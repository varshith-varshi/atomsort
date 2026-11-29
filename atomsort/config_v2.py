"""
v2 configuration: the v1 Config plus the EXTENDED hardware model "X1"
(multi-segment single-pick-up trajectories).  v1 code is unchanged; a
V2Config can be passed anywhere a Config is accepted.

X1 assumptions (IDEAS.md X1, LITERATURE §J realism verdict):
  * one tweezer picks ONE atom, moves along up to ``max_segments`` straight
    segments (stopping at each corner, i.e. zero velocity at waypoints, as in
    the concatenated-segment experiments of KAIST arXiv 2410.22627), then drops it;
  * every segment obeys the SAME clearance rule as v1 moves (>= clearance_sites
    from every other atom, endpoint included) -> no fly-over, no lanes;
  * time  = t_pick + t_drop + sum_k 2 sqrt(d_k a / a_max)          (stop at corners)
  * loss  = s_h^2 * s_t^(sum_k d_k) * s_corner^(#segments - 1)
    with a conservative extra per-corner survival (no excess loss was
    measured for concatenated paths in 2410.22627; 0.999 is our safety margin).
"""
from __future__ import annotations
from dataclasses import dataclass
from .config import Config


@dataclass(frozen=True)
class V2Config(Config):
    allow_multisegment: bool = False     # False = original model (X1 disabled)
    max_segments: int = 6
    s_corner: float = 0.999              # extra survival per corner (conservative, see docstring)
    # v7 hardware option "G": gap transport (AOD traps travel in the gaps between static rows/columns; idea credited
    # to HiPARS, Winklmann & Schulz 2025).  Off by default (= the original model).  See atomsort/model/gap.py.
    gap_transport: bool = False
    gap_min_spacing: float = 4e-6        # [m] smallest static-trap pitch at which a half-site lane is safe (ASSUMPTION)
    gap_clearance_sites: float = 0.5     # min distance of a moving tweezer to stationary atoms on a gap move
    gap_empty_onto_occupied: bool = False  # may an EMPTY tweezer come down onto a stored atom (HiPARS default: yes)


ORIGINAL = V2Config()
EXTENDED_X1 = V2Config(allow_multisegment=True)
