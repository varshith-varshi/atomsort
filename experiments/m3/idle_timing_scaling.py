"""
M3 scaling: idle-machine component timing (1 process, median of reps) on the scaling instances.

  python -m experiments.m3.idle_timing_scaling --set dev|heldout [--reps 3]

Components as in idle_timing.py: rt{mc} (plan_rt), s2_{mc}_{w} (batching), lr1, tetris, tetris-repair, gate.
Writes results/m3/idle_timing_scaling[_dev].csv (+ meta).
"""
from __future__ import annotations
import argparse, csv, json, os, platform, time

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.batching import batch_plan_fast
from atomsort.v5.planner import features, gate_choice, load_policy
from atomsort.v5.timemodel import TimeProfile
from experiments.m3.gen_candidates import OUT, instance, warm
from experiments.m3.gen_scaling import SC, OFFS, MCS, WINS, REFS
from experiments.m3.idle_timing import loadavg, med


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "heldout"], required=True)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seeds", type=int, default=None)
    a = ap.parse_args(argv)
    ns = a.seeds or (SC["seeds_per_cell_dev"] if a.set == "dev" else SC["seeds_per_cell_heldout"])
    pol = load_policy(); prof = TimeProfile(t_pick=175e-6, t_drop=175e-6, a_max=891.0)
    meta = dict(start=time.ctime(), load_start=loadavg(), cpu=platform.processor(), reps=a.reps)
    rows, t0 = [], time.time()
    for m in ("U", "P"):
        warm(m)
        cfg = V2Config(uniform_displacement=(m == "U"))
        for N in SC["N"]:
            for p in SC["p"]:
                for s in range(ns):
                    seed = OFFS[a.set] + s
                    occ, tgt = instance(p, seed, N, 0.6)
                    row = dict(model=m, N=N, p=p, seed=seed)
                    for mc in MCS:
                        row[f"rt{mc}"], pl = med(lambda: plan_rt(occ, tgt, cfg, mc=mc), a.reps)
                        for w in WINS:
                            if w:
                                row[f"s2_{mc}_{w}"], _ = med(lambda: batch_plan_fast(occ, pl.moves, cfg, tgt, window=w), a.reps)
                    for name in REFS:
                        row[name], _ = med(lambda: get_planner(name)(occ, tgt, cfg), a.reps)
                    row["gate"], _ = med(lambda: gate_choice(features(occ, tgt, cfg, prof), pol), a.reps)
                    rows.append(row)
                print(f"  {m} N={N} done ({time.time() - t0:.0f}s, load {loadavg()})", flush=True)
    meta.update(end=time.ctime(), load_end=loadavg())
    tag = "" if a.set == "heldout" else "_dev"
    with open(os.path.join(OUT, f"idle_timing_scaling{tag}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    json.dump(meta, open(os.path.join(OUT, f"idle_timing_scaling{tag}_meta.json"), "w"), indent=1)
    print("wrote", meta, flush=True)


if __name__ == "__main__":
    main()
