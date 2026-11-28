"""
v6: idle-machine planning time (1 process, median of reps, after warm-up) of the v6 line planners and of the v6 gate,
on a given instance set. Same method as experiments/m3/idle_timing.py.

  python -m experiments.m6.idle_timing --set dev  --what heldout,scaling,targets   (dev: tuning only)
  python -m experiments.m6.idle_timing --set test --what heldout,scaling,targets   (final; test seeds)

Writes results/m6/idle_<set>_<what>.csv (+ _meta.json).
"""
from __future__ import annotations
import argparse, csv, json, os, platform, time
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.v6.line import plan_line2, plan_line3, plan_line4
from experiments.m3.idle_timing import loadavg, med
from experiments.m6.sets import jobs, make_instance

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m6")
PLANNERS = {"lp2": lambda o, t, c: plan_line2(o, t, c), "lp3": lambda o, t, c: plan_line3(o, t, c),
            "lp4": lambda o, t, c: plan_line4(o, t, c)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], required=True)
    ap.add_argument("--what", default="heldout,scaling,targets")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--max-N", type=int, default=120)
    a = ap.parse_args(argv)
    for what in a.what.split(","):
        meta = dict(start=time.ctime(), load_start=loadavg(), cpu=platform.processor(), reps=a.reps)
        rows, t0 = [], time.time()
        for model in "UP":
            cfg = V2Config(uniform_displacement=(model == "U"))
            o, t = make_instance("heldout", "P", 24, 0.5, 1, None)
            for fn in PLANNERS.values():
                fn(o, t, cfg); fn(o, t, cfg)
            for job in jobs(a.set, what):
                _, m, N, p, seed, shape = job
                if m != model or N > a.max_N:
                    continue
                occ, tgt = make_instance(what, m, N, p, seed, shape)
                row = dict(model=m, N=N, p=p, seed=seed, shape=shape or "")
                for n, fn in PLANNERS.items():
                    row[n], _ = med(lambda: fn(occ, tgt, cfg), a.reps)
                rows.append(row)
            print(f"  {a.set} {what} {model} done ({time.time() - t0:.0f}s, load {loadavg()})", flush=True)
        meta.update(end=time.ctime(), load_end=loadavg(), seconds=time.time() - t0)
        with open(os.path.join(OUT, f"idle_{a.set}_{what}.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        json.dump(meta, open(os.path.join(OUT, f"idle_{a.set}_{what}_meta.json"), "w"), indent=1)
        print("wrote", a.set, what, meta, flush=True)


if __name__ == "__main__":
    main()
