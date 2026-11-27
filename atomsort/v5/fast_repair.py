"""
M3 (a): faster relay repair for large arrays.

Profiling (results/m3/profile_*.txt) shows ~85% of v4-rt planning time at 2500-5000 atoms is the compiled relay repair
(rt_core._repair_nb): one A* search per hole, guided by H = cost from the nearest spare computed ONCE before the first
hole. Spares are consumed as holes fill, so H becomes a loose (still admissible) bound and each search floods
~N cells: total work ~ holes x N ~ N^3.

Change (v5 only; v4 is untouched): recompute H every `refresh` holes. H is exact when recomputed and true costs only grow
afterwards (spares disappear, holes fill), so it stays an admissible A* heuristic; the search still returns a
least-cost path. Paths of EQUAL cost may be broken differently, so plans can differ slightly from v4-rt (measured, M3).
Hole ORDER is unchanged (fixed from the initial H, as in v4). The search, relay execution and legality check are v4's
compiled functions, called unchanged.
"""
from __future__ import annotations
import numpy as np
import numba as nb

from ..model.move import Move
from ..planners.v2_paths import D8, INF
from ..v4.rt_core import _d0_map, _local_reverse, _exec_relay, _depth_map, step_cost, cost_cfg, _finish
from ..v4 import rt_core as _rt


@nb.njit(cache=True)
def _repair_refresh_nb(cur, target, depth, D8, step_cost, refresh):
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
    since = 0
    for oi in range(nh):
        h = hl[order[oi]]
        if cur[h // m, h % m]:
            continue
        if refresh > 0 and since >= refresh:
            Hc = np.minimum(_d0_map(cur, target, D8, step_cost), INF)
            since = 0
        L = _local_reverse(cur, target, h, D8, step_cost, path, dist, nxt, dout, obst, done, touched, hc, hs, Hc)
        k = _exec_relay(cur, path, L, m, out, no) if L > 0 else -1
        if k >= 0:
            no = k
        else:
            left += 1
        since += 1
    return out[:no], left, touched[N]


def relay_repair_refresh(cur, target, cfg, refresh=32):
    if cfg.clearance_sites >= 0.70:
        return _rt.rt_relay_repair(cur, target, cfg)
    cur = np.ascontiguousarray(cur, dtype=np.bool_).copy()
    tgt = np.ascontiguousarray(target, dtype=np.bool_)
    if not (tgt & ~cur).any():
        return [], cur
    seg, _left, _nt = _repair_refresh_nb(cur, tgt, _depth_map(tgt), D8, step_cost(cfg), refresh)
    moves = [Move.fast((int(r),), (int(c),), (int(dr),), (int(dc),), "seg") for r, c, dr, dc in seg.tolist()]
    return moves, cur


def plan_rt_fast(occ, target, cfg, mc=2, lam=0.5, col_w=2.0, small_holes=120, refresh=32):
    """plan_rt with the refreshed-heuristic repair (same phases, same fallbacks; tone-budget configs use v4 as is)."""
    if cfg.max_row_tones is not None or cfg.max_col_tones is not None or refresh <= 0:
        return _rt.plan_rt(occ, target, cfg, mc, lam, col_w, small_holes)
    orig = _rt.rt_relay_repair
    try:                                     # route plan_rt's repair calls through the refreshed kernel
        _rt.rt_relay_repair = lambda c, t, k: relay_repair_refresh(c, t, k, refresh)
        p = _rt.plan_rt(occ, target, cfg, mc, lam, col_w, small_holes)
    finally:
        _rt.rt_relay_repair = orig
    p.planner = "v5-rtfast"
    return p
