"""
v2 benchmark harness.  Same instances (same seed -> grid generator as v1
eval/benchmark.py), same metric names, so v2 rows can be paired seed-by-seed
with v1 rows (incl. atommovr) by eval/report.py.

    python -m atomsort.eval.v2_bench --suite dev   [--seeds 20]     # development seeds only
    python -m atomsort.eval.v2_bench --suite large --heldout        # final, SAME held-out set as v1

Every plan is replayed through the v2 validator (v1 checker for v1 moves,
X1 checker for PathMoves); illegal plans abort the run.
Planner names starting with 'v2x' run in the EXTENDED model X1; all others
in the ORIGINAL model.
"""
from __future__ import annotations
import argparse
import os
import time
from multiprocessing import Pool
import numpy as np

from ..config_v2 import V2Config
from ..model import random_occupancy, centered_square, side_for_ratio
from ..model.v2_eval import v2_validate, v2_analyse, v2_run_with_feedback
from ..bounds import lower_bounds
from ..planners import REGISTRY
from ..planners import v2_paths, v2_hybrid  # noqa: F401  (register v2 planners)
from .table import write_csv, group_summary
from .benchmark import HELDOUT_OFFSET, KEYS

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")
DEV_PLANNERS = ["tetris", "tetris-repair", "lr1", "v2o-relay-b", "v2o-port", "v2o-lr1r", "v2x-relay", "v2x-port"]


def run_instance(job):
    model, N, p, ratio, seed, planners, feedback = job
    L = side_for_ratio(N, ratio)
    rng = np.random.default_rng([seed, N, int(p * 1000), int(ratio * 1000)])   # identical to v1
    occ = random_occupancy(N, p, rng)
    tgt = centered_square(N, L)
    base = V2Config(uniform_displacement=(model == "U"))
    lb = lower_bounds(occ, tgt, base, with_emd=True)
    rows = []
    for name in planners:
        cfg = base.replace(allow_multisegment=name.startswith("v2x"))
        fn = REGISTRY[name]
        t0 = time.perf_counter()
        plan = fn(occ, tgt, cfg)
        tp = time.perf_counter() - t0
        v = v2_validate(occ, plan.moves, cfg, tgt)
        if not v["legal"]:
            raise RuntimeError(f"ILLEGAL PLAN {name} {job}: {v['reason']}")
        a = v2_analyse(occ, plan.moves, tgt, cfg)
        row = dict(model=model, N=N, p=p, ratio=ratio, L=L, seed=seed, planner=name,
                   hw_model=("X1" if name.startswith("v2x") else "original"),
                   atoms=int(occ.sum()), holes=lb["holes"], plan_time_ms=tp * 1e3, n_steps=a["n_moves"],
                   n_atom_moves=a["n_handoffs"], target_handoffs=a["target_handoffs"],
                   sort_time_ms=a["sort_time"] * 1e3, atom_distance=a["atom_distance"],
                   exp_losses=a["expected_losses"], filled_noiseless=a["filled"],
                   p_success_1round=a["p_success"], time_lb_ms=lb["time_lb"] * 1e3, emd=lb["emd"],
                   p_success_ub=lb["p_success_ub"], chosen=plan.info.get("chosen", name))
        if feedback:
            fb = v2_run_with_feedback(occ, tgt, fn, cfg, rng=[seed, 7, N], rounds=feedback)
            later = fb["plan_times"][1:]
            row.update(success_fb=fb["success"], rounds_fb=fb["rounds"], sort_time_fb_ms=fb["sort_time"] * 1e3,
                       cycle_time_fb_ms=fb["cycle_time"] * 1e3, plan_time_fb_total_ms=sum(fb["plan_times"]) * 1e3,
                       plan_time_later_max_ms=(max(later) * 1e3 if later else 0.0))
        rows.append(row)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="dev", choices=["dev", "large", "large70", "sens"])
    ap.add_argument("--seeds", type=int, default=None)
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--heldout", action="store_true")
    ap.add_argument("--planners", default=None)
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    pl = a.planners.split(",") if a.planners else DEV_PLANNERS
    off = HELDOUT_OFFSET if a.heldout else 0
    if a.suite == "dev":
        seeds = a.seeds or 20
        jobs = [(m, 46, p, 0.6, off + s, pl, 3) for m in ("U", "P") for p in (0.5, 0.55, 0.6) for s in range(seeds)]
    elif a.suite == "large":       # identical to v1 'large' (acceptance set)
        seeds = a.seeds or 200
        jobs = [(m, 46, p, 0.6, off + s, pl, 3) for m in ("U", "P") for p in (0.5, 0.55, 0.6) for s in range(seeds)]
    else:                          # identical to v1 'large70'
        seeds = a.seeds or 50
        jobs = [(m, 70, p, 0.6, off + s, pl, 3) for m in ("U", "P") for p in (0.5, 0.55, 0.6) for s in range(seeds)]
    print(f"v2 suite={a.suite}: {len(jobs)} instances x {len(pl)} planners, {a.procs} procs", flush=True)
    rows = []
    t0 = time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run_instance, jobs, chunksize=1)):
            rows.extend(r)
            if (k + 1) % max(1, len(jobs) // 20) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    name = f"v2_{a.suite}" + ("_heldout" if a.heldout else "") + a.tag
    write_csv(os.path.join(RESULTS, f"{name}_raw.csv"), rows)
    write_csv(os.path.join(RESULTS, f"{name}_summary.csv"), group_summary(rows, KEYS))
    print("wrote", name)


if __name__ == "__main__":
    main()
