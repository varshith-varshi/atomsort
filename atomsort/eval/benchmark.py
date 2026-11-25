"""
Benchmark harness.

    python -m atomsort.eval.benchmark --suite main      # sizes x fill x target ratio, 200 seeds
    python -m atomsort.eval.benchmark --suite scaling   # planning-time scaling to ~5000 atoms
    python -m atomsort.eval.benchmark --suite exact     # tiny grids vs exhaustive optimum
    python -m atomsort.eval.benchmark --suite quick     # 2-minute smoke version of main

Every plan is replayed through the ground-truth legality checker; an
illegal plan aborts the run (it never happened in our runs).  Outputs go to
results/<suite>_raw.csv (one row per instance x planner) and
results/<suite>_summary.csv (mean and std per group).
"""
from __future__ import annotations
import argparse
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

from ..config import Config
from ..model import random_occupancy, centered_square, side_for_ratio, validate_plan, analyse_plan
from ..bounds import lower_bounds
from ..planners import REGISTRY
from ..simulate import run_with_feedback
from .table import write_csv, group_summary

RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "results")

AMV = ["amv-Hungarian", "amv-ParallelHungarian", "amv-ParallelLBAP", "amv-BalanceAndCompact",
       "amv-BCv2", "amv-GeneralizedBalance"]
AMV += [a + "+m" for a in AMV]          # "+m": consecutive unit steps of one atom merged into straight moves
MAIN_PLANNERS = ["endres", "tetris", "tetris-repair", "shuttle", "hungarian", "parhungarian", "hung-batch",
                 "lr1-loss", "lr1-contig", "lr1-single", "lr1-norepair", "lr1-portfolio3", "lr1"]
# skip above this N because planning time is impractical (reported in RESULTS.md)
SLOW = {"hung-batch": 30, "parhungarian": 50, "amv-ParallelLBAP": 20, "amv-ParallelHungarian": 46,
        "amv-ParallelLBAP+m": 20, "amv-ParallelHungarian+m": 46}
HELDOUT_OFFSET = 100_000      # final results use seeds >= this; development only ever used seeds < 1000


def get_planner(name):
    if name.startswith("amv-"):
        from ..external.atommovr_adapter import make_planner
        if name.endswith("+m"):
            return make_planner(name[4:-2], merge=True)
        return make_planner(name[4:])
    return REGISTRY[name]


def _cfg(model):
    return Config(uniform_displacement=(model == "U"))


def run_instance(job):
    model, N, p, ratio, seed, planners, feedback, with_emd = job
    cfg = _cfg(model)
    L = side_for_ratio(N, ratio)
    rng = np.random.default_rng([seed, N, int(p * 1000), int(ratio * 1000)])
    occ = random_occupancy(N, p, rng)
    tgt = centered_square(N, L)
    lb = lower_bounds(occ, tgt, cfg, with_emd=with_emd)
    rows = []
    for name in planners:
        if N > SLOW.get(name, 10 ** 9):
            continue
        t0 = time.perf_counter()
        fn = get_planner(name)
        plan = fn(occ, tgt, cfg)
        tp = time.perf_counter() - t0
        v = validate_plan(occ, plan, cfg, tgt)
        if not v["legal"]:
            raise RuntimeError(f"ILLEGAL PLAN {name} {job}: {v['reason']}")
        a = analyse_plan(occ, plan, tgt, cfg, check=False)
        row = dict(model=model, N=N, p=p, ratio=ratio, L=L, seed=seed, planner=name,
                   atoms=int(occ.sum()), holes=lb["holes"], feasible=lb["feasible"],
                   plan_time_ms=tp * 1e3, n_steps=a["n_moves"], n_atom_moves=a["n_handoffs"],
                   target_handoffs=a["target_handoffs"], atoms_moved=a["atoms_moved"],
                   sort_time_ms=a["sort_time"] * 1e3, atom_distance=a["atom_distance"],
                   exp_losses=a["expected_losses"], exp_losses_target=a["expected_losses_in_target"],
                   filled_noiseless=a["filled"], p_success_1round=a["p_success"],
                   time_lb_ms=lb["time_lb"] * 1e3, emd=lb["emd"], bottleneck=lb["bottleneck"],
                   p_success_ub=lb["p_success_ub"], chosen=plan.info.get("chosen", name),
                   native_steps=plan.info.get("native_steps", a["n_moves"]))
        if feedback:
            fb = run_with_feedback(occ, tgt, fn, cfg, rng=[seed, 7, N], rounds=feedback)
            later = fb["plan_times"][1:]
            row.update(success_fb=fb["success"], rounds_fb=fb["rounds"],
                       sort_time_fb_ms=fb["sort_time"] * 1e3, cycle_time_fb_ms=fb["cycle_time"] * 1e3,
                       plan_time_fb_total_ms=fb["plan_time"] * 1e3,
                       plan_time_later_max_ms=(max(later) * 1e3 if later else 0.0))
        rows.append(row)
    return rows


def run_jobs(jobs, procs):
    out = []
    t0 = time.time()
    with Pool(procs) as pool:
        for k, rows in enumerate(pool.imap_unordered(run_instance, jobs, chunksize=1)):
            out.extend(rows)
            if (k + 1) % max(1, len(jobs) // 20) == 0:
                print(f"  {k + 1}/{len(jobs)} instances  ({time.time() - t0:.0f}s)", flush=True)
    return out


KEYS = ["model", "N", "p", "ratio", "L", "planner"]


def suite_jobs(suite, seeds, off=0):
    allp = MAIN_PLANNERS + AMV
    if suite == "dev":     # development set at >= 1000 atoms (dev seeds only)
        return [(model, N, p, 0.6, off + s, allp, 3, True)
                for model in ("U", "P") for N in (46, 50) for p in (0.5, 0.55, 0.6) for s in range(seeds)]
    if suite == "large":   # the >= 1000-atom acceptance set (use --heldout for final numbers)
        return [(model, 46, p, 0.6, off + s, allp, 3, True)
                for model in ("U", "P") for p in (0.5, 0.55, 0.6) for s in range(seeds)]
    if suite == "large70":  # supplementary 2700-2900-atom set (50 seeds: compute budget, see DECISION_LOG I-19)
        return [(model, 70, p, 0.6, off + s, allp, 3, True)
                for model in ("U", "P") for p in (0.5, 0.55, 0.6) for s in range(seeds)]
    if suite == "main":
        jobs = []
        for model in ("U", "P"):
            for N in (10, 20, 30, 50):
                for p in (0.5, 0.55, 0.6):
                    for ratio in (0.5, 0.6):
                        for s in range(seeds):
                            jobs.append((model, N, p, ratio, off + s, allp, 3, True))
        return jobs
    if suite == "targets":   # target-size sweep at N = 30
        return [(model, 30, p, ratio, off + s, allp, 3, True)
                for model in ("U", "P") for p in (0.5, 0.6) for ratio in (0.4, 0.5, 0.6, 0.7)
                for s in range(seeds)]
    if suite == "scaling":
        pl = ["endres", "tetris", "shuttle", "hungarian", "lr1-loss", "lr1"]
        return [(model, N, 0.5, 0.6, off + s, [q for q in pl if not (q == "hungarian" and N > 50)], 0, False)
                for model in ("U", "P") for N in (10, 20, 30, 40, 50, 70, 85, 100) for s in range(seeds)]
    if suite == "quick":
        return [(model, N, 0.55, 0.6, off + s, allp, 3, True)
                for model in ("U", "P") for N in (10, 20, 30) for s in range(seeds)]
    raise ValueError(suite)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="quick", choices=["main", "targets", "scaling", "quick", "exact", "dev", "large", "large70"])
    ap.add_argument("--heldout", action="store_true", help="use the held-out seed range (final results only)")
    ap.add_argument("--planners", default=None, help="comma-separated subset of planners")
    ap.add_argument("--tag", default="", help="suffix for output files")
    ap.add_argument("--seeds", type=int, default=None)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    a = ap.parse_args(argv)
    os.makedirs(RESULTS, exist_ok=True)
    if a.suite == "exact":
        from .exact_eval import run_exact
        rows = run_exact(a.seeds or 40, a.procs)
        write_csv(os.path.join(RESULTS, "exact_raw.csv"), rows)
        summ = group_summary(rows, ["N", "L", "planner"])
        write_csv(os.path.join(RESULTS, "exact_summary.csv"), summ)
        for r in summ:
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if not k.endswith("_std")})
        return
    seeds = a.seeds or {"main": 200, "targets": 200, "scaling": 20, "quick": 10, "dev": 10, "large": 200, "large70": 50}[a.suite]
    jobs = suite_jobs(a.suite, seeds, HELDOUT_OFFSET if a.heldout else 0)
    if a.planners:
        keep = a.planners.split(",")
        jobs = [j[:5] + ([p for p in j[5] if p in keep],) + j[6:] for j in jobs]
    # big instances first -> better load balance
    jobs.sort(key=lambda j: -j[1])
    print(f"suite={a.suite}: {len(jobs)} instances, {a.procs} processes", flush=True)
    rows = run_jobs(jobs, a.procs)
    name = a.suite + ("_heldout" if a.heldout else "") + a.tag
    write_csv(os.path.join(RESULTS, f"{name}_raw.csv"), rows)
    write_csv(os.path.join(RESULTS, f"{name}_summary.csv"), group_summary(rows, KEYS))
    print("wrote", os.path.abspath(RESULTS))


if __name__ == "__main__":
    main()
