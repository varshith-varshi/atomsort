"""
Lower bound on the charged loss of ANY planner (our loss and time model), for the avoidable-loss analysis:
avoidable loss = E_ch(planner) - LB  (>= 0 for every legal plan).

Model (atomsort/model/loss.py): atom i survives with H_i = s_h^(2 k_i) s_t^(d_i) (k_i pick-ups, d_i sites carried)
and every atom survives the sort time T with e^(-T/tau). Hence the expected loss is
    E = sum_i (1 - H_i e^(-T/tau)) = L_h + (n - L_h)(1 - e^(-T/tau)),   L_h = sum_i (1 - H_i),
which increases in both L_h (coefficient e^(-T/tau) > 0) and T. The charged loss adds n (1 - e^(-t_plan/tau)) >= 0.

Handling bound. Let h = #holes (empty target sites). Every hole ends with an atom that was picked up at least once,
and distinct holes need distinct atoms, so at least h atoms have k_i >= 1. For such an atom,
1 - s_h^(2k) s_t^d >= 1 - s_h^2 s_t^d = (1 - s_h^2) + s_h^2 (1 - s_t^d), and on [0, dmax] the concave 1 - s_t^d lies above
its chord c d, c = (1 - s_t^dmax) / dmax, with dmax the grid diagonal (no straight displacement is longer; for an atom
that travels further, min(d_i, dmax) >= its net displacement, which is <= dmax). The atoms that end in the target are
an assignment of atoms to target sites, so the sum of their net displacements is >= EMD (min-cost assignment, Euclidean
sites; bounds/lower.py B1). Therefore
    L_h >= LB_h = h (1 - s_h^2) + s_h^2 c EMD_lb,
with EMD_lb = exact EMD when the spare x hole cost matrix has <= 1e7 entries (up to ~5k atoms), else the larger of two
valid, weaker lower bounds on EMD: (i) the nearest-spare relaxation (each hole's atom travels at least to the nearest
atom outside the target; holes may share it, which relaxes the assignment); (ii) the LINE bound: a column whose target sites outnumber its atoms must import the difference
horizontally, each import adding >= 1 to some atom's |dx| (X = sum of these column deficits, or the prefix-cut count if
larger); Y likewise for rows. Euclidean displacement >= max(|dx|, |dy|) and >= (|dx| + |dy|) / sqrt 2, so
    EMD >= max(X, Y, (X + Y) / sqrt 2).
Time bound. If h > 0 at least one AOD move is needed: T >= T_min = t_pick + t_drop + t_motion(1 site).
Planning time >= 0. So
    LB = LB_h + (n - LB_h) (1 - e^(-T_min / tau)).
"""
from __future__ import annotations
import math
import numpy as np

EXACT_MAX_ENTRIES = 1e7


def cut_bound(occ, target):
    """Valid lower bound on EMD (weaker than the exact value; used above 1e7 cost-matrix entries).
    X = max(prefix-cut crossings, sum over columns of max(0, target sites - atoms)): a column that ends with more atoms
    than it started with imports the difference horizontally, each import moving >= 1 site; Y likewise for rows."""
    def one_axis(o, t):
        a = o.sum(0).astype(float)
        s = t.sum(0).astype(float)
        A, S = np.cumsum(a)[:-1], np.cumsum(s)[:-1]
        At, St = a.sum() - A, s.sum() - S
        cuts = float(np.maximum(0, S - A).sum() + np.maximum(0, St - At).sum())
        lines = float(np.maximum(0, s - a).sum())
        return max(cuts, lines)
    X = one_axis(occ, target)
    Y = one_axis(occ.T, target.T)
    return max(X, Y, (X + Y) / math.sqrt(2.0))


def nearest_spare_bound(occ, target):
    """Valid lower bound on EMD: relax 'distinct atoms' -- every hole is filled by SOME spare atom (atom outside the
    target; bounds/lower.py shows an optimal assignment keeps atoms already on target sites), so its atom travels at
    least the distance to the nearest spare. Summing over holes lets several holes share one spare (a relaxation of
    the assignment), hence <= EMD. O(h log n) with a k-d tree."""
    from scipy.spatial import cKDTree
    S = np.argwhere(occ & ~target).astype(float)
    H = np.argwhere(target & ~occ).astype(float)
    if len(H) == 0 or len(S) == 0:
        return 0.0
    d, _ = cKDTree(S).query(H, k=1)
    return float(d.sum())


def handling_bound(occ, target, cfg):
    """(h, EMD_lb, kind, LB_h): planner-independent; computed once per array."""
    from atomsort.bounds.lower import emd_displacement
    occ = np.asarray(occ, bool); target = np.asarray(target, bool)
    h = int((target & ~occ).sum())
    spares = int((occ & ~target).sum())
    if h == 0:
        return h, 0.0, "none", 0.0
    if spares * h <= EXACT_MAX_ENTRIES:
        emd, kind = emd_displacement(occ, target), "exact EMD"
    else:
        emd, kind = max(cut_bound(occ, target), nearest_spare_bound(occ, target)), "nearest-spare relaxation"
    nr, nc = occ.shape
    dmax = math.hypot(nr - 1, nc - 1)
    c = (1 - cfg.s_transport_per_site ** dmax) / dmax
    sh2 = cfg.s_handoff ** 2
    return h, float(emd), kind, h * (1 - sh2) + sh2 * c * float(emd)


def charged_lower_bound(n_atoms, h, LB_h, prof):
    if h == 0:
        return 0.0
    t_min = prof.t_pick + prof.t_drop + float(prof.motion_time(1.0))
    return LB_h + (n_atoms - LB_h) * (1 - math.exp(-t_min / prof.tau))
