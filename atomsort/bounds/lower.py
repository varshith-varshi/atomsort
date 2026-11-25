"""
Lower bounds used to judge plan quality (all valid for BOTH move models).

Let h = #holes (target sites empty initially), m = #target sites.

B1  EMD / optimal transport.  Atoms that end in the target form a matching
    of atoms to target sites, and each travels at least its net
    displacement, so  sum of atom travel  >=  min-cost assignment of atoms to
    target sites (Euclidean cost) = EMD for unit masses.  (Exact via
    scipy's linear_sum_assignment.)

B2  Bottleneck distance D* = min over assignments of the MAX distance
    (linear bottleneck assignment, as in atommovr).  Some atom must travel
    >= D*.  With bang-bang transport and concave sqrt, splitting its trip
    into several moves never helps:  sum_i 2 sqrt(d_i/a) >= 2 sqrt(D*/a),
    and at least one pick+drop is paid, hence
        T_sort >= t_pick + t_drop + 2 sqrt(D* * spacing / a_max)     (if h > 0)

B3  Handoffs.  Every hole is finally occupied by a different atom that was
    moved at least once:  #pick-ups of target atoms >= h.  Hence
        P_success <= s_h^(2h) * s_t^(EMD) * exp(-m * T_LB / tau)
    and expected losses of target atoms >= the corresponding sum.

B4  Parallel steps.  We know no non-trivial general bound: one AOD move can
    in principle fill every hole (e.g. shifting a whole half-filled lattice).
    So steps >= 1 if h > 0.  For tiny grids the exact optimum comes from
    bounds/exact.py.  (Stated honestly in RESULTS.md.)
"""
from __future__ import annotations
import math
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

from ..config import Config, DEFAULT


def emd_displacement(occ, target):
    """Exact EMD.  Reduction: some optimal assignment keeps every atom that
    already sits on a target site (if atom a on site t were sent to t' while
    atom b fills t, re-routing b -> t' and a -> t costs d(b,t') <= d(b,t)+d(t,t')
    by the triangle inequality, never more).  So only spares x holes remain."""
    if occ.sum() < target.sum():
        return math.nan
    A = np.argwhere(occ & ~target).astype(float)
    T = np.argwhere(target & ~occ).astype(float)
    if len(T) == 0:
        return 0.0
    C = cdist(A, T)
    r, c = linear_sum_assignment(C)
    return float(C[r, c].sum())


def bottleneck_distance(occ, target):
    """Linear bottleneck assignment via binary search on squared integer distance."""
    A = np.argwhere(occ)
    T = np.argwhere(target)
    m = len(T)
    if len(A) < m:
        return math.nan
    if m == 0:
        return 0.0
    tree_a, tree_t = cKDTree(A), cKDTree(T)
    n = max(occ.shape)
    lo, hi = 0, 2 * n * n                     # squared distances are integers
    def feasible(d2):
        nb = tree_t.query_ball_tree(tree_a, math.sqrt(d2) + 1e-9)
        lens = np.fromiter((len(x) for x in nb), int, m)
        if (lens == 0).any():
            return False
        cols = np.fromiter((j for x in nb for j in x), int, lens.sum())
        rows = np.repeat(np.arange(m), lens)
        # max bipartite matching as a unit-capacity max-flow (Dinic): scipy's
        # Hopcroft-Karp was pathologically slow (seconds) on nearly-feasible graphs
        na = len(A)
        K = m + na + 2
        r = np.concatenate([np.zeros(m, int), rows + 1, m + 1 + np.arange(na)])
        c = np.concatenate([np.arange(m) + 1, cols + m + 1, np.full(na, m + na + 1)])
        F = csr_matrix((np.ones(r.size, np.int32), (r, c)), shape=(K, K))
        return maximum_flow(F, 0, K - 1, method="dinic").flow_value == m
    if not (target & ~occ).any():
        return 0.0
    lo = 1                                    # at least one hole -> D* >= 1 site
    # exponential search upward first: neighbour lists stay small because D* is
    # typically a few sites (a radius of N would create ~10^7 candidate pairs)
    probe = 1
    while not feasible(probe):
        lo = probe + 1
        probe *= 2
        if probe >= hi:
            probe = hi
            break
    hi = probe
    while lo < hi:
        mid = (lo + hi) // 2
        if feasible(mid):
            hi = mid
        else:
            lo = mid + 1
    return math.sqrt(lo)


def lower_bounds(occ, target, cfg: Config = DEFAULT, with_emd=True):
    h = int((target & ~occ).sum())
    m = int(target.sum())
    out = dict(holes=h, emd=math.nan, bottleneck=math.nan, time_lb=0.0, steps_lb=int(h > 0),
               handoffs_lb=h, p_success_ub=1.0, feasible=bool(occ.sum() >= m))
    if h == 0 or not out["feasible"]:
        out["p_success_ub"] = 1.0 if h == 0 else 0.0
        return out
    D = bottleneck_distance(occ, target)
    out["bottleneck"] = D
    out["time_lb"] = cfg.t_pick + cfg.t_drop + 2 * math.sqrt(D * cfg.spacing / cfg.a_max)
    if with_emd:
        out["emd"] = emd_displacement(occ, target)
    emd = out["emd"] if with_emd else h
    out["p_success_ub"] = float(cfg.s_handoff ** (2 * h) * cfg.s_transport_per_site ** emd
                                * math.exp(-m * out["time_lb"] / cfg.tau_vacuum))
    return out
