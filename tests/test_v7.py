"""v7: gap-transport move model, GT3 planner, plan_v7 in both hardware models."""
import math
import numpy as np
import pytest

from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square
from atomsort.model.gap import make_gap_move, check_gap_move, apply_gap_move, _seg_point_dist
from atomsort.model.v2_eval import v2_validate, v2_analyse
from atomsort.v7.gt3 import plan_gt3
from atomsort.v7.planner import plan_v7, GT3_S, GT3_L
from atomsort.v5.timemodel import TimeProfile

G = dict(uniform_displacement=False, gap_transport=True)


def inst(N, p, seed, ratio=0.6):
    return random_occupancy(N, p, np.random.default_rng([seed, N, int(p * 1000)])), centered_square(N, int(round(N * ratio)))


def test_gap_move_basic_and_option_off():
    occ = np.zeros((10, 10), bool); occ[0, [2, 5, 7]] = True; occ[4, :] = True; occ[4, [2, 5, 7]] = False
    mv = make_gap_move([0], [2, 5, 7], [4], [2, 5, 7], occ.shape)
    assert check_gap_move(occ, mv, V2Config(**G))[0]
    assert not check_gap_move(occ, mv, V2Config(uniform_displacement=False))[0]            # option off
    assert not check_gap_move(occ, mv, V2Config(**G, gap_min_spacing=5e-6))[0]            # pitch too small
    bad = make_gap_move([0], [2, 5], [4], [3, 6], occ.shape)                                # lands on atoms
    assert not check_gap_move(occ, bad, V2Config(**G))[0]


def test_gap_clearance_brute_force():
    """The exact clearance check agrees with dense sampling of every tweezer path."""
    rng = np.random.default_rng(3)
    cfg = V2Config(**G, gap_empty_onto_occupied=True)
    agree = 0; total = 0
    for _ in range(200):
        occ = rng.random((12, 12)) < 0.4
        R = sorted(rng.choice(12, 2, replace=False)); C = sorted(rng.choice(12, 2, replace=False))
        R2 = sorted(rng.choice(12, 2, replace=False)); C2 = sorted(rng.choice(12, 2, replace=False))
        mv = make_gap_move(R, C, R2, C2, occ.shape)
        if mv is None or not occ[np.ix_(R, C)].any():
            continue
        ok, _ = check_gap_move(occ, mv, cfg)
        picked = np.zeros_like(occ); picked[np.ix_(R, C)] = occ[np.ix_(R, C)]
        static = np.argwhere(occ & ~picked).astype(float)
        sub = occ[np.ix_(R, C)]
        brute = True
        Re, Ce = mv.end_rows, mv.end_cols
        for i in range(2):
            for j in range(2):
                for k in range(1, len(mv.row_path)):
                    a = (mv.row_path[k - 1][i], mv.col_path[k - 1][j]); b = (mv.row_path[k][i], mv.col_path[k][j])
                    for t in np.linspace(0, 1, 401):
                        x = a[0] + t * (b[0] - a[0]); y = a[1] + t * (b[1] - a[1])
                        d = np.hypot(static[:, 0] - x, static[:, 1] - y) if static.size else np.array([9.0])
                        if not sub[i, j] and k == len(mv.row_path) - 1:
                            d = d[~((static[:, 0] == Re[i]) & (static[:, 1] == Ce[j]))] if static.size else d
                        if d.size and d.min() < 0.5 - 1e-6:
                            brute = False
        land = (occ & ~picked)[np.ix_(Re, Ce)]
        if (land & sub).any():
            brute = False
        agree += ok == brute; total += 1
    assert total >= 100 and agree == total


@pytest.mark.parametrize("kw", [GT3_S, GT3_L])
@pytest.mark.parametrize("allow", [True, False])
def test_gt3_legal_complete(kw, allow):
    cfg = V2Config(**G, gap_empty_onto_occupied=allow)
    for seed in range(5):
        for p in (0.5, 0.55, 0.6):
            occ, tgt = inst(46, p, 800 + seed)
            pl = plan_gt3(occ, tgt, cfg, **kw)
            v = v2_validate(occ, pl.moves, cfg, tgt)
            assert v["legal"], v["reason"]
            assert v["filled"] and pl.info["complete"]
            a = v2_analyse(occ, pl.moves, tgt, cfg)
            assert a["n_handoffs"] == int((tgt & ~occ).sum())       # one pick-up per hole


def test_gt3_large():
    cfg = V2Config(**G, gap_empty_onto_occupied=True)
    occ, tgt = inst(141, 0.55, 5)
    pl = plan_gt3(occ, tgt, cfg, **GT3_L)
    v = v2_validate(occ, pl.moves, cfg, tgt)
    assert v["legal"] and v["filled"]


@pytest.mark.parametrize("gap", [False, True])
@pytest.mark.parametrize("model", ["U", "P"])
def test_plan_v7_legal(gap, model):
    cfg = V2Config(uniform_displacement=(model == "U"), gap_transport=gap, gap_empty_onto_occupied=True)
    for prof in (TimeProfile(), TimeProfile(name="slow", t_pick=3e-4, t_drop=3e-4, a_max=80.0)):
        occ, tgt = inst(46, 0.55, 11)
        pl = plan_v7(occ, tgt, cfg, prof)
        v = v2_validate(occ, pl.moves, cfg, tgt)
        assert v["legal"], v["reason"]
        assert v["filled"]
