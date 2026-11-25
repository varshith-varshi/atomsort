"""Move-time models (pluggable).

Default: bounded-acceleration ("bang-bang") profile.  Accelerate at a_max
for half the distance, decelerate for the other half:
    d/2 = 1/2 a (t/2)^2  ->  t_transport = 2 sqrt(d / a_max)
plus the fixed pick (AOD ramp-up) and drop (ramp-down) times.

Moves are executed one after another (one AOD), so total sorting time is
the SUM of move times.  To use a different model implement any callable
``f(move, cfg) -> seconds`` and pass it as ``time_model``.
"""
from __future__ import annotations
import math
from ..config import Config, DEFAULT
from .move import Move, Plan


class BangBangTime:
    """t = t_pick + 2 sqrt(d/a_max) + t_drop, with d the Euclidean displacement in metres."""

    def __call__(self, mv: Move, cfg: Config = DEFAULT) -> float:
        d = mv.dist_sites * cfg.spacing
        return cfg.t_pick + cfg.t_drop + 2.0 * math.sqrt(d / cfg.a_max)


class ConstantVelocityTime:
    """Alternative (for experiments): t = t_pick + t_drop + d / v."""

    def __init__(self, v: float = 0.08):  # 0.08 m/s = 80 um/ms
        self.v = v

    def __call__(self, mv: Move, cfg: Config = DEFAULT) -> float:
        return cfg.t_pick + cfg.t_drop + mv.dist_sites * cfg.spacing / self.v


DEFAULT_TIME_MODEL = BangBangTime()


def move_time(mv: Move, cfg: Config = DEFAULT, time_model=None) -> float:
    return (time_model or DEFAULT_TIME_MODEL)(mv, cfg)


def plan_time(plan, cfg: Config = DEFAULT, time_model=None) -> float:
    moves = plan.moves if isinstance(plan, Plan) else plan
    tm = time_model or DEFAULT_TIME_MODEL
    return float(sum(tm(m, cfg) for m in moves))
