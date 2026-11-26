"""
v4 benchmark: identical instances, ground-truth checker and metrics as the
v3 harness (eval/v3_bench.run_instance -- planning time charged as vacuum
loss, frozen v1 strict checker on every plan), plus the v4 planners.

    python -m atomsort.v4.bench --suite dev   [--planners a,b] [--seeds 20]
    python -m atomsort.v4.bench --suite large --heldout

Writes results/v4_<suite>[_heldout]<tag>_{raw,summary}.csv.
"""
from __future__ import annotations
import argparse
import os
import time
from multiprocessing import Pool

from . import anytime  # noqa: F401  (registers v4-* planners)
from ..eval.v3_bench import run_instance
from ..eval.table import write_csv, group_summary
from ..eval.benchmark import HELDOUT_OFFSET, KEYS

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")
DEV = ["tetris", "tetris-rr3", "lr1", "v3b", "v3b-x", "v4-rt", "v4-x", "v4-any5", "v4-any10", "v4-any20", "v4-any50"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="dev", choices=["dev", "large", "large70"])
    ap.add_argument("--seeds", type=int, default=None)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--heldout", action="store_true")
    ap.add_argument("--planners", default=None)
    ap.add_argument("--tag", default="")
    ap.add_argument("--fb", type=int, default=3, help="feedback rounds (0 = off)")
    a = ap.parse_args(argv)
    pl = a.planners.split(",") if a.planners else DEV
    off = HELDOUT_OFFSET if a.heldout else 0
    N = 70 if a.suite == "large70" else 46
    seeds = a.seeds or {"dev": 20, "large": 200, "large70": 50}[a.suite]
    jobs = [(m, N, p, 0.6, off + s, pl, a.fb) for m in ("U", "P") for p in (0.5, 0.55, 0.6) for s in range(seeds)]
    print(f"v4 suite={a.suite}: {len(jobs)} instances x {len(pl)} planners, {a.procs} procs", flush=True)
    rows = []
    t0 = time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run_instance, jobs, chunksize=1)):
            rows.extend(r)
            if (k + 1) % max(1, len(jobs) // 20) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    name = f"v4_{a.suite}" + ("_heldout" if a.heldout else "") + a.tag
    write_csv(os.path.join(RESULTS, f"{name}_raw.csv"), rows)
    write_csv(os.path.join(RESULTS, f"{name}_summary.csv"), group_summary(rows, KEYS))
    print("wrote", name)


if __name__ == "__main__":
    main()
