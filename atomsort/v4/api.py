"""
Public v4 API.

    from atomsort.v4 import plan
    res = plan(grid, target, profile="spec_default", budget_ms=10)
    res.moves            # list of Move (rank-1 AOD moves; rows, cols, dr, dc)
    res.stats            # expected losses, sort time, planning time, legal, filled ...
    res.schedule()       # AOD RF tone schedule (dict), res.save_json / res.save_csv

Guarantees (simulation-validated only):
  * every returned plan is replayed through the frozen strict legality checker
    (``check=True``, default); an illegal plan raises instead of being returned;
  * ``deterministic=True`` (default) gives bit-identical output for identical
    input (one fixed planner, no timing-dependent choices); ``deterministic=False``
    enables the anytime portfolio, whose choice can depend on machine speed;
  * bad input raises ``InputError`` with a message naming the problem.
"""
from __future__ import annotations
import math
import time
from dataclasses import dataclass, field
import numpy as np

from .profiles import load_profile, Profile
from .targets import parse_target
from .fastcheck import fast_score
from . import anytime as _any
from . import rt_core
from . import rf as _rf
from ..model.legality import validate_plan
from ..planners.base import REGISTRY

__version__ = "4.0.0"
MAX_SITES = 400 * 400


class InputError(ValueError):
    pass


@dataclass
class Result:
    moves: list
    stats: dict
    profile: Profile
    occ: np.ndarray
    target: np.ndarray
    info: dict = field(default_factory=dict)

    def schedule(self, t_start_us=0.0):
        return _rf.plan_to_schedule(self.moves, self.occ.shape, self.profile.cfg, self.profile.rf, t_start_us)

    def validate_schedule(self):
        return _rf.validate_schedule(self.schedule(), self.occ, self.profile.cfg, self.target)

    def save_json(self, path):
        _rf.write_json(self.schedule(), path)

    def save_csv(self, path):
        _rf.write_csv(self.schedule(), path)


def _as_grid(x, name):
    try:
        a = np.asarray(x)
    except Exception as e:  # pragma: no cover
        raise InputError(f"{name}: cannot convert to an array ({e})") from None
    if a.ndim != 2:
        raise InputError(f"{name} must be a 2-D array, got shape {a.shape}")
    if a.size == 0:
        raise InputError(f"{name} is empty")
    if a.size > MAX_SITES:
        raise InputError(f"{name} has {a.size} sites; limit is {MAX_SITES}")
    if a.dtype != bool:
        if not np.issubdtype(a.dtype, np.number):
            raise InputError(f"{name} must be boolean or 0/1 numbers, got dtype {a.dtype}")
        if not np.isin(a, (0, 1)).all():
            raise InputError(f"{name} must contain only 0/1 (or True/False)")
        a = a.astype(bool)
    return np.ascontiguousarray(a)


def plan(grid, target, profile="spec_default", budget_ms=10.0, method="auto", deterministic=True,
         check=True, priors="auto") -> Result:
    """Plan a rearrangement.

    grid    : 2-D 0/1 array, the MEASURED occupancy (True = atom).
    target  : 2-D 0/1 array of the same shape, or a spec string (see targets.parse_target).
    profile : built-in profile name, path to a profile JSON, dict or Profile.
    budget_ms : anytime budget (used when deterministic=False).
    method  : "auto" (v4-rt, or the anytime portfolio if deterministic=False) or
              any registered planner name (e.g. "lr1", "tetris", "v3b").
    """
    t0 = time.perf_counter()
    prof = load_profile(profile)
    cfg = prof.cfg
    occ = _as_grid(grid, "grid")
    tgt = _as_grid(parse_target(target, occ.shape), "target") if isinstance(target, str) else _as_grid(target, "target")
    if tgt.shape != occ.shape:
        raise InputError(f"target shape {tgt.shape} != grid shape {occ.shape}")
    if not tgt.any():
        raise InputError("target has no sites")
    na, nt = int(occ.sum()), int(tgt.sum())
    if na < nt:
        raise InputError(f"not enough atoms: {na} atoms for {nt} target sites")
    if not (isinstance(budget_ms, (int, float)) and math.isfinite(budget_ms) and budget_ms > 0):
        raise InputError(f"budget_ms must be a positive number, got {budget_ms!r}")
    if method == "auto":
        if deterministic:
            p = rt_core.plan_rt(occ, tgt, cfg)
        else:
            pri = None
            if priors == "auto":
                from .calibrate import load_priors
                d = load_priors(prof.name)
                pri = d["gain"] if d else None
            elif isinstance(priors, dict):
                pri = priors
            p = _any.plan_anytime(occ, tgt, cfg, budget_s=budget_ms * 1e-3, priors=pri)
    else:
        if method not in REGISTRY:
            raise InputError(f"unknown method {method!r}; available: {sorted(REGISTRY)}")
        p = REGISTRY[method](occ, tgt, cfg)
    t_plan = time.perf_counter() - t0
    if check:
        v = validate_plan(occ, p.moves, cfg, tgt)
        if not v["legal"]:
            raise RuntimeError(f"internal error: planner {method} produced an illegal move "
                               f"#{v['first_illegal']}: {v['reason']} (please report)")
    s = fast_score(occ, p.moves, tgt, cfg)
    stats = dict(legal=True if check else None, filled=s["filled"], n_moves=len(p.moves), atoms=na,
                 target_sites=nt, expected_losses=s["expected_losses"], sort_time_ms=s["sort_time"] * 1e3,
                 plan_time_ms=t_plan * 1e3,
                 expected_losses_incl_planning=s["expected_losses"] + na * (1 - math.exp(-t_plan / cfg.tau_vacuum)),
                 p_success_1round=math.exp(s["log_p_success"]) if s["filled"] else 0.0,
                 planner=p.info.get("chosen", p.planner or method), mode=p.info.get("mode"))
    return Result(list(p.moves), stats, prof, occ, tgt, dict(p.info))


def warmup(profile="spec_default"):
    """Compile every numba kernel once (first call in a fresh process otherwise
    pays ~0.5-40 s of JIT; compiled code is cached on disk afterwards).
    Call this at control-system start-up, never inside the timing loop."""
    from ..model import random_occupancy
    from .targets import centered_rect
    cfg = load_profile(profile).cfg
    for N, side in ((16, 10), (30, 18)):
        occ = random_occupancy(N, 0.55, np.random.default_rng(0))
        tgt = centered_rect(N, N, side, side)
        rt_core.plan_rt(occ, tgt, cfg)
        _any.plan_anytime(occ, tgt, cfg, budget_s=1.0, voc=False)
    return True
