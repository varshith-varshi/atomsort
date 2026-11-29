"""
AtomSort v7 = v6 + the optional gap-transport hardware model (atomsort/model/gap.py) + the GT3 planner
(atomsort/v7/gt3.py) + a U-model selector fix.

plan_v7(occ, target, cfg, prof):
  * hardware without gap transport, or the U move model: v6 (plan_v6) with the v7 selector policy (policy.json: the
    v6 rule with a third loading band, tuned on DEV only with a 1 % per-cell guard against v6);
  * gap transport + per-tone displacements (P model): a rule chooses between
        GT3-S  (multi-line transfers, wide search; small arrays),
        GT3-L  (single-line transfers, narrow search; fast for large arrays), and
        v6     (ordinary moves; best when moves are slow and arrays large),
    from the number of atoms and v5's move-overhead ratio kappa (gap_rule in policy.json; DEV only).
The planner never runs a reference planner.
"""
from __future__ import annotations
import json, os, time
import numpy as np

from ..v5.planner import features, overhead_ratio
from ..v6.planner import plan_v6
from .gt3 import plan_gt3

HERE = os.path.dirname(__file__)
GT3_S = dict(lam0=10.0, alpha=0.3, ratio=True, window=6, reach=6, qmax=10, refresh_every=64)
GT3_L = dict(lam0=10.0, alpha=0.3, ratio=True, window=2, reach=1, qmax=1, refresh_every=64)
_POL = None


def load_policy():
    global _POL
    if _POL is None:
        p = os.environ.get("ATOMSORT_V7_POLICY", os.path.join(HERE, "policy.json"))
        _POL = json.load(open(p)) if os.path.exists(p) else {}
    return _POL


_POL6 = None


def _v6_policy():
    """The v6 selector rule used by v7 when there is no gap transport (v7 U-model fix); None = v6's own policy."""
    global _POL6
    pol = load_policy()
    if _POL6 is None and pol.get("v6_policy"):
        _POL6 = json.load(open(os.path.join(HERE, pol["v6_policy"])))
    return _POL6


def gap_choice(n_atoms, kappa, pol):
    g = pol.get("gap_rule", {"n_s": 4000, "n_l": None, "k_l": None})
    inf = lambda v: float("inf") if v is None else v
    if n_atoms <= inf(g["n_s"]):
        return "gt3-s"
    if n_atoms <= inf(g["n_l"]) or kappa <= inf(g["k_l"]):
        return "gt3-l"
    return "v6"


def plan_v7(occ, target, cfg, prof=None, force=None):
    t0 = time.perf_counter()
    occ = np.asarray(occ, bool); target = np.asarray(target, bool)
    gap = bool(getattr(cfg, "gap_transport", False)) and not cfg.uniform_displacement
    if not gap:
        pol6 = _v6_policy()
        p = plan_v6(occ, target, cfg, prof, policy=pol6) if pol6 is not None else plan_v6(occ, target, cfg, prof)
        p.info["v7_choice"] = "v6"
        return p
    n = int(occ.sum())
    kappa = overhead_ratio(n, cfg, prof) if prof is not None else 0.0
    ch = force or gap_choice(n, kappa, load_policy())
    if ch == "v6":
        p = plan_v6(occ, target, cfg, prof)
    else:
        p = plan_gt3(occ, target, cfg, **(GT3_S if ch == "gt3-s" else GT3_L))
        if not p.info["complete"]:
            p6 = plan_v6(occ, target, cfg, prof)
            if p6.info.get("complete"):
                p, ch = p6, "v6"
    p.info["v7_choice"] = ch
    p.info["plan_time_s"] = time.perf_counter() - t0
    return p
