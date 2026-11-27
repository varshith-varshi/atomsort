"""
Check that the 11 slow references (atommovr x5 (+m variants), parhungarian) never beat the best fast reference on the
NEW held-out set either (as on the old one, M1). Even with NO planning charge, their plain expected loss is compared
with the best fast reference's CHARGED loss (favourable to them).

  python -m experiments.m3.slow_refs_check --procs 12 [--seeds 40]     -> results/m3/slow_refs_check.md
"""
from __future__ import annotations
import argparse, os, pickle, time
from collections import defaultdict
from multiprocessing import Pool
import numpy as np

from experiments.m1.sweep_timemodel_check import run as m1_run, CONF as M1, planner_configs
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import CONF, OUT


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=12)
    ap.add_argument("--seeds", type=int, default=40)
    a = ap.parse_args(argv)
    off = CONF["sets"]["heldout"]["seed_offset"]
    # ParallelHungarian (+m) plans for ~1 min per instance at N = 46: 10 seeds per cell (M1 used 40 of 200)
    ns = lambda n: min(a.seeds, 10) if "ParallelHungarian" in n else a.seeds
    jobs = [(m, p, off + s, [n], planner_configs()) for m in "UP" for p in CONF["instances"]["p"]
            for n in M1["slow_refs"] for s in range(ns(n))]
    jobs.sort(key=lambda j: "ParallelHungarian" not in j[3][0])
    print(f"slow refs on new held-out: {len(jobs)} jobs", flush=True)
    res, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(m1_run, jobs)):
            res.append(r)
            if (k + 1) % 100 == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    pickle.dump(res, open(os.path.join(OUT, "slow_refs_heldout.pkl"), "wb"))
    report(res)


def report(res=None):
    res = res or pickle.load(open(os.path.join(OUT, "slow_refs_heldout.pkl"), "rb"))
    import csv
    _, named = profiles()
    grid = [r for r in csv.DictReader(open(os.path.join(OUT, "heldout_grid.csv"))) if r["named"] == "True"]
    best = {(r["profile"], r["model"], float(r["p"])): float(r["best_ref_charged"]) for r in grid}
    v5 = {(r["profile"], r["model"], float(r["p"])): float(r["v5|charged"]) for r in grid}
    L = ["# Slow references on the NEW held-out set (first 40 seeds per cell; ParallelHungarian variants: first 10)", "",
         "Plain expected loss (no planning charge) of each slow reference, mean over its instances, vs the best FAST "
         "reference's CHARGED loss on all 200 seeds. A slow reference could only change the comparison if its plain "
         "loss were below that value.", "", "| setting | model | p | best slow ref (plain) | best fast ref (charged) | v5 (charged) | could be best? |",
         "|---|---|---|---|---|---|---|"]
    acc = defaultdict(lambda: defaultdict(list))
    for r in res:
        name = next(iter(r["plans"]))
        h = next(iter(r["plans"][name].values()))
        for pn in ("spec", "darmstadt", "barredo"):
            acc[(pn, r["model"], r["p"])][name].append(r["digests"][h].evaluate(named[pn])["exp_losses"])
    n_bad = 0
    for k in sorted(acc):
        nm, v = min(((n, np.mean(x)) for n, x in acc[k].items()), key=lambda t: t[1])
        bad = v < best[k]; n_bad += bad
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | {nm} {v:.1f} | {best[k]:.1f} | {v5[k]:.1f} | {'**yes**' if bad else 'no'} |")
    L += ["", f"Cells where a slow reference could be the best reference: {n_bad} of {len(acc)}."]
    open(os.path.join(OUT, "slow_refs_check.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
