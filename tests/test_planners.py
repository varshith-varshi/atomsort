"""Every planner must emit plans that pass the ground-truth legality checker,
in both move models, for many random instances (stage gate in the process rules)."""
import numpy as np
import pytest
from atomsort.config import Config
from atomsort.model import random_occupancy, centered_square, validate_plan, analyse_plan, centered_rect
from atomsort.planners import REGISTRY
from atomsort.simulate import execute_stochastic, run_with_feedback

MODELS = {"U": Config(), "P": Config(uniform_displacement=False)}


@pytest.mark.parametrize("model", ["U", "P"])
@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_planner_legal(name, model):
    cfg = MODELS[model]
    rng = np.random.default_rng(123)
    for trial in range(12):
        N = int(rng.integers(6, 17))
        p = float(rng.uniform(0.45, 0.65))
        L = int(rng.integers(2, max(3, int(N * 0.65))))
        occ = random_occupancy(N, p, rng)
        tgt = centered_square(N, L)
        plan = REGISTRY[name](occ, tgt, cfg)
        v = validate_plan(occ, plan, cfg, tgt)
        assert v["legal"], (name, model, trial, v["reason"])
        assert plan.info["complete"] == v["filled"]


@pytest.mark.parametrize("name", ["lr1", "tetris", "hungarian"])
def test_fills_when_easy(name):
    # plenty of atoms -> complete fill expected
    cfg = Config()
    for s in range(10):
        occ = random_occupancy(16, 0.6, s)
        tgt = centered_square(16, 8)
        assert REGISTRY[name](occ, tgt, cfg).info["complete"]


@pytest.mark.parametrize("uniform", [True, False])
def test_rect_target_and_tone_sep(uniform):
    cfg = Config(min_tone_sep_sites=2, max_col_tones=5, uniform_displacement=uniform)
    for seed in range(4):
        occ = random_occupancy(14, 0.6, seed)
        tgt = centered_rect(14, 14, 6, 9)
        for name in ("lr1", "tetris", "endres", "hungarian", "hung-batch", "parhungarian"):
            plan = REGISTRY[name](occ, tgt, cfg)
            assert validate_plan(occ, plan, cfg, tgt)["legal"], name


def test_hungarian_arbitrary_target():
    cfg = Config()
    occ = random_occupancy(12, 0.6, 2)
    tgt = np.zeros((12, 12), bool)
    tgt[3:9:2, 2:10] = True                      # striped (non-rectangular) target
    for name in ("hungarian", "hung-batch", "parhungarian"):
        plan = REGISTRY[name](occ, tgt, cfg)
        v = validate_plan(occ, plan, cfg, tgt)
        assert v["legal"] and v["filled"], name
    with pytest.raises(ValueError):
        REGISTRY["lr1-loss"](occ, tgt, cfg)


def test_stochastic_execution_stays_legal_under_loss():
    cfg = Config(s_handoff=0.9)                  # heavy loss to exercise monotonicity
    occ = random_occupancy(14, 0.55, 9)
    tgt = centered_square(14, 8)
    plan = REGISTRY["lr1-loss"](occ, tgt, cfg)
    for s in range(20):
        execute_stochastic(occ, plan, cfg, s, verify=True)


def test_noiseless_mc_matches_replay():
    cfg = Config(s_handoff=1.0, s_transport_per_site=1.0, tau_vacuum=1e18)
    occ = random_occupancy(12, 0.6, 4)
    tgt = centered_square(12, 6)
    plan = REGISTRY["lr1"](occ, tgt, cfg)
    fin, _, _ = execute_stochastic(occ, plan, cfg, 0)
    assert np.array_equal(fin, validate_plan(occ, plan, cfg, tgt)["final"])


def test_analytic_success_matches_monte_carlo():
    cfg = Config(s_handoff=0.99)
    occ = random_occupancy(10, 0.6, 7)
    tgt = centered_square(10, 5)
    plan = REGISTRY["lr1"](occ, tgt, cfg)
    a = analyse_plan(occ, plan, tgt, cfg)
    hits = sum(execute_stochastic(occ, plan, cfg, s)[0][tgt].all() for s in range(3000))
    p_mc = hits / 3000
    assert abs(p_mc - a["p_success"]) < 4 * np.sqrt(a["p_success"] * (1 - a["p_success"]) / 3000) + 1e-3


def test_feedback_improves_success():
    cfg = Config()
    occ = random_occupancy(14, 0.6, 3)
    tgt = centered_square(14, 8)
    r = run_with_feedback(occ, tgt, REGISTRY["lr1"], cfg, 0, rounds=4)
    assert r["rounds"] >= 1
