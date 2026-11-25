"""Planner implementations (thin compositions of lines.py / singles.py / shuttle.py)."""
from __future__ import annotations
import time
import numpy as np

from ..config import Config, DEFAULT
from ..model.move import Plan
from ..model.target import target_bbox
from ..model.loss import analyse_plan  # noqa: F401
from ..model.fastscore import score_plan
from .base import register
from . import lines
from .singles import hungarian_singles, group_consecutive, reorder_batch
from .shuttle import shuttle_rows, dest_from_D


def _box(target):
    r0, r1, c0, c1, is_rect = target_bbox(target)
    if not is_rect:
        raise ValueError("two-phase planners need a rectangular target; use hungarian / hung-batch")
    return (r0, r1, c0, c1)


def _finish(plan, occ, target, cur, t0):
    plan.info["complete"] = bool(np.all(cur[target]))
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


def _two_phase(occ, target, cfg, row_assign, multi, repair, name, col_w=2.0):
    t0 = time.perf_counter()
    box = _box(target)
    plan = Plan(planner=name)
    D = row_assign(occ, box)
    mv, cur = lines.execute_line_phase(occ, D, cfg, axis=0, multi=multi, tag="rows")
    plan.extend(mv)
    plan.info["n_row_moves"] = len(mv)
    Dv = lines.assign_columns(cur, box, w_move=col_w)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=multi, tag="cols")
    plan.extend(mv)
    plan.info["n_col_moves"] = len(mv)
    if repair and not np.all(cur[target]):
        singles, _ = hungarian_singles(cur, target, cfg)
        mv, cur = reorder_batch(cur, singles, cfg, tag="repair")
        plan.extend(mv)
        plan.info["n_repair_moves"] = len(mv)
    return _finish(plan, occ, target, cur, t0)


# ----------------------------- baselines ---------------------------------
@register("endres")
def plan_endres(occ, target, cfg: Config = DEFAULT):
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_centered_rows(o, b),
                      multi=False, repair=False, name="endres", col_w=0.0)


@register("tetris")
def plan_tetris(occ, target, cfg: Config = DEFAULT):
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_balanced_rows(o, b, "tetris"),
                      multi=False, repair=False, name="tetris", col_w=0.0)


@register("tetris-repair")
def plan_tetris_repair(occ, target, cfg: Config = DEFAULT):
    """Tetris-style baseline + our batched-Hungarian repair (separates the repair
    gain from the assignment / batching gains; audit suggestion)."""
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_balanced_rows(o, b, "tetris"),
                      multi=False, repair=True, name="tetris-repair", col_w=0.0)


@register("hungarian")
def plan_hungarian(occ, target, cfg: Config = DEFAULT):
    t0 = time.perf_counter()
    singles, cur = hungarian_singles(occ, target, cfg)
    return _finish(Plan(singles, "hungarian"), occ, target, cur, t0)


@register("parhungarian")
def plan_parhungarian(occ, target, cfg: Config = DEFAULT):
    t0 = time.perf_counter()
    singles, _ = hungarian_singles(occ, target, cfg)
    mv, cur = group_consecutive(occ, singles, cfg)
    return _finish(Plan(mv, "parhungarian"), occ, target, cur, t0)


@register("shuttle")
def plan_shuttle(occ, target, cfg: Config = DEFAULT):
    if cfg.min_tone_sep_sites > 1 or cfg.max_col_tones is not None or cfg.max_row_tones is not None:
        raise ValueError("shuttle baseline needs every AOD tone (contiguous, unit-spaced tones)")
    t0 = time.perf_counter()
    box = _box(target)
    plan = Plan(planner="shuttle")
    D = lines.assign_balanced_rows(occ, box, "tetris")
    mv, cur = shuttle_rows(occ, dest_from_D(occ, D), cfg, "rows")
    plan.extend(mv)
    Dv = lines.assign_columns(cur, box, w_move=0.0)
    mvT, curT = shuttle_rows(cur.T, dest_from_D(cur.T, Dv.T), cfg, "cols")
    from ..model.move import Move
    plan.extend([Move(m.cols, m.rows, m.dc, m.dr, m.tag) for m in mvT])
    return _finish(plan, occ, target, curT.T, t0)


# ----------------------------- ours --------------------------------------
@register("lr1-loss")
def plan_lr1_loss(occ, target, cfg: Config = DEFAULT):
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_balanced_rows(o, b, "loss"),
                      multi=True, repair=True, name="lr1-loss")


@register("lr1-res")
def plan_lr1_res(occ, target, cfg: Config = DEFAULT):
    """variant D: reservoir rows supply the target columns first (target rows are
    touched in the row phase only if a deficit remains) -> fewer double moves."""
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_balanced_rows(o, b, "loss", reservoir_first=True),
                      multi=True, repair=True, name="lr1-res")


@register("lr1-min")
def plan_lr1_min(occ, target, cfg: Config = DEFAULT):
    """variant E: minimal-move column balancing (only real deficits, one pick-up
    per transferred atom) + rank-1 batched line phases + repair."""
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_min_rows(o, b),
                      multi=True, repair=True, name="lr1-min")


@register("lr1-contig")
def plan_lr1_contig(occ, target, cfg: Config = DEFAULT):
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_balanced_rows(o, b, "contig"),
                      multi=True, repair=True, name="lr1-contig")


@register("hung-batch")
def plan_hung_batch(occ, target, cfg: Config = DEFAULT):
    t0 = time.perf_counter()
    singles, _ = hungarian_singles(occ, target, cfg)
    mv, cur = reorder_batch(occ, singles, cfg)
    return _finish(Plan(mv, "hung-batch"), occ, target, cur, t0)


# ablations of our method (used in RESULTS.md)
@register("lr1-norepair")
def plan_lr1_norepair(occ, target, cfg: Config = DEFAULT):
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_balanced_rows(o, b, "loss"),
                      multi=True, repair=False, name="lr1-norepair")


@register("lr1-single")
def plan_lr1_single(occ, target, cfg: Config = DEFAULT):
    """Our assignment + repair but one line per move (isolates the rank-1 batching gain)."""
    return _two_phase(occ, target, cfg, lambda o, b: lines.assign_balanced_rows(o, b, "loss"),
                      multi=False, repair=True, name="lr1-single")


LR1_PORTFOLIO = ("lr1-loss", "hung-batch")      # candidates when few holes remain
HUNG_BATCH_MAX_HOLES = 120


@register("lr1")
def plan_lr1(occ, target, cfg: Config = DEFAULT, portfolio=LR1_PORTFOLIO):
    """Our method (final configuration, fixed on development seeds, DECISION_LOG I-15).

    * many holes (first rearrangement round): the loss-aware two-phase planner
      lr1-loss alone -- it is the fastest of our variants to plan and to execute,
      and the contiguous variant gave no loss gain on development data;
    * few holes (<= HUNG_BATCH_MAX_HOLES, i.e. feedback rounds): run the
      candidates and keep the plan with the highest analytic success probability
      (prices vacuum loss of the sorting time and handling loss in one number;
      ties -> shorter time).  Batched Hungarian usually wins here because a
      nearly full target needs only short domino chains.
    """
    from .base import REGISTRY
    t0 = time.perf_counter()
    n_holes = int((target & ~occ).sum())
    if n_holes > HUNG_BATCH_MAX_HOLES:
        best = REGISTRY["lr1-loss"](occ, target, cfg)
        best.info["chosen"] = "lr1-loss"
    else:
        best, bkey = None, None
        for name in portfolio:
            p = REGISTRY[name](occ, target, cfg)
            a = score_plan(occ, p, target, cfg)
            key = (a["filled"], a["log_p_success"], -a["sort_time"])
            if bkey is None or key > bkey:
                best, bkey = p, key
        best.info["chosen"] = best.planner
    best.planner = "lr1"
    best.info["plan_time_s"] = time.perf_counter() - t0
    return best


@register("lr1-portfolio3")
def plan_lr1_p3(occ, target, cfg: Config = DEFAULT):
    """Earlier (development) configuration: always try lr1-loss, lr1-contig and,
    for <= 120 holes, hung-batch.  Kept as an ablation (slower planning)."""
    from .base import REGISTRY
    t0 = time.perf_counter()
    n_holes = int((target & ~occ).sum())
    names = ["lr1-loss", "lr1-contig"] + (["hung-batch"] if n_holes <= HUNG_BATCH_MAX_HOLES else [])
    best, bkey = None, None
    for name in names:
        p = REGISTRY[name](occ, target, cfg)
        a = score_plan(occ, p, target, cfg)
        key = (a["filled"], a["log_p_success"], -a["sort_time"])
        if bkey is None or key > bkey:
            best, bkey = p, key
    best.info["chosen"] = best.planner
    best.planner = "lr1-portfolio3"
    best.info["plan_time_s"] = time.perf_counter() - t0
    return best

