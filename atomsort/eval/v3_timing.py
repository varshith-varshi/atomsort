"""
Idle-machine planning-time pass (DECISION_LOG V2-13 / audit M1): run ALONE,
single process, after all benchmarks have finished.

    python -m atomsort.eval.v3_timing [--seeds 20]

For every planner: warm-up once, then on each instance the MIN of 3 timed
plans (wall clock, perf_counter).  Instances: the held-out acceptance set
(N = 46, p in {0.5, 0.55, 0.6}, both move models, first ``--seeds`` held-out
seeds) plus a scaling sweep N = 20 ... 100 (p = 0.5) for the real-time planners.
Writes results/v3_timing_raw.csv and prints medians / p90.
"""
from __future__ import annotations
import argparse
import os
import time
import numpy as np

from ..config_v2 import V2Config
from ..model import random_occupancy, centered_square, side_for_ratio
from ..planners import REGISTRY
from ..planners import v2_paths, v2_hybrid, v3_supply, v3_fast  # noqa: F401
from .table import write_csv
from .benchmark import HELDOUT_OFFSET

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")
ACC = ["v3b", "v3b-x", "tetris", "tetris-rr3", "lr1", "lr1-loss", "endres", "shuttle", "hungarian", "parhungarian"]
SCALE = ["v3b", "v3b-x", "tetris", "lr1", "shuttle"]


def instance(N, p, seed, ratio=0.6):
    rng = np.random.default_rng([seed, N, int(p * 1000), int(ratio * 1000)])
    return random_occupancy(N, p, rng), centered_square(N, side_for_ratio(N, ratio))


def tmin(fn, occ, tgt, cfg, reps=3):
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(occ, tgt, cfg)
        best = min(best, time.perf_counter() - t0)
    return best


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    a = ap.parse_args(argv)
    rows = []
    for model in ("U", "P"):
        cfg = V2Config(uniform_displacement=(model == "U"))
        for name in ACC:
            fn = REGISTRY[name]
            o, t = instance(16, 0.55, 1); fn(o, t, cfg)          # warm-up (JIT)
            for p in (0.5, 0.55, 0.6):
                for s in range(a.seeds):
                    occ, tgt = instance(46, p, HELDOUT_OFFSET + s)
                    rows.append(dict(suite="acceptance", model=model, N=46, p=p, seed=HELDOUT_OFFSET + s,
                                     planner=name, atoms=int(occ.sum()), plan_ms=1e3 * tmin(fn, occ, tgt, cfg)))
            v = np.array([r["plan_ms"] for r in rows if r["planner"] == name and r["model"] == model and r["suite"] == "acceptance"])
            print(f"{model} {name:12s} median {np.median(v):8.2f} ms  p90 {np.percentile(v, 90):8.2f}  max {v.max():8.2f}", flush=True)
        for name in SCALE:
            fn = REGISTRY[name]
            for N in (20, 30, 46, 70, 85, 100):
                ts = []
                for s in range(5):
                    occ, tgt = instance(N, 0.5, HELDOUT_OFFSET + s)
                    ts.append(1e3 * tmin(fn, occ, tgt, cfg))
                    rows.append(dict(suite="scaling", model=model, N=N, p=0.5, seed=HELDOUT_OFFSET + s, planner=name,
                                     atoms=int(occ.sum()), plan_ms=ts[-1]))
                print(f"  scaling {model} {name:8s} N={N:3d} median {np.median(ts):8.2f} ms", flush=True)
    write_csv(os.path.join(RESULTS, "v3_timing_raw.csv"), rows)
    print("wrote v3_timing_raw.csv")


if __name__ == "__main__":
    main()
