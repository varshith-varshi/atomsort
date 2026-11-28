"""
PSCA benchmark, part 2: planning time of every PSCA variant on an IDLE machine (1 process, median of reps, after
warm-up/compilation), on the held-out, scaling and target instances. Same method as experiments/m3/idle_timing.py.
For the targets set, every planner of that experiment is timed (v5, Tetris, Hungarian too), since no M3 timing exists.

  python -m experiments.m4.psca_idle_timing [--reps 3] [--what heldout,scaling,targets]

Writes results/m4/psca_idle_{heldout,scaling,targets}.csv (+ _meta.json).
"""
from __future__ import annotations
import argparse, csv, json, os, platform, time
import numpy as np

from atomsort.config_v2 import V2Config
from experiments.m3.idle_timing import loadavg, med
from experiments.m3.gen_candidates import instance, CONF as M3CONF
from experiments.m4.psca_gen import CONF, OUT, jobs_for, variants, target_shapes, plan_one


def warm(cfg, names):
    o, t = instance(0.55, 1, 16, 0.6)
    for n in names:
        for _ in range(2):
            try:
                plan_one(o, t, cfg, n)
            except ValueError:
                pass


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--what", default="heldout,scaling,targets")
    ap.add_argument("--seeds", type=int, default=None)
    a = ap.parse_args(argv)
    for what in a.what.split(","):
        names = variants(what)
        if what == "targets":
            names = names + [f"{k}@{pn}" for k in ("v5", "v5core") for pn in CONF["named_report"]]
        meta = dict(start=time.ctime(), load_start=loadavg(), cpu=platform.processor(), python=platform.python_version(),
                    reps=a.reps, method="median of reps, perf_counter around each planner call, 1 process, after warm-up")
        rows, t0 = [], time.time()
        for model in "UP":
            cfg = V2Config(uniform_displacement=(model == "U"))
            warm(cfg, names)
            for (_, m, N, p, seed, shape) in jobs_for(what, a.seeds):
                if m != model:
                    continue
                if what == "targets":
                    occ = np.random.default_rng([seed, N, int(p * 1000), 777]).random((N, N)) < p
                    tgt = target_shapes(N)[shape]
                else:
                    occ, tgt = instance(p, seed, N, M3CONF["instances"]["ratio"])
                row = dict(model=m, p=p, seed=seed)
                if what == "scaling":
                    row["N"] = N
                if what == "targets":
                    row["shape"] = shape
                for n in names:
                    try:
                        row[n], _ = med(lambda: plan_one(occ, tgt, cfg, n), a.reps)
                    except ValueError:
                        row[n] = ""
                rows.append(row)
            print(f"  {what} {model} done ({time.time() - t0:.0f}s, load {loadavg()})", flush=True)
        meta.update(end=time.ctime(), load_end=loadavg(), seconds=time.time() - t0)
        tag = f"_s{a.seeds}" if a.seeds else ""
        keys = list(rows[0])
        with open(os.path.join(OUT, f"psca_idle_{what}{tag}.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
        json.dump(meta, open(os.path.join(OUT, f"psca_idle_{what}{tag}_meta.json"), "w"), indent=1)
        print("wrote", what, meta, flush=True)


if __name__ == "__main__":
    main()
