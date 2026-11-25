"""
Single-atom moves: Hungarian assignment + obstacle ("domino") resolution,
and two ways of parallelising the resulting sequential list.

* ``hungarian_singles``  -- Lee et al. 2017 assignment (min total distance,
  cost d**alpha) of spare atoms to holes; atoms already in the target stay.
  A straight path that would hit an atom is resolved with Barredo's rule:
  S->T blocked by O becomes O->T then S->(O's old role).  Output: a list of
  single-tweezer moves that is legal when executed in order.

* ``group_consecutive`` -- atommovr "ParHungarian"-style greedy
  parallelisation: consecutive moves with the same displacement are merged
  while the merged R x C rectangle picks exactly those atoms and is legal.

* ``reorder_batch``     -- (ours) list scheduling: any move whose execution
  now cannot disturb an earlier pending move is "ready"; ready moves with a
  common displacement are packed into a Boolean rank-1 rectangle (greedy
  biclique cover with don't-care empty sites, cf. AOD-Cover / BMF).
"""
from __future__ import annotations
from collections import deque
import math
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

from ..config import Config
from ..model.move import Move
from ..model.legality import path_offsets, check_move, apply_move


def _cells(s, d, shape, clr):
    offs = path_offsets(int(d[0]), int(d[1]), clr)
    cells = offs + np.asarray(s)[None, :]
    ok = (cells[:, 0] >= 0) & (cells[:, 0] < shape[0]) & (cells[:, 1] >= 0) & (cells[:, 1] < shape[1])
    return cells[ok]


def hungarian_singles(occ, target, cfg: Config, alpha: float = 1.0, max_rounds: int = 4):
    """Return (moves, final_occ).  Sequential single-atom moves only."""
    cur = occ.copy()
    shape = occ.shape
    clr = cfg.clearance_sites
    moves = []
    for _ in range(max_rounds):
        holes = np.argwhere(target & ~cur)
        spares = np.argwhere(cur & ~target)
        if len(holes) == 0 or len(spares) == 0:
            break
        cost = cdist(spares, holes)
        ri, ci = linear_sum_assignment(cost ** alpha)
        order = np.argsort(cost[ri, ci], kind="stable")
        job_of = {}
        queue = deque()
        for k in order:
            s, t = tuple(spares[ri[k]]), tuple(holes[ci[k]])
            job_of[s] = t
            queue.append(s)
        cap = 60 * (len(holes) + 10)
        it = 0
        while queue and it < cap:
            it += 1
            s = queue.popleft()
            t = job_of.get(s)
            if t is None:
                continue
            if cur[t] or not cur[s]:
                del job_of[s]
                continue
            d = (t[0] - s[0], t[1] - s[1])
            cells = _cells(s, d, shape, clr)
            occd = cells[cur[cells[:, 0], cells[:, 1]]]
            if occd.size == 0:
                mv = Move((s[0],), (s[1],), d[0], d[1], "single")
                cur = apply_move(cur, mv, cfg, check=False)
                moves.append(mv)
                del job_of[s]
                continue
            # domino: the blocker closest to the hole takes over the hole
            b = tuple(occd[np.argmin(np.hypot(*(occd - np.asarray(t)).T))])
            del job_of[s]
            if b in job_of:                   # b had its own job: swap roles
                tb = job_of[b]
                job_of[b] = t
                job_of[s] = tb
                queue.appendleft(s)
            elif target[b]:                   # b sits in the target: s refills b's site
                job_of[b] = t
                job_of[s] = b
                queue.appendleft(s)
            else:                             # b is a free spare: it simply replaces s
                job_of[b] = t
            queue.appendleft(b)
    return moves, cur


def group_consecutive(occ, singles, cfg: Config):
    """atommovr ParHungarian-style greedy parallelisation of a sequential list."""
    cur = occ.copy()
    out = []
    group = []

    def as_move(g):
        rows = sorted({m.rows[0] for m in g})
        cols = sorted({m.cols[0] for m in g})
        return Move(tuple(rows), tuple(cols), g[0].dr[0], g[0].dc[0], "pargroup")

    def ok_group(g, state):
        mv = as_move(g)
        rc = np.zeros(state.shape, bool)
        rc[np.ix_(mv.rows, mv.cols)] = True
        want = np.zeros(state.shape, bool)
        for m in g:
            want[m.rows[0], m.cols[0]] = True
        if not np.array_equal(state & rc, want):
            return False
        return check_move(state, mv, cfg)[0]

    for m in singles:
        if group and (m.dr, m.dc) == (group[0].dr, group[0].dc) and ok_group(group + [m], cur):
            group.append(m)
            continue
        if group:
            mv = as_move(group)
            cur = apply_move(cur, mv, cfg, check=False)
            out.append(mv)
        group = [m]
        if not ok_group(group, cur):        # should not happen: list is sequentially legal
            raise RuntimeError("sequential single move illegal in grouping")
    if group:
        mv = as_move(group)
        cur = apply_move(cur, mv, cfg, check=False)
        out.append(mv)
    return out, cur


def _rect_for(cur, ready_d, d, cfg):
    """Greedy biclique: rows x cols containing only ready-d atoms or safe empty sites.

    A cell may be inside the rectangle iff it holds a ready-d atom, or it is empty
    and a tweezer there would sweep over / land on no atom at all (and its
    destination is inside the grid).  Safety is evaluated lazily, only for the
    candidate columns (the full-grid version dominated planning time)."""
    nr, nc = cur.shape
    offs = path_offsets(int(d[0]), int(d[1]), cfg.clearance_sites)
    rows_ok = np.zeros(nr, bool)
    rows_ok[max(0, -d[0]):min(nr, nr - d[0])] = True
    cols_ok = np.zeros(nc, bool)
    cols_ok[max(0, -d[1]):min(nc, nc - d[1])] = True
    rr_all = np.arange(nr)

    def allowed_cols(C):
        """bool (nr, |C|): cell allowed in the rectangle."""
        A = ready_d[:, C].copy()
        emp = ~cur[:, C]
        if cfg.empty_tweezer_clearance:
            rr = rr_all[:, None, None] + offs[None, None, :, 0]
            cc = np.asarray(C)[None, :, None] + offs[None, None, :, 1]
            rr, cc = np.broadcast_arrays(rr, cc)
            inb = (rr >= 0) & (rr < nr) & (cc >= 0) & (cc < nc)
            hit = np.zeros(rr.shape, bool)
            hit[inb] = cur[rr[inb], cc[inb]]
            emp &= ~hit.any(2)
        A |= emp
        A &= rows_ok[:, None] & cols_ok[np.asarray(C)][None, :]
        return A

    best = None
    per_row = ready_d.sum(1)
    for seed in np.argsort(-per_row)[:3]:
        if per_row[seed] == 0:
            break
        C = np.flatnonzero(ready_d[seed])
        al = allowed_cols(C)
        R = np.flatnonzero(al.all(1) & ready_d[:, C].any(1))
        cand = [(R, C)]
        extra = np.flatnonzero(ready_d[R].any(0) & ~np.isin(np.arange(nc), C))
        if extra.size:
            ale = allowed_cols(extra)
            ok_extra = extra[ale[R].all(0)]
            if ok_extra.size:
                C2 = np.union1d(C, ok_extra)
                al2 = allowed_cols(C2)
                R2 = np.flatnonzero(al2.all(1) & ready_d[:, C2].any(1))
                cand.append((R2, C2))
        for Rr, Cc in cand:
            n = int(ready_d[np.ix_(Rr, Cc)].sum())
            if best is None or n > best[0]:
                best = (n, Rr, Cc)
    return best


def reorder_batch(occ, singles, cfg: Config, tag: str = "batch"):
    """Our list-scheduling + rank-1 batching of a sequentially legal single-move list.

    Move k (in the original order) is READY iff it is legal on the current
    grid on its own, and neither its source nor its destination is touched
    (source / path / destination) by any EARLIER pending move.  Executing a
    ready move early therefore cannot invalidate anything that was planned
    before it, and the first pending move is always ready (no deadlock).
    Vectorised with "first-touch" indices: first[cell] = smallest pending
    index whose footprint contains the cell.
    """
    from ..model.timing import move_time
    cur = occ.copy()
    shape = occ.shape
    ncell = shape[0] * shape[1]
    clr = cfg.clearance_sites
    K = len(singles)
    src = np.array([m.rows[0] * shape[1] + m.cols[0] for m in singles], int)
    dr = np.array([m.dr[0] for m in singles], int)
    dc = np.array([m.dc[0] for m in singles], int)
    dst = src + dr * shape[1] + dc
    cell_lists = [np.ravel_multi_index(_cells((m.rows[0], m.cols[0]), (m.dr[0], m.dc[0]), shape, clr).T, shape)
                  for m in singles]
    alive = np.ones(K, bool)
    out = []
    while alive.any():
        idx = np.flatnonzero(alive)
        cells = np.concatenate([cell_lists[k] for k in idx])
        owner = np.repeat(np.arange(idx.size), [cell_lists[k].size for k in idx])
        first = np.full(ncell, idx.size)
        np.minimum.at(first, cells, owner)
        np.minimum.at(first, src[idx], np.arange(idx.size))
        ar = np.arange(idx.size)
        order_ok = (first[dst[idx]] == ar) & (first[src[idx]] == ar)
        starts = np.concatenate([[0], np.cumsum([cell_lists[k].size for k in idx])[:-1]])
        blocked = np.add.reduceat(cur.ravel()[cells].astype(int), starts) > 0
        ready = order_ok & ~blocked & cur.ravel()[src[idx]]
        if not ready.any():
            raise RuntimeError("reorder_batch deadlock (should be impossible)")
        rk = idx[ready]
        keys = dr[rk] * 100003 + dc[rk]
        uk, cnt = np.unique(keys, return_counts=True)
        best = None
        for key in uk[np.argsort(-cnt)][:3]:
            ks = rk[keys == key]
            d = (int(dr[ks[0]]), int(dc[ks[0]]))
            mask = np.zeros(ncell, bool)
            mask[src[ks]] = True
            rect = _rect_for(cur, mask.reshape(shape), d, cfg)
            if rect is None:
                continue
            n, R, C = rect
            score = n / move_time(Move((0,), (0,), d[0], d[1]), cfg)
            if best is None or score > best[0]:
                best = (score, R, C, d, ks)
        _, R, C, d, ks = best
        mv = Move(tuple(R), tuple(C), d[0], d[1], tag)
        if not check_move(cur, mv, cfg)[0]:          # safety net: first ready single
            k = ks[0]
            mv = Move((src[k] // shape[1],), (src[k] % shape[1],), d[0], d[1], tag)
            ok, why = check_move(cur, mv, cfg)
            assert ok, why
        picked = np.flatnonzero((cur & _rc(shape, mv)).ravel())
        done = ks[np.isin(src[ks], picked)]
        assert done.size == picked.size, "picked an atom that was not a ready move"
        cur = apply_move(cur, mv, cfg, check=False)
        alive[done] = False
        out.append(mv)
    return out, cur


def _rc(shape, mv):
    m = np.zeros(shape, bool)
    m[np.ix_(mv.rows, mv.cols)] = True
    return m


def edge_chain_singles(occ, target, cfg: Config, max_iter: int | None = None):
    """Repair by cheapest axis chain (ours).

    For every hole, look along the 4 axis directions for the nearest SPARE atom
    (an atom outside the target).  The segment from the hole to that spare is
    compacted towards the hole with an order-preserving 1D map: the atoms of the
    segment, nearest first, fill the segment's target sites nearest first.
    Cost = number of atoms that move.  The cheapest (hole, direction) is executed
    first, then costs are recomputed.  Every emitted single move travels along
    the line over sites that are empty at that time (front-most atom first), so
    the list is sequentially legal; ``reorder_batch`` then parallelises it.
    Compared with the Hungarian + domino rule this chooses the direction in
    which the hole is closest to a supply, instead of the direction implied by
    the min-distance assignment.
    """
    cur = occ.copy()
    nr, nc = cur.shape
    moves = []
    dirs = ((0, 1), (0, -1), (1, 0), (-1, 0))
    it = 0
    max_iter = max_iter or 4 * int(target.sum()) + 10
    while it < max_iter:
        it += 1
        holes = np.argwhere(target & ~cur)
        if len(holes) == 0:
            break
        best = None
        for (hr, hc) in holes:
            for dr, dc in dirs:
                r, c, atoms, sites = hr, hc, [], []
                while 0 <= r < nr and 0 <= c < nc:
                    sites.append((r, c))
                    if cur[r, c]:
                        atoms.append((r, c))
                        if not target[r, c]:
                            break                      # reached a spare
                    r += dr; c += dc
                else:
                    continue                           # no spare in this direction
                tsites = [s for s in sites if target[s]]
                # atoms (nearest first) -> target sites (nearest first); extra atoms stay
                k = min(len(atoms), len(tsites))
                plan = [(a, s) for a, s in zip(atoms[:k], tsites[:k]) if a != s]
                cost = len(plan)
                if cost and (best is None or cost < best[0]):
                    best = (cost, plan)
        if best is None:
            break
        for (a, s) in best[1]:                         # front-most first: paths are clear
            mv = Move((a[0],), (a[1],), s[0] - a[0], s[1] - a[1], "chain")
            ok, why = check_move(cur, mv, cfg)
            if not ok:
                raise RuntimeError("edge_chain internal error: " + why)
            cur = apply_move(cur, mv, cfg, check=False)
            moves.append(mv)
    return moves, cur
