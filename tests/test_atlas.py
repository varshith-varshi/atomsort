"""ATLAS reference planner: legal, complete plans in both move models; rectangular targets only."""
import numpy as np
import pytest
from atomsort.config_v2 import V2Config
from atomsort.planners.atlas import plan_atlas
from atomsort.model.v2_eval import v2_validate
from atomsort.model import random_occupancy, centered_square


def instance(p, seed, N, ratio):
    return random_occupancy(N, p, np.random.default_rng([seed, N, int(p * 1000)])), centered_square(N, int(round(N * ratio)))


@pytest.mark.parametrize("model", ["U", "P"])
@pytest.mark.parametrize("par", [False, True])
def test_atlas_legal_complete(model, par):
    cfg = V2Config(uniform_displacement=(model == "U"))
    for seed in range(6):
        for p in (0.5, 0.6):
            occ, tgt = instance(p, 900 + seed, 32, 0.6)
            pl = plan_atlas(occ, tgt, cfg, parallel=par)
            v = v2_validate(occ, pl.moves, cfg, tgt)
            assert v["legal"], v["reason"]
            assert v["filled"] == pl.info["complete"]
            if occ.sum() >= tgt.sum() * 1.3:
                assert pl.info["complete"]


def test_atlas_rect_only():
    occ, tgt = instance(0.5, 1, 20, 0.6)
    tgt = tgt.copy(); tgt[tgt.nonzero()[0][0], tgt.nonzero()[1][0]] = False
    with pytest.raises(ValueError):
        plan_atlas(occ, tgt, V2Config())
