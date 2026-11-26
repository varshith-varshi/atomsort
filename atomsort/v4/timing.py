"""
v4 idle-machine timing pass (run ALONE; single process):

    python -m atomsort.v4.timing [--seeds 20]

Per planner: warm-up, then per instance 3 wall-clock runs; plan_ms = MEDIAN of
the 3 (headline), plan_ms_min3 = their minimum (optimistic).
Acceptance set: first --seeds held-out seeds, N=46, p in {.5,.55,.6}, U and P.
Scaling: N = 20 ... 120 (p = 0.5; ~200 ... 7200 atoms).
Also records the machine load average at start/end, so a contaminated run is visible.
Writes results/v4_timing_raw.csv and results/v4_timing_summary.txt.
"""
from __future__ import annotations
import argparse
import os
import time
import numpy as np

from ..config_v2 import V2Config
from ..model import random_occupancy, centered_square, side_for_ratio
from ..planners.base import REGISTRY
from ..planners import v2_paths, v2_hybrid, v3_supply, v3_fast  # noqa: F401
from ..eval.table import write_csv
from ..eval.benchmark import HELDOUT_OFFSET
from . import anytime  # noqa: F401

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")
ACC = ["v4-rt", "v4-any10", "v3b", "tetris", "tetris-rr3", "lr1"]
SCALE = ["v4-rt", "v3b", "tetris"]


def instance(N, p, seed, ratio=0.6):
    rng = np.random.default_rng([seed, N, int(p * 1000), int(ratio * 1000)])
    return random_occupancy(N, p, rng), centered_square(N, side_for_ratio(N, ratio))


def tmin(fn, occ, tgt, cfg, reps=3, both=False):
    """min (and median) of ``reps`` wall-clock runs.  The min is optimistic for a
    real-time claim (audit); the median is recorded too and reported first."""
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(occ, tgt, cfg)
        ts.append(time.perf_counter() - t0)
    return (min(ts), float(np.median(ts))) if both else min(ts)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    a = ap.parse_args(argv)
    load0 = os.getloadavg()
    rows, lines = [], []
    for model in ("U", "P"):
        cfg = V2Config(uniform_displacement=(model == "U"))
        for name in ACC:
            fn = REGISTRY[name]
            for N in (16, 46):
                o, t = instance(N, 0.55, 1); fn(o, t, cfg)
            for p in (0.5, 0.55, 0.6):
                for s in range(a.seeds):
                    occ, tgt = instance(46, p, HELDOUT_OFFSET + s)
                    mn, md = tmin(fn, occ, tgt, cfg, both=True)
                    rows.append(dict(suite="acceptance", model=model, N=46, p=p, seed=HELDOUT_OFFSET + s,
                                     planner=name, atoms=int(occ.sum()), plan_ms=1e3 * md, plan_ms_min3=1e3 * mn))
            for p in (0.5, 0.55, 0.6, None):
                v = np.array([r["plan_ms"] for r in rows if r["planner"] == name and r["model"] == model
                              and r["suite"] == "acceptance" and (p is None or r["p"] == p)])
                ln = (f"{model} {name:10s} p={'all' if p is None else p}: median {np.median(v):7.2f} ms  "
                      f"p90 {np.percentile(v, 90):7.2f}  p99 {np.percentile(v, 99):7.2f}  max {v.max():7.2f}")
                print(ln, flush=True); lines.append(ln)
        for name in SCALE:
            fn = REGISTRY[name]
            for N in (20, 30, 46, 70, 100, 120):
                ts = []
                for s in range(5):
                    occ, tgt = instance(N, 0.5, HELDOUT_OFFSET + s)
                    ts.append(1e3 * tmin(fn, occ, tgt, cfg))
                    rows.append(dict(suite="scaling", model=model, N=N, p=0.5, seed=HELDOUT_OFFSET + s, planner=name,
                                     atoms=int(occ.sum()), plan_ms=ts[-1]))
                ln = f"  scaling {model} {name:8s} N={N:3d} (~{int(0.5 * N * N)} atoms) median {np.median(ts):8.2f} ms"
                print(ln, flush=True); lines.append(ln)
    load1 = os.getloadavg()
    write_csv(os.path.join(RESULTS, "v4_timing_raw.csv"), rows)
    with open(os.path.join(RESULTS, "v4_timing_summary.txt"), "w") as f:
        f.write(f"load average at start {load0}, at end {load1} (cores: {os.cpu_count()})\n")
        f.write("\n".join(lines) + "\n")
    print("wrote v4_timing_raw.csv")


if __name__ == "__main__":
    main()
