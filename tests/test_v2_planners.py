"""v2 planners: legal in the right hardware model; v2 analysis == v1 analysis on v1 plans."""
import math
import numpy as np
import pytest
from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square, analyse_plan
from atomsort.model.v2_eval import v2_validate, v2_analyse, v2_execute_stochastic
from atomsort.planners import REGISTRY
from atomsort.planners import v2_paths, v2_hybrid  # noqa: F401

V2 = ["v2o-seg", "v2o-relay", "v2o-relay-b", "v2o-relay-w", "v2o-port", "v2o-port2", "v2o-colrelay", "v2o-lr1r", "tetris-rr", "v2x-path", "v2x-relay", "v2x-port"]


@pytest.mark.parametrize("uniform", [True, False])
@pytest.mark.parametrize("name", V2)
def test_v2_planner_legal(name, uniform):
    rng = np.random.default_rng(5)
    for trial in range(6):
        N = int(rng.integers(8, 17))
        occ = random_occupancy(N, float(rng.uniform(0.45, 0.65)), rng)
        tgt = centered_square(N, int(rng.integers(3, int(0.65 * N))))
        cfg = V2Config(uniform_displacement=uniform, allow_multisegment=name.startswith("v2x"))
        plan = REGISTRY[name](occ, tgt, cfg)
        v = v2_validate(occ, plan.moves, cfg, tgt)
        assert v["legal"], (name, trial, v["reason"])
        if occ.sum() >= tgt.sum() + 5:
            assert v["filled"], (name, trial)


def test_original_model_planners_emit_no_path_moves():
    from atomsort.model.v2_moves import PathMove
    occ = random_occupancy(14, 0.55, 1); tgt = centered_square(14, 8)
    for name in V2:
        if name.startswith("v2o") or name == "tetris-rr":
            plan = REGISTRY[name](occ, tgt, V2Config())
            assert not any(isinstance(m, PathMove) for m in plan.moves), name


def test_v2_analyse_equals_v1_on_v1_plans():
    cfg = V2Config()
    occ = random_occupancy(16, 0.55, 3); tgt = centered_square(16, 9)
    for name in ("lr1", "tetris", "hungarian"):
        p = REGISTRY[name](occ, tgt, cfg)
        a, b = analyse_plan(occ, p, tgt, cfg), v2_analyse(occ, p.moves, tgt, cfg)
        for k in ("sort_time", "expected_losses", "p_success", "n_handoffs", "atom_distance"):
            assert math.isclose(a[k], b[k], rel_tol=1e-9, abs_tol=1e-12), (name, k)


def test_v2_analytic_matches_mc_for_path_moves():
    cfg = V2Config(allow_multisegment=True, s_handoff=0.99)
    occ = random_occupancy(10, 0.6, 7); tgt = centered_square(10, 5)
    plan = REGISTRY["v2x-relay"](occ, tgt, cfg)
    a = v2_analyse(occ, plan.moves, tgt, cfg)
    hits = sum(v2_execute_stochastic(occ, plan.moves, cfg, s)[0][tgt].all() for s in range(3000))
    p = a["p_success"]
    assert abs(hits / 3000 - p) < 4 * math.sqrt(p * (1 - p) / 3000) + 1e-3
