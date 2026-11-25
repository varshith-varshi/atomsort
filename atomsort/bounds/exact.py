"""
Exact optimum for tiny grids by exhaustive search (ground truth).

State = bitmask of occupied sites (N*N <= 64).  The move set is EVERY legal
U-model move: all non-empty row sets R, column sets C and displacements d
with every tweezer destination inside the grid -- for N = 4 that is a few
thousand moves, for N = 5 about 20,000.  Legality of all moves for one state
is evaluated at once with numpy bit operations, reproducing rules L1-L5 of
legality.py (tests cross-check against the real checker).

* ``exact_min_moves``  breadth-first search -> minimum number of AOD moves.
* ``exact_min_time``   Dijkstra with move times as edge weights -> minimum
                       sorting time.
Both stop at a state cap and then return a LOWER BOUND instead (flag
``exact=False``).  Why only N <= 6: the move set grows like
(2^N)^2 * (2N-1)^2 and the reachable state set combinatorially; an 8x8
grid would need ~1.5e7 moves per state, far beyond exhaustive search (see
DECISION_LOG D13; an ILP with time-indexed variables is listed as future work).
"""
from __future__ import annotations
import heapq
import itertools
import math
from functools import lru_cache
import numpy as np

from ..config import Config, DEFAULT
from ..model.legality import path_offsets
from ..model.move import Move


def _bit(r, c, n):
    return np.uint64(1) << np.uint64(r * n + c)


@lru_cache(maxsize=16)
def _move_table(n: int, clearance: float, etc: bool):
    subsets = [s for k in range(1, n + 1) for s in itertools.combinations(range(n), k)]
    RC, PATH, SH, D, MR, MC, DD = [], [], [], [], [], [], []
    for dr in range(-(n - 1), n):
        for dc in range(-(n - 1), n):
            if dr == 0 and dc == 0:
                continue
            offs = path_offsets(dr, dc, clearance)
            for R in subsets:
                if R[0] + dr < 0 or R[-1] + dr >= n:
                    continue
                for C in subsets:
                    if C[0] + dc < 0 or C[-1] + dc >= n:
                        continue
                    rc = np.uint64(0)
                    path = np.uint64(0)
                    for r in R:
                        for c in C:
                            rc |= _bit(r, c, n)
                            for o in offs:
                                rr, cc = r + o[0], c + o[1]
                                if 0 <= rr < n and 0 <= cc < n:
                                    path |= _bit(rr, cc, n)
                    RC.append(rc); PATH.append(path); SH.append(dr * n + dc)
                    D.append(math.hypot(dr, dc)); MR.append(R); MC.append(C); DD.append((dr, dc))
    if not etc:
        raise NotImplementedError("exact search implemented for empty_tweezer_clearance=True only")
    return (np.array(RC, np.uint64), np.array(PATH, np.uint64), np.array(SH, np.int64),
            np.array(D), MR, MC, DD)


def _to_mask(occ):
    n = occ.shape[0]
    m = np.uint64(0)
    for r, c in zip(*np.nonzero(occ)):
        m |= _bit(r, c, n)
    return m


def _successors(s, tab):
    RC, PATH, SH = tab[0], tab[1], tab[2]
    s = np.uint64(s)
    moved = RC & s
    static = s & ~RC
    legal = (moved != 0) & ((PATH & static) == 0)
    idx = np.flatnonzero(legal)
    mv = moved[idx]
    sh = SH[idx]
    out = np.where(sh >= 0, mv << np.abs(sh).astype(np.uint64), mv >> np.abs(sh).astype(np.uint64))
    return idx, (static[idx] | out)


def _check(cfg, n, shape=None):
    if not cfg.empty_tweezer_clearance:
        raise NotImplementedError("exact search implemented for empty_tweezer_clearance=True only")
    if not cfg.uniform_displacement or cfg.min_tone_sep_sites != 1 or cfg.max_row_tones or cfg.max_col_tones:
        raise NotImplementedError("exact search: default U-model tone rules only")
    if n * n > 64:
        raise ValueError("grid too large for bitmask search")


def exact_min_moves(occ, target, cfg: Config = DEFAULT, max_states: int = 2_000_000):
    """BFS.  Returns dict(moves, exact, plan, states)."""
    n = occ.shape[0]
    _check(cfg, n)
    tab = _move_table(n, cfg.clearance_sites, cfg.empty_tweezer_clearance)
    goal = _to_mask(target)
    s0 = _to_mask(occ)
    if s0 & goal == goal:
        return dict(moves=0, exact=True, plan=[], states=1)
    parent = {int(s0): None}
    frontier = np.array([s0], np.uint64)
    depth = 0
    while frontier.size:
        depth += 1
        nxt_all = []
        for s in frontier:
            idx, succ = _successors(s, tab)
            for i, t in zip(idx, succ):
                ti = int(t)
                if ti in parent:
                    continue
                parent[ti] = (int(s), int(i))
                if t & goal == goal:
                    return dict(moves=depth, exact=True, plan=_backtrack(parent, ti, tab), states=len(parent))
                nxt_all.append(ti)
            if len(parent) > max_states:
                return dict(moves=depth, exact=False, plan=None, states=len(parent))  # optimum >= depth
        frontier = np.array(nxt_all, np.uint64)
    return dict(moves=math.inf, exact=True, plan=None, states=len(parent))      # unreachable


def exact_min_time(occ, target, cfg: Config = DEFAULT, max_states: int = 400_000):
    """Dijkstra on sorting time.  Returns dict(time, moves, exact, plan, states)."""
    n = occ.shape[0]
    _check(cfg, n)
    tab = _move_table(n, cfg.clearance_sites, cfg.empty_tweezer_clearance)
    cost = cfg.t_pick + cfg.t_drop + 2 * np.sqrt(tab[3] * cfg.spacing / cfg.a_max)
    goal = int(_to_mask(target))
    s0 = int(_to_mask(occ))
    dist = {s0: 0.0}
    parent = {s0: None}
    pq = [(0.0, s0)]
    done = set()
    while pq:
        t, s = heapq.heappop(pq)
        if s in done:
            continue
        done.add(s)
        if s & goal == goal:
            plan = _backtrack(parent, s, tab)
            return dict(time=t, moves=len(plan), exact=True, plan=plan, states=len(dist))
        if len(dist) > max_states:
            return dict(time=t, moves=None, exact=False, plan=None, states=len(dist))  # optimum >= t
        idx, succ = _successors(np.uint64(s), tab)
        for i, u in zip(idx, succ):
            ui = int(u)
            nt = t + cost[i]
            if nt < dist.get(ui, math.inf) - 1e-15:
                dist[ui] = nt
                parent[ui] = (s, int(i))
                heapq.heappush(pq, (nt, ui))
    return dict(time=math.inf, moves=None, exact=True, plan=None, states=len(dist))


def _backtrack(parent, s, tab):
    moves = []
    while parent[s] is not None:
        p, i = parent[s]
        dr, dc = tab[6][i]
        moves.append(Move(tab[4][i], tab[5][i], dr, dc, "exact"))
        s = p
    moves.reverse()
    return moves


def exact_min_handoffs(occ, target, cfg: Config = DEFAULT, max_states: int = 300_000):
    """Dijkstra with edge cost = number of atoms picked by the move (= pick-ups).
    Minimum total pick-ups to fill the target (dominant term of expected loss)."""
    n = occ.shape[0]
    _check(cfg, n)
    tab = _move_table(n, cfg.clearance_sites, cfg.empty_tweezer_clearance)
    goal = int(_to_mask(target))
    s0 = int(_to_mask(occ))
    dist = {s0: 0}
    pq = [(0, s0)]
    done = set()
    while pq:
        c, s = heapq.heappop(pq)
        if s in done:
            continue
        done.add(s)
        if s & goal == goal:
            return dict(handoffs=c, exact=True, states=len(dist))
        if len(dist) > max_states:
            return dict(handoffs=c, exact=False, states=len(dist))      # optimum >= c
        su = np.uint64(s)
        idx, succ = _successors(su, tab)
        w = np.bitwise_count(tab[0][idx] & su).astype(np.int64)
        for u, wc in zip(succ, w):
            ui = int(u)
            nc = c + int(wc)
            if nc < dist.get(ui, 1 << 60):
                dist[ui] = nc
                heapq.heappush(pq, (nc, ui))
    return dict(handoffs=math.inf, exact=True, states=len(dist))
