"""
T1 (IDEA_BANK): realistic move-time profiles for EVALUATION.

The frozen v4 code computes move time as  t = t_pick + t_drop + 2 sqrt(d / a_max)  (bang-bang, no velocity cap)
in about eight places, some inside numba kernels. v5 does not touch them. Instead:

1. A plan is reduced once to a `PlanDigest`. It holds the per-atom handling log-survival H_i (pick-ups, drops,
   transport sites, corners; this does not depend on time) and every move's displacement segments (in sites).
2. `evaluate(digest, profile)` recomputes the sort time and the expected loss for ANY time profile exactly:
       T = sum_moves [ t_pick + t_drop + sum_segments t_motion(d) ]
       E = sum_i (1 - exp(H_i - T / tau))
   With `TimeProfile.spec()` (bang-bang, no cap) this is bit-identical to model/v2_eval.v2_analyse
   (tests/test_v5_timemodel.py).

Planners still receive a plain config. Only t_pick, t_drop and a_max reach them; v_max and the profile
shape do not. This is stated in every M1 table. (In the M1 check, no planner's plan changed with t_pick or a_max.)

Motion profiles (d in metres; a = peak acceleration; v = velocity cap, None = no cap):
  bangbang : +a then -a.            no cap: 2 sqrt(d/a);  capped (d >= v^2/a): d/v + v/a
  cjerk    : constant-jerk S-curve, triangular acceleration pulses with peak a (accelerate, then
             decelerate).            no cap: 2 sqrt(2 d/a) (= sqrt(2) x bang-bang);
                                    capped (d >= 2 v^2/a): d/v + 2 v/a
Both are standard kinematics. "a" in cjerk is the PEAK acceleration, which is how Sturm et al. 2026 report theirs.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, asdict
import numpy as np

from ..model.legality import apply_move
from ..model.v2_moves import PathMove, apply_path_move
from ..model.gap import GapMove, apply_gap_move


@dataclass(frozen=True)
class TimeProfile:
    name: str = "spec"
    t_pick: float = 15e-6        # s
    t_drop: float = 15e-6        # s
    a_max: float = 6400.0        # m/s^2 (peak acceleration)
    v_max: float | None = None   # m/s; None = no cap
    shape: str = "bangbang"      # "bangbang" | "cjerk"
    spacing: float = 4e-6        # m per site
    tau: float = 30.0            # s, vacuum lifetime (also the planning-charge constant)

    @staticmethod
    def spec():
        return TimeProfile()

    def as_dict(self):
        return asdict(self)

    def motion_time(self, d_sites):
        """Vectorised motion time [s] for displacements in sites (0 -> 0)."""
        d = np.asarray(d_sites, float) * self.spacing
        a, v = self.a_max, self.v_max
        k = 1.0 if self.shape == "bangbang" else 2.0          # cjerk: triangular acceleration pulses
        if self.shape not in ("bangbang", "cjerk"):
            raise ValueError(self.shape)
        t = 2.0 * np.sqrt(k * d / a)
        if v is not None:
            capped = d >= k * v * v / a
            t = np.where(capped, d / v + k * v / a, t)
        return t

    def planner_overrides(self):
        """The fields a v4-era planner config understands (v_max and shape are evaluation-only)."""
        return dict(t_pick=self.t_pick, t_drop=self.t_drop, a_max=self.a_max, tau_vacuum=self.tau)


@dataclass
class PlanDigest:
    H: np.ndarray            # per-atom handling log-survival (no vacuum term)
    seg_d: np.ndarray        # displacement (sites) of every motion segment, concatenated
    seg_move: np.ndarray     # index of the move each segment belongs to
    n_moves: int
    n_handoffs: int
    target_handoffs: int
    atom_distance: float
    filled: bool
    in_target: np.ndarray    # atom ids that end in the target (for p_success)


def digest(occ, moves, target, cfg) -> PlanDigest:
    """One replay of the plan: everything the time-independent loss and the time model need.
    The same accounting as v2_eval.v2_analyse."""
    ids = np.full(occ.shape, -1, int)
    ids[occ] = np.arange(int(occ.sum()))
    n = int(occ.sum())
    H = np.zeros(n); nmv = np.zeros(n, int); dist = np.zeros(n)
    lsh, lst = math.log(cfg.s_handoff), math.log(cfg.s_transport_per_site)
    seg_d, seg_m = [], []
    cur = occ.copy()
    for k, mv in enumerate(moves):
        if isinstance(mv, PathMove):
            a = ids[mv.r, mv.c]
            if a >= 0:
                H[a] += 2 * lsh + mv.length * lst + (len(mv.segs) - 1) * math.log(cfg.s_corner)
                nmv[a] += 1; dist[a] += mv.length
            for d in mv.seg_lengths:
                seg_d.append(d); seg_m.append(k)
            cur, ids = apply_path_move(cur, mv, ids)
        elif isinstance(mv, GapMove):
            who = ids[np.ix_(mv.rows, mv.cols)]
            dd = mv.tweezer_dists()
            sel = who >= 0
            H[who[sel]] += 2 * lsh + dd[sel] * lst
            nmv[who[sel]] += 1; dist[who[sel]] += dd[sel]
            for d in mv.seg_dists():
                seg_d.append(d); seg_m.append(k)
            cur, ids = apply_gap_move(cur, mv, ids)
        else:
            who = ids[np.ix_(mv.rows, mv.cols)]
            dd = mv.tweezer_dists()
            sel = who >= 0
            H[who[sel]] += 2 * lsh + dd[sel] * lst
            nmv[who[sel]] += 1; dist[who[sel]] += dd[sel]
            seg_d.append(mv.dist_sites); seg_m.append(k)
            cur, ids = apply_move(cur, mv, cfg, check=False, ids=ids)
    tid = ids[target]; tid = tid[tid >= 0]
    return PlanDigest(H=H, seg_d=np.asarray(seg_d, float), seg_move=np.asarray(seg_m, int), n_moves=len(moves),
                      n_handoffs=int(nmv.sum()), target_handoffs=int(nmv[tid].sum()),
                      atom_distance=float(dist.sum()), filled=bool(cur[target].all()), in_target=tid)


def sort_time(dg: PlanDigest, prof: TimeProfile) -> float:
    # summed in move order, one term per move (the same summation order as v2_analyse, for bit-identity at spec)
    tm = prof.motion_time(dg.seg_d)
    per_move = np.full(dg.n_moves, prof.t_pick + prof.t_drop)
    np.add.at(per_move, dg.seg_move, tm)
    T = 0.0
    for x in per_move:
        T += float(x)
    return T


def evaluate(dg: PlanDigest, prof: TimeProfile, t_plan: float = 0.0, overlap: float = 0.0) -> dict:
    """Expected loss under `prof`.
    exp_losses_plan charges max(0, t_plan - overlap) of vacuum loss to every atom
    (overlap = 0 is the conservative headline definition; overlap > 0 is IDEA T3, a sensitivity only)."""
    T = sort_time(dg, prof)
    logs = dg.H - T / prof.tau
    E = float((1 - np.exp(logs)).sum())
    n = len(dg.H)
    tc = max(0.0, t_plan - overlap)
    return dict(sort_time_ms=T * 1e3, exp_losses=E, exp_losses_plan=E + n * (1 - math.exp(-tc / prof.tau)),
                p_success=float(np.exp(logs[dg.in_target].sum())) if dg.filled else 0.0)


@dataclass
class CompactDigest:
    """Everything evaluate() needs, in O(#distinct distances) memory.
    E(T) = n - S0 exp(-T/tau);  T = n_moves (t_pick + t_drop) + sum_j count_j t_motion(d_j)."""
    n: int
    S0: float                # sum_i exp(H_i)
    sumH_target: float       # sum of H_i over atoms ending in the target
    n_target: int
    filled: bool
    n_moves: int
    n_handoffs: int
    target_handoffs: int
    atom_distance: float
    d_vals: np.ndarray
    d_counts: np.ndarray

    @classmethod
    def of(cls, dg: PlanDigest):
        v, c = np.unique(np.round(dg.seg_d, 12), return_counts=True)
        return cls(n=len(dg.H), S0=float(np.exp(dg.H).sum()), sumH_target=float(dg.H[dg.in_target].sum()),
                   n_target=len(dg.in_target), filled=dg.filled, n_moves=dg.n_moves, n_handoffs=dg.n_handoffs,
                   target_handoffs=dg.target_handoffs, atom_distance=dg.atom_distance, d_vals=v, d_counts=c)

    def sort_time(self, prof: TimeProfile) -> float:
        return self.n_moves * (prof.t_pick + prof.t_drop) + float((self.d_counts * prof.motion_time(self.d_vals)).sum())

    def evaluate(self, prof: TimeProfile, t_plan: float = 0.0, overlap: float = 0.0) -> dict:
        T = self.sort_time(prof)
        E = self.n - self.S0 * math.exp(-T / prof.tau)
        tc = max(0.0, t_plan - overlap)
        return dict(sort_time_ms=T * 1e3, exp_losses=E,
                    exp_losses_plan=E + self.n * (1 - math.exp(-tc / prof.tau)),
                    p_success=math.exp(self.sumH_target - self.n_target * T / prof.tau) if self.filled else 0.0)
