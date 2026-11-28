"""
PSCA benchmark, part 3: closed-loop Monte Carlo (imaging errors, repair rounds), the same harness as
experiments/m3/closedloop_check.py (its `loop`, same instances = first 20 new held-out seeds per cell, 10 MC
repetitions, common random numbers: the MC seed depends only on (instance, rep, profile, imaging), never on the
planner). PSCA's multi-cycle correction is exactly this loop: image -> plan on the image -> execute -> re-image ->
re-plan, up to 3 rounds, as for every other planner.

  python -m experiments.m4.psca_closedloop --procs 8

Profiles: spec, darmstadt, barredo (bang-bang, no velocity cap: the executor's time model is exact for them).
Output: results/m4/psca_closedloop.csv (one row per instance x rep x profile x imaging x planner).
"""
from __future__ import annotations
import argparse, csv, os, time
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.v5.timemodel import digest, CompactDigest
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.closedloop_check import loop, planner_fn, IMAGING, PROFS
from experiments.m3.gen_candidates import CONF, instance
from experiments.m4.psca_gen import OUT

PLANNERS = ["v5", "tetris", "tetris-repair", "psca", "psca-dop7", "psca-multi",
            "psca-repair", "psca-dop7-repair", "psca-multi-repair"]


def run(job):
    model, p, seed, reps = job
    occ, tgt = instance(p, seed)
    _, named = profiles()
    out = []
    for pn in PROFS:
        prof = named[pn]
        cfg = V2Config(uniform_displacement=(model == "U"), **prof.planner_overrides())
        for name in PLANNERS:
            f = planner_fn(name, prof)
            pl = f(occ, tgt, cfg)
            E = CompactDigest.of(digest(occ, pl.moves, tgt, cfg)).evaluate(prof)["exp_losses"]
            for im, ip in IMAGING.items():
                for k in range(reps):
                    rng = np.random.default_rng([seed, k, PROFS.index(pn), 7 if im == "default" else 3])  # as M3
                    r = loop(occ, tgt, f, cfg, dict(ip), rng)
                    out.append(dict(model=model, p=p, seed=seed, profile=pn, planner=name, imaging=im, rep=k,
                                    atoms=int(occ.sum()), analytic_E=E, mc_r1_lost=r["r1_lost"],
                                    mc_total_lost=r["total_lost"], success=int(r["success"]), rounds=r["rounds"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--reps", type=int, default=10)
    a = ap.parse_args(argv)
    S, I = CONF["sets"]["heldout"], CONF["instances"]
    jobs = [(m, p, S["seed_offset"] + s, a.reps) for m in I["models"] for p in I["p"] for s in range(a.seeds)]
    rows, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs)):
            rows += r
            if (k + 1) % 10 == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    with open(os.path.join(OUT, "psca_closedloop.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("wrote psca_closedloop.csv", flush=True)


if __name__ == "__main__":
    main()
