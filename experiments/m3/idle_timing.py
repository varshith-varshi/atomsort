"""
M3 step 3: planning time of every component on an IDLE machine (1 process), NEW HELD-OUT instances.

  python -m experiments.m3.idle_timing [--seeds 200] [--reps 3]

Components (median of reps, after warm-up): plan_rt(mc) for mc in config core_mc; S2 batching per window (timed on
that mc's plan); each fast reference; the v5 feature + gate overhead (features() + gate_choice()).
A v5 plan's planning time = sum of the components it runs (selector overhead included); 'all' mode = core + lr1 +
tetris + 3 analytic scorings (scoring timed too). A spot check times plan_v5 end to end on every 10th seed.
Writes results/m3/idle_timing.csv (+ _meta.json).
"""
from __future__ import annotations
import argparse, csv, json, os, platform, statistics, time
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.batching import batch_plan_fast
from atomsort.v5.planner import features, gate_choice, load_policy, plan_v5
from atomsort.v5.timemodel import TimeProfile, digest, CompactDigest
from experiments.m3.gen_candidates import CONF, OUT, instance, warm


def loadavg():
    return tuple(float(x) for x in open("/proc/loadavg").read().split()[:3])


def med(f, reps):
    ts, r = [], None
    for _ in range(reps):
        t1 = time.perf_counter(); r = f(); ts.append((time.perf_counter() - t1) * 1e3)
    return statistics.median(ts), r


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=None)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--set", default="heldout")
    a = ap.parse_args(argv)
    S, I = CONF["sets"][a.set], CONF["instances"]
    pol = load_policy()
    meta = dict(start=time.ctime(), load_start=loadavg(), cpu=platform.processor(), python=platform.python_version(),
                reps=a.reps, method="median of reps, perf_counter around each component call, 1 process, after warm-up")
    rows, t0 = [], time.time()
    prof_d = TimeProfile(t_pick=175e-6, t_drop=175e-6, a_max=891.0)
    for m in I["models"]:
        warm(m)
        cfg = V2Config(uniform_displacement=(m == "U"))
        for p in I["p"]:
            for s in range(a.seeds or S["seeds_per_cell"]):
                seed = S["seed_offset"] + s
                occ, tgt = instance(p, seed)
                row = dict(model=m, p=p, seed=seed)
                for mc in CONF["core_mc"]:
                    row[f"rt{mc}"], pl = med(lambda: plan_rt(occ, tgt, cfg, mc=mc), a.reps)
                    for w in CONF["core_window"]:
                        if w:
                            row[f"s2_{mc}_{w}"], _ = med(lambda: batch_plan_fast(occ, pl.moves, cfg, tgt, window=w), a.reps)
                for name in CONF["refs"]:
                    row[name], pl = med(lambda: get_planner(name)(occ, tgt, cfg), a.reps)
                row["gate"], _ = med(lambda: gate_choice(features(occ, tgt, cfg, prof_d), pol), a.reps)
                row["score"], _ = med(lambda: CompactDigest.of(digest(occ, pl.moves, tgt, cfg)).evaluate(prof_d), a.reps)
                if s % 10 == 0:
                    row["v5_e2e_darmstadt"], _ = med(lambda: plan_v5(occ, tgt, cfg, prof_d), a.reps)
                rows.append(row)
            print(f"  {m} {p} done ({time.time() - t0:.0f}s, load {loadavg()})", flush=True)
    meta.update(end=time.ctime(), load_end=loadavg(), seconds=time.time() - t0)
    tag = f"_s{a.seeds}" if a.seeds else ""
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("model", "p", "seed"), k))
    with open(os.path.join(OUT, f"idle_timing_{a.set}{tag}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump(meta, open(os.path.join(OUT, f"idle_timing_{a.set}{tag}_meta.json"), "w"), indent=1)
    print("wrote", meta, flush=True)


if __name__ == "__main__":
    main()
