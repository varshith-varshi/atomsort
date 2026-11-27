"""Regression: the frozen v4 headline path reproduces its numbers exactly (first 3 old held-out seeds per cell)."""
import json, os
import numpy as np
import pytest

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4 import anytime  # noqa: F401
from atomsort.model import random_occupancy, centered_square, side_for_ratio
from atomsort.model.v2_eval import v2_analyse, v2_validate

ROWS = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "v4_headline_seeds.json")))["rows"]


@pytest.mark.parametrize("row", ROWS, ids=lambda r: f"{r['planner']}-{r['model']}-{r['p']}-{r['seed']}")
def test_headline_instance_reproduces(row):
    N, ratio = 46, 0.6
    rng = np.random.default_rng([row["seed"], N, int(row["p"] * 1000), int(ratio * 1000)])
    occ, tgt = random_occupancy(N, row["p"], rng), centered_square(N, side_for_ratio(N, ratio))
    cfg = V2Config(uniform_displacement=(row["model"] == "U"))
    plan = get_planner(row["planner"])(occ, tgt, cfg)
    assert v2_validate(occ, plan.moves, cfg, tgt)["legal"]
    a = v2_analyse(occ, plan.moves, tgt, cfg)
    assert len(plan.moves) == row["n_moves"]
    assert a["expected_losses"] == pytest.approx(row["exp_losses"], abs=1e-9)
    assert a["sort_time"] * 1e3 == pytest.approx(row["sort_time_ms"], abs=1e-9)
