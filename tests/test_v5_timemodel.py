"""T1 time-model evaluation: exact at spec, correct kinematics, monotone."""
import math
import numpy as np
import pytest

from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square
from atomsort.model.v2_eval import v2_analyse
from atomsort.planners import REGISTRY
from atomsort.v4 import anytime  # noqa: F401  (registers v4-*)
from atomsort.v5.timemodel import TimeProfile, digest, evaluate


@pytest.mark.parametrize("model", ["U", "P"])
@pytest.mark.parametrize("name", ["tetris", "v4-rt", "hungarian", "lr1"])
def test_spec_profile_reproduces_v2_analyse(model, name):
    occ = random_occupancy(20, 0.55, np.random.default_rng(3))
    tgt = centered_square(20, 12)
    cfg = V2Config(uniform_displacement=(model == "U"))
    plan = REGISTRY[name](occ, tgt, cfg)
    ref = v2_analyse(occ, plan.moves, tgt, cfg)
    dg = digest(occ, plan.moves, tgt, cfg)
    ev = evaluate(dg, TimeProfile.spec())
    assert ev["sort_time_ms"] == ref["sort_time"] * 1e3
    assert ev["exp_losses"] == pytest.approx(ref["expected_losses"], rel=0, abs=1e-12)
    assert dg.n_handoffs == ref["n_handoffs"] and dg.filled == ref["filled"]


def test_kinematics():
    sp = 4e-6
    bb = TimeProfile(a_max=6400.0)
    assert bb.motion_time([1.0])[0] == pytest.approx(50e-6)               # D5: one site in 50 us
    cj = TimeProfile(a_max=6400.0, shape="cjerk")
    assert cj.motion_time([1.0])[0] == pytest.approx(math.sqrt(2) * 50e-6)
    cap = TimeProfile(a_max=6400.0, v_max=0.1)
    d = 40 * sp                                                            # long move: cruise phase
    assert cap.motion_time([40])[0] == pytest.approx(d / 0.1 + 0.1 / 6400)
    assert cap.motion_time([0.1])[0] == pytest.approx(bb.motion_time([0.1])[0])   # short move: cap inactive
    # continuity at the switching distance d* = v^2/a
    ds = 0.1 ** 2 / 6400 / sp
    assert cap.motion_time([ds * (1 - 1e-9)])[0] == pytest.approx(cap.motion_time([ds * (1 + 1e-9)])[0], rel=1e-6)
    cjc = TimeProfile(a_max=6400.0, v_max=0.1, shape="cjerk")
    ds2 = 2 * 0.1 ** 2 / 6400 / sp
    assert cjc.motion_time([ds2 * (1 - 1e-9)])[0] == pytest.approx(cjc.motion_time([ds2 * (1 + 1e-9)])[0], rel=1e-6)
    assert TimeProfile().motion_time([0.0])[0] == 0.0


def test_monotone_in_slowness():
    occ = random_occupancy(20, 0.55, np.random.default_rng(5))
    tgt = centered_square(20, 12)
    cfg = V2Config(uniform_displacement=False)
    dg = digest(occ, REGISTRY["tetris"](occ, tgt, cfg).moves, tgt, cfg)
    e = [evaluate(dg, TimeProfile(t_pick=r, t_drop=r, a_max=a, v_max=v))["exp_losses"]
         for r, a, v in [(15e-6, 6400, None), (60e-6, 6400, None), (60e-6, 1600, None), (60e-6, 1600, 0.13),
                         (300e-6, 80, 0.13)]]
    assert all(x < y for x, y in zip(e, e[1:]))


@pytest.mark.parametrize("model", ["U", "P"])
def test_compact_digest_matches_exact(model):
    from atomsort.v5.timemodel import CompactDigest
    occ = random_occupancy(24, 0.55, np.random.default_rng(11))
    tgt = centered_square(24, 14)
    cfg = V2Config(uniform_displacement=(model == "U"))
    for name in ["v4-rt", "tetris", "hungarian"]:
        dg = digest(occ, REGISTRY[name](occ, tgt, cfg).moves, tgt, cfg)
        cd = CompactDigest.of(dg)
        for prof in [TimeProfile.spec(), TimeProfile(t_pick=3e-4, t_drop=3e-4, a_max=80, v_max=0.13, shape="cjerk")]:
            a, b = evaluate(dg, prof, t_plan=0.01), cd.evaluate(prof, t_plan=0.01)
            for k in a:
                assert b[k] == pytest.approx(a[k], rel=1e-9, abs=1e-9)
