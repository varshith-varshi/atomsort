"""
M2 imaging-error sensitivity (closed loop, Monte Carlo): read error (false pos. = false neg.) 0.1%, 1%, 3%.

  python -m experiments.m2.imaging_m2 --procs 12      -> results/m2/imaging.csv, imaging.md

NEW held-out, first 10 seeds per cell, p in {0.5, 0.6}, timings spec and darmstadt, 10 MC repetitions with common
random numbers. Planners: v5, frozen v4-rt, tetris-repair, tetris; all plan on the raw image (no Bayes tracker, for
every planner alike). Up to 3 repair rounds. Same conservative rules as the frozen closed loop (unseen atom swept = lost;
two atoms in one trap = both lost). Planning-time charge not applied (it is identical in structure to M3; the question
here is the effect of imaging errors).
"""
from __future__ import annotations
import argparse, csv, os, time
from collections import defaultdict
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from experiments.m1.report_timemodel_check import profiles
from experiments.m2.gen_m2 import CONF, OUT
from experiments.m3.closedloop_check import loop, planner_fn
from experiments.m3.gen_candidates import instance

PLANNERS = ["v5", "v4-rt", "tetris-repair", "tetris"]


def run(job):
    model, p, seed, reps = job
    occ, tgt = instance(p, seed)
    _, named = profiles()
    I = CONF["imaging"]
    out = []
    for tn in I["timings"]:
        prof = named[tn]
        cfg = V2Config(uniform_displacement=(model == "U"), **prof.planner_overrides())
        for name in PLANNERS:
            f = planner_fn(name, prof)
            for e in I["levels"]:
                im = dict(p_loss_image=0.0, p_false_pos=e, p_false_neg=e)
                for k in range(reps):
                    rng = np.random.default_rng([seed, k, int(e * 1e4), I["timings"].index(tn)])
                    r = loop(occ, tgt, f, cfg, im, rng)
                    out.append(dict(model=model, p=p, seed=seed, timing=tn, planner=name, err=e, rep=k,
                                    atoms=int(occ.sum()), lost=r["total_lost"], success=int(r["success"]),
                                    rounds=r["rounds"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=12)
    a = ap.parse_args(argv)
    I = CONF["imaging"]
    jobs = [(m, p, CONF["seed_offset"] + s, I["reps"]) for m in "UP" for p in I["p"] for s in range(I["seeds_per_cell"])]
    rows, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs)):
            rows += r
            print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "imaging.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    G = defaultdict(lambda: defaultdict(list))
    for r in rows:
        G[(r["model"], r["p"], r["timing"], r["err"])][r["planner"]].append((r["lost"], r["success"]))
    L = ["# M2: imaging-error sensitivity (closed loop, ≤3 repair rounds, raw-image planning for every planner)", "",
         f"NEW held-out, {I['seeds_per_cell']} seeds/cell × {I['reps']} MC reps. Lost = atoms lost over the whole loop "
         "(mean); success = true defect-free target at the end (fraction, ±2 s.e. ≈ ±0.1 at n = 100).", "",
         "| model | p | timing | read error | v5 lost / success | v4-rt | tetris-repair | tetris | v5 vs best ref (lost) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(G):
        g = G[k]
        cell = {n: (np.mean([x[0] for x in g[n]]), np.mean([x[1] for x in g[n]])) for n in PLANNERS}
        br = min(("tetris-repair", "tetris"), key=lambda n: cell[n][0])
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | {100 * k[3]:.1f}% | " +
                 " | ".join(f"{cell[n][0]:.1f} / {cell[n][1]:.2f}" for n in PLANNERS) +
                 f" | {100 * (cell['v5'][0] / cell[br][0] - 1):+.1f}% |")
    open(os.path.join(OUT, "imaging.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
