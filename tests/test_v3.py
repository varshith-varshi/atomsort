"""v3 planners: legal and complete in the original model (both U and P)."""
import numpy as np
import pytest
from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square
from atomsort.model.v2_eval import v2_validate
from atomsort.model.v2_moves import PathMove
from atomsort.planners import REGISTRY
from atomsort.planners import v3_supply, v3_fast  # noqa: F401

V3 = ["v3-ressup", "v3-ressup3", "v3-fast", "v3", "v3-local", "v3-hyb", "v3-cell", "v3a", "tetris-rr3", "v3-c3"]


@pytest.mark.parametrize("uniform", [True, False])
@pytest.mark.parametrize("name", V3)
def test_v3_legal_complete(name, uniform):
    rng = np.random.default_rng(11)
    cfg = V2Config(uniform_displacement=uniform)
    for trial in range(6):
        N = int(rng.integers(10, 22))
        occ = random_occupancy(N, float(rng.uniform(0.5, 0.62)), rng)
        tgt = centered_square(N, int(0.6 * N))
        plan = REGISTRY[name](occ, tgt, cfg)
        v = v2_validate(occ, plan.moves, cfg, tgt)
        assert v["legal"], (name, trial, v["reason"])
        assert not any(isinstance(m, PathMove) for m in plan.moves)
        if occ.sum() >= tgt.sum() + 3:
            assert v["filled"], (name, trial)


def test_v3_near_full_grid():
    cfg = V2Config()
    occ = random_occupancy(30, 0.55, 3); tgt = centered_square(30, 18)
    cur = occ.copy(); cur[tgt] = True
    cur[tgt & (np.random.default_rng(0).random(tgt.shape) < 0.05)] = False
    for name in ("v3a", "tetris-rr3"):
        plan = REGISTRY[name](cur, tgt, cfg)
        v = v2_validate(cur, plan.moves, cfg, tgt)
        assert v["legal"] and v["filled"]
