"""The numba fast path must produce exactly the same plans as the numpy reference."""
import numpy as np
import pytest
from atomsort.config import Config
from atomsort.model import random_occupancy, centered_square, validate_plan
from atomsort.planners import REGISTRY, lines

pytest.importorskip("numba")


@pytest.mark.parametrize("uniform", [True, False])
@pytest.mark.parametrize("name", ["lr1-loss", "lr1-contig", "tetris", "endres", "lr1-single"])
def test_fast_equals_reference(name, uniform):
    cfg = Config(uniform_displacement=uniform)
    for s in range(6):
        N = 8 + 5 * s
        occ = random_occupancy(N, 0.55, s)
        tgt = centered_square(N, int(0.6 * N))
        lines.USE_FAST = True
        a = REGISTRY[name](occ, tgt, cfg)
        lines.USE_FAST = False
        b = REGISTRY[name](occ, tgt, cfg)
        lines.USE_FAST = True
        assert [(m.rows, m.cols, m.dr, m.dc) for m in a.moves] == [(m.rows, m.cols, m.dr, m.dc) for m in b.moves]
        assert validate_plan(occ, a, cfg, tgt)["legal"]
