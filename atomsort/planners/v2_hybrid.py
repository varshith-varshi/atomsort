"""
v2 hybrids (ORIGINAL move model unless stated).

* ``v2o-port``   (idea O4): plan with lr1 and with the path-domino relay
  (v2o-relay-b) and keep the plan with the lower analytic EXPECTED LOSS
  (handoffs + transport + vacuum, all atoms) -- the v2 primary metric.
* ``v2o-lr1r``   (idea O1): lr1, but its repair stage and its feedback-round
  plans use the farthest-first path-domino relay instead of Hungarian+domino.
* ``v2x-port``   (EXTENDED X1): same as v2o-port with the X1 relay as candidate.
"""
from __future__ import annotations
import math
import time
import numpy as np

from ..model.move import Plan
from ..model.v2_eval import v2_analyse
from .base import register, REGISTRY
from . import planners as v1p            # noqa: F401  (ensures v1 planners are registered)
from . import lines
from .singles import reorder_batch
from .v2_paths import route_relay


def _exp_loss(occ, plan, target, cfg):
    a = v2_analyse(occ, plan.moves, target, cfg)
    return (a["filled"], -a["expected_losses"])


def _pick(occ, target, cfg, names, label):
    t0 = time.perf_counter()
    best, bkey = None, None
    for n in names:
        p = REGISTRY[n](occ, target, cfg)
        key = _exp_loss(occ, p, target, cfg)
        if bkey is None or key > bkey:
            best, bkey = p, key
    best.info["chosen"] = best.planner
    best.planner = label
    best.info["plan_time_s"] = time.perf_counter() - t0
    return best


@register("v2o-port")
def plan_v2o_port(occ, target, cfg):
    return _pick(occ, target, cfg, ("lr1", "v2o-relay-b"), "v2o-port")


@register("v2x-port")
def plan_v2x_port(occ, target, cfg):
    if not getattr(cfg, "allow_multisegment", False):
        raise ValueError("extended model X1 required")
    return _pick(occ, target, cfg, ("lr1", "v2x-relay"), "v2x-port")


@register("v2o-lr1r")
def plan_v2o_lr1r(occ, target, cfg):
    """lr1 two-phase (many holes) / relay (few holes), relay-based repair."""
    t0 = time.perf_counter()
    n_holes = int((target & ~occ).sum())
    if n_holes <= 120:
        plan = REGISTRY["v2o-relay-b"](occ, target, cfg)
        plan.planner = "v2o-lr1r"
        plan.info["plan_time_s"] = time.perf_counter() - t0
        return plan
    p = lines.assign_balanced_rows(occ, (lambda b: b)(v1p._box(target)), "loss")
    box = v1p._box(target)
    mv, cur = lines.execute_line_phase(occ, p, cfg, axis=0, multi=True, tag="rows")
    moves = list(mv)
    Dv = lines.assign_columns(cur, box, w_move=2.0)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    if not cur[target].all():
        singles, cur2, _ = route_relay(cur, target, cfg, "segments")
        rep, cur = reorder_batch(cur, singles, cfg, tag="relay-repair")
        moves += rep
    plan = Plan(moves, "v2o-lr1r", dict(complete=bool(cur[target].all())))
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


@register("v2o-colrelay")
def plan_v2o_colrelay(occ, target, cfg):
    """Hybrid H (ORIGINAL model): relays deliver atoms only to target holes in
    columns whose total supply is below H (one round of farthest-first relays per
    Dijkstra pass, until no column has a deficit); then v1's parallel column
    phase compacts every target column; relay repair for leftovers.
    Replaces lr1's row phase (the main source of double moves)."""
    from .v2_paths import route_relay
    t0 = time.perf_counter()
    box = v1p._box(target)
    r0, r1, c0, c1 = box
    H = r1 - r0
    band = np.zeros(occ.shape[1], bool); band[c0:c1] = True

    def deficit_cols(cur):
        cnt = cur.sum(0)
        return band & (cnt < H)

    def hole_filter(cur):
        m = np.zeros(cur.shape, bool)
        m[:, deficit_cols(cur)] = True
        return m

    def spare_filter(cur):
        cnt = cur.sum(0)
        ok = (~band) | (cnt > H)
        return np.broadcast_to(ok[None, :], cur.shape)

    singles, cur, n = route_relay(occ, target, cfg, "segments", hole_filter=hole_filter, spare_filter=spare_filter)
    moves, cur = reorder_batch(occ, singles, cfg, tag="col-supply")
    Dv = lines.assign_columns(cur, box, w_move=2.0)
    mv, cur = lines.execute_line_phase(cur, Dv, cfg, axis=1, multi=True, tag="cols")
    moves += mv
    if not cur[target].all():
        rest, cur2, _ = route_relay(cur, target, cfg, "segments")
        rep, cur = reorder_batch(cur, rest, cfg, tag="relay-repair")
        moves += rep
    plan = Plan(moves, "v2o-colrelay", dict(n_supply_relays=n, complete=bool(cur[target].all())))
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan


@register("v2o-port2")
def plan_v2o_port2(occ, target, cfg):
    """FINAL v2 configuration (original model), fixed on development seeds
    (DECISION_LOG V2-11): lowest analytic expected loss among lr1, the
    column-supply hybrid and the pure relay."""
    return _pick(occ, target, cfg, ("lr1", "v2o-colrelay", "v2o-relay-b"), "v2o-port2")


@register("tetris-rr")
def plan_tetris_rr(occ, target, cfg):
    """REFERENCE (not ours): Tetris-style baseline given the same v2 relay repair
    that helped our fill success (fairness rule: re-apply techniques to baselines).
    Many holes: Tetris two-phase + relay repair; <= 120 holes: relay plan."""
    from .v2_paths import route_relay
    t0 = time.perf_counter()
    if int((target & ~occ).sum()) <= 120:
        plan = REGISTRY["v2o-relay-b"](occ, target, cfg)
        plan.planner = "tetris-rr"
        plan.info["plan_time_s"] = time.perf_counter() - t0
        return plan
    base = REGISTRY["tetris"](occ, target, cfg)
    from ..model.v2_eval import v2_validate
    cur = v2_validate(occ, base.moves, cfg)["final"]
    moves = list(base.moves)
    if not cur[target].all():
        singles, _, _ = route_relay(cur, target, cfg, "segments")
        rep, cur = reorder_batch(cur, singles, cfg, tag="relay-repair")
        moves += rep
    plan = Plan(moves, "tetris-rr", dict(complete=bool(cur[target].all())))
    plan.info["plan_time_s"] = time.perf_counter() - t0
    return plan
