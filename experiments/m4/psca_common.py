"""Shared helpers for the PSCA benchmark: idle-time tables and v5's planning-time rule (identical to M3).

v5 is evaluated exactly as experiments/m3/report_heldout.py and report_scaling.py do: the S1 gate is computed from
the instance features and the profile, the chosen candidate's stored plan is used, and its planning time is the sum of
the idle-machine component times it runs plus the gate overhead. psca_report checks that this reproduces the
published v5 numbers (results/m3/heldout_grid.csv, scaling_grid.csv) before using them.
"""
from __future__ import annotations
import csv, math, os

from atomsort.config_v2 import V2Config
from atomsort.v5.planner import overhead_ratio, load_policy, _lookup, gate_choice

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
M3 = os.path.join(ROOT, "results", "m3")
M4 = os.path.join(ROOT, "results", "m4")
CFGS = {m: V2Config(uniform_displacement=(m == "U")) for m in "UP"}


def _num(r, skip):
    return {k: float(v) for k, v in r.items() if k not in skip and v not in ("", None)}


def load_idle_heldout():
    """(model, p, seed) -> component times in ms (M3 idle table + PSCA idle table)."""
    idle = {}
    for r in csv.DictReader(open(os.path.join(M3, "idle_timing_heldout.csv"))):
        idle[(r["model"], float(r["p"]), int(r["seed"]))] = _num(r, ("model", "p", "seed"))
    for r in csv.DictReader(open(os.path.join(M4, "psca_idle_heldout.csv"))):
        idle[(r["model"], float(r["p"]), int(r["seed"]))].update(_num(r, ("model", "p", "seed")))
    return idle


def load_idle_scaling():
    T = {}
    for r in csv.DictReader(open(os.path.join(M3, "idle_timing_scaling.csv"))):
        T[(r["model"], int(r["N"]), float(r["p"]), int(r["seed"]))] = _num(r, ("model", "N", "p", "seed"))
    for r in csv.DictReader(open(os.path.join(M4, "psca_idle_scaling.csv"))):
        T[(r["model"], int(r["N"]), float(r["p"]), int(r["seed"]))].update(_num(r, ("model", "N", "p", "seed")))
    return T


def v5_key_ms(model, atoms, holes, target, t, prof, scaling=False):
    """(candidate key, planning ms) of v5's choice on one instance under `prof` (M3 rule)."""
    pol = load_policy()
    k = overhead_ratio(atoms, CFGS[model], prof)
    f = dict(model=model, kappa=k, hole_frac=holes / target, n_atoms=atoms, fill=0)
    mc = _lookup(pol["t2_mc"][model], k); w = _lookup(pol["s2_window"][model], k)
    if scaling and mc not in (2, 10):
        mc = 10 if mc > 2 else 2                 # as report_scaling.py (scaling candidates: mc in {2, 10})
    ch = gate_choice(f, pol)
    if ch == "core":
        return f"core{mc}w{w}", t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0.0) + t["gate"], ch
    return ch, t[ch] + t["gate"], ch


def charge(n_atoms, ms, tau):
    return n_atoms * (1 - math.exp(-ms / 1e3 / tau))
