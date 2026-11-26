"""
Per-profile calibration of the anytime planner's value-of-computation priors
(DECISION_LOG V4-3).  Runs every candidate on DEVELOPMENT instances (seeds
0..k-1, never the held-out range) for a hardware profile and records the mean
relative expected-loss reduction over the v4-rt incumbent and the run time.

    python -m atomsort.v4.calibrate cryo_pasqal_2026 [--N 46 --seeds 6]

writes atomsort/v4/profiles/<name>.priors.json, which atomsort.v4.api.plan
loads automatically for that profile.
"""
from __future__ import annotations
import argparse
import json
import os
import time
import numpy as np

from ..model import random_occupancy, centered_square, side_for_ratio
from .profiles import load_profile, PROFILE_DIR
from .anytime import CANDIDATES
from .fastcheck import fast_score


def calibrate_priors(profile, N=46, seeds=6, ps=(0.5, 0.55, 0.6)):
    prof = load_profile(profile)
    cfg = prof.cfg
    o = random_occupancy(16, 0.55, 1)
    for f in CANDIDATES.values():
        f(o, centered_square(16, 10), cfg)                       # JIT warm-up
    L = {k: [] for k in CANDIDATES}
    T = {k: [] for k in CANDIDATES}
    for p in ps:
        for s in range(seeds):
            rng = np.random.default_rng([s, N, int(p * 1000), 600])
            occ = random_occupancy(N, p, rng)
            tgt = centered_square(N, side_for_ratio(N, 0.6))
            for k, f in CANDIDATES.items():
                t0 = time.perf_counter()
                pl = f(occ, tgt, cfg)
                T[k].append((time.perf_counter() - t0) * 1e3 / occ.sum() * 1000)
                sc = fast_score(occ, pl.moves, tgt, cfg)
                L[k].append(sc["expected_losses"] if sc["filled"] else np.inf)
    inc = np.array(L["v4-rt"])
    pri = {k: float(np.maximum(0, inc - np.array(L[k])).mean() / inc.mean()) for k in CANDIDATES}
    cost = {k: float(np.median(T[k])) for k in CANDIDATES}
    return dict(profile=prof.name, N=N, seeds=seeds, gain=pri, ms_per_1000_atoms=cost)


def load_priors(name):
    path = os.path.join(PROFILE_DIR, f"{name}.priors.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("profile")
    ap.add_argument("--N", type=int, default=46)
    ap.add_argument("--seeds", type=int, default=6)
    a = ap.parse_args(argv)
    r = calibrate_priors(a.profile, a.N, a.seeds)
    name = load_profile(a.profile).name
    with open(os.path.join(PROFILE_DIR, f"{name}.priors.json"), "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
