"""
Idle-machine planning time at ~5000 atoms (paper, Phase A1; DECISION_LOG P-1).

The frozen v4 timing pass (atomsort/v4/timing.py) measures the ~1000-atom acceptance
set with 20 seeds but the N = 100 scaling point with only 5 seeds, too few for a
95th percentile.  This pass uses the SAME method (warm-up, then the median of 3
wall-clock runs per instance, single process; run ALONE) on 20 held-out seeds at
N = 100, p = 0.5, target 60x60 (~5000 atoms), U and P models.

    python -m atomsort.eval.timing5k [--seeds 20]

Writes results/timing5k_raw.csv and results/timing5k_summary.txt.
"""
from __future__ import annotations
import argparse
import os
import numpy as np

from ..config_v2 import V2Config
from ..planners.base import REGISTRY
from ..planners import v2_paths, v2_hybrid, v3_supply, v3_fast  # noqa: F401
from ..v4 import anytime  # noqa: F401
from ..v4.timing import instance, tmin
from .table import write_csv
from .benchmark import HELDOUT_OFFSET

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")
PLANNERS = ["v4-rt", "v3b", "tetris", "tetris-rr3", "lr1"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--N", type=int, default=100)
    a = ap.parse_args(argv)
    load0 = os.getloadavg()
    rows, lines = [], []
    for model in ("U", "P"):
        cfg = V2Config(uniform_displacement=(model == "U"))
        for name in PLANNERS:
            fn = REGISTRY[name]
            for N in (16, 46, a.N):
                o, t = instance(N, 0.5, 1); fn(o, t, cfg)                     # warm-up incl. this size (dev seed)
            for s in range(a.seeds):
                occ, tgt = instance(a.N, 0.5, HELDOUT_OFFSET + s)
                mn, md = tmin(fn, occ, tgt, cfg, both=True)
                rows.append(dict(model=model, N=a.N, p=0.5, seed=HELDOUT_OFFSET + s, planner=name,
                                 atoms=int(occ.sum()), plan_ms=1e3 * md, plan_ms_min3=1e3 * mn))
            v = np.array([r["plan_ms"] for r in rows if r["planner"] == name and r["model"] == model])
            ln = (f"{model} {name:10s} N={a.N}: median {np.median(v):8.2f} ms  p95 {np.percentile(v, 95):8.2f}  "
                  f"max {v.max():8.2f}")
            print(ln, flush=True); lines.append(ln)
    load1 = os.getloadavg()
    write_csv(os.path.join(RESULTS, "timing5k_raw.csv"), rows)
    with open(os.path.join(RESULTS, "timing5k_summary.txt"), "w") as f:
        f.write(f"load average at start {load0}, at end {load1} (cores: {os.cpu_count()})\n")
        f.write("\n".join(lines) + "\n")
    print("wrote timing5k_raw.csv")


if __name__ == "__main__":
    main()
