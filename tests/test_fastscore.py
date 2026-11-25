import math
import numpy as np
from atomsort.config import Config
from atomsort.model import random_occupancy, centered_square, analyse_plan
from atomsort.model.fastscore import score_plan
from atomsort.planners import REGISTRY


def test_fastscore_matches_analyse_plan():
    for uni in (True, False):
        cfg = Config(uniform_displacement=uni)
        for s in range(5):
            occ = random_occupancy(14 + 3 * s, 0.55, s)
            tgt = centered_square(occ.shape[0], int(0.6 * occ.shape[0]))
            for name in ("lr1-loss", "hungarian", "shuttle"):
                p = REGISTRY[name](occ, tgt, cfg)
                a = analyse_plan(occ, p, tgt, cfg)
                b = score_plan(occ, p, tgt, cfg)
                assert a["filled"] == b["filled"]
                assert math.isclose(a["sort_time"], b["sort_time"], rel_tol=1e-9)
                assert a["target_handoffs"] == b["target_handoffs"] and a["n_handoffs"] == b["handoffs"]
                assert math.isclose(a["p_success"], b["p_success"], rel_tol=1e-6, abs_tol=1e-300)
