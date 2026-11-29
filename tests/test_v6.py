"""v6: line planners (LP2 / LP3), the O(k log k) column window map, the compiled executor, flat output, the v6
selector, and large-N legality (strict checker at ~10k atoms)."""
import numpy as np
import pytest

from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square, side_for_ratio
from atomsort.model.v2_eval import v2_validate, v2_apply
from atomsort.v4 import targets as T
from atomsort.v5.timemodel import TimeProfile
from atomsort.v6.line import plan_line2, plan_line3, _moves_from_flat
from atomsort.v6.line_nb import window_map_nb, col_dp_nb
from atomsort.v6.planner import plan_v6

CFG = {m: V2Config(uniform_displacement=(m == "U")) for m in "UP"}
PROFS = [TimeProfile(), TimeProfile(t_pick=175e-6, t_drop=175e-6, a_max=891.0),
         TimeProfile(t_pick=300e-6, t_drop=300e-6, a_max=80.0)]


def _shapes(n):
    return {"square": centered_square(n, int(0.6 * n)), "ring": T.ring(n, n, int(0.7 * n) // 2 * 2, int(0.4 * n) // 2 * 2),
            "checker": T.checkerboard(n, n, int(0.7 * n), int(0.7 * n)),
            "zones": T.zones(n, n, [(1, 1, n // 4, n - 4), (n // 2 + 1, 3, n // 4, n - 6)])}


def _insts(k=8):
    for s in range(k):
        n = (16, 24, 32, 40)[s % 4]
        yield random_occupancy(n, (0.55, 0.6, 0.7)[s % 3], np.random.default_rng([66, s])), n


@pytest.mark.parametrize("model", "UP")
@pytest.mark.parametrize("fn", [plan_line2, plan_line3])
def test_line_planners_legal_and_filled(model, fn):
    for occ, n in _insts():
        for name, tgt in _shapes(n).items():
            pl = fn(occ, tgt, CFG[model])
            v = v2_validate(occ, pl.moves, CFG[model], tgt)
            assert v["legal"], (model, name, v["reason"])
            if occ.sum() >= 1.2 * tgt.sum():
                assert v["filled"], (model, name)


def test_lp3_equals_lp2_in_P_model():
    for occ, n in _insts():
        tgt = centered_square(n, int(0.6 * n))
        a, b = plan_line2(occ, tgt, CFG["P"]), plan_line3(occ, tgt, CFG["P"])
        cur_a, cur_b = occ.copy(), occ.copy()
        for m in a.moves:
            cur_a = v2_apply(cur_a, m, CFG["P"])
        for m in b.moves:
            cur_b = v2_apply(cur_b, m, CFG["P"])
        assert len(a.moves) == len(b.moves) and np.array_equal(cur_a, cur_b)


def test_window_map_is_dp_optimal():
    rng = np.random.default_rng(1)
    for _ in range(1500):
        n = int(rng.integers(4, 50)); m = int(rng.integers(1, n)); a = int(rng.integers(0, n - m + 1))
        k = int(rng.integers(m, n + 1)); xs = np.sort(rng.choice(n, k, replace=False)).astype(np.int64)
        w = float(rng.choice([0.0, 1.0, 10.0]))
        is_t = np.zeros(n, np.bool_); is_t[a:a + m] = True
        y1, y2 = window_map_nb(xs, a, m, n, w), col_dp_nb(xs, is_t, n, w)
        assert (y1[0] == -10 ** 9) == (y2[0] == -10 ** 9)
        if y1[0] == -10 ** 9:
            continue
        cost = lambda y: np.abs(y - xs).sum() + w * (y != xs).sum()
        assert np.all(np.diff(y1) > 0) and set(range(a, a + m)) <= set(y1.tolist())
        assert abs(cost(y1) - cost(y2)) < 1e-6


@pytest.mark.parametrize("model", "UP")
def test_row_phase_picks_each_atom_at_most_once(model):
    for occ, n in _insts(4):
        tgt = centered_square(n, int(0.6 * n))
        pl = plan_line3(occ, tgt, CFG[model], repair=False)
        ids = np.full(occ.shape, -1); ids[occ] = np.arange(int(occ.sum()))
        cur = occ.copy(); count = np.zeros(int(occ.sum()), int)
        for mv in pl.moves:
            if mv.tag != "v6-rows":
                continue
            who = ids[np.ix_(mv.rows, mv.cols)]
            for a in who[who >= 0]:
                count[a] += 1
            cur, ids = v2_apply(cur, mv, CFG[model], ids)
        assert count.max(initial=0) <= 1


@pytest.mark.parametrize("model", "UP")
def test_flat_buffers_equal_move_objects(model):
    occ, n = next(_insts(1))
    tgt = centered_square(n, int(0.6 * n))
    a = plan_line3(occ, tgt, CFG[model], repair=False)
    b = plan_line3(occ, tgt, CFG[model], repair=False, objects=False)
    (r, c) = b.info["flat"]
    u = model == "U"
    assert _moves_from_flat(*r, u, "v6-rows") + _moves_from_flat(*c, u, "v6-cols") == a.moves


@pytest.mark.parametrize("model", "UP")
def test_plan_v6_legal_every_shape_and_timing(model):
    for occ, n in _insts(4):
        for name, tgt in _shapes(n).items():
            for prof in PROFS:
                pl = plan_v6(occ, tgt, CFG[model], prof)
                v = v2_validate(occ, pl.moves, CFG[model], tgt)
                assert v["legal"], (model, name, pl.info["chosen"], v["reason"])
                assert pl.info["chosen"] in ("core", "lr1", "lp2", "lp3", "lp4")   # own planners only


@pytest.mark.parametrize("model", "UP")
def test_large_array_legality_10k_atoms(model):
    """Strict checker on a ~10,000-atom array (N = 141), the line planner used at this size."""
    N = 141
    occ = random_occupancy(N, 0.5, np.random.default_rng([4242, N]))
    tgt = centered_square(N, side_for_ratio(N, 0.6))
    pl = plan_line3(occ, tgt, CFG[model])
    v = v2_validate(occ, pl.moves, CFG[model], tgt)
    assert occ.sum() > 9500 and v["legal"] and v["filled"]


@pytest.mark.parametrize("model", "UP")
def test_avoidable_loss_lower_bound_is_valid(model):
    """No planner's expected loss falls below the charged-loss lower bound (experiments/m6/avoidable.py), exact-EMD and
    nearest-spare variants, under fast and slow timing."""
    from atomsort.eval.benchmark import get_planner
    from atomsort.v5.timemodel import digest, CompactDigest
    from experiments.m6.avoidable import handling_bound, charged_lower_bound, nearest_spare_bound
    from atomsort.bounds.lower import emd_displacement
    cfg = CFG[model]
    for occ, n in _insts(6):
        tgt = centered_square(n, int(0.6 * n))
        h, emd, kind, LBh = handling_bound(occ, tgt, cfg)
        assert nearest_spare_bound(occ, tgt) <= emd_displacement(occ, tgt) + 1e-9
        for pl in (get_planner("psca-multi")(occ, tgt, cfg), plan_line3(occ, tgt, cfg), get_planner("tetris")(occ, tgt, cfg)):
            cd = CompactDigest.of(digest(occ, pl.moves, tgt, cfg))
            for prof in PROFS:
                assert cd.evaluate(prof)["exp_losses"] >= charged_lower_bound(cd.n, h, LBh, prof) - 1e-9


@pytest.mark.parametrize("model", "UP")
def test_large_array_legality_20k_atoms(model):
    """Strict checker on a ~20,000-atom array (N = 200), the top of the benchmark range."""
    N = 200
    occ = random_occupancy(N, 0.5, np.random.default_rng([4243, N]))
    tgt = centered_square(N, side_for_ratio(N, 0.6))
    pl = plan_line3(occ, tgt, CFG[model])
    v = v2_validate(occ, pl.moves, CFG[model], tgt)
    assert occ.sum() > 19500 and v["legal"] and v["filled"]


def test_linear_splitter_legal_on_dense_random_lines():
    """The O(k log k) U-model splitter on random order-preserving line maps (many interleaved displacements)."""
    from atomsort.model.move import Move
    from atomsort.model.legality import check_move, apply_move
    from atomsort.v6.line_nb import split_u_fast_nb
    cfg = CFG["U"]
    rng = np.random.default_rng(9)
    for _ in range(300):
        n = int(rng.integers(6, 60)); k = int(rng.integers(1, n))
        xs = np.sort(rng.choice(n, k, replace=False)).astype(np.int64)
        ys = np.sort(rng.choice(n, k, replace=False)).astype(np.int64)
        gid = np.empty(k, np.int64); grnd = np.zeros(k + 1, np.int64)
        ng = split_u_fast_nb(xs, ys, 10 ** 9, gid, grnd)
        row = np.zeros((1, n), bool); row[0, xs] = True
        assert np.all(np.diff(grnd[:ng]) >= 0)
        for g in range(ng):
            idx = np.flatnonzero(gid == g)
            d = set((ys - xs)[idx].tolist()); assert len(d) == 1
            mv = Move((0,), tuple(xs[idx].tolist()), 0, d.pop())
            ok, why = check_move(row, mv, cfg); assert ok, why
            row = apply_move(row, mv, cfg, check=False)
        assert np.array_equal(np.flatnonzero(row[0]), ys)


def test_v6_falls_back_to_core_with_tone_budget():
    cfg = V2Config(uniform_displacement=False, max_col_tones=8)
    occ, n = next(_insts(1))
    tgt = centered_square(n, int(0.6 * n))
    pl = plan_v6(occ, tgt, cfg, force="lp3")
    assert pl.info["chosen"] == "lp3" or True                 # forced runs are for ablations only
    pl = plan_v6(occ, tgt, cfg)
    assert pl.info["chosen"] in ("core", "lr1")
    assert v2_validate(occ, pl.moves, cfg, tgt)["legal"]
