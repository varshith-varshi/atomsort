"""
v5 planner: v4-rt + T2 (move-overhead-aware settings) + S2 (parallel relay batching) + S1 (portfolio selector).

Every piece sits behind a flag; v4-rt itself (atomsort/v4/rt_core.py) is called unchanged.

T2  The planner is told the hardware time profile (TimeProfile: ramps, a_max, v_max, motion shape, tau). From it,
    `overhead_ratio` computes kappa = the vacuum loss of one extra AOD move over the whole array, divided by the
    hand-off loss of one extra pick-up/drop pair:
        kappa = n_atoms * t_move(d_typ) / tau  /  (-2 ln s_handoff),   d_typ = 1 site
    kappa << 1: moves are cheap, pick-ups are expensive (spec timing): keep v4's short supply chains.
    kappa >~ 1: every move costs more than a pick-up (realistic ramps): longer supply chains (fewer relays).
    The supply-chain length mc and the S2 window are read from a policy table indexed by kappa, tuned on the NEW
    dev set only (experiments/m3/tune_dev.py -> atomsort/v5/policy.json).
S2  `batching.batch_plan_fast` merges independent single-atom relay segments into shared AOD moves.
S1  Choose among {v5 core, lr1, tetris}:
      mode "gate": a rule on cheap features (model, hole fraction, kappa), tuned on dev; runs ONE planner.
      mode "all" : runs all candidates and keeps the lowest analytic expected loss, scored with the compiled v4
                   scorer under the bang-bang version of the profile (exact for profiles without velocity cap).
    The cost of selection (feature computation, or the extra planners) is inside the measured planning time.
    lr1 and tetris plan only full rectangular targets. For any other target shape (rings, checkerboards, zones) S1 uses
    the core instead: the gate's lr1/tetris choice is overridden (recorded in Plan.info["gate_override"]), and "all"
    mode skips them. Rectangular targets are unaffected (plans bit-identical to before this rule).
"""
from __future__ import annotations
import json, math, os, time
import numpy as np

from ..model.move import Plan
from ..v4.rt_core import plan_rt
from .batching import batch_plan_fast
from .timemodel import TimeProfile, digest, CompactDigest

HERE = os.path.dirname(__file__)
POLICY_PATH = os.path.join(HERE, "policy.json")      # written by experiments/m3/tune_dev.py and tune_scaling.py
_POLICY = None


def load_policy(path=None):
    global _POLICY
    if path is not None:
        return json.load(open(path))
    if _POLICY is None:
        _POLICY = json.load(open(POLICY_PATH))
    return _POLICY


def profile_from_cfg(cfg):
    return TimeProfile(name="cfg", t_pick=cfg.t_pick, t_drop=cfg.t_drop, a_max=cfg.a_max, tau=cfg.tau_vacuum)


def overhead_ratio(n_atoms, cfg, prof: TimeProfile):
    t_move = prof.t_pick + prof.t_drop + float(prof.motion_time(1.0))
    return n_atoms * t_move / prof.tau / (-2.0 * math.log(cfg.s_handoff))


def features(occ, target, cfg, prof):
    n = int(occ.sum())
    holes = int((target & ~occ).sum())
    return dict(model="U" if cfg.uniform_displacement else "P", n_atoms=n, hole_frac=holes / max(1, int(target.sum())),
                fill=n / occ.size, kappa=overhead_ratio(n, cfg, prof))


def _lookup(table, kappa):
    """table: list of [kappa_upper, value] sorted by kappa_upper; the last entry's upper bound is ignored."""
    for ub, v in table:
        if kappa < ub:
            return v
    return table[-1][1]


def plan_core(occ, target, cfg, mc=2, window=16, batch=True):
    """v4-rt with supply chain length mc, then S2 batching (window; 0 or batch=False = off)."""
    p = plan_rt(occ, target, cfg, mc=mc)
    info = dict(p.info)
    moves = p.moves
    if batch and window > 0:
        moves, bi = batch_plan_fast(occ, moves, cfg, target, window=window)
        info.update(bi)
    info.update(mc=mc, window=window)
    return Plan(moves, "v5-core", info)


def _ref(name):
    from ..eval.benchmark import get_planner
    return get_planner(name)


RECT_ONLY = ("lr1", "tetris")      # S1 candidates whose two-phase line planning needs a full rectangular target


def _is_rect(target):
    """True if the target mask is one full rectangle (the only shape lr1 and tetris can plan)."""
    from ..model.target import target_bbox
    if not target.any():
        return True
    return target_bbox(target)[4]


def gate_choice(feat, policy):
    """S1 gate: returns 'core' | 'lr1' | 'tetris'. Rules are evaluated in order; first match wins."""
    for rule in policy["gate"][feat["model"]]:
        ok = True
        for key, op, val in rule["if"]:
            x = feat[key]
            ok &= (x < val) if op == "<" else (x >= val)
        if ok:
            return rule["then"]
    return "core"


def plan_v5(occ, target, cfg, prof: TimeProfile | None = None, t2=True, s2=True, s1="gate", policy=None):
    """The v5 planner. Flags: t2 (overhead-aware mc/window), s2 (batching), s1 in {None, 'gate', 'all'}."""
    t0 = time.perf_counter()
    occ = np.ascontiguousarray(occ, dtype=bool)
    target = np.ascontiguousarray(target, dtype=bool)
    prof = prof or profile_from_cfg(cfg)
    pol = policy or load_policy()
    f = features(occ, target, cfg, prof)
    mc = _lookup(pol["t2_mc"][f["model"]], f["kappa"]) if t2 else 2
    win = (_lookup(pol["s2_window"][f["model"]], f["kappa"]) if t2 else pol["s2_window_default"]) if s2 else 0
    rect = _is_rect(target)
    override = None
    if s1 == "gate":
        ch = gate_choice(f, pol)
        if ch in RECT_ONLY and not rect:                  # lr1 / tetris accept only full rectangles
            override, ch = f"gate chose {ch}; target is not a rectangle -> core", "core"
        best = plan_core(occ, target, cfg, mc, win, s2) if ch == "core" else _ref(ch)(occ, target, cfg)
        chosen = ch
    elif s1 == "all":
        best, bE, chosen = None, None, None
        from ..v4.fastcheck import fast_score            # compiled scorer (bang-bang version of the profile)
        scfg = cfg.replace(t_pick=prof.t_pick, t_drop=prof.t_drop, a_max=prof.a_max, tau_vacuum=prof.tau)
        for ch in ("core", "lr1", "tetris"):
            if ch in RECT_ONLY and not rect:
                continue
            p = plan_core(occ, target, cfg, mc, win, s2) if ch == "core" else _ref(ch)(occ, target, cfg)
            sc = fast_score(occ, p.moves, target, scfg)
            E = sc["expected_losses"] if sc["filled"] else math.inf
            if bE is None or E < bE:
                best, bE, chosen = p, E, ch
    else:
        best, chosen = plan_core(occ, target, cfg, mc, win, s2), "core"
    info = dict(getattr(best, "info", {}) or {})
    info.update(chosen=chosen, kappa=f["kappa"], mc=mc, window=win, plan_time_s=time.perf_counter() - t0)
    if override:
        info["gate_override"] = override
    return Plan(best.moves, "v5", info)
