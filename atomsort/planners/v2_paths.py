"""
v2 planners that route spare atoms to holes through EMPTY space
(IDEAS.md X1 and O6).  v1 code is reused, not modified.

Geometry: a spare atom (outside the target) travels along straight segments in
the 8 lattice directions.  Every visited site must be empty; axis steps keep 1
site from side atoms, diagonal steps keep 0.707 sites (the v1 clearance is 0.5),
so a diagonal "squeeze" between two occupied sites is legal, while flying over
an occupied site is never allowed.

Search: multi-source 0-1 BFS over states (site, direction) from all spare
atoms at once; cost = number of segments (a turn costs 1).  Holes are filled
**farthest-from-the-target-boundary first** (HCA, Sheng et al. 2021), which
keeps the empty corridors to the inner holes open.  In one BFS round we accept
many paths, skipping any that would pass through a hole filled earlier in the
same round or reuse a spare; then the BFS is recomputed.

* ``v2x-path`` (EXTENDED model X1): each path is ONE pick-up (PathMove).
* ``v2o-seg``  (ORIGINAL model, idea O6): each straight segment is a separate
  v1 Move (one pick-up per segment); only paths with <= ``max_seg_orig``
  segments are used.
Holes that cannot be reached are filled by the v1 Hungarian + domino
fallback, batched with v1 ``reorder_batch``.
"""
from __future__ import annotations
import time
import numpy as np

try:
    import numba as nb
    HAVE_NUMBA = True
except Exception:                    # pragma: no cover
    HAVE_NUMBA = False

from ..config import Config
from ..model.move import Move, Plan
from ..model.legality import apply_move, check_move
from ..model.target import target_bbox
from ..model.v2_moves import PathMove, check_path_move, apply_path_move
from .base import register
from .singles import hungarian_singles, reorder_batch

D8 = np.array([(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)], np.int64)
INF = 1 << 30


def _bfs_py(cur, spare, max_seg):           # reference (slow) implementation
    raise NotImplementedError


if HAVE_NUMBA:
    @nb.njit(cache=True)
    def _bfs(cur, spare, max_seg, D8):
        n, m = cur.shape
        S = n * m * 8
        dist = np.full(S, INF, np.int32)
        par = np.full(S, -1, np.int64)       # previous state, or -(src_flat+1) for a source step
        q = np.empty(4 * S + 16, np.int64)
        head = 2 * S + 8
        tail = head
        for r in range(n):
            for c in range(m):
                if not spare[r, c]:
                    continue
                for d in range(8):
                    rr = r + D8[d, 0]; cc = c + D8[d, 1]
                    if 0 <= rr < n and 0 <= cc < m and not cur[rr, cc]:
                        s = (rr * m + cc) * 8 + d
                        if dist[s] > 1:
                            dist[s] = 1
                            par[s] = -(r * m + c + 1)
                            q[tail] = s; tail += 1
        while head < tail:
            s = q[head]; head += 1
            k = dist[s]
            if k > max_seg:
                continue
            d = s % 8
            cell = s // 8
            r = cell // m; c = cell % m
            for d2 in range(8):
                rr = r + D8[d2, 0]; cc = c + D8[d2, 1]
                if rr < 0 or rr >= n or cc < 0 or cc >= m or cur[rr, cc]:
                    continue
                k2 = k if d2 == d else k + 1
                if k2 > max_seg:
                    continue
                s2 = (rr * m + cc) * 8 + d2
                if k2 < dist[s2]:
                    dist[s2] = k2
                    par[s2] = s
                    if d2 == d:
                        head -= 1; q[head] = s2
                    else:
                        q[tail] = s2; tail += 1
        return dist, par


if HAVE_NUMBA:
    @nb.njit(cache=True)
    def _dijkstra(cur, spare, turn_cost, D8, max_obst, step_cost):
        """Min-cost paths from all spare atoms; states (site, dir).
        Cost (integer) = 256 * pick-ups + step_cost * steps (loss-calibrated:
        one pick-up ~ 2 ln(s_h)/ln(s_t) ~ 10 sites -> step_cost ~ 26), where entering an OCCUPIED site
        costs one extra pick-up (that atom is relayed forward: path-domino) and,
        in the original model (turn_cost = 1), every direction change costs one
        pick-up (each straight segment is a separate move).  par[s] = previous
        state or -(src_flat + 1)."""
        n, m = cur.shape
        S = n * m * 8
        dist = np.full(S, INF, np.int64)
        obst = np.zeros(S, np.int32)
        par = np.full(S, -1, np.int64)
        heap_c = np.empty(16 * S + 64, np.int64)
        heap_s = np.empty(16 * S + 64, np.int64)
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
                        s = (rr * m + cc) * 8 + d
                        if cst < dist[s]:
                            dist[s] = cst; obst[s] = ob; par[s] = -(r * m + c + 1)
                            # push
                            i = hn; hn += 1
                            heap_c[i] = cst; heap_s[i] = s
                            while i > 0:
                                p = (i - 1) // 2
                                if heap_c[p] <= heap_c[i]:
                                    break
                                heap_c[p], heap_c[i] = heap_c[i], heap_c[p]
                                heap_s[p], heap_s[i] = heap_s[i], heap_s[p]
                                i = p
        while hn > 0:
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
            d = s % 8
            cell = s // 8
            r = cell // m; c = cell % m
            for d2 in range(8):
                rr = r + D8[d2, 0]; cc = c + D8[d2, 1]
                if rr < 0 or rr >= n or cc < 0 or cc >= m:
                    continue
                ob = 1 if cur[rr, cc] else 0
                if obst[s] + ob > max_obst:
                    continue
                # leaving an occupied site starts a new pick-up anyway (relay), so no turn cost there
                tc = turn_cost if (d2 != d and not cur[r, c]) else 0
                c2 = cst + 256 * (ob + tc) + step_cost
                s2 = (rr * m + cc) * 8 + d2
                if c2 < dist[s2]:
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


def _straight_segments(cells):
    """Split a list of 8-connected cells into straight segments (displacements)."""
    segs = []
    if len(cells) < 2:
        return segs
    start = cells[0]
    d0 = (cells[1][0] - cells[0][0], cells[1][1] - cells[0][1])
    for i in range(1, len(cells) - 1):
        d = (cells[i + 1][0] - cells[i][0], cells[i + 1][1] - cells[i][1])
        if d != d0:
            segs.append((cells[i][0] - start[0], cells[i][1] - start[1]))
            start, d0 = cells[i], d
    segs.append((cells[-1][0] - start[0], cells[-1][1] - start[1]))
    return segs


def _fast_seg_ok(grid, pos, dr, dc):
    """Exact legality of a single-atom straight 8-direction segment when
    clearance < 0.707: only the lattice sites ON the segment can be within the
    clearance of its path, so the move is legal iff they are all empty."""
    k = max(abs(dr), abs(dc))
    sr, sc = (dr > 0) - (dr < 0), (dc > 0) - (dc < 0)
    if (abs(dr) not in (0, k)) or (abs(dc) not in (0, k)):
        return None                                   # not an 8-direction segment
    n, m = grid.shape
    for i in range(1, k + 1):
        r, c = pos[0] + sr * i, pos[1] + sc * i
        if not (0 <= r < n and 0 <= c < m) or grid[r, c]:
            return False
    return True


def relay_moves(cur, cells, cfg, mode, fast=False):
    """Execute a path-domino along ``cells`` (cells[0] = spare atom, cells[-1] = hole).
    Occupied cells on the path are relayed: the atom nearest the hole moves first
    along the remaining (empty) cells, then the previous one into its place, etc.
    Returns (moves, new_cur) or (None, cur) if a step turns out illegal."""
    occ_idx = [i for i in range(len(cells) - 1) if cur[cells[i]]]      # spare + obstacles, in path order
    if not occ_idx or occ_idx[0] != 0:
        return None, cur
    stops = occ_idx + [len(cells) - 1]
    moves, trial = [], cur
    for j in range(len(occ_idx) - 1, -1, -1):
        sub = cells[stops[j]:stops[j + 1] + 1]
        segs = _straight_segments(sub)
        if mode == "pathmove":
            mv = PathMove(sub[0][0], sub[0][1], tuple((int(a), int(b)) for a, b in segs), "relay")
            if not check_path_move(trial, mv, cfg)[0]:
                return None, cur
            trial = apply_path_move(trial, mv)
            moves.append(mv)
        else:
            pos = sub[0]
            for (dr, dc) in segs:
                mv = Move.fast((int(pos[0]),), (int(pos[1]),), (int(dr),), (int(dc),), "seg") if fast else \
                    Move((pos[0],), (pos[1],), int(dr), int(dc), "seg")
                ok = _fast_seg_ok(trial, pos, dr, dc) if (fast and cfg.clearance_sites < 0.70) else None
                if ok is None:
                    ok = check_move(trial, mv, cfg)[0]
                if not ok:
                    return None, cur
                if fast:
                    trial = trial.copy()
                    trial[pos[0], pos[1]] = False
                    trial[pos[0] + dr, pos[1] + dc] = True
                else:
                    trial = apply_move(trial, mv, cfg, check=False)
                moves.append(mv)
                pos = (pos[0] + dr, pos[1] + dc)
    return moves, trial


def _cells_from(par, s, m):
    states = [s]
    while par[s] >= 0:
        s = int(par[s]); states.append(s)
    src_flat = -int(par[s]) - 1
    states.reverse()
    return [(src_flat // m, src_flat % m)] + [((st // 8) // m, (st // 8) % m) for st in states]


def loss_step_cost(cfg):
    """Pick-up cost / per-site transport cost in loss units, scaled to 256 per pick-up."""
    import math
    w = 2 * math.log(cfg.s_handoff) / math.log(cfg.s_transport_per_site)     # ~10 sites
    return max(1, int(round(256 / w)))


def route_relay(occ, target, cfg, mode="pathmove", max_obst=6, order="far", step_cost=None, rounds_out=None,
                hole_filter=None, spare_filter=None, max_rounds=None, strict_disjoint=True, fast=False):
    """(v3 options) strict_disjoint=False: accept every relay of a Dijkstra round
    whose hops are still legal on the LIVE grid (a relay changes occupancy only at
    its source and its hole, so most stale-tree paths stay valid) -> far fewer
    Dijkstra rounds.  fast=True: cheap exact per-hop check (clearance < 0.707)."""
    """Greedy path-domino filling (farthest-first).  Returns (moves, cur, n_routed)."""
    cur = occ.copy()
    depth = _depth(target)
    moves = []
    n_routed = 0
    n, m = occ.shape
    turn_cost = 0 if mode == "pathmove" else 1
    rnd = 0
    while True:
        holes = target & ~cur
        if hole_filter is not None:
            holes &= hole_filter(cur)
        if not holes.any():
            break
        rnd += 1
        if max_rounds is not None and rnd > max_rounds:
            break
        sc = loss_step_cost(cfg) if step_cost is None else step_cost
        spare = cur & ~target
        if spare_filter is not None:
            spare &= spare_filter(cur)
        dist, par = _dijkstra(cur, spare, turn_cost, D8, max_obst, sc)
        dist = dist.reshape(n, m, 8)
        best = dist.min(axis=2)
        hr, hc = np.nonzero(holes & (best < INF))
        if hr.size == 0:
            break
        pk = best[hr, hc] // 256
        keys = (best[hr, hc], -depth[hr, hc]) if order == "cheap" else (pk, -depth[hr, hc])
        idx = np.lexsort(keys)
        touched = np.zeros(occ.shape, bool)
        accepted = 0
        this_round = []
        for i in idx:
            r, c = int(hr[i]), int(hc[i])
            d = int(np.argmin(dist[r, c]))
            cells = _cells_from(par, (r * m + c) * 8 + d, m)
            if strict_disjoint and any(touched[x] for x in cells):
                continue
            if not cur[cells[0]] or cur[cells[-1]]:
                continue                                  # source used / hole filled earlier this round
            mv, new = relay_moves(cur, cells, cfg, mode, fast=fast)
            if mv is None:
                continue
            cur = new
            moves.extend(mv)
            this_round.append(mv)
            for x in cells:
                touched[x] = True
            accepted += 1
            n_routed += 1
        if rounds_out is not None and this_round:
            rounds_out.append(this_round)
        if accepted == 0:
            break
    return moves, cur, n_routed


def _rebuild(par, s, m):
    """States from source to s -> (source (r,c), list of straight segments)."""
    states = [s]
    while par[s] >= 0:
        s = int(par[s]); states.append(s)
    src_flat = -int(par[s]) - 1
    src = (src_flat // m, src_flat % m)
    states.reverse()
    cells = [src] + [((st // 8) // m, (st // 8) % m) for st in states]
    dirs = [st % 8 for st in states]
    segs, start, cur_d = [], cells[0], dirs[0]
    for i in range(1, len(dirs)):
        if dirs[i] != cur_d:
            segs.append((cells[i][0] - start[0], cells[i][1] - start[1]))
            start, cur_d = cells[i], dirs[i]
    segs.append((cells[-1][0] - start[0], cells[-1][1] - start[1]))
    return src, segs, cells


def _depth(target):
    r0, r1, c0, c1, _ = target_bbox(target)
    rr, cc = np.indices(target.shape)
    return np.minimum.reduce([rr - r0, (r1 - 1) - rr, cc - c0, (c1 - 1) - cc])


def route_through_empty(occ, target, cfg, max_seg, mode="pathmove"):
    """Greedy farthest-first routing.  Returns (moves, cur, n_routed)."""
    cur = occ.copy()
    depth = _depth(target)
    moves = []
    n_routed = 0
    m = occ.shape[1]
    while True:
        holes = target & ~cur
        if not holes.any():
            break
        dist, par = _bfs(cur, cur & ~target, max_seg, D8)
        dist = dist.reshape(occ.shape[0], m, 8)
        best = dist.min(axis=2)
        hr, hc = np.nonzero(holes & (best < INF))
        if hr.size == 0:
            break
        order = np.lexsort((best[hr, hc], -depth[hr, hc]))
        filled = np.zeros(occ.shape, bool)
        used_src = set()
        accepted = 0
        for i in order:
            r, c = int(hr[i]), int(hc[i])
            d = int(np.argmin(dist[r, c]))
            src, segs, cells = _rebuild(par, (r * m + c) * 8 + d, m)
            if src in used_src or any(filled[x] for x in cells[1:]):
                continue
            if mode == "pathmove":
                mv = PathMove(src[0], src[1], tuple((int(a), int(b)) for a, b in segs), "x1")
                ok, why = check_path_move(cur, mv, cfg)
                if not ok:
                    continue                      # stale after earlier fills this round
                cur = apply_path_move(cur, mv)
                moves.append(mv)
            else:                                 # original model: one v1 move per segment
                trial, seq, pos = cur, [], src
                ok = True
                for (dr, dc) in segs:
                    mv = Move((pos[0],), (pos[1],), int(dr), int(dc), "seg")
                    if not check_move(trial, mv, cfg)[0]:
                        ok = False; break
                    trial = apply_move(trial, mv, cfg, check=False)
                    seq.append(mv); pos = (pos[0] + dr, pos[1] + dc)
                if not ok:
                    continue
                cur = trial
                moves.extend(seq)
            filled[r, c] = True
            used_src.add(src)
            accepted += 1
            n_routed += 1
        if accepted == 0:
            break
    return moves, cur, n_routed


def _finish(plan, cur, target, t0, cfg, fallback=True):
    if fallback and not cur[target].all():
        singles, _ = hungarian_singles(cur, target, cfg)
        mv, cur = reorder_batch(cur, singles, cfg, tag="fallback")
        plan.moves.extend(mv)
        plan.info["n_fallback_moves"] = len(mv)
    plan.info["complete"] = bool(cur[target].all())
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


@register("v2x-path")
def plan_v2x_path(occ, target, cfg):
    """EXTENDED model X1: one pick-up per routed hole (multi-segment PathMove)."""
    if not getattr(cfg, "allow_multisegment", False):
        raise ValueError("v2x-path needs V2Config(allow_multisegment=True) (extended model X1)")
    t0 = time.perf_counter()
    moves, cur, n = route_through_empty(occ, target, cfg, cfg.max_segments, "pathmove")
    plan = Plan(moves, "v2x-path", dict(n_routed=n))
    return _finish(plan, cur, target, t0, cfg)


@register("v2o-seg")
def plan_v2o_seg(occ, target, cfg, max_seg_orig=2):
    """ORIGINAL model, idea O6: route through empty space, one pick-up per segment."""
    t0 = time.perf_counter()
    moves, cur, n = route_through_empty(occ, target, cfg, max_seg_orig, "segments")
    plan = Plan(moves, "v2o-seg", dict(n_routed=n))
    return _finish(plan, cur, target, t0, cfg)


@register("v2x-relay")
def plan_v2x_relay(occ, target, cfg):
    """EXTENDED model X1 + path-domino: holes cost 1 + #obstacles pick-ups."""
    if not getattr(cfg, "allow_multisegment", False):
        raise ValueError("v2x-relay needs the extended model X1")
    t0 = time.perf_counter()
    moves, cur, n = route_relay(occ, target, cfg, "pathmove")
    plan = Plan(moves, "v2x-relay", dict(n_routed=n))
    return _finish(plan, cur, target, t0, cfg)


@register("v2o-relay")
def plan_v2o_relay(occ, target, cfg):
    """ORIGINAL model path-domino: every straight segment and every relay hop is a pick-up."""
    t0 = time.perf_counter()
    moves, cur, n = route_relay(occ, target, cfg, "segments")
    plan = Plan(moves, "v2o-relay", dict(n_routed=n))
    return _finish(plan, cur, target, t0, cfg)


@register("v2o-relay-b")
def plan_v2o_relay_b(occ, target, cfg):
    """ORIGINAL model path-domino, single-atom segment moves packed into rank-1
    AOD rectangles with v1 reorder_batch (same plan, parallel execution)."""
    t0 = time.perf_counter()
    singles, cur, n = route_relay(occ, target, cfg, "segments")
    if not cur[target].all():
        more, cur2 = hungarian_singles(cur, target, cfg)
        singles = singles + more
    moves, cur = reorder_batch(occ, singles, cfg, tag="relay-b")
    plan = Plan(moves, "v2o-relay-b", dict(n_routed=n, n_singles=len(singles)))
    plan.info["complete"] = bool(cur[target].all())
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


def _group_heads(cur, heads, cfg):
    """Pack simultaneously-legal single-atom moves ``heads`` into few AOD moves.
    P model: hops sharing a row and the same dr ride one move (per-column dc),
    likewise hops sharing a column and the same dc.  U model: hops sharing a row
    (or column) AND the same displacement.  Every candidate is verified with the
    v1 checker; anything that fails is emitted on its own."""
    out = []
    pending = list(heads)
    while pending:
        buckets = {}
        for k, m in enumerate(pending):
            r, c, dr, dc = m.rows[0], m.cols[0], m.dr[0], m.dc[0]
            if cfg.uniform_displacement:
                buckets.setdefault(("r", r, dr, dc), []).append(k)
                buckets.setdefault(("c", c, dr, dc), []).append(k)
            else:
                buckets.setdefault(("r", r, dr), []).append(k)
                buckets.setdefault(("c", c, dc), []).append(k)
        key, ks = max(buckets.items(), key=lambda kv: len(kv[1]))
        ks = sorted(ks, key=lambda k: (pending[k].cols[0] if key[0] == "r" else pending[k].rows[0]))
        chosen = None
        while ks:
            ms = [pending[k] for k in ks]
            if key[0] == "r":
                cand = Move((ms[0].rows[0],), tuple(m.cols[0] for m in ms), ms[0].dr[0],
                            tuple(m.dc[0] for m in ms) if not cfg.uniform_displacement else ms[0].dc[0], "relay-w")
            else:
                cand = Move(tuple(m.rows[0] for m in ms), (ms[0].cols[0],),
                            tuple(m.dr[0] for m in ms) if not cfg.uniform_displacement else ms[0].dr[0], ms[0].dc[0], "relay-w")
            if len(ks) == 1 or check_move(cur, cand, cfg)[0]:
                chosen = (cand, ks)
                break
            ks = ks[:-1]
        cand, ks = chosen
        if not check_move(cur, cand, cfg)[0]:
            raise RuntimeError("wave grouping produced an illegal single move")
        cur = apply_move(cur, cand, cfg, check=False)
        out.append(cand)
        drop = set(ks)
        pending = [m for k, m in enumerate(pending) if k not in drop]
    return out, cur


def wave_schedule(occ, rounds, cfg):
    """Execute relays round by round; within a round all relays are cell-disjoint,
    so the current head move of every relay is legal simultaneously."""
    cur = occ.copy()
    out = []
    for relays in rounds:
        queues = [list(r) for r in relays]
        while any(queues):
            heads = [q.pop(0) for q in queues if q]
            mv, cur = _group_heads(cur, heads, cfg)
            out.extend(mv)
    return out, cur


@register("v2o-relay-w")
def plan_v2o_relay_w(occ, target, cfg):
    """ORIGINAL model path-domino with wave scheduling (parallel AOD moves)."""
    t0 = time.perf_counter()
    rounds = []
    singles, cur, n = route_relay(occ, target, cfg, "segments", rounds_out=rounds)
    moves, cur2 = wave_schedule(occ, rounds, cfg)
    assert np.array_equal(cur, cur2)
    plan = Plan(moves, "v2o-relay-w", dict(n_routed=n, n_singles=len(singles)))
    return _finish(plan, cur2, target, t0, cfg)
