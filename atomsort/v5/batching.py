"""
S2 (IDEA_BANK): parallel batching of single-atom relay/repair segments.

The frozen v4 relay repair emits one AOD move per straight single-atom segment ("seg" moves), executed one after
another. In the P model one AOD move may carry several tweezers with different displacements, so independent
segments can share a move and pay the fixed pick/drop ramp once instead of k times.

Algorithm (list scheduling with a commutation test; the plan's final state is unchanged):
  * Only maximal runs of single-tweezer moves are rebatched. Every multi-tweezer move (supply, column phases) is a
    barrier, so the line phases are untouched.
  * Inside a run, take the first unscheduled segment as the seed of a new batch. Scan forward over the next `window`
    unscheduled segments. Segment s joins the batch if
      (a) its footprint (start cell + every lattice site within clearance of its path, path_offsets) is disjoint
          from the footprints of every earlier unscheduled segment it would overtake, and of the batch members.
          Disjoint footprints commute, so reordering cannot change the final state or any skipped segment's legality;
      (b) its row/column displacements are consistent with the batch's AOD tones (a row tone has one dr, a column
          tone one dc); and
      (c) the merged move passes the ground-truth checker (legality.check_move) on the live grid, with
          `expected` = exactly the batch's atoms (so no spectator is picked up, and empty tweezers at the extra
          intersections sweep clear of every static atom: rule L5).
  * Apply the batch, repeat.
The whole new plan is then replayed through the strict validator. If it is illegal or changes the final occupancy,
the original plan is returned (never observed in tests; counted in info["s2_fallback"]).

The loss model is unchanged (the same atoms make the same hops: same handoffs and transport sites). Only the number of
moves, and so the time, falls. In the U model all tweezers share one displacement, so only equal-displacement
segments can merge and the checker enforces that.
"""
from __future__ import annotations
import numpy as np

from ..model.move import Move
from ..model.legality import check_move, path_offsets


def _is_single(mv):
    return len(mv.rows) == 1 and len(mv.cols) == 1


def _footprint(mv, clearance):
    r, c = mv.rows[0], mv.cols[0]
    offs = path_offsets(int(mv.dr[0]), int(mv.dc[0]), clearance)
    s = {(r, c)}
    for o in offs:
        s.add((r + int(o[0]), c + int(o[1])))
    return s


def _merge(members):
    rows, cols = {}, {}
    for mv in members:
        r, c, dr, dc = mv.rows[0], mv.cols[0], mv.dr[0], mv.dc[0]
        if rows.setdefault(r, dr) != dr or cols.setdefault(c, dc) != dc:
            return None
    R = tuple(sorted(rows)); C = tuple(sorted(cols))
    return Move.fast(R, C, tuple(rows[r] for r in R), tuple(cols[c] for c in C), "seg-batch")


def _apply(occ, mv):
    R = np.asarray(mv.rows); C = np.asarray(mv.cols)
    Re = R + np.asarray(mv.dr); Ce = C + np.asarray(mv.dc)
    sub = occ[np.ix_(R, C)].copy()
    occ[np.ix_(R, C)] = False
    occ[np.ix_(Re, Ce)] |= sub


def _batch_run(cur, run, cfg, window, max_batch):
    out = []
    fps = [_footprint(m, cfg.clearance_sites) for m in run]
    pending = list(range(len(run)))
    while pending:
        seed = pending[0]
        members = [run[seed]]
        taken = [0]
        fp_batch = set(fps[seed])
        fp_skipped = set()
        rows_used = {run[seed].rows[0]: run[seed].dr[0]}
        cols_used = {run[seed].cols[0]: run[seed].dc[0]}
        for k in range(1, min(window, len(pending))):
            if len(members) >= max_batch:
                break
            i = pending[k]
            mv = run[i]
            fp = fps[i]
            ok = fp.isdisjoint(fp_skipped) and fp.isdisjoint(fp_batch)
            if ok:
                r, c, dr, dc = mv.rows[0], mv.cols[0], mv.dr[0], mv.dc[0]
                ok = rows_used.get(r, dr) == dr and cols_used.get(c, dc) == dc
                # a new row AND a new column creates intersections with every existing tone: cheap reject when the
                # batch already spans both several rows and several columns (ghost tweezers almost never clear)
            if ok:
                trial = _merge(members + [mv])
                exp = np.zeros_like(cur)
                for m in members + [mv]:
                    exp[m.rows[0], m.cols[0]] = True
                ok = trial is not None and check_move(cur, trial, cfg, expected=exp)[0]
            if ok:
                members.append(mv); taken.append(k)
                fp_batch |= fp
                rows_used.setdefault(mv.rows[0], mv.dr[0]); cols_used.setdefault(mv.cols[0], mv.dc[0])
            else:
                fp_skipped |= fp
        mv = members[0] if len(members) == 1 else _merge(members)
        _apply(cur, mv)
        out.append(mv)
        for k in reversed(taken):
            pending.pop(k)
    return out


def batch_plan(occ, moves, cfg, target=None, window=64, max_batch=64, validate=True):
    """Return (new_moves, info). `moves` is any legal plan for `occ`."""
    cur = np.array(occ, dtype=bool, copy=True)
    out, run = [], []
    n_single = 0

    def flush():
        nonlocal run
        if run:
            out.extend(_batch_run(cur, run, cfg, window, max_batch))
            run = []

    for mv in moves:
        if _is_single(mv):
            run.append(mv); n_single += 1
        else:
            flush()
            out.append(mv)
            _apply(cur, mv)
    flush()
    info = dict(s2_in=len(moves), s2_out=len(out), s2_single=n_single, s2_fallback=False)
    if validate:
        from ..v4.fastcheck import fast_validate
        ref = np.array(occ, dtype=bool, copy=True)
        for mv in moves:
            _apply(ref, mv)
        v = fast_validate(occ, out, cfg, target)
        if not v["legal"] or not np.array_equal(ref, cur):
            info["s2_fallback"] = True
            return list(moves), info
    return out, info


# ---------------------------------------------------------------- compiled version (same rules, same output)
import math as _math
import numba as nb


@nb.njit(cache=True)
def _path_cells(r, c, dr, dc, clearance, n, m, buf):
    """Lattice cells within `clearance` of segment (r,c)->(r+dr,c+dc), endpoint included, start excluded
    (identical set to legality.path_offsets shifted by (r,c)). Cells outside the grid are written as -1."""
    pad = int(_math.ceil(clearance))
    L2 = float(dr * dr + dc * dc)
    k = 0
    for gr in range(min(0, dr) - pad, max(0, dr) + pad + 1):
        for gc in range(min(0, dc) - pad, max(0, dc) + pad + 1):
            if gr == 0 and gc == 0:
                continue
            if gr == dr and gc == dc:
                keep = True
            else:
                t = (gr * dr + gc * dc) / L2
                t = min(1.0, max(0.0, t))
                ex = gr - t * dr; ey = gc - t * dc
                keep = _math.sqrt(ex * ex + ey * ey) < clearance - 1e-9
            if keep:
                rr = r + gr; cc = c + gc
                buf[k] = rr * m + cc if (0 <= rr < n and 0 <= cc < m) else -1
                k += 1
    return k


@nb.njit(cache=True)
def _batch_nb(cur, segs, window, max_batch, sep, uniform, clearance):
    """segs: (k,4) r,c,dr,dc single-atom moves (a legal sequential run on `cur`).
    Returns (batch_id per segment in execution order: order[], bid[]). Applies the batches to cur."""
    n, m = cur.shape
    k = segs.shape[0]
    pending = np.arange(k)
    npend = k
    order = np.empty(k, np.int64); bid = np.empty(k, np.int64); no = 0
    skip = np.zeros(n * m, np.int64); inb = np.zeros(n * m, np.int64); start_mark = np.zeros(n * m, np.int64)
    rowdr = np.zeros(n, np.int64); rowon = np.zeros(n, np.int64)
    coldc = np.zeros(m, np.int64); colon = np.zeros(m, np.int64)
    buf = np.empty((2 * int(_math.ceil(clearance)) + 1 + n + m) ** 2 + 8, np.int64)
    mem = np.empty(k, np.int64)
    R = np.empty(n, np.int64); C = np.empty(m, np.int64)
    b = 0
    while npend > 0:
        b += 1
        stamp = b
        nm = 0; nR = 0; nC = 0
        taken = np.zeros(min(window, npend), np.bool_)
        for kk in range(min(window, npend)):
            i = pending[kk]
            r = segs[i, 0]; c = segs[i, 1]; dr = segs[i, 2]; dc = segs[i, 3]
            nf = _path_cells(r, c, dr, dc, clearance, n, m, buf)
            ok = True
            if kk > 0:
                if nm >= max_batch:
                    ok = False
                x0 = r * m + c
                if ok and (skip[x0] == stamp or inb[x0] == stamp):
                    ok = False
                if ok:
                    for q in range(nf):
                        y = buf[q]
                        if y >= 0 and (skip[y] == stamp or inb[y] == stamp):
                            ok = False
                            break
                if ok and rowon[r] == stamp and rowdr[r] != dr:
                    ok = False
                if ok and colon[c] == stamp and coldc[c] != dc:
                    ok = False
                if ok and uniform and nm > 0:
                    if dr != rowdr[R[0]] or dc != coldc[C[0]]:
                        ok = False
                if ok:
                    newr = rowon[r] != stamp; newc = colon[c] != stamp
                    # tone order/separation (start and end) for the new tone
                    if newr:
                        for j in range(nR):
                            ro = R[j]
                            if abs(ro - r) < sep or abs((ro + rowdr[ro]) - (r + dr)) < sep or \
                               (ro < r) != (ro + rowdr[ro] < r + dr):
                                ok = False
                                break
                    if ok and newc:
                        for j in range(nC):
                            co = C[j]
                            if abs(co - c) < sep or abs((co + coldc[co]) - (c + dc)) < sep or \
                               (co < c) != (co + coldc[co] < c + dc):
                                ok = False
                                break
                    # new intersections: (r, every col) if new row; (every row, c) if new col; and (r, c)
                    if ok:
                        start_mark[r * m + c] = stamp          # tentatively a member start
                        nRr = nR + (1 if newr else 0); nCc = nC + (1 if newc else 0)
                        for a in range(nRr):
                            rr = R[a] if a < nR else r
                            for bb in range(nCc):
                                cc = C[bb] if bb < nC else c
                                if not ((rr == r and newr) or (cc == c and newc)):
                                    continue                  # old intersection, already checked
                                if rr == r and cc == c:
                                    continue                  # the member itself (checked as a single move)
                                if cur[rr, cc] and start_mark[rr * m + cc] != stamp:
                                    ok = False                # spectator pick-up
                                    break
                                a_dr = dr if rr == r else rowdr[rr]
                                a_dc = dc if cc == c else coldc[cc]
                                er = rr + a_dr; ec = cc + a_dc
                                if er < 0 or er >= n or ec < 0 or ec >= m:
                                    ok = False
                                    break
                                if a_dr == 0 and a_dc == 0:
                                    continue
                                nq = _path_cells(rr, cc, a_dr, a_dc, clearance, n, m, buf)
                                for q in range(nq):
                                    y = buf[q]
                                    if y >= 0 and cur[y // m, y % m] and start_mark[y] != stamp:
                                        ok = False
                                        break
                                if not ok:
                                    break
                            if not ok:
                                break
                        # the old members' paths: a new member atom is no longer static, so nothing new to check;
                        # but the NEW member's own path must also clear (static set unchanged except members)
                        if not ok:
                            start_mark[r * m + c] = 0
                    if ok:
                        nf = _path_cells(r, c, dr, dc, clearance, n, m, buf)   # buf was reused
            if ok:
                taken[kk] = True
                mem[nm] = i; nm += 1
                start_mark[r * m + c] = stamp
                inb[r * m + c] = stamp
                for q in range(nf):
                    y = buf[q]
                    if y >= 0:
                        inb[y] = stamp
                if rowon[r] != stamp:
                    rowon[r] = stamp; rowdr[r] = dr; R[nR] = r; nR += 1
                if colon[c] != stamp:
                    colon[c] = stamp; coldc[c] = dc; C[nC] = c; nC += 1
            else:
                skip[r * m + c] = stamp
                nf = _path_cells(r, c, dr, dc, clearance, n, m, buf)   # buf may have been reused by the checks
                for q in range(nf):
                    y = buf[q]
                    if y >= 0:
                        skip[y] = stamp
        # apply batch: all members leave, then land
        for j in range(nm):
            i = mem[j]
            cur[segs[i, 0], segs[i, 1]] = False
        for j in range(nm):
            i = mem[j]
            cur[segs[i, 0] + segs[i, 2], segs[i, 1] + segs[i, 3]] = True
            order[no] = i; bid[no] = b; no += 1
        # compact pending
        w = 0
        for kk in range(npend):
            if kk < taken.size and taken[kk]:
                continue
            pending[w] = pending[kk]; w += 1
        npend = w
    return order, bid


def _batch_run_fast(cur, run, cfg, window, max_batch):
    segs = np.array([(mv.rows[0], mv.cols[0], mv.dr[0], mv.dc[0]) for mv in run], np.int64)
    order, bid = _batch_nb(cur, segs, window, max_batch, cfg.min_tone_sep_sites, bool(cfg.uniform_displacement),
                           float(cfg.clearance_sites))
    out, j = [], 0
    while j < len(order):
        e = j
        while e < len(order) and bid[e] == bid[j]:
            e += 1
        grp = [run[i] for i in order[j:e]]
        out.append(grp[0] if len(grp) == 1 else _merge(grp))
        j = e
    return out


def batch_plan_fast(occ, moves, cfg, target=None, window=64, max_batch=64, validate=True):
    """Compiled S2 (same rules as batch_plan; tests check the outputs agree). Needs empty_tweezer_clearance=True
    and no tone budget; otherwise it falls back to the Python version."""
    if not cfg.empty_tweezer_clearance or cfg.max_row_tones is not None or cfg.max_col_tones is not None:
        return batch_plan(occ, moves, cfg, target, window, max_batch, validate)
    cur = np.array(occ, dtype=bool, copy=True)
    out, run = [], []
    for mv in moves:
        if _is_single(mv):
            run.append(mv)
        else:
            if run:
                out.extend(_batch_run_fast(cur, run, cfg, window, max_batch)); run = []
            out.append(mv)
            _apply(cur, mv)
    if run:
        out.extend(_batch_run_fast(cur, run, cfg, window, max_batch))
    info = dict(s2_in=len(moves), s2_out=len(out), s2_fallback=False)
    if validate:
        from ..v4.fastcheck import fast_validate
        v = fast_validate(occ, out, cfg, target)
        ref = np.array(occ, dtype=bool, copy=True)
        for mv in moves:
            _apply(ref, mv)
        if not v["legal"] or not np.array_equal(v["final"], ref):
            info["s2_fallback"] = True
            return list(moves), info
    return out, info
