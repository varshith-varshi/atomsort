"""
v4 anytime planner (DECISION_LOG V4-3).

    plan = plan_anytime(occ, target, cfg, budget_s=0.010)

1. Produce a first legal plan immediately (``first``; default "v4-rt", the
   fastest planner we have; ``first="lr1"`` gives the behaviour literally
   asked for in the v4 brief -- see V4-3 for why it is not the default).
2. While the budget allows, run further candidates (cheapest first) and keep
   the best plan.  A candidate is only started if its PREDICTED run time
   (online estimate, ms per atom, EWMA) fits in the remaining budget, so the
   budget can be overshot by at most one mis-predicted candidate; the
   overshoot is recorded in ``plan.info``.
3. Every candidate is replayed through the compiled checker (fastcheck); an
   illegal candidate is discarded (never returned) and counted.
4. Ranking: filled first, then lowest expected loss.  Because all atoms wait
   while we plan, the vacuum loss of the elapsed planning time is reported
   (``info["exp_losses_plan"]``).  With ``voc=True`` (default) a candidate is
   only run if its value of computation is positive:
       prior_gain[name] * incumbent_loss  >  atoms * (1 - exp(-predicted_time / tau))
   prior_gain = mean relative loss reduction over the v4-rt incumbent measured
   on DEVELOPMENT seeds (V4-3).  If the incumbent does not fill the target,
   every candidate that fits the budget is run.  So a long-lived (cryogenic)
   machine spends its budget on the exact repair, a tau = 30 s one does not.
"""
from __future__ import annotations
import math
import time
import numpy as np

from ..model.move import Plan
from ..model.fastscore import _flatten
from ..planners.base import REGISTRY, register
from .fastcheck import fast_validate, fast_score
from . import rt_core


def _v4x(occ, target, cfg):
    """v4 pipeline with the exact (cell, direction) relay repair of v3b-x."""
    from ..planners.v3_fast import fast_relay_repair
    if int((target & ~occ).sum()) <= 120:
        return rt_core.plan_rt(occ, target, cfg)
    t0 = time.perf_counter()
    box = rt_core.v1p._box(target)
    r0, r1, c0, c1 = box
    D = rt_core._supply_nb(occ, r0, r1, c0, c1, 2, 0.5)
    mv, cur = rt_core.execute_line_phase_v4(occ, D, cfg, axis=0, multi=True, tag="res-supply")
    moves = list(mv)
    Dv = rt_core.lines.assign_columns(cur, box, w_move=2.0)
    mv, cur = rt_core.execute_line_phase_v4(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    if not cur[target].all():
        rep, cur = fast_relay_repair(cur, target, rt_core.cost_cfg(cfg))
        moves += rep
    moves, cur = rt_core._finish(occ, cur, target, cfg, moves)
    p = Plan(moves, "v4-x", dict(complete=bool(cur[target].all())))
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p


def _lr1_split(occ, target, cfg):
    """Frozen lr1 planned WITHOUT the tone budget, over-budget moves split
    perpendicular to their motion (rt_core._tone_split); falls back to lr1
    with the budget if splitting is impossible or the result is illegal."""
    if cfg.max_row_tones is None and cfg.max_col_tones is None:
        return REGISTRY["lr1"](occ, target, cfg)
    free = cfg.replace(max_row_tones=None, max_col_tones=None)
    p = REGISTRY["lr1"](occ, target, free)
    ms = rt_core._tone_split(p.moves, cfg)
    if ms is not None and fast_validate(occ, ms, cfg)["legal"]:
        return Plan(ms, "lr1-split", dict(p.info))
    return REGISTRY["lr1"](occ, target, cfg)


CANDIDATES = {
    "lr1-split": _lr1_split,
    "v4-rt": rt_core.plan_rt,
    "lr1": lambda o, t, c: REGISTRY["lr1"](o, t, c),
    "v4-rt-c3": lambda o, t, c: rt_core.plan_rt(o, t, c, mc=3),
    "v4-rt-w1": lambda o, t, c: rt_core.plan_rt(o, t, c, col_w=1.0),
    "v4-x": _v4x,
}
# prior cost estimates [ms per 1000 atoms] (idle-ish machine); refined online
_COST = {"lr1-split": 8.0, "v4-rt": 5.0, "lr1": 8.0, "v4-rt-c3": 5.0, "v4-rt-w1": 5.0, "v4-x": 25.0}
_ALPHA = 0.3
# dev-seed prior: mean relative expected-loss reduction vs the v4-rt incumbent
# (N=46, p in {.5,.55,.6}, dev seeds 0-19 run directly (not the 10-seed v4_dev CSV), both move models; V4-3)
_GAIN = {"lr1-split": 0.0, "v4-rt": 0.0, "lr1": 0.0, "v4-rt-c3": 0.0001, "v4-rt-w1": 0.0, "v4-x": 0.011}


def reset_cost_model():
    """The run-time estimates are a process-global EWMA (choices therefore depend
    on the process history and machine load -- audit); reset to the priors."""
    _COST.update({"lr1-split": 8.0, "v4-rt": 5.0, "lr1": 8.0, "v4-rt-c3": 5.0, "v4-rt-w1": 5.0, "v4-x": 25.0})


def _predict(name, atoms):
    return _COST.get(name, 50.0) * atoms / 1000.0 * 1e-3


def _learn(name, atoms, dt):
    obs = dt * 1e3 / max(atoms, 1) * 1000.0
    _COST[name] = (1 - _ALPHA) * _COST.get(name, obs) + _ALPHA * obs


def plan_anytime(occ, target, cfg, budget_s=0.010, first="v4-rt",
                 order=("v4-rt", "v4-x", "lr1-split", "v4-rt-c3", "v4-rt-w1"), voc=True, priors=None):
    """priors: {candidate: relative gain} (e.g. from calibrate.calibrate_priors
    for the machine's profile); default = the spec-model dev priors _GAIN."""
    gain = _GAIN if priors is None else priors
    t_start = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=np.bool_)
    target = np.ascontiguousarray(target, dtype=np.bool_)
    atoms = int(occ.sum())
    seq = [first] + [c for c in order if c != first]
    best = None          # (key, plan, score, name)
    log = []
    n_illegal = 0
    for k, name in enumerate(seq):
        elapsed = time.perf_counter() - t_start
        if k > 0:
            pred = _predict(name, atoms)
            if elapsed + pred > budget_s:
                log.append((name, "skipped(budget)", None, None))
                continue
            if voc and best is not None and best[2]["filled"] and \
                    gain.get(name, 0.0) * best[2]["expected_losses"] <= atoms * (1 - math.exp(-pred / cfg.tau_vacuum)):
                log.append((name, "skipped(voc)", None, None))
                continue
        t0 = time.perf_counter()
        try:
            p = CANDIDATES[name](occ, target, cfg)
        except Exception as e:                       # a failing candidate never kills the call
            log.append((name, f"error:{type(e).__name__}", None, None))
            continue
        dt = time.perf_counter() - t0
        _learn(name, atoms, dt)
        flat = _flatten(p.moves) if p.moves else None
        v = fast_validate(occ, p.moves, cfg, target, flat=flat)
        if not v["legal"]:
            n_illegal += 1
            log.append((name, "illegal:" + v["reason"], dt, None))
            continue
        s = fast_score(occ, p.moves, target, cfg, flat=flat)
        key = (0 if s["filled"] else 1, s["expected_losses"])
        log.append((name, "ok", dt, s["expected_losses"]))
        if best is None or key < best[0]:
            best = (key, p, s, name)
    t_tot = time.perf_counter() - t_start
    if best is None:
        raise RuntimeError("anytime: no candidate produced a legal plan")
    _, p, s, name = best
    out = Plan(list(p.moves), "v4-any", dict(p.info))
    out.info.update(chosen=name, candidates=log, n_illegal=n_illegal, budget_s=budget_s,
                    plan_time_s=t_tot, overshoot_s=max(0.0, t_tot - budget_s),
                    exp_losses=s["expected_losses"],
                    exp_losses_plan=s["expected_losses"] + atoms * (1 - math.exp(-t_tot / cfg.tau_vacuum)),
                    complete=s["filled"])
    return out


# --------------------------------------------------------------- registry
@register("v4-rt")
def _reg_rt(occ, target, cfg):
    return rt_core.plan_rt(occ, target, cfg)


@register("v4-x")
def _reg_x(occ, target, cfg):
    return _v4x(occ, target, cfg)


def _mk(b, voc):
    def f(occ, target, cfg):
        return plan_anytime(occ, target, cfg, budget_s=b * 1e-3, voc=voc)
    f.__doc__ = f"v4 anytime planner, {b} ms budget, voc={voc}"
    return f


for _b in (5, 10, 20, 50, 200):
    register(f"v4-any{_b}")(_mk(_b, True))
    register(f"v4-any{_b}-novoc")(_mk(_b, False))
