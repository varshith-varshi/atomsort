"""
v4 real-time core: the v3b pipeline with the relay repair moved entirely into
numba (DECISION_LOG V4-2).

What changed versus v3 ``cell_relay_repair`` (frozen, untouched):
  * v3 ran up to ~13 global multi-source Dijkstra rounds per plan, because a
    hole whose spare was already used in the round was deferred to the next
    round.  v4 runs ONE global Dijkstra (same costs, same tie-breaking) to fix
    the hole order (deepest first, then cheapest), keeps the global path when
    its spare is still unused, and otherwise runs a LOCAL reverse Dijkstra from
    that hole on the live grid, stopping at the first spare it settles.
  * path -> straight single-atom segments -> exact per-hop legality check
    (all lattice sites on a segment must be empty; exact when
    clearance < 0.707, see v2_paths._fast_seg_ok) -> apply, all compiled.

The supply / column phases are the frozen v1/v3 kernels.  Every plan is still
replayed through the strict v1 checker by tests and benchmarks.
"""
from __future__ import annotations
import time
import numpy as np
import numba as nb

from ..model.move import Move, Plan
from ..planners import lines
from ..planners import planners as v1p
from ..planners.v2_paths import D8, INF, loss_step_cost
from ..planners.v3_fast import _supply_nb, fast_relay_repair
from .phase_fast import execute_line_phase_v4


# ---------------------------------------------------------------- helpers
@nb.njit(cache=True)
def _heap_push(hc, hs, hn, c, x):
    i = hn
    hc[i] = c; hs[i] = x
    while i > 0:
        p = (i - 1) // 2
        if hc[p] <= hc[i]:
            break
        hc[p], hc[i] = hc[i], hc[p]; hs[p], hs[i] = hs[i], hs[p]; i = p
    return hn + 1


@nb.njit(cache=True)
def _heap_pop(hc, hs, hn):
    c = hc[0]; x = hs[0]
    hn -= 1
    hc[0] = hc[hn]; hs[0] = hs[hn]
    i = 0
    while True:
        l = 2 * i + 1; r = l + 1; sm = i
        if l < hn and hc[l] < hc[sm]:
            sm = l
        if r < hn and hc[r] < hc[sm]:
            sm = r
        if sm == i:
            break
        hc[sm], hc[i] = hc[i], hc[sm]; hs[sm], hs[i] = hs[i], hs[sm]; i = sm
    return c, x, hn


@nb.njit(cache=True)
def _d0_map(cur, target, D8, step_cost):
    """Turn-free cost from the nearest spare to every cell on the entry grid
    (A* heuristic for _local_reverse: spares only disappear and holes only
    fill, so true costs can only grow, except at used-spare cells)."""
    n, m = cur.shape
    N = n * m
    dist = np.full(N, INF, np.int64)
    done = np.zeros(N, np.bool_)
    cap = 8 * N + 64
    hc = np.empty(cap, np.int64); hs = np.empty(cap, np.int64)
    hn = 0
    for r in range(n):
        for c in range(m):
            if cur[r, c] and not target[r, c]:
                x = r * m + c
                dist[x] = 0
                hn = _heap_push(hc, hs, hn, 0, x)
    while hn > 0:
        cst, x, hn = _heap_pop(hc, hs, hn)
        if done[x] or cst > dist[x]:
            continue
        done[x] = True
        r = x // m; c = x % m
        for d in range(8):
            rr = r + D8[d, 0]; cc = c + D8[d, 1]
            if rr < 0 or rr >= n or cc < 0 or cc >= m:
                continue
            y = rr * m + cc
            if done[y]:
                continue
            c2 = cst + (256 if cur[rr, cc] else 0) + step_cost
            if c2 < dist[y] and hn < cap:
                dist[y] = c2
                hn = _heap_push(hc, hs, hn, c2, y)
    return dist


@nb.njit(cache=True)
def _local_reverse(cur, target, h, D8, step_cost, path, dist, nxt, dout, obst, done, touched, hc, hs, H):
    """Reverse Dijkstra from hole ``h`` (flat index) on the live grid.  Same edge
    costs as v3 _dijkstra_cells: entering an occupied cell +256 (relayed
    obstacle), a turn at an empty cell +256, every step +step_cost, the spare's
    own pick-up +256; at most 8 obstacles.  Stops at the first spare settled.
    Writes the cell path spare -> ... -> hole into ``path``; returns its length
    (0 if no spare is reachable).  Work arrays are reset via ``touched``."""
    n, m = cur.shape
    nt = 0
    hn = 0
    dist[h] = 0; dout[h] = -1; obst[h] = 0; nxt[h] = -1
    touched[nt] = h; nt += 1
    hn = _heap_push(hc, hs, hn, H[h] << 20, h)        # priority: f, ties -> larger g
    found = -1
    while hn > 0:
        pri, x, hn = _heap_pop(hc, hs, hn)
        cst = dist[x]
        if done[x] or pri > ((cst + H[x]) << 20) - min(cst, 1048575):
            continue
        done[x] = True
        r = x // m; c = x % m
        if cur[r, c] and not target[r, c] and x != h:
            found = x                                   # a spare: path start
            break
        if cur[r, c] and x != h:
            ob_x = 1
        else:
            ob_x = 0
        for d in range(8):                              # predecessor w = x - D8[d]  (edge w -> x has dir d)
            rr = r - D8[d, 0]; cc = c - D8[d, 1]
            if rr < 0 or rr >= n or cc < 0 or cc >= m:
                continue
            w = rr * m + cc
            if done[w]:
                continue
            if obst[x] + ob_x > 8:
                continue
            tc = 1 if (dout[x] >= 0 and d != dout[x] and not cur[r, c]) else 0
            c2 = cst + 256 * (ob_x + tc) + step_cost
            if cur[rr, cc] and not target[rr, cc]:
                c2 += 256                               # pick-up of the spare itself
            if c2 < dist[w]:
                if dist[w] == INF:
                    touched[nt] = w; nt += 1
                dist[w] = c2; nxt[w] = x; dout[w] = d; obst[w] = obst[x] + ob_x
                if hn < hc.size:
                    hn = _heap_push(hc, hs, hn, ((c2 + H[w]) << 20) - min(c2, 1048575), w)
    L = 0
    if found >= 0:
        x = found
        while x >= 0:
            path[L] = x; L += 1
            if x == h:
                break
            x = nxt[x]
    touched[touched.size - 1] += nt                     # stats: cells touched (last slot)
    for i in range(nt):                                 # reset work arrays
        y = touched[i]
        dist[y] = INF; nxt[y] = -1; dout[y] = -1; obst[y] = 0; done[y] = False
    return L


@nb.njit(cache=True)
def _exec_relay(cur, path, L, m, out, no):
    """Path-domino along path[0..L-1] (path[0] = spare, path[L-1] = hole).
    Writes single-atom straight segments (r, c, dr, dc) into out[no:], applies
    them to ``cur``.  Returns the new move count, or -1 (cur untouched) if a
    hop is illegal on the live grid."""
    if L < 2 or not cur[path[0] // m, path[0] % m] or cur[path[L - 1] // m, path[L - 1] % m]:
        return -1
    n = cur.shape[0]
    stops = np.empty(L, np.int64)
    ns = 0
    for i in range(L - 1):
        if cur[path[i] // m, path[i] % m]:
            stops[ns] = i; ns += 1
    stops[ns] = L - 1
    trial = cur.copy()
    k = no
    for j in range(ns - 1, -1, -1):
        a = stops[j]; b = stops[j + 1]
        sr = path[a] // m; sc = path[a] % m
        i = a
        while i < b:
            # extend a straight run from path[i]
            r0 = path[i] // m; c0 = path[i] % m
            r1 = path[i + 1] // m; c1 = path[i + 1] % m
            ddr = r1 - r0; ddc = c1 - c0
            e = i + 1
            while e < b:
                r2 = path[e + 1] // m; c2 = path[e + 1] % m
                if r2 - path[e] // m != ddr or c2 - path[e] % m != ddc:
                    break
                e += 1
            er = path[e] // m; ec = path[e] % m
            # exact hop check: every lattice site on the segment must be empty
            rr = r0; cc = c0
            for _ in range(e - i):
                rr += ddr; cc += ddc
                if rr < 0 or rr >= n or cc < 0 or cc >= m or trial[rr, cc]:
                    return -1
            trial[r0, c0] = False
            trial[er, ec] = True
            out[k, 0] = r0; out[k, 1] = c0; out[k, 2] = er - r0; out[k, 3] = ec - c0
            k += 1
            i = e
    cur[:, :] = trial
    return k


@nb.njit(cache=True)
def _repair_nb(cur, target, depth, D8, step_cost):
    """Sequential relay repair: holes deepest-first (ties: cheapest by the
    turn-free spare-distance map H), each routed by an A* reverse search on
    the live grid.  Returns (segments, holes left unreachable, cells touched)."""
    n, m = cur.shape
    N = n * m
    H = _d0_map(cur, target, D8, step_cost)
    hl = np.empty(N, np.int64); nh = 0
    for r in range(n):
        for c in range(m):
            if target[r, c] and not cur[r, c]:
                hl[nh] = r * m + c; nh += 1
    hl = hl[:nh]
    key = np.empty(nh, np.float64)
    for i in range(nh):
        x = hl[i]
        key[i] = -depth[x // m, x % m] * 4.0 * INF + min(H[x], INF)
    order = np.argsort(key, kind="mergesort")
    out = np.empty((16 * N + 64, 4), np.int64)
    no = 0
    path = np.empty(N + 2, np.int64)
    dist = np.full(N, INF, np.int64); nxt = np.full(N, -1, np.int64)
    dout = np.full(N, -1, np.int64); obst = np.zeros(N, np.int32)
    done = np.zeros(N, np.bool_); touched = np.zeros(N + 1, np.int64)
    cap = 8 * N + 64
    hc = np.empty(cap, np.int64); hs = np.empty(cap, np.int64)
    Hc = np.minimum(H, INF)
    left = 0
    for oi in range(nh):
        h = hl[order[oi]]
        if cur[h // m, h % m]:
            continue
        L = _local_reverse(cur, target, h, D8, step_cost, path, dist, nxt, dout, obst, done, touched, hc, hs, Hc)
        k = _exec_relay(cur, path, L, m, out, no) if L > 0 else -1
        if k >= 0:
            no = k
        else:
            left += 1
    return out[:no], left, touched[N]


def cost_cfg(cfg):
    """Config used ONLY for path-cost weights: the frozen v3 step-cost formula
    divides by log(s_transport_per_site), so a profile that folds distance loss
    into the hand-off (s_transport_per_site = 1) gets a tiny per-site loss
    (1e-6) for weighting.  Legality never depends on these numbers."""
    kw = {}
    if cfg.s_transport_per_site >= 1.0 - 1e-9:
        kw["s_transport_per_site"] = 1.0 - 1e-6
    if cfg.s_handoff >= 1.0 - 1e-9:
        kw["s_handoff"] = 1.0 - 1e-5            # keeps the pick-up : site weight ratio finite (~20 sites)
    return cfg.replace(**kw) if kw else cfg


def step_cost(cfg):
    return loss_step_cost(cost_cfg(cfg))


def _depth_map(target):
    """Chessboard distance of each target site to the nearest non-target site
    (equals v3's bbox depth for rectangles; well defined for any target)."""
    from scipy.ndimage import distance_transform_cdt
    pad = np.pad(target, 1)
    return distance_transform_cdt(pad, metric="chessboard")[1:-1, 1:-1].astype(np.int64)


def rt_relay_repair(cur, target, cfg):
    """Drop-in replacement of v3 cell_relay_repair.  Returns (moves, cur)."""
    if cfg.clearance_sites >= 0.70:
        from ..planners.v3_fast import cell_relay_repair
        return cell_relay_repair(cur, target, cost_cfg(cfg))       # audit M1: cost weights only
    cur = np.ascontiguousarray(cur, dtype=np.bool_).copy()
    tgt = np.ascontiguousarray(target, dtype=np.bool_)
    holes = tgt & ~cur
    nh = int(holes.sum())
    if nh == 0:
        return [], cur
    sc = step_cost(cfg)
    seg, _left, _nt = _repair_nb(cur, tgt, _depth_map(tgt), D8, sc)
    moves = [Move.fast((int(r),), (int(c),), (int(dr),), (int(dc),), "seg") for r, c, dr, dc in seg.tolist()]
    return moves, cur


def _finish(occ, cur, target, cfg, moves):
    if not cur[target].all():
        rep, cur = fast_relay_repair(cur, target, cost_cfg(cfg))
        moves += rep
    if not cur[target].all():
        from ..planners.singles import hungarian_singles
        rest, cur = hungarian_singles(cur, target, cfg)
        moves += rest
    return moves, cur


def _tone_split(moves, cfg):
    """Split moves that exceed the AOD tone budget along the axis PERPENDICULAR
    to their motion (a horizontal move's rows never interact when
    clearance < 1, so any subset of its rows is itself legal; same for the
    columns of a vertical move).  Returns None if a move cannot be split this
    way (budget exceeded along its motion axis or a diagonal move)."""
    mr, mc = cfg.max_row_tones, cfg.max_col_tones
    out = []
    for mv in moves:
        nr, nc = len(mv.rows), len(mv.cols)
        okr = mr is None or nr <= mr
        okc = mc is None or nc <= mc
        if okr and okc:
            out.append(mv)
            continue
        horiz = all(v == 0 for v in mv.dr)
        vert = all(v == 0 for v in mv.dc)
        if horiz and okc and not okr:
            for i in range(0, nr, mr):
                out.append(Move.fast(mv.rows[i:i + mr], mv.cols, mv.dr[i:i + mr], mv.dc, mv.tag))
        elif vert and okr and not okc:
            for j in range(0, nc, mc):
                out.append(Move.fast(mv.rows, mv.cols[j:j + mc], mv.dr, mv.dc[j:j + mc], mv.tag))
        else:
            return None
    return out


def _line_pipeline(occ, target, cfg, mc, lam, col_w):
    box = v1p._box(target)
    r0, r1, c0, c1 = box
    D = _supply_nb(occ, r0, r1, c0, c1, mc, lam)
    mv, cur = execute_line_phase_v4(occ, D, cfg, axis=0, multi=True, tag="res-supply")
    moves = list(mv)
    Dv = lines.assign_columns(cur, box, w_move=col_w)
    mv, cur = execute_line_phase_v4(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    return moves, cur


def plan_rt(occ, target, cfg, mc=2, lam=0.5, col_w=2.0, small_holes=120):
    """v4 real-time planner (v3b algorithm, compiled repair).

    Hardware variants (V4-4): a single moving tweezer (1 x 1 tones) uses the
    compiled relay planner alone; a finite tone budget plans without the budget
    and splits over-budget moves perpendicular to their motion, then re-checks
    the whole plan (falls back to the frozen budget-aware executor if needed)."""
    t0 = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=np.bool_)
    target = np.ascontiguousarray(target, dtype=np.bool_)
    single = cfg.max_row_tones == 1 and cfg.max_col_tones == 1
    budget = (cfg.max_row_tones is not None or cfg.max_col_tones is not None) and not single
    mode = "single" if single else ("relay" if int((target & ~occ).sum()) <= small_holes or not _is_rect(target)
                                    else "lines")
    if mode != "lines":
        moves, cur = rt_relay_repair(occ, target, cfg)
    else:
        moves = None
        if budget:
            free = cfg.replace(max_row_tones=None, max_col_tones=None)
            m1, cur = _line_pipeline(occ, target, free, mc, lam, col_w)
            m1 = _tone_split(m1, cfg)
            if m1 is not None:
                from .fastcheck import fast_validate
                if fast_validate(occ, m1, cfg)["legal"]:
                    moves = m1
                    mode = "lines+split"
        if moves is None:
            moves, cur = _line_pipeline(occ, target, cfg, mc, lam, col_w)
        if not cur[target].all():
            rep, cur = rt_relay_repair(cur, target, cfg)
            moves += rep
    moves, cur = _finish(occ, cur, target, cfg, moves)
    if mode != "single" and mode != "relay":
        # audit C1: the frozen budget-aware executor applies the tone budget in the
        # transposed frame for column phases, so a budgeted plan can be illegal.
        # Every lines-mode plan is re-checked; an illegal one is replaced by the
        # compiled relay planner (single-atom moves: always within any budget >= 1).
        from .fastcheck import fast_validate
        if not fast_validate(occ, moves, cfg, target)["legal"]:
            moves, cur = rt_relay_repair(occ, target, cfg)
            moves, cur = _finish(occ, cur, target, cfg, moves)
            mode += "->relay(fallback)"
    p = Plan(moves, "v4-rt", dict(complete=bool(cur[target].all()), mode=mode))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


def _is_rect(target):
    rows = np.flatnonzero(target.any(1)); cols = np.flatnonzero(target.any(0))
    if rows.size == 0:
        return False
    return bool(target[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1].all())
