"""
Monte Carlo executor.

``execute_stochastic`` applies a plan open-loop (the controller does not
see losses until the next image): for every move each carried atom
survives pick-up (s_h), transport (s_t ** d) and drop (s_h) independently;
afterwards every atom in the array survives the move duration with
exp(-t/tau).  A lost atom simply disappears.  Because legality is monotone
under atom removal (legality.py), the remaining moves stay legal; a move
whose atoms were all lost is still executed (it costs time) -- the
controller cannot know.

``run_with_feedback`` repeats   plan -> execute -> image   up to
(cycle time = sum of planning wall time + sorting time + imaging time), up to
``cfg.max_feedback_rounds`` times, stopping as soon as an image shows the
target filled.  Each image costs ``cfg.t_image`` (vacuum loss applies).
"""
from __future__ import annotations
import math
import time
import numpy as np

from ..config import Config, DEFAULT
from ..model.legality import apply_move, check_move
from ..model.timing import move_time


def _vacuum(cur, t, cfg, rng):
    if t <= 0:
        return cur
    keep = rng.random(cur.shape) < math.exp(-t / cfg.tau_vacuum)
    return cur & keep


def execute_stochastic(occ, plan, cfg: Config = DEFAULT, rng=None, time_model=None, verify=False):
    rng = np.random.default_rng(rng)
    moves = plan.moves if hasattr(plan, "moves") else plan
    cur = occ.copy()
    T = 0.0
    lost_handling = 0
    for mv in moves:
        R = np.asarray(mv.rows); C = np.asarray(mv.cols)
        sub = cur[np.ix_(R, C)]
        if sub.any():
            if verify:
                ok, why = check_move(cur, mv, cfg)
                assert ok, why
            d = mv.tweezer_dists()
            p = cfg.s_handoff ** 2 * cfg.s_transport_per_site ** d
            survive = rng.random(sub.shape) < p
            lost_handling += int((sub & ~survive).sum())
            cur[np.ix_(R, C)] = sub & survive
            if (sub & survive).any():
                cur = apply_move(cur, mv, cfg, check=False)
            else:
                cur[np.ix_(R, C)] = False
        t = move_time(mv, cfg, time_model)
        T += t
        cur = _vacuum(cur, t, cfg, rng)
    return cur, T, lost_handling


def run_with_feedback(occ0, target, planner, cfg: Config = DEFAULT, rng=None, rounds=None, time_model=None):
    """Returns dict(success, rounds, sort_time, cycle_time, plan_time, atoms_left)."""
    rng = np.random.default_rng(rng)
    rounds = rounds or cfg.max_feedback_rounds
    cur = occ0.copy()
    sort_t = cyc_t = plan_t = 0.0
    plan_ts = []
    for k in range(1, rounds + 1):
        if cur[target].all():
            return dict(success=True, rounds=k - 1, sort_time=sort_t, cycle_time=cyc_t,
                        plan_time=plan_t, plan_times=plan_ts, atoms_left=int(cur.sum()))
        if cur.sum() < target.sum():
            break
        t0 = time.perf_counter()
        plan = planner(cur, target, cfg)
        dt = time.perf_counter() - t0
        plan_t += dt
        plan_ts.append(dt)
        cur, T, _ = execute_stochastic(cur, plan, cfg, rng, time_model)
        sort_t += T
        cyc_t += dt + T + cfg.t_image          # cycle = planning + moves + image
        cur = _vacuum(cur, cfg.t_image, cfg, rng)
    ok = bool(cur[target].all())
    return dict(success=ok, rounds=rounds, sort_time=sort_t, cycle_time=cyc_t,
                plan_time=plan_t, plan_times=plan_ts, atoms_left=int(cur.sum()))
