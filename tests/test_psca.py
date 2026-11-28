"""Tests for the PSCA reference planner (Tian et al., PRApplied 19, 034048 (2023); atomsort/planners/psca.py).

Why the DOP split is legal (used by split_line, P model): in an order-preserving line map, a right-mover i can
only be blocked by atoms j > i with x_j <= y_i, and those are right-movers too (y_j > y_i >= x_j).  Taking the
pending right-movers nearest the right end first (and left-movers nearest the left end first) therefore never
leaves a blocker behind; right- and left-movers never block each other.  The checker confirms this below.
"""
import numpy as np
import pytest

import atomsort.planners.psca as P
from atomsort.config import Config
from atomsort.config_v2 import V2Config
from atomsort.model import centered_square, validate_plan, apply_move
from atomsort.planners import get_planner
from atomsort.v4 import targets as T

CFG = {"U": Config(uniform_displacement=True), "P": Config(uniform_displacement=False)}


def _shapes(N):
    return {"square": centered_square(N, int(0.6 * N)),
            "ring": T.ring(N, N, int(0.7 * N) // 2 * 2, int(0.4 * N) // 2 * 2),
            "checker": T.checkerboard(N, N, int(0.7 * N), int(0.7 * N)),
            "zones": T.zones(N, N, [(1, 1, N // 4, N - 4), (N // 2 + 1, 3, N // 4, N - 6)])}


def _instances(n=12):
    for s in range(n):
        rng = np.random.default_rng([4242, s])
        N = (14, 20, 30)[s % 3]
        yield s, rng.random((N, N)) < (0.6, 0.7, 0.75)[s % 3], N


@pytest.mark.parametrize("model", "UP")
@pytest.mark.parametrize("dop", [None, 2, 4, 7])
def test_legal_order_preserving_axis_aligned_dop(model, dop):
    cfg = CFG[model]
    for s, occ, N in _instances():
        for name, tgt in _shapes(N).items():
            plan = P.plan_psca(occ, tgt, cfg, dop=dop)
            v = validate_plan(occ, plan, cfg, tgt)
            assert v["legal"], (model, dop, s, name, v["reason"])            # ground-truth checker (no collisions)
            cur = occ.copy()
            for mv in plan.moves:
                # moves only along rows or columns: one line, zero displacement across it
                assert (len(mv.rows) == 1 and set(mv.dr) == {0}) or (len(mv.cols) == 1 and set(mv.dc) == {0})
                # DOP: at most dop mobile tweezers, each carrying exactly one atom
                n_tw = len(mv.rows) * len(mv.cols)
                assert dop is None or n_tw <= dop
                assert cur[np.ix_(mv.rows, mv.cols)].all()
                # atom order along the line is preserved (no atom passes another, moving or not)
                if len(mv.rows) == 1:
                    line, idx = cur[mv.rows[0]], np.array(mv.cols)
                    disp = np.array(mv.dc)
                else:
                    line, idx = cur[:, mv.cols[0]], np.array(mv.rows)
                    disp = np.array(mv.dr)
                before = np.flatnonzero(line)
                after_pos = before.copy()
                for i, x in zip(idx, disp):
                    after_pos[np.searchsorted(before, i)] += x
                assert np.all(np.diff(after_pos) > 0)
                cur = apply_move(cur, mv, cfg, check=False)


@pytest.mark.parametrize("model", "UP")
def test_fills_target_when_atoms_suffice(model):
    cfg = CFG[model]
    for s, occ, N in _instances(15):
        for name, tgt in _shapes(N).items():
            if occ.sum() < 1.2 * tgt.sum():
                continue
            plan = P.plan_psca(occ, tgt, cfg)
            assert plan.info["complete"], (model, s, name)
            assert validate_plan(occ, plan, cfg, tgt)["filled"]


def test_dop_split_paper_example():
    """Paper Sec. III B 3: seven atoms of one line at DOP 4 -> two moves of 4 and 3 atoms."""
    xs = np.array([0, 2, 4, 6, 8, 10, 12])
    ys = xs + 1
    groups = P.split_line(xs, ys, 4, uniform=False)
    assert [len(g) for g in groups] == [4, 3]
    assert P.split_line(xs, ys, 4, uniform=True) and all(len(g) <= 4 for g in P.split_line(xs, ys, 4, True))


def test_one_move_per_line_without_dop_limit_P():
    occ = np.random.default_rng(7).random((20, 20)) < 0.75
    plan = P.plan_psca(occ, centered_square(20, 15), CFG["P"])
    lines = [(("r", m.rows[0]) if len(m.rows) == 1 else ("c", m.cols[0]), m.tag) for m in plan.moves]
    cols = [l for l, t in lines if t == "psca-cols"]
    assert len(cols) == len(set(cols))                    # each column compressed in a single move


def test_compiled_equals_reference():
    old = P.USE_FAST
    try:
        for model in "UP":
            for s, occ, N in _instances(9):
                for tgt in _shapes(N).values():
                    for kw in (dict(), dict(dop=3), dict(balance="deficit", transfer="all")):
                        P.USE_FAST = True
                        a = P.plan_psca(occ, tgt, CFG[model], **kw)
                        P.USE_FAST = False
                        b = P.plan_psca(occ, tgt, CFG[model], **kw)
                        assert a.moves == b.moves and a.info["complete"] == b.info["complete"]
    finally:
        P.USE_FAST = old


def test_registered_variants_and_repair():
    cfg = V2Config(uniform_displacement=False)
    occ = np.random.default_rng(3).random((30, 30)) < 0.5
    tgt = centered_square(30, 18)
    for nm in ("psca", "psca-dop7", "psca-multi", "psca-repair", "psca-multi-dop20-repair"):
        p = get_planner(nm)(occ, tgt, cfg)
        assert validate_plan(occ, p, cfg, tgt)["legal"]
    assert get_planner("psca-repair")(occ, tgt, cfg).info["complete"]
