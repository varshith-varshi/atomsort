"""v4 tests: equivalence, legality (property-based + fuzz), determinism,
hardware profiles, RF export round trip, input errors, stress."""
import json
import math
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st, HealthCheck

from atomsort.config import Config
from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square, side_for_ratio
from atomsort.model.move import Move
from atomsort.model.legality import check_move, validate_plan
from atomsort.planners import lines
from atomsort.planners import planners as v1p
from atomsort.v4 import plan, InputError, load_profile, list_profiles, ProfileError, targets
from atomsort.v4 import rt_core, anytime, rf
from atomsort.v4.phase_fast import execute_line_phase_v4
from atomsort.v4.fastcheck import fast_validate, fast_score
from atomsort.v4.profiles import profile_from_dict
from atomsort.v4.closedloop import run_closed_loop, run_closed_loop_bayes, execute_true
from atomsort.model.v2_eval import v2_analyse

CFG_U = V2Config(uniform_displacement=True)
CFG_P = V2Config(uniform_displacement=False)


def inst(N, p, s, ratio=0.6):
    rng = np.random.default_rng([s, N, int(p * 1000), int(ratio * 1000)])
    return random_occupancy(N, p, rng), centered_square(N, side_for_ratio(N, ratio))


# ---------------------------------------------------------------- equivalence
def test_phase_kernel_identical_to_frozen():
    for N in (10, 23, 46):
        for s in range(4):
            occ, tgt = inst(N, 0.5 + 0.05 * s, s)
            r0, r1, c0, c1 = v1p._box(tgt)
            D = rt_core._supply_nb(occ, r0, r1, c0, c1, 2, 0.5)
            for multi in (True, False):
                a, ca = lines.execute_line_phase(occ, D, CFG_U, axis=0, multi=multi)
                b, cb = execute_line_phase_v4(occ, D, CFG_U, axis=0, multi=multi)
                assert [(m.rows, m.cols, m.dr, m.dc) for m in a] == [(m.rows, m.cols, m.dr, m.dc) for m in b]
                assert (ca == cb).all()
                Dv = lines.assign_columns(ca, (r0, r1, c0, c1), w_move=2.0)
                a, _ = lines.execute_line_phase(ca, Dv, CFG_U, axis=1, multi=multi)
                b, _ = execute_line_phase_v4(ca, Dv, CFG_U, axis=1, multi=multi)
                assert [(m.rows, m.cols, m.dr, m.dc) for m in a] == [(m.rows, m.cols, m.dr, m.dc) for m in b]


CFGS = [Config(), Config(uniform_displacement=False), Config(clearance_sites=0.75),
        Config(clearance_sites=0.9, uniform_displacement=False), Config(empty_tweezer_clearance=False),
        Config(min_tone_sep_sites=2, uniform_displacement=False), Config(max_row_tones=2, max_col_tones=3)]


def _rand_move(rng, n):
    kr, kc = int(rng.integers(1, 4)), int(rng.integers(1, 4))
    R = tuple(sorted(rng.choice(n, size=kr, replace=False)))
    C = tuple(sorted(rng.choice(n, size=kc, replace=False)))
    if rng.random() < 0.5:
        return Move(R, C, int(rng.integers(-2, 3)), int(rng.integers(-2, 3)))
    return Move(R, C, tuple(rng.integers(-2, 3, kr)), tuple(rng.integers(-2, 3, kc)))


def test_fastcheck_matches_ground_truth_fuzz():
    rng = np.random.default_rng(1)
    n_legal = 0
    for it in range(20000):
        cfg = CFGS[it % len(CFGS)]
        n = int(rng.integers(4, 9))
        occ = rng.random((n, n)) < rng.uniform(0.05, 0.5)
        mv = _rand_move(rng, n)
        ok, why = check_move(occ, mv, cfg)
        v = fast_validate(occ, [mv], cfg)
        assert ok == v["legal"], (cfg, mv, why, v["reason"])
        if not ok:
            assert why.split(":")[0] == v["reason"].split(":")[0]
        n_legal += ok
    assert n_legal > 500


def test_fast_score_matches_v2_analyse():
    for cfg in (CFG_U, CFG_P):
        occ, tgt = inst(30, 0.55, 3)
        p = rt_core.plan_rt(occ, tgt, cfg)
        a = v2_analyse(occ, p.moves, tgt, cfg)
        s = fast_score(occ, p.moves, tgt, cfg)
        assert math.isclose(a["expected_losses"], s["expected_losses"], rel_tol=1e-9)
        assert math.isclose(a["sort_time"], s["sort_time"], rel_tol=1e-9)
        assert a["filled"] == s["filled"]


# ---------------------------------------------------------------- legality / property based
grids = st.integers(6, 24).flatmap(lambda n: st.tuples(
    st.just(n), st.floats(0.3, 0.8), st.integers(0, 10 ** 6),
    st.sampled_from(["center", "zones", "ring", "checker", "random"]), st.booleans()))


def _target(kind, n, rng):
    if kind == "center":
        return targets.centered_rect(n, n, max(2, n // 2), max(2, n // 2))
    if kind == "zones":
        return targets.zones(n, n, [(1, 1, max(1, n // 4), max(1, n // 3)), (n // 2, n // 2, max(1, n // 4), max(1, n // 3))])
    if kind == "ring":
        return targets.ring(n, n, max(3, n // 2), max(1, n // 2 - 2))
    if kind == "checker":
        return targets.checkerboard(n, n, max(2, n // 2), max(2, n // 2))
    return rng.random((n, n)) < 0.2


@settings(max_examples=120, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(grids)
def test_property_v4_plans_legal_and_complete(g):
    n, p, seed, kind, U = g
    rng = np.random.default_rng(seed)
    occ = rng.random((n, n)) < p
    tgt = _target(kind, n, rng)
    if not tgt.any() or occ.sum() < tgt.sum():
        return
    cfg = CFG_U if U else CFG_P
    pl = rt_core.plan_rt(occ, tgt, cfg)
    v = validate_plan(occ, pl.moves, cfg, tgt)
    assert v["legal"], v["reason"]
    assert v["filled"]


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.integers(0, 10 ** 6), st.sampled_from(list_profiles()))
def test_property_all_profiles(seed, prof):
    cfg = load_profile(prof).cfg
    rng = np.random.default_rng(seed)
    n = int(rng.integers(8, 22))
    occ = rng.random((n, n)) < rng.uniform(0.45, 0.75)
    tgt = targets.centered_rect(n, n, n // 2, n // 2)
    if occ.sum() < tgt.sum():
        return
    for p in (rt_core.plan_rt(occ, tgt, cfg), anytime.plan_anytime(occ, tgt, cfg, budget_s=0.5)):
        v = validate_plan(occ, p.moves, cfg, tgt)
        assert v["legal"] and v["filled"], (prof, v["reason"])
        if cfg.max_row_tones is not None:
            assert all(len(m.rows) <= cfg.max_row_tones and len(m.cols) <= cfg.max_col_tones for m in p.moves)


def test_random_profiles_fuzz():
    """Random (valid) hardware parameters: every plan legal and complete."""
    rng = np.random.default_rng(5)
    base = json.load(open(rt_core.__file__.replace("rt_core.py", "profiles/spec_default.json")))
    for k in range(15):
        d = json.loads(json.dumps(base))
        P = d["params"]
        P["uniform_displacement"]["value"] = bool(rng.random() < 0.5)
        P["s_handoff"]["value"] = float(rng.uniform(0.95, 0.9999))
        P["s_transport_per_site"]["value"] = float(rng.choice([1.0, rng.uniform(0.99, 0.99999)]))
        P["tau_vacuum_s"]["value"] = float(rng.uniform(1, 5000))
        P["t_pick_us"]["value"] = float(rng.uniform(1, 400))
        t = int(rng.choice([1, 2, 5, 30])) if rng.random() < 0.6 else None
        P["max_row_tones"]["value"] = t
        P["max_col_tones"]["value"] = t
        cfg = profile_from_dict(d).cfg
        occ, tgt = inst(20, 0.55, k)
        p = rt_core.plan_rt(occ, tgt, cfg)
        v = validate_plan(occ, p.moves, cfg, tgt)
        assert v["legal"] and v["filled"], (k, v["reason"])


# ---------------------------------------------------------------- determinism / API
def test_deterministic_output():
    occ, tgt = inst(46, 0.55, 11)
    a = plan(occ, tgt)
    b = plan(occ.copy(), tgt.copy())
    assert [(m.rows, m.cols, m.dr, m.dc) for m in a.moves] == [(m.rows, m.cols, m.dr, m.dc) for m in b.moves]


def test_api_input_errors():
    occ, tgt = inst(20, 0.55, 1)
    with pytest.raises(InputError):
        plan(occ[0], tgt)
    with pytest.raises(InputError):
        plan(occ, tgt[:5])
    with pytest.raises(InputError):
        plan(occ * 2, tgt)
    with pytest.raises(InputError):
        plan(np.zeros_like(occ), tgt)
    with pytest.raises(InputError):
        plan(occ, np.zeros_like(tgt))
    with pytest.raises(InputError):
        plan(occ, tgt, budget_ms=-1)
    with pytest.raises(InputError):
        plan(occ, tgt, method="nope")
    with pytest.raises(ValueError):
        plan(occ, "blob:3")
    with pytest.raises(ProfileError):
        plan(occ, tgt, profile="no_such_machine")


def test_profile_errors():
    d = json.load(open(rt_core.__file__.replace("rt_core.py", "profiles/spec_default.json")))
    bad = json.loads(json.dumps(d)); del bad["params"]["tau_vacuum_s"]
    with pytest.raises(ProfileError, match="tau_vacuum_s"):
        profile_from_dict(bad)
    bad = json.loads(json.dumps(d)); bad["params"]["s_handoff"]["value"] = 1.5
    with pytest.raises(ProfileError, match="s_handoff"):
        profile_from_dict(bad)
    bad = json.loads(json.dumps(d)); bad["params"]["warp_drive"] = {"value": 1, "source": "x"}
    with pytest.raises(ProfileError, match="unknown"):
        profile_from_dict(bad)
    bad = json.loads(json.dumps(d)); bad["params"]["spacing_um"]["source"] = ""
    with pytest.raises(ProfileError, match="source"):
        profile_from_dict(bad)


def test_every_profile_value_has_source():
    for n in list_profiles():
        prof = load_profile(n)
        assert all(str(s).strip() for s in prof.sources.values())


# ---------------------------------------------------------------- RF export
@pytest.mark.parametrize("prof", ["spec_default", "darmstadt_mla_2026", "cryo_pasqal_2026"])
def test_rf_schedule_round_trip(prof, tmp_path):
    occ, tgt = inst(30, 0.55, 2)
    r = plan(occ, tgt, profile=prof)
    sched = r.schedule()
    v = rf.validate_schedule(sched, occ, r.profile.cfg, tgt)
    assert v["ok"], v["problems"]
    back = rf.schedule_to_moves(sched)
    assert [(m.rows, m.cols, m.dr, m.dc) for m in back] == [(m.rows, m.cols, m.dr, m.dc) for m in r.moves]
    r.save_json(tmp_path / "s.json"); r.save_csv(tmp_path / "s.csv")
    assert json.load(open(tmp_path / "s.json"))["format"] == rf.FORMAT_VERSION
    # total time equals the analytic sort time
    assert math.isclose(sched["total_time_us"] * 1e-3, r.stats["sort_time_ms"], rel_tol=1e-6)


def test_rf_validator_catches_corruption():
    occ, tgt = inst(46, 0.55, 2)
    r = plan(occ, tgt)
    sched = r.schedule()
    k = next(i for i, s in enumerate(sched["moves"]) if len(s["col_tones"]) > 1)
    a, b = sched["moves"][k]["col_tones"][:2]
    a["f_start_MHz"], b["f_start_MHz"] = b["f_start_MHz"], a["f_start_MHz"]        # tones crossed
    assert not rf.validate_schedule(sched, occ, r.profile.cfg, tgt)["ok"]
    sched = r.schedule()
    sched["moves"][0]["row_tones"][0]["f_end_MHz"] = 1e4                               # out of band
    assert not rf.validate_schedule(sched, occ, r.profile.cfg, tgt)["ok"]


# ---------------------------------------------------------------- closed loop
def test_closed_loop_noiseless_reaches_target():
    cfg = CFG_U.replace(s_handoff=1.0, s_transport_per_site=1.0, tau_vacuum=1e12)
    occ, tgt = inst(20, 0.6, 1)
    im = dict(p_false_pos=0.0, p_false_neg=0.0, p_loss_image=0.0)
    r = run_closed_loop(occ, tgt, rt_core.plan_rt, cfg, im, rng=0, max_rounds=2)
    assert r["success"] and r["declared"] and r["rounds"] == 1
    r = run_closed_loop_bayes(occ, tgt, rt_core.plan_rt, cfg, im, rng=0, max_rounds=3)
    assert r["success"] and r["declared"]


def test_execute_true_matches_legal_plan_without_noise():
    cfg = CFG_U.replace(s_handoff=1.0, s_transport_per_site=1.0, tau_vacuum=1e12)
    occ, tgt = inst(25, 0.55, 4)
    p = rt_core.plan_rt(occ, tgt, cfg)
    fin, T, ev = execute_true(occ, p.moves, cfg, np.random.default_rng(0))
    assert (fin == validate_plan(occ, p.moves, cfg)["final"]).all()
    assert ev["swept_lost"] == ev["collision_lost"] == 0


# ---------------------------------------------------------------- stress
def test_stress_5000_atoms_and_worst_cases():
    occ, tgt = inst(100, 0.5, 1)                       # ~5000 atoms
    assert occ.sum() > 4800
    p = rt_core.plan_rt(occ, tgt, CFG_U)
    v = fast_validate(occ, p.moves, CFG_U, tgt)
    assert v["legal"] and v["filled"]
    n = 30
    tgt = targets.centered_rect(n, n, 14, 14)
    occ = np.zeros((n, n), bool); occ[:, :8] = True                  # all atoms on one side
    p = rt_core.plan_rt(occ, tgt, CFG_U)
    assert validate_plan(occ, p.moves, CFG_U, tgt)["filled"]
    rng = np.random.default_rng(0)                                      # barely enough atoms
    occ = np.zeros((n, n), bool); idx = rng.choice(n * n, int(tgt.sum()) + 2, replace=False); occ.flat[idx] = True
    p = rt_core.plan_rt(occ, tgt, CFG_U)
    v = validate_plan(occ, p.moves, CFG_U, tgt)
    assert v["legal"] and v["filled"]


# ---------------------------------------------------------------- audit regressions (results/v4_audit.md)
@pytest.mark.parametrize("budget", [(3, None), (2, 3), (1, 4), (None, 3), (4, 4)])
@pytest.mark.parametrize("U", [True, False])
def test_audit_C1_tone_budgets_lines_mode(budget, U):
    cfg = V2Config(uniform_displacement=U, max_row_tones=budget[0], max_col_tones=budget[1])
    occ, tgt = inst(46, 0.55, 3)                          # > 120 holes: lines mode
    p = rt_core.plan_rt(occ, tgt, cfg)
    v = validate_plan(occ, p.moves, cfg, tgt)
    assert v["legal"] and v["filled"], (budget, p.info.get("mode"), v["reason"])


@pytest.mark.parametrize("prof", ["cryo_pasqal_2026", "darmstadt_mla_2026", "rt_schymik_2020"])
def test_audit_M1_high_clearance_unit_transport(prof):
    cfg = load_profile(prof).cfg.replace(clearance_sites=0.8)
    occ, tgt = inst(20, 0.55, 1)
    p = rt_core.plan_rt(occ, tgt, cfg)
    v = validate_plan(occ, p.moves, cfg, tgt)
    assert v["legal"] and v["filled"]


def test_audit_M3_target_specs_must_fit():
    occ, _ = inst(20, 0.6, 1)
    for bad in ("center:30", "rect:18,18,5,5", "zones:0,0,3,3;19,19,3,3", "ring:30,4", "checker:0x5"):
        with pytest.raises(InputError):
            plan(occ, bad)


def test_audit_M4_rf_validator_new_checks():
    occ, tgt = inst(46, 0.55, 2)
    r = plan(occ, tgt)
    cfg, rfd = r.profile.cfg, r.profile.rf
    good = r.schedule()
    assert rf.validate_schedule(good, occ, cfg, tgt, rf=rfd)["ok"]
    k = next(i for i, s in enumerate(good["moves"]) if any(a["f_end_MHz"] != a["f_start_MHz"] for a in s["row_tones"] + s["col_tones"]))
    for mut in ("offlattice", "fast", "ramp", "window"):
        s = r.schedule()
        seg = s["moves"][k]
        if mut == "offlattice":
            seg["row_tones"][0]["f_start_MHz"] += 0.4 * s["pitch_um"] / s["um_per_MHz"]
        elif mut == "fast":
            seg["t_move_us"] = 0.01
        elif mut == "ramp":
            seg["t_pick_us"] = -1.0
        else:
            s["f_min_MHz"], s["f_max_MHz"] = -1e6, 1e6
            seg["row_tones"][0]["f_end_MHz"] = rfd["f_max_MHz"] + 50
        assert not rf.validate_schedule(s, occ, cfg, tgt, rf=rfd)["ok"], mut


def test_audit_M2_darmstadt_deterministic_uses_calibrated_candidate():
    occ, tgt = inst(46, 0.55, 5)
    a = plan(occ, tgt, profile="darmstadt_mla_2026")
    b = plan(occ, tgt, profile="darmstadt_mla_2026")
    assert [(m.rows, m.cols, m.dr, m.dc) for m in a.moves] == [(m.rows, m.cols, m.dr, m.dc) for m in b.moves]
    rt = rt_core.plan_rt(occ, tgt, a.profile.cfg)
    assert a.stats["expected_losses"] <= fast_score(occ, rt.moves, tgt, a.profile.cfg)["expected_losses"] + 1e-9


def test_rf_window_must_be_positive():
    d = json.load(open(rt_core.__file__.replace("rt_core.py", "profiles/spec_default.json")))
    d["params"]["f_center_MHz"]["value"] = 50.0
    with pytest.raises(ProfileError):
        profile_from_dict(d)
