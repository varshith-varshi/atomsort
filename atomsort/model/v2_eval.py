"""
Validation, exact analysis and Monte Carlo execution for v2 plans, which may
mix v1 ``Move`` objects (AOD rectangles) and X1 ``PathMove`` objects.
v1 code is reused unchanged for v1 moves.
"""
from __future__ import annotations
import math
import numpy as np

from .legality import check_move, apply_move
from .timing import move_time
from .v2_moves import PathMove, check_path_move, apply_path_move
from .gap import GapMove, check_gap_move, apply_gap_move


def v2_check(occ, mv, cfg):
    if isinstance(mv, GapMove):
        return check_gap_move(occ, mv, cfg)
    return check_path_move(occ, mv, cfg) if isinstance(mv, PathMove) else check_move(occ, mv, cfg)


def v2_apply(occ, mv, cfg, ids=None):
    if isinstance(mv, GapMove):
        return apply_gap_move(occ, mv, ids)
    if isinstance(mv, PathMove):
        return apply_path_move(occ, mv, ids)
    return apply_move(occ, mv, cfg, check=False, ids=ids)


def v2_move_time(mv, cfg):
    if isinstance(mv, GapMove):
        return cfg.t_pick + cfg.t_drop + sum(2 * math.sqrt(d * cfg.spacing / cfg.a_max) for d in mv.seg_dists())
    if isinstance(mv, PathMove):
        return cfg.t_pick + cfg.t_drop + sum(2 * math.sqrt(d * cfg.spacing / cfg.a_max) for d in mv.seg_lengths)
    return move_time(mv, cfg)


def v2_validate(occ, moves, cfg, target=None):
    cur = occ.copy()
    for k, mv in enumerate(moves):
        ok, why = v2_check(cur, mv, cfg)
        if not ok:
            return dict(legal=False, first_illegal=k, reason=why, final=cur, filled=None)
        cur = v2_apply(cur, mv, cfg)
    return dict(legal=True, first_illegal=None, reason="ok", final=cur,
                filled=None if target is None else bool(cur[target].all()))


def v2_analyse(occ, moves, target, cfg):
    """Exact analysis (same definitions as v1 loss.analyse_plan)."""
    ids = np.full(occ.shape, -1, int)
    ids[occ] = np.arange(int(occ.sum()))
    n = int(occ.sum())
    logs = np.zeros(n); nmv = np.zeros(n, int); dist = np.zeros(n)
    cur = occ.copy()
    T = 0.0
    for mv in moves:
        if isinstance(mv, PathMove):
            a = ids[mv.r, mv.c]
            if a >= 0:
                logs[a] += 2 * math.log(cfg.s_handoff) + mv.length * math.log(cfg.s_transport_per_site) \
                    + (len(mv.segs) - 1) * math.log(cfg.s_corner)
                nmv[a] += 1; dist[a] += mv.length
        else:
            who = ids[np.ix_(mv.rows, mv.cols)]
            dd = mv.tweezer_dists()
            sel = who >= 0
            logs[who[sel]] += 2 * math.log(cfg.s_handoff) + dd[sel] * math.log(cfg.s_transport_per_site)
            nmv[who[sel]] += 1; dist[who[sel]] += dd[sel]
        T += v2_move_time(mv, cfg)
        cur, ids = v2_apply(cur, mv, cfg, ids)
    logs -= T / cfg.tau_vacuum
    S = np.exp(logs)
    filled = bool(cur[target].all())
    tid = ids[target]; tid = tid[tid >= 0]
    return dict(filled=filled, n_moves=len(moves), sort_time=T, n_handoffs=int(nmv.sum()),
                target_handoffs=int(nmv[tid].sum()), atom_distance=float(dist.sum()),
                expected_losses=float((1 - S).sum()), p_success=float(np.exp(logs[tid].sum())) if filled else 0.0,
                unfilled=int((target & ~cur).sum()), final=cur)


def v2_execute_stochastic(occ, moves, cfg, rng=None):
    rng = np.random.default_rng(rng)
    cur = occ.copy()
    T = 0.0
    for mv in moves:
        if isinstance(mv, PathMove):
            if cur[mv.r, mv.c]:
                p = cfg.s_handoff ** 2 * cfg.s_transport_per_site ** mv.length * cfg.s_corner ** (len(mv.segs) - 1)
                if rng.random() < p:
                    cur = apply_path_move(cur, mv)
                else:
                    cur[mv.r, mv.c] = False
        else:
            R = np.asarray(mv.rows); C = np.asarray(mv.cols)
            sub = cur[np.ix_(R, C)]
            if sub.any():
                p = cfg.s_handoff ** 2 * cfg.s_transport_per_site ** mv.tweezer_dists()
                surv = rng.random(sub.shape) < p
                cur[np.ix_(R, C)] = sub & surv
                if (sub & surv).any():
                    cur = apply_gap_move(cur, mv) if isinstance(mv, GapMove) else apply_move(cur, mv, cfg, check=False)
        t = v2_move_time(mv, cfg)
        T += t
        cur &= rng.random(cur.shape) < math.exp(-t / cfg.tau_vacuum)
    return cur, T


def v2_run_with_feedback(occ0, target, planner, cfg, rng=None, rounds=3):
    import time
    rng = np.random.default_rng(rng)
    cur = occ0.copy()
    sort_t = cyc = 0.0
    plan_ts = []
    for k in range(1, rounds + 1):
        if cur[target].all():
            return dict(success=True, rounds=k - 1, sort_time=sort_t, cycle_time=cyc, plan_times=plan_ts)
        if cur.sum() < target.sum():
            break
        t0 = time.perf_counter()
        plan = planner(cur, target, cfg)
        dt = time.perf_counter() - t0
        plan_ts.append(dt)
        moves = plan.moves if hasattr(plan, "moves") else plan
        cur, T = v2_execute_stochastic(cur, moves, cfg, rng)
        sort_t += T
        cyc += dt + T + cfg.t_image
        cur &= rng.random(cur.shape) < math.exp(-cfg.t_image / cfg.tau_vacuum)
    return dict(success=bool(cur[target].all()), rounds=rounds, sort_time=sort_t, cycle_time=cyc, plan_times=plan_ts)
