"""
AtomSort v6 planner: v5 (unchanged, atomsort/v5/planner.py) + the v6 line planners (atomsort/v6/line.py) + a retuned
S1 selector. v6 only ever runs OUR planners (v5 core, lr1, LP2, LP3, LP4); where v5's gate would hand the array to Tetris,
v6 uses its line planner instead. Rule (parameters in atomsort/v6/policy.json, tuned on DEV sets only,
experiments/m6/tune_selector.py):

    non-rectangular target            -> LP if kappa >= k_shape else v5 core
    n_atoms >= n_big or kappa >= k_lp -> LP
    else                              -> v5's own gate (core / lr1; 'tetris' -> LP)
    LP = LP2 if U model and n_atoms <= n_eng, else LP4 (LP3 in the better of two orientations) if n_atoms <= n_orient,
         else LP3

kappa is v5's move-overhead ratio (vacuum loss of one extra AOD move / hand-off loss of one pick-up pair) for the
hardware time profile the planner is told.
"""
from __future__ import annotations
import json, math, os, time
import numpy as np

from ..model.move import Plan
from ..model.target import target_bbox
from ..v5.planner import features, gate_choice, load_policy as load_v5_policy, plan_core, _lookup, profile_from_cfg
from .line import plan_line2, plan_line3, plan_line4

HERE = os.path.dirname(__file__)
_POL = None


def load_policy(path=None):
    global _POL
    if path is not None:
        return json.load(open(path))
    if _POL is None:
        # ATOMSORT_V6_POLICY selects another frozen policy file (used to evaluate test set 1 with the round-1 policy
        # and test set 2 with the round-2 policy while both evaluations ran); default: the shipped policy.json
        _POL = json.load(open(os.environ.get("ATOMSORT_V6_POLICY", os.path.join(HERE, "policy.json"))))
    return _POL


def _inf(x):
    return math.inf if x is None else x


def is_rect(target):
    return (not target.any()) or bool(target_bbox(target)[4])


def decide(feat, rect, pol, v5pol):
    """Round-2 rule (policy "_version": 2): thresholds on kappa and n_atoms depend on the loading fraction
    f = n_atoms / n_sites (feat["fill"], from the image). Round-1 policies (no "_version") use one threshold each."""
    p = pol[feat["model"]]
    if feat["model"] == "U" and feat["n_atoms"] <= _inf(p["n_eng"]):
        lp = "lp2"
    elif feat["n_atoms"] <= _inf(p.get("n_orient", 0)):
        lp = "lp4"
    else:
        lp = "lp3"
    if not rect:
        return (lp, "non-rectangular target, kappa >= k_shape") if feat["kappa"] >= _inf(p["k_shape"]) else \
            ("core", "non-rectangular target, kappa < k_shape")
    if pol.get("_version", 1) >= 3:
        # v7 fix: three loading bands f < f1 <= f < f2 <= f, each with its own thresholds
        band = 0 if feat["fill"] < p["f1"] else (1 if feat["fill"] < p["f2"] else 2)
        n_big = _inf(p["n_big"][band]); k_lp = _inf(p["k_lp"][band]); k_max = _inf(p.get("k_max", [None] * 3)[band])
        if feat["n_atoms"] >= n_big and feat["kappa"] <= k_max:
            return lp, "n_atoms >= n_big (band), kappa <= k_max"
        n_big = math.inf
    elif pol.get("_version", 1) >= 2:
        hi = feat["fill"] >= p["f_split"]
        n_big = _inf(p["n_big_hi"] if hi else p["n_big_lo"])
        k_lp = _inf(p["k_lp_hi"] if hi else p["k_lp_lo"])
    else:
        n_big, k_lp = _inf(p["n_big"]), _inf(p["k_lp"])
    if feat["n_atoms"] >= n_big:
        return lp, "n_atoms >= n_big"
    if feat["kappa"] >= k_lp:
        return lp, "kappa >= k_lp"
    g = gate_choice(feat, v5pol)
    if g == "tetris":
        return lp, "v5 gate chose tetris -> own line planner"
    return g, "v5 gate"


def plan_v6(occ, target, cfg, prof=None, policy=None, force=None):
    """force: run one candidate ('core', 'lr1', 'lp2', 'lp3') regardless of the rule (for ablations)."""
    t0 = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=bool)
    target = np.ascontiguousarray(target, dtype=bool)
    prof = prof or profile_from_cfg(cfg)
    pol = policy or load_policy()
    v5pol = load_v5_policy()
    f = features(occ, target, cfg, prof)
    rect = is_rect(target)
    ch, why = (force, "forced") if force else decide(f, rect, pol, v5pol)
    if ch in ("lp2", "lp3", "lp4") and (cfg.max_row_tones is not None or cfg.max_col_tones is not None
                                         or cfg.min_tone_sep_sites > 1):
        ch, why = "core", "tone budget / tone separation set: line planners do not enforce it -> v5 core"
    if ch == "core":
        mc = _lookup(v5pol["t2_mc"][f["model"]], f["kappa"]); win = _lookup(v5pol["s2_window"][f["model"]], f["kappa"])
        best = plan_core(occ, target, cfg, mc, win, True)
    elif ch == "lr1":
        from ..eval.benchmark import get_planner
        best = get_planner("lr1")(occ, target, cfg)
    elif ch == "lp2":
        best = plan_line2(occ, target, cfg)
    elif ch == "lp4":
        best = plan_line4(occ, target, cfg)
    else:
        best = plan_line3(occ, target, cfg)
    info = dict(getattr(best, "info", {}) or {})
    info.update(chosen=ch, reason=why, kappa=f["kappa"], plan_time_s=time.perf_counter() - t0)
    return Plan(best.moves, "v6", info)
