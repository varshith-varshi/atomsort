"""
M1 sweep, step 1: plan every held-out instance and store compact digests.

  python -m experiments.m1.sweep_timemodel_check --group fast --procs 12
  python -m experiments.m1.sweep_timemodel_check --group slow --procs 12

- ours (v4-rt, v4-any10, v3b, lr1) are planned at EVERY planner config (t_pick = t_drop = ramp, a_max), because their
  code reads these fields.
- The fast refs are planned at spec + two check configs. Their code does not read timing; a changed plan is detected and
  reported (and the planner is then re-planned at all configs).
- The slow refs (atommovr, parhungarian) are planned once. Their code does not read timing.
Every distinct plan is replayed through the strict legality checker (v2_validate); an illegal plan aborts the run.
Planning times measured here are UNDER LOAD and are NOT used for any reported number (idle pass: idle_timing_*.py).
Output: results/m1/digests_<group>.pkl
"""
from __future__ import annotations
import argparse, hashlib, json, os, pickle, time
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square, side_for_ratio
from atomsort.model.v2_eval import v2_validate
from atomsort.eval.benchmark import get_planner
from atomsort.v4 import anytime  # noqa: F401
from atomsort.v5.timemodel import digest, CompactDigest

HERE = os.path.dirname(__file__)
CONF = json.load(open(os.path.join(HERE, "config.json")))
OUT = os.path.join(HERE, "..", "..", "results", "m1")


def planner_configs():
    g, cf = CONF["grid"], set()
    for r in g["ramp_us"]:
        for a in g["a_max"]:
            cf.add((float(r), float(a)))
    for v in CONF["named"].values():
        cf.add((float(v["ramp_us"]), float(v["a_max"])))
    return sorted(cf)


SPEC = (15.0, 6400.0)
CHECKS = [SPEC, (300.0, 80.0), (175.0, 891.0)]


def plan_hash(moves):
    h = hashlib.sha1()
    for m in moves:
        h.update(repr((getattr(m, "rows", None), getattr(m, "cols", None), getattr(m, "dr", None),
                       getattr(m, "dc", None), getattr(m, "segs", None), getattr(m, "r", None),
                       getattr(m, "c", None))).encode())
    return h.hexdigest()[:16]


def instance(model, p, seed):
    N, ratio = CONF["instances"]["N"], CONF["instances"]["ratio"]
    rng = np.random.default_rng([seed, N, int(p * 1000), int(ratio * 1000)])   # identical to eval/v3_bench
    return random_occupancy(N, p, rng), centered_square(N, side_for_ratio(N, ratio))


_FN, _WARM = {}, set()


def fn(name, model):
    if name not in _FN:
        _FN[name] = get_planner(name)
    if (name, model) not in _WARM:
        o = random_occupancy(16, 0.55, 1)
        _FN[name](o, centered_square(16, 10), V2Config(uniform_displacement=(model == "U")))
        _WARM.add((name, model))
    return _FN[name]


def run(job):
    model, p, seed, names, pcfgs = job
    occ, tgt = instance(model, p, seed)
    out = dict(model=model, p=p, seed=seed, atoms=int(occ.sum()), plans={}, digests={}, load_ms={}, changed=[])
    for name in names:
        f = fn(name, model)
        cfgs = pcfgs if name in CONF["ours"] else (CHECKS if name in CONF["fast_refs"] else [SPEC])
        hashes = {}
        k = 0
        while k < len(cfgs):
            r, a = cfgs[k]
            cfg = V2Config(uniform_displacement=(model == "U"), t_pick=r * 1e-6, t_drop=r * 1e-6, a_max=a)
            t0 = time.perf_counter()
            plan = f(occ, tgt, cfg)
            out["load_ms"][(name, cfgs[k])] = (time.perf_counter() - t0) * 1e3
            h = plan_hash(plan.moves)
            hashes[cfgs[k]] = h
            if h not in out["digests"]:
                v = v2_validate(occ, plan.moves, cfg, tgt)
                if not v["legal"]:
                    raise RuntimeError(f"ILLEGAL PLAN {name} {model} {p} {seed} {cfgs[k]}: {v['reason']}")
                out["digests"][h] = CompactDigest.of(digest(occ, plan.moves, tgt, cfg))
            if name in CONF["fast_refs"] and cfgs is CHECKS and len(set(hashes.values())) > 1:
                out["changed"].append(name)            # unexpected: fall back to all configs
                cfgs = list(dict.fromkeys(CHECKS + pcfgs))
            k += 1
        out["plans"][name] = hashes
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=["fast", "slow"], required=True)
    ap.add_argument("--procs", type=int, default=12)
    ap.add_argument("--seeds", type=int, default=None, help="override seeds per cell (smoke test)")
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    I = CONF["instances"]
    pcfgs = planner_configs()
    jobs = []
    for m in I["models"]:
        for p in I["p"]:
            if a.group == "fast":
                for s in range(a.seeds or I["seeds_per_cell"]):
                    jobs.append((m, p, I["seed_offset"] + s, CONF["ours"] + CONF["fast_refs"], pcfgs))
            else:
                for name in CONF["slow_refs"]:
                    ns = CONF["slow_refs_seeds_per_cell"].get(name, CONF["slow_refs_seeds_per_cell"]["default"])
                    for s in range(min(ns, a.seeds or ns)):
                        jobs.append((m, p, I["seed_offset"] + s, [name], pcfgs))
    # slowest first for load balance
    jobs.sort(key=lambda j: ("ParallelHungarian" not in j[3][0], j[3][0]))
    print(f"M1 sweep group={a.group}: {len(jobs)} jobs, {len(pcfgs)} planner configs, {a.procs} procs", flush=True)
    res, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs, chunksize=1)):
            res.append(r)
            if (k + 1) % max(1, len(jobs) // 40) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    tag = f"_s{a.seeds}" if a.seeds else ""
    path = os.path.join(OUT, f"digests_{a.group}{tag}.pkl")
    pickle.dump(dict(conf=CONF, planner_configs=pcfgs, results=res), open(path, "wb"))
    ch = sorted({n for r in res for n in r["changed"]})
    print("wrote", path, "| fast refs whose plan changed with timing:", ch or "none", flush=True)


if __name__ == "__main__":
    main()
