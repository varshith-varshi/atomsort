"""
v3 real-time version of the reservoir-supply planner (ideas 1+5+6).

Pipeline (ORIGINAL move model):
  1. reservoir supply  -- horizontal chain transfers (<= 3 atoms per chain) only
     in rows outside the target, raising every target column's atom count to H;
     compiled (numba).  Each row's transfers form one order-preserving line map.
  2. v1 parallel line executor runs the supply rows, then v1's column phase.
  3. relay repair for the few holes left: path-domino Dijkstra (numba, stops as
     soon as every hole is settled), every relay of a round accepted if its hops
     are legal on the live grid, exact cheap per-hop check (clearance < 0.707).
Every plan is still replayed through the strict v1 checker by the benchmark.
"""
from __future__ import annotations
import time
import numpy as np
import numba as nb

from ..model.move import Move, Plan
from .base import register
from . import lines
from . import planners as v1p
from .v2_paths import D8, INF, _depth, relay_moves


@nb.njit(cache=True)
def _supply_nb(O, r0, r1, c0, c1, max_chain, lam):
    nr, nc = O.shape
    return _supply_state_nb(O.copy(), np.zeros((nr, nc), np.int64), np.zeros((nr, nc), np.bool_),
                            r0, r1, c0, c1, max_chain, lam, False)


@nb.njit(cache=True)
def _supply_state_nb(O, D, moved, r0, r1, c0, c1, max_chain, lam, target_rows):
    """In-place continuation version: O (current), D (pending w.r.t. original
    positions), moved (atoms already moved; never moved twice)."""
    nr, nc = O.shape
    H = r1 - r0
    cnt = np.zeros(nc, np.int64)
    for c in range(nc):
        for r in range(nr):
            if O[r, c]:
                cnt[c] += 1
    rows_ok = np.ones(nr, np.bool_)
    if not target_rows:
        for r in range(r0, r1):
            rows_ok[r] = False
    dist_row = np.zeros(nr)
    for r in range(nr):
        dist_row[r] = max(max(r0 - r, r - (r1 - 1)), 0)
    cand_c = np.empty(2 * nr)
    cand_r = np.empty(2 * nr, np.int64)
    cand_a = np.empty(2 * nr, np.int64)
    for _ in range(8):
        progress = False
        # columns by deficit (largest first)
        defi = np.empty(c1 - c0, np.int64)
        for j in range(c1 - c0):
            defi[j] = H - cnt[c0 + j]
        order = np.argsort(-defi, kind="mergesort")
        for oj in range(order.size):
            c = c0 + order[oj]
            need = H - cnt[c]
            if need <= 0:
                continue
            nc_ = 0
            for r in range(nr):
                if not rows_ok[r] or O[r, c]:
                    continue
                for side in range(2):
                    step = -1 if side == 0 else 1
                    x = c + step
                    k = 0
                    while 0 <= x < nc:
                        if O[r, x]:
                            if moved[r, x]:
                                break
                            donor = (x < c0 or x >= c1) or (cnt[x] > H)
                            if donor:
                                if k + 1 <= max_chain:
                                    cand_c[nc_] = k + 1 + lam * dist_row[r]
                                    cand_r[nc_] = r
                                    cand_a[nc_] = x
                                    nc_ += 1
                                break
                            k += 1
                            if k + 1 > max_chain:
                                break
                        x += step
            if nc_ == 0:
                continue
            idx = np.argsort(cand_c[:nc_], kind="mergesort")
            used = np.zeros(nr, np.bool_)
            for ii in range(nc_):
                if need <= 0:
                    break
                i = idx[ii]
                r = cand_r[i]; a = cand_a[i]
                if used[r] or O[r, c] or not O[r, a] or moved[r, a]:
                    continue
                if (c0 <= a < c1) and cnt[a] <= H:
                    continue
                lo = min(a, c); hi = max(a, c)
                ok = True
                nseg = 0
                for x in range(lo, hi + 1):
                    if O[r, x]:
                        nseg += 1
                        if moved[r, x]:
                            ok = False
                if not ok:
                    continue
                seg = np.empty(nseg, np.int64)
                j = 0
                for x in range(lo, hi + 1):
                    if O[r, x]:
                        seg[j] = x; j += 1
                newp = np.empty(nseg, np.int64)
                if a < c:
                    for j in range(nseg - 1):
                        newp[j] = seg[j + 1]
                    newp[nseg - 1] = c
                else:
                    newp[0] = c
                    for j in range(1, nseg):
                        newp[j] = seg[j - 1]
                for j in range(nseg):
                    O[r, seg[j]] = False
                for j in range(nseg):
                    O[r, newp[j]] = True
                    D[r, seg[j]] = newp[j] - seg[j]
                    moved[r, newp[j]] = True
                cnt[a] -= 1; cnt[c] += 1
                need -= 1; used[r] = True; progress = True
        if not progress:
            break
    return D


@nb.njit(cache=True)
def _dijkstra_holes(cur, spare, holes, n_holes, turn_cost, D8, max_obst, step_cost):
    """v2 path-domino Dijkstra with early exit once all holes are settled."""
    n, m = cur.shape
    S = n * m * 8
    dist = np.full(S, INF, np.int64)
    obst = np.zeros(S, np.int32)
    par = np.full(S, -1, np.int64)
    done = np.zeros(n * m, np.bool_)
    cap = 8 * S + 64
    heap_c = np.empty(cap, np.int64)
    heap_s = np.empty(cap, np.int64)
    hn = 0
    settled = 0
    for r in range(n):
        for c in range(m):
            if not spare[r, c]:
                continue
            for d in range(8):
                rr = r + D8[d, 0]; cc = c + D8[d, 1]
                if 0 <= rr < n and 0 <= cc < m:
                    ob = 1 if cur[rr, cc] else 0
                    cst = 256 * (1 + ob) + step_cost
                    s = (rr * m + cc) * 8 + d
                    if cst < dist[s]:
                        dist[s] = cst; obst[s] = ob; par[s] = -(r * m + c + 1)
                        i = hn; hn += 1
                        heap_c[i] = cst; heap_s[i] = s
                        while i > 0:
                            p = (i - 1) // 2
                            if heap_c[p] <= heap_c[i]:
                                break
                            heap_c[p], heap_c[i] = heap_c[i], heap_c[p]
                            heap_s[p], heap_s[i] = heap_s[i], heap_s[p]
                            i = p
    while hn > 0 and settled < n_holes:
        cst = heap_c[0]; s = heap_s[0]
        hn -= 1
        heap_c[0] = heap_c[hn]; heap_s[0] = heap_s[hn]
        i = 0
        while True:
            l = 2 * i + 1; r2 = l + 1; sm = i
            if l < hn and heap_c[l] < heap_c[sm]:
                sm = l
            if r2 < hn and heap_c[r2] < heap_c[sm]:
                sm = r2
            if sm == i:
                break
            heap_c[sm], heap_c[i] = heap_c[i], heap_c[sm]
            heap_s[sm], heap_s[i] = heap_s[i], heap_s[sm]
            i = sm
        if cst > dist[s]:
            continue
        cell = s // 8
        if holes[cell // m, cell % m] and not done[cell]:
            done[cell] = True
            settled += 1
        d = s % 8
        r = cell // m; c = cell % m
        for d2 in range(8):
            rr = r + D8[d2, 0]; cc = c + D8[d2, 1]
            if rr < 0 or rr >= n or cc < 0 or cc >= m:
                continue
            ob = 1 if cur[rr, cc] else 0
            if obst[s] + ob > max_obst:
                continue
            tc = turn_cost if (d2 != d and not cur[r, c]) else 0
            c2 = cst + 256 * (ob + tc) + step_cost
            s2 = (rr * m + cc) * 8 + d2
            if c2 < dist[s2] and hn < cap:
                dist[s2] = c2; obst[s2] = obst[s] + ob; par[s2] = s
                i = hn; hn += 1
                heap_c[i] = c2; heap_s[i] = s2
                while i > 0:
                    p = (i - 1) // 2
                    if heap_c[p] <= heap_c[i]:
                        break
                    heap_c[p], heap_c[i] = heap_c[i], heap_c[p]
                    heap_s[p], heap_s[i] = heap_s[i], heap_s[p]
                    i = p
    return dist, par


def _cells(par, s, m):
    out = [s]
    while par[s] >= 0:
        s = int(par[s]); out.append(s)
    src = -int(par[s]) - 1
    out.reverse()
    return [(src // m, src % m)] + [((x // 8) // m, (x // 8) % m) for x in out]


def cascade_supply(occ, box, passes=((3, False), (6, False), (3, True))):
    r0, r1, c0, c1 = box
    O = occ.copy(); D = np.zeros(occ.shape, np.int64); moved = np.zeros(occ.shape, np.bool_)
    for mc, tr in passes:
        D = _supply_state_nb(O, D, moved, r0, r1, c0, c1, mc, 0.5, tr)
    return D


def fast_relay_repair(cur, target, cfg, max_rounds=12):
    from .v2_paths import loss_step_cost
    n, m = cur.shape
    depth = _depth(target)
    sc = loss_step_cost(cfg)
    moves = []
    for _ in range(max_rounds):
        holes = target & ~cur
        nh = int(holes.sum())
        if nh == 0:
            break
        dist, par = _dijkstra_holes(cur, cur & ~target, holes, nh, 1, D8, 6, sc)
        dist = dist.reshape(n, m, 8)
        best = dist.min(axis=2)
        hr, hc = np.nonzero(holes & (best < INF))
        if hr.size == 0:
            break
        idx = np.lexsort((best[hr, hc], -depth[hr, hc]))
        acc = 0
        for i in idx:
            r, c = int(hr[i]), int(hc[i])
            d = int(np.argmin(dist[r, c]))
            cells = _cells(par, (r * m + c) * 8 + d, m)
            if not cur[cells[0]] or cur[cells[-1]]:
                continue
            mv, new = relay_moves(cur, cells, cfg, "segments", fast=True)
            if mv is None:
                continue
            cur = new
            moves.extend(mv)
            acc += 1
        if acc == 0:
            break
    return moves, cur


@register("v3")
def plan_v3(occ, target, cfg):
    """FINAL v3 candidate (original model): parallel reservoir supply + parallel
    column phase + fast relay repair; Hungarian fallback if anything is left."""
    t0 = time.perf_counter()
    box = v1p._box(target)
    r0, r1, c0, c1 = box
    D = _supply_nb(occ, r0, r1, c0, c1, 3, 0.5)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=True, tag="res-supply")
    moves = list(mv)
    Dv = lines.assign_columns(cur, box, w_move=2.0)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    hb = int((target & ~cur).sum())
    if hb:
        rep, cur = fast_relay_repair(cur, target, cfg)
        moves += rep
    if not cur[target].all():
        from .singles import hungarian_singles
        rest, cur = hungarian_singles(cur, target, cfg)
        moves += rest
    p = Plan(moves, "v3", dict(complete=bool(cur[target].all()), holes_before_repair=hb))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


def _v3_pipeline(occ, target, cfg, passes, name):
    t0 = time.perf_counter()
    box = v1p._box(target)
    D = cascade_supply(occ, box, passes)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=True, tag="res-supply")
    moves = list(mv)
    Dv = lines.assign_columns(cur, box, w_move=2.0)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    hb = int((target & ~cur).sum())
    if hb:
        rep, cur = fast_relay_repair(cur, target, cfg)
        moves += rep
    if not cur[target].all():
        from .singles import hungarian_singles
        rest, cur = hungarian_singles(cur, target, cfg)
        moves += rest
    p = Plan(moves, name, dict(complete=bool(cur[target].all()), holes_before_repair=hb))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


@register("v3-c2")
def plan_v3_c2(occ, target, cfg):
    return _v3_pipeline(occ, target, cfg, ((3, False), (6, False)), "v3-c2")


@register("v3-c3")
def plan_v3_c3(occ, target, cfg):
    return _v3_pipeline(occ, target, cfg, ((3, False), (6, False), (3, True)), "v3-c3")


@register("v3-c4")
def plan_v3_c4(occ, target, cfg):
    return _v3_pipeline(occ, target, cfg, ((3, False), (6, False), (3, True), (6, True)), "v3-c4")


@nb.njit(cache=True)
def _local_relay_nb(cur, spare, hr, hc, R, D8, step_cost, max_obst):
    """Reverse path-domino search from ONE hole inside a (2R+1)^2 window.
    States (cell, dir); cost = 256 * pick-ups + step_cost * steps, where entering an
    occupied target atom = one relayed obstacle (+256), a turn at an empty site
    (+256, original model: each straight segment is its own move), and reaching a
    spare atom ends the search (its own pick-up +256).  Returns the path cells
    from the spare to the hole as an (k, 2) array, or an empty array."""
    n, m = cur.shape
    r0 = max(0, hr - R); r1 = min(n, hr + R + 1)
    c0 = max(0, hc - R); c1 = min(m, hc + R + 1)
    W = c1 - c0
    S = (r1 - r0) * W * 8
    dist = np.full(S, INF, np.int64)
    obst = np.zeros(S, np.int32)
    par = np.full(S, -1, np.int64)
    cap = 8 * S + 64
    hc_ = np.empty(cap, np.int64); hs_ = np.empty(cap, np.int64)
    hn = 0
    # seeds: leave the hole in all 8 directions (first step's direction)
    for d in range(8):
        rr = hr + D8[d, 0]; cc = hc + D8[d, 1]
        if r0 <= rr < r1 and c0 <= cc < c1:
            s = ((rr - r0) * W + (cc - c0)) * 8 + d
            ob = 1 if cur[rr, cc] else 0
            cst = step_cost + 256 * ob
            if cst < dist[s]:
                dist[s] = cst; obst[s] = ob; par[s] = -1
                i = hn; hn += 1; hc_[i] = cst; hs_[i] = s
                while i > 0:
                    p = (i - 1) // 2
                    if hc_[p] <= hc_[i]:
                        break
                    hc_[p], hc_[i] = hc_[i], hc_[p]; hs_[p], hs_[i] = hs_[i], hs_[p]; i = p
    best_s = -1
    while hn > 0:
        cst = hc_[0]; s = hs_[0]
        hn -= 1; hc_[0] = hc_[hn]; hs_[0] = hs_[hn]
        i = 0
        while True:
            l = 2 * i + 1; r2 = l + 1; sm = i
            if l < hn and hc_[l] < hc_[sm]:
                sm = l
            if r2 < hn and hc_[r2] < hc_[sm]:
                sm = r2
            if sm == i:
                break
            hc_[sm], hc_[i] = hc_[i], hc_[sm]; hs_[sm], hs_[i] = hs_[i], hs_[sm]; i = sm
        if cst > dist[s]:
            continue
        cell = s // 8; d = s % 8
        r = r0 + cell // W; c = c0 + cell % W
        if spare[r, c]:
            best_s = s            # first settled spare = cheapest source (its pick-up already counted as obstacle cost)
            break
        for d2 in range(8):
            rr = r + D8[d2, 0]; cc = c + D8[d2, 1]
            if rr < r0 or rr >= r1 or cc < c0 or cc >= c1:
                continue
            ob = 1 if cur[rr, cc] else 0
            if obst[s] + ob > max_obst + 1:
                continue
            tc = 1 if (d2 != d and not cur[r, c]) else 0
            c2 = cst + 256 * (ob + tc) + step_cost
            s2 = ((rr - r0) * W + (cc - c0)) * 8 + d2
            if c2 < dist[s2] and hn < cap:
                dist[s2] = c2; obst[s2] = obst[s] + ob; par[s2] = s
                i = hn; hn += 1; hc_[i] = c2; hs_[i] = s2
                while i > 0:
                    p = (i - 1) // 2
                    if hc_[p] <= hc_[i]:
                        break
                    hc_[p], hc_[i] = hc_[i], hc_[p]; hs_[p], hs_[i] = hs_[i], hs_[p]; i = p
    if best_s < 0:
        return np.empty((0, 2), np.int64)
    # walk back: spare ... hole (the state chain goes from hole outward)
    k = 1
    s = best_s
    while par[s] >= 0:
        s = par[s]; k += 1
    out = np.empty((k + 1, 2), np.int64)
    s = best_s; j = 0
    while True:
        cell = s // 8
        out[j, 0] = r0 + cell // W; out[j, 1] = c0 + cell % W
        j += 1
        if par[s] < 0:
            break
        s = par[s]
    out[k, 0] = hr; out[k, 1] = hc
    return out


def local_relay_repair(cur, target, cfg, R=0, R_max=30):
    from .v2_paths import loss_step_cost
    sc = loss_step_cost(cfg)
    depth = _depth(target)
    moves = []
    pending = np.argwhere(target & ~cur)
    pending = pending[np.argsort(-depth[pending[:, 0], pending[:, 1]], kind="stable")]
    # chessboard distance to the nearest spare atom: a lower bound for the whole
    # repair (spares are only used up), so it sizes each search window correctly
    from scipy.ndimage import distance_transform_cdt
    dspare = distance_transform_cdt(~(cur & ~target), metric="chessboard")
    for (hr, hc) in pending:
        if cur[hr, hc]:
            continue
        rad = int(dspare[hr, hc]) + 3
        while rad <= max(R_max, rad):
            path = _local_relay_nb(cur, cur & ~target, int(hr), int(hc), rad, D8, sc, 8)
            if len(path):
                cells = [(int(a), int(b)) for a, b in path]
                mv, new = relay_moves(cur, cells, cfg, "segments", fast=True)
                if mv is not None:
                    cur = new
                    moves.extend(mv)
                    break
            if rad >= R_max:
                break
            rad = min(2 * rad, R_max)
    return moves, cur


@register("v3-local")
def plan_v3_local(occ, target, cfg):
    """v3 with per-hole local relay repair (no global Dijkstra rounds)."""
    t0 = time.perf_counter()
    box = v1p._box(target)
    r0, r1, c0, c1 = box
    D = _supply_nb(occ, r0, r1, c0, c1, 3, 0.5)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=True, tag="res-supply")
    moves = list(mv)
    Dv = lines.assign_columns(cur, box, w_move=2.0)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    hb = int((target & ~cur).sum())
    if hb:
        rep, cur = local_relay_repair(cur, target, cfg)
        moves += rep
    if not cur[target].all():
        rep, cur = fast_relay_repair(cur, target, cfg)
        moves += rep
    if not cur[target].all():
        from .singles import hungarian_singles
        rest, cur = hungarian_singles(cur, target, cfg)
        moves += rest
    p = Plan(moves, "v3-local", dict(complete=bool(cur[target].all()), holes_before_repair=hb))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


def hybrid_relay_repair(cur, target, cfg, global_rounds=1):
    """One (or a few) global multi-source Dijkstra rounds settle most holes at once;
    the remaining holes (whose spare was taken by another relay) get local searches."""
    moves, cur = fast_relay_repair(cur, target, cfg, max_rounds=global_rounds)
    if not cur[target].all():
        mv, cur = local_relay_repair(cur, target, cfg)
        moves += mv
    return moves, cur


def _v3_core(occ, target, cfg, name, repair):
    t0 = time.perf_counter()
    box = v1p._box(target)
    r0, r1, c0, c1 = box
    D = _supply_nb(occ, r0, r1, c0, c1, 3, 0.5)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=True, tag="res-supply")
    moves = list(mv)
    Dv = lines.assign_columns(cur, box, w_move=2.0)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    hb = int((target & ~cur).sum())
    if hb:
        rep, cur = repair(cur, target, cfg)
        moves += rep
    if not cur[target].all():
        rep, cur = fast_relay_repair(cur, target, cfg)
        moves += rep
    if not cur[target].all():
        from .singles import hungarian_singles
        rest, cur = hungarian_singles(cur, target, cfg)
        moves += rest
    p = Plan(moves, name, dict(complete=bool(cur[target].all()), holes_before_repair=hb))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


@register("v3-hyb")
def plan_v3_hyb(occ, target, cfg):
    return _v3_core(occ, target, cfg, "v3-hyb", hybrid_relay_repair)


@nb.njit(cache=True)
def _dijkstra_cells(cur, spare, holes, n_holes, D8, step_cost):
    """Cell-level path-domino Dijkstra (8x fewer states than the (cell, dir) version).
    The turn cost is charged against the incoming direction of the settled label
    (approximate: a label-setting heuristic, not exact for turn costs).  Early exit
    when every hole is settled.  Returns dist, par (cell index or -(src+1))."""
    n, m = cur.shape
    N = n * m
    dist = np.full(N, INF, np.int64)
    par = np.full(N, -1, np.int64)
    din = np.full(N, -1, np.int64)
    obst = np.zeros(N, np.int32)
    done = np.zeros(N, np.bool_)
    srcof = np.full(N, -1, np.int64)
    cap = 8 * N + 64
    hc_ = np.empty(cap, np.int64); hs_ = np.empty(cap, np.int64)
    hn = 0
    for r in range(n):
        for c in range(m):
            if not spare[r, c]:
                continue
            for d in range(8):
                rr = r + D8[d, 0]; cc = c + D8[d, 1]
                if 0 <= rr < n and 0 <= cc < m:
                    ob = 1 if cur[rr, cc] else 0
                    cst = 256 * (1 + ob) + step_cost
                    x = rr * m + cc
                    if cst < dist[x]:
                        dist[x] = cst; par[x] = -(r * m + c + 1); din[x] = d; obst[x] = ob
                        srcof[x] = r * m + c
                        i = hn; hn += 1; hc_[i] = cst; hs_[i] = x
                        while i > 0:
                            p = (i - 1) // 2
                            if hc_[p] <= hc_[i]:
                                break
                            hc_[p], hc_[i] = hc_[i], hc_[p]; hs_[p], hs_[i] = hs_[i], hs_[p]; i = p
    settled = 0
    while hn > 0 and settled < n_holes:
        cst = hc_[0]; x = hs_[0]
        hn -= 1; hc_[0] = hc_[hn]; hs_[0] = hs_[hn]
        i = 0
        while True:
            l = 2 * i + 1; r2 = l + 1; sm = i
            if l < hn and hc_[l] < hc_[sm]:
                sm = l
            if r2 < hn and hc_[r2] < hc_[sm]:
                sm = r2
            if sm == i:
                break
            hc_[sm], hc_[i] = hc_[i], hc_[sm]; hs_[sm], hs_[i] = hs_[i], hs_[sm]; i = sm
        if done[x] or cst > dist[x]:
            continue
        done[x] = True
        r = x // m; c = x % m
        if holes[r, c]:
            settled += 1
        for d2 in range(8):
            rr = r + D8[d2, 0]; cc = c + D8[d2, 1]
            if rr < 0 or rr >= n or cc < 0 or cc >= m:
                continue
            y = rr * m + cc
            if done[y]:
                continue
            ob = 1 if cur[rr, cc] else 0
            if obst[x] + ob > 8:
                continue
            tc = 1 if (d2 != din[x] and not cur[r, c]) else 0
            c2 = cst + 256 * (ob + tc) + step_cost
            if c2 < dist[y] and hn < cap:
                dist[y] = c2; par[y] = x; din[y] = d2; obst[y] = obst[x] + ob
                srcof[y] = srcof[x]
                i = hn; hn += 1; hc_[i] = c2; hs_[i] = y
                while i > 0:
                    p = (i - 1) // 2
                    if hc_[p] <= hc_[i]:
                        break
                    hc_[p], hc_[i] = hc_[i], hc_[p]; hs_[p], hs_[i] = hs_[i], hs_[p]; i = p
    return dist, par, srcof


def cell_relay_repair(cur, target, cfg, max_rounds=60):
    from .v2_paths import loss_step_cost
    n, m = cur.shape
    sc = loss_step_cost(cfg)
    depth = _depth(target)
    moves = []
    for _ in range(max_rounds):
        holes = target & ~cur
        nh = int(holes.sum())
        if nh == 0:
            break
        dist, par, srcof = _dijkstra_cells(cur, cur & ~target, holes, nh, D8, sc)
        hr, hc = np.nonzero(holes)
        ok = dist[hr * m + hc] < INF
        hr, hc = hr[ok], hc[ok]
        if hr.size == 0:
            break
        idx = np.lexsort((dist[hr * m + hc], -depth[hr, hc]))
        acc = 0
        used = set()
        for i in idx:
            x = int(hr[i] * m + hc[i])
            sid = int(srcof[x])
            if sid in used:
                continue                       # its spare was taken this round -> next round
            path = [x]
            while par[x] >= 0:
                x = int(par[x]); path.append(x)
            src = -int(par[x]) - 1
            cells = [(src // m, src % m)] + [(y // m, y % m) for y in reversed(path)]
            if not cur[cells[0]] or cur[cells[-1]]:
                continue
            mv, new = relay_moves(cur, cells, cfg, "segments", fast=True)
            if mv is None:
                continue
            used.add(sid)
            cur = new
            moves.extend(mv)
            acc += 1
        if acc == 0:
            break
    return moves, cur


@register("v3-cell")
def plan_v3_cell(occ, target, cfg):
    """v3 with cell-level Dijkstra relay repair (fast)."""
    return _v3_core(occ, target, cfg, "v3-cell", cell_relay_repair)


@register("v3a")
def plan_v3a(occ, target, cfg):
    """v3-cell, adaptive: with <= 120 holes (feedback rounds) only the fast cell
    relay repair runs (no supply / column phase on a nearly full grid)."""
    t0 = time.perf_counter()
    if int((target & ~occ).sum()) <= 120:
        moves, cur = cell_relay_repair(occ, target, cfg)
        if not cur[target].all():
            from .singles import hungarian_singles
            rest, cur = hungarian_singles(cur, target, cfg)
            moves += rest
        p = Plan(moves, "v3a", dict(complete=bool(cur[target].all())))
        p.info["plan_time_s"] = time.perf_counter() - t0
        return p
    p = _v3_core(occ, target, cfg, "v3a", cell_relay_repair)
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


@register("tetris-rr3")
def plan_tetris_rr3(occ, target, cfg):
    """REFERENCE (not ours): Tetris-style baseline + the SAME fast cell relay repair
    as v3a (fairness: techniques that helped us are re-applied to the baseline)."""
    from .base import REGISTRY
    t0 = time.perf_counter()
    if int((target & ~occ).sum()) <= 120:
        moves, cur = cell_relay_repair(occ, target, cfg)
    else:
        base = REGISTRY["tetris"](occ, target, cfg)
        from ..model.legality import apply_move
        cur = occ
        for mv_ in base.moves:                      # final grid without re-checking (plans are legal)
            cur = apply_move(cur, mv_, cfg, check=False)
        moves = list(base.moves)
        if not cur[target].all():
            rep, cur = cell_relay_repair(cur, target, cfg)
            moves += rep
    if not cur[target].all():
        from .singles import hungarian_singles
        rest, cur = hungarian_singles(cur, target, cfg)
        moves += rest
    p = Plan(moves, "tetris-rr3", dict(complete=bool(cur[target].all())))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


def v3_pipeline(occ, target, cfg, mc=3, lam=0.5, col_w=2.0, repair=None, name="v3x"):
    """Parameterised v3 pipeline (for development sweeps)."""
    repair = repair or cell_relay_repair
    t0 = time.perf_counter()
    box = v1p._box(target)
    r0, r1, c0, c1 = box
    D = _supply_nb(occ, r0, r1, c0, c1, mc, lam)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=True, tag="res-supply")
    moves = list(mv)
    Dv = lines.assign_columns(cur, box, w_move=col_w)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    if not cur[target].all():
        rep, cur = repair(cur, target, cfg)
        moves += rep
    if not cur[target].all():
        from .singles import hungarian_singles
        rest, cur = hungarian_singles(cur, target, cfg)
        moves += rest
    p = Plan(moves, name, dict(complete=bool(cur[target].all())))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


@register("v3b")
def plan_v3b(occ, target, cfg):
    """v3a with supply chain cap 2 (dev sweep V3-6)."""
    t0 = time.perf_counter()
    if int((target & ~occ).sum()) <= 120:
        p = plan_v3a(occ, target, cfg)
        p.planner = "v3b"
        return p
    p = v3_pipeline(occ, target, cfg, mc=2, lam=0.5, col_w=2.0, repair=cell_relay_repair, name="v3b")
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


@register("v3b-x")
def plan_v3bx(occ, target, cfg):
    """v3b with the exact-turn (cell, direction) global repair."""
    t0 = time.perf_counter()
    if int((target & ~occ).sum()) <= 120:
        p = plan_v3a(occ, target, cfg)
        p.planner = "v3b-x"
        return p
    p = v3_pipeline(occ, target, cfg, mc=2, lam=0.5, col_w=2.0, repair=fast_relay_repair, name="v3b-x")
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p
