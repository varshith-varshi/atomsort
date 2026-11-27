"""
M1 step 2: planning time on an IDLE machine (single process, nothing else running). This is the source of every
planning-time number and planning charge reported in M1 (paper Secs. V.B and V.C).

  python -m experiments.m1.idle_timing_timemodel_check [--seeds 200] [--reps 3]

For each held-out instance and each fast planner (ours + fast refs): the median of `reps` timed calls at the spec
planner config. Ours are also timed at the Barredo (300 us, 80) and Darmstadt (175 us, 891) planner configs, to check
that planning time does not depend on the timing parameters.
Writes results/m1/idle_timing.csv and results/m1/idle_timing_meta.json (load average before and after, CPU, versions).
"""
from __future__ import annotations
import argparse, csv, json, os, platform, statistics, time

from atomsort.config_v2 import V2Config
from experiments.m1.sweep_timemodel_check import CONF, OUT, instance, fn

EXTRA = [(300.0, 80.0), (175.0, 891.0)]


def loadavg():
    return tuple(float(x) for x in open("/proc/loadavg").read().split()[:3])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=None)
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    I = CONF["instances"]
    names = CONF["ours"] + CONF["fast_refs"]
    meta = dict(start=time.ctime(), load_start=loadavg(), cpu=platform.processor(), python=platform.python_version(),
                reps=a.reps, method="median of reps x time.perf_counter() around planner call, after warm-up, 1 process")
    rows, t0 = [], time.time()
    seeds = a.seeds or I["seeds_per_cell"]
    for m in I["models"]:
        for p in I["p"]:
            for s in range(seeds):
                seed = I["seed_offset"] + s
                occ, tgt = instance(m, p, seed)
                for name in names:
                    f = fn(name, m)
                    for r, acc in [(15.0, 6400.0)] + (EXTRA if name in CONF["ours"] else []):
                        cfg = V2Config(uniform_displacement=(m == "U"), t_pick=r * 1e-6, t_drop=r * 1e-6, a_max=acc)
                        ts = []
                        for _ in range(a.reps):
                            t1 = time.perf_counter(); f(occ, tgt, cfg); ts.append((time.perf_counter() - t1) * 1e3)
                        rows.append(dict(model=m, p=p, seed=seed, planner=name, ramp_us=r, a_max=acc,
                                         plan_ms=statistics.median(ts), plan_ms_min=min(ts), plan_ms_max=max(ts)))
            print(f"  {m} {p} done ({time.time() - t0:.0f}s, load {loadavg()})", flush=True)
    meta.update(end=time.ctime(), load_end=loadavg(), seconds=time.time() - t0)
    tag = f"_s{a.seeds}" if a.seeds else ""
    with open(os.path.join(OUT, f"idle_timing{tag}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    json.dump(meta, open(os.path.join(OUT, f"idle_timing{tag}_meta.json"), "w"), indent=1)
    print("wrote idle_timing", meta, flush=True)


if __name__ == "__main__":
    main()
