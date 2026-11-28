"""v5: S2 batching (legal, same final state, same handling loss, fewer or equal moves; compiled == Python),
T2/S1 planner (legal + filled in every mode), policy lookups, and v4-rt untouched."""
import numpy as np
import pytest

from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square
from atomsort.model.legality import validate_plan
from atomsort.model.v2_eval import v2_validate
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.batching import batch_plan, batch_plan_fast
from atomsort.v5.planner import plan_v5, plan_core, overhead_ratio, _lookup, gate_choice, load_policy
from atomsort.v5.timemodel import TimeProfile, digest, CompactDigest

PROFS = [TimeProfile(), TimeProfile(t_pick=175e-6, t_drop=175e-6, a_max=891.0),
         TimeProfile(t_pick=300e-6, t_drop=300e-6, a_max=80.0)]


def inst(n, p, seed, side):
    return random_occupancy(n, p, np.random.default_rng(seed)), centered_square(n, side)


@pytest.mark.parametrize("model", ["U", "P"])
@pytest.mark.parametrize("seed", range(4))
def test_batching_preserves_everything_but_time(model, seed):
    occ, tgt = inst(24, 0.5, seed, 14)
    cfg = V2Config(uniform_displacement=(model == "U"))
    base = plan_rt(occ, tgt, cfg).moves
    for fn in (batch_plan, batch_plan_fast):
        out, info = fn(occ, base, cfg, tgt, window=32)
        assert not info["s2_fallback"]
        v = validate_plan(occ, out, cfg, tgt)                 # frozen ground-truth checker
        assert v["legal"] and v["filled"]
        ref = validate_plan(occ, base, cfg, tgt)
        assert np.array_equal(v["final"], ref["final"])       # same final occupancy
        assert len(out) <= len(base)
        a, b = digest(occ, base, tgt, cfg), digest(occ, out, tgt, cfg)
        assert np.allclose(np.sort(a.H), np.sort(b.H))       # identical per-atom handling loss
        assert b.n_handoffs == a.n_handoffs
        for pr in PROFS:
            assert CompactDigest.of(b).sort_time(pr) <= CompactDigest.of(a).sort_time(pr) + 1e-12


@pytest.mark.parametrize("model", ["U", "P"])
def test_compiled_batcher_equals_python(model):
    for seed in range(5):
        occ, tgt = inst(30, 0.5, 100 + seed, 18)
        cfg = V2Config(uniform_displacement=(model == "U"))
        base = plan_rt(occ, tgt, cfg).moves
        a, _ = batch_plan(occ, base, cfg, tgt, window=16)
        b, _ = batch_plan_fast(occ, base, cfg, tgt, window=16)
        assert repr(a) == repr(b)


def test_batching_reduces_moves_in_P_model():
    occ, tgt = inst(46, 0.5, 7, 28)
    cfg = V2Config(uniform_displacement=False)
    base = plan_rt(occ, tgt, cfg).moves
    out, _ = batch_plan_fast(occ, base, cfg, tgt, window=32)
    assert len(out) < 0.9 * len(base)


@pytest.mark.parametrize("model", ["U", "P"])
@pytest.mark.parametrize("s1", ["gate", "all", None])
def test_plan_v5_legal_and_filled(model, s1):
    occ, tgt = inst(30, 0.5, 11, 18)
    cfg = V2Config(uniform_displacement=(model == "U"))
    for pr in PROFS:
        for t2 in (True, False):
            p = plan_v5(occ, tgt, cfg, pr, t2=t2, s1=s1)
            v = v2_validate(occ, p.moves, cfg, tgt)
            assert v["legal"] and v["filled"], (pr, t2, s1)
            assert p.info["chosen"] in ("core", "lr1", "tetris")


def test_core_without_flags_is_v4_rt():
    occ, tgt = inst(30, 0.55, 5, 18)
    for model in "UP":
        cfg = V2Config(uniform_displacement=(model == "U"))
        assert repr(plan_core(occ, tgt, cfg, mc=2, window=0).moves) == repr(plan_rt(occ, tgt, cfg).moves)


def test_policy_lookup_and_kappa():
    pol = load_policy()
    for m in "UP":
        assert _lookup(pol["t2_mc"][m], 0.0) in (2, 4, 10)
        assert _lookup(pol["t2_mc"][m], 1e6) in (2, 4, 10)
    cfg = V2Config()
    k_spec = overhead_ratio(1000, cfg, PROFS[0]); k_slow = overhead_ratio(1000, cfg, PROFS[2])
    assert 0 < k_spec < k_slow
    f = dict(model="P", kappa=0.0, hole_frac=0.0, n_atoms=1000)
    assert gate_choice(f, pol) == "core"                     # moves are cheap: always the core planner


from hypothesis import given, settings, strategies as st


@settings(max_examples=60, deadline=None)
@given(n=st.integers(8, 22), p=st.floats(0.35, 0.75), seed=st.integers(0, 10 ** 6), U=st.booleans(),
       window=st.sampled_from([2, 8, 32, 64]))
def test_property_batching_random_grids(n, p, seed, U, window):
    occ = random_occupancy(n, p, np.random.default_rng(seed))
    side = max(2, int(0.6 * n))
    tgt = centered_square(n, side)
    if occ.sum() < tgt.sum():
        return
    cfg = V2Config(uniform_displacement=U)
    base = plan_rt(occ, tgt, cfg).moves
    out, info = batch_plan_fast(occ, base, cfg, tgt, window=window)
    v = validate_plan(occ, out, cfg, tgt)
    assert v["legal"]
    assert np.array_equal(v["final"], validate_plan(occ, base, cfg, tgt)["final"])
    assert digest(occ, out, tgt, cfg).n_handoffs == digest(occ, base, tgt, cfg).n_handoffs


# ---- regression: S1 must not hand a non-rectangular target to a rectangle-only planner (lr1 / tetris raised
# ValueError on rings, checkerboards and zoned targets when the gate chose them, i.e. on slow timing profiles)
@pytest.mark.parametrize("model", ["U", "P"])
@pytest.mark.parametrize("s1", ["gate", "all"])
def test_plan_v5_non_rectangular_targets_on_slow_profiles(model, s1):
    from atomsort.v4 import targets as T
    from atomsort.v5.planner import RECT_ONLY
    cfg = V2Config(uniform_displacement=(model == "U"))
    shapes = [T.ring(30, 30, 22, 12), T.checkerboard(30, 30, 24, 24), T.zones(30, 30, [(2, 2, 8, 26), (18, 2, 8, 26)])]
    for k, tgt in enumerate(shapes):
        occ = random_occupancy(30, 0.55, np.random.default_rng([77, k]))
        for prof in PROFS:
            pl = plan_v5(occ, tgt, cfg, prof, s1=s1)
            v = v2_validate(occ, pl.moves, cfg, tgt)
            assert v["legal"] and v["filled"]
            assert pl.info["chosen"] not in RECT_ONLY


def test_gate_override_only_for_non_rectangles():
    """On a rectangle the gate's choice is used unchanged (no override recorded)."""
    cfg = V2Config(uniform_displacement=False)
    occ, tgt = inst(30, 0.5, 3, 18)
    for prof in PROFS:
        assert "gate_override" not in plan_v5(occ, tgt, cfg, prof).info
