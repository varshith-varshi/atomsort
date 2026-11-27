"""
M3 step 1: plan every candidate on one instance set and store compact digests.

  python -m experiments.m3.gen_candidates --set dev --procs 8
  python -m experiments.m3.gen_candidates --set heldout --procs 8

Candidates: core(mc, window) = v4-rt with supply-chain length mc, then S2 batching with that window (0 = no S2;
core(2,0) IS v4-rt), plus the fast references. Every distinct plan is replayed through the strict checker
(v2_validate). Planning times recorded here are UNDER LOAD: used for dev tuning only, never reported
(the reported planning times come from experiments/m3/idle_timing.py).
Output: results/m3/cands_<set>.pkl (git-ignored; regenerate with this script).
"""
from __future__ import annotations
import argparse, json, os, pickle, time
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square, side_for_ratio
from atomsort.model.v2_eval import v2_validate
from atomsort.eval.benchmark import get_planner
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.batching import batch_plan_fast
from atomsort.v5.timemodel import digest, CompactDigest

HERE = os.path.dirname(__file__)
CONF = json.load(open(os.path.join(HERE, "config.json")))
OUT = os.path.join(HERE, "..", "..", "results", "m3")


def instance(p, seed, N=None, ratio=None):
    N = N or CONF["instances"]["N"]; ratio = ratio or CONF["instances"]["ratio"]
    rng = np.random.default_rng([seed, N, int(p * 1000), int(ratio * 1000)])   # identical to eval/v3_bench
    return random_occupancy(N, p, rng), centered_square(N, side_for_ratio(N, ratio))


_W = set()


def warm(model):
    if model in _W:
        return
    o, t = instance(0.55, 1, 16, 0.6)
    cfg = V2Config(uniform_displacement=(model == "U"))
    for name in CONF["refs"]:
        get_planner(name)(o, t, cfg)
    pl = plan_rt(o, t, cfg); batch_plan_fast(o, pl.moves, cfg, t, window=8)
    _W.add(model)


def check(occ, moves, cfg, tgt, tag, need_fill=True):
    v = v2_validate(occ, moves, cfg, tgt)
    if not v["legal"] or (need_fill and not v.get("filled", True)):
        raise RuntimeError(f"ILLEGAL/UNFILLED {tag}: {v.get('reason')}")


def run(job):
    model, p, seed, N, ratio = job
    warm(model)
    occ, tgt = instance(p, seed, N, ratio)
    cfg = V2Config(uniform_displacement=(model == "U"))
    out = dict(model=model, p=p, seed=seed, N=N, atoms=int(occ.sum()), holes=int((tgt & ~occ).sum()),
               target=int(tgt.sum()), cands={}, ms={}, info={})
    for mc in CONF["core_mc"]:
        t0 = time.perf_counter(); pl = plan_rt(occ, tgt, cfg, mc=mc); t_rt = time.perf_counter() - t0
        for w in CONF["core_window"]:
            if w == 0:
                mv, inf, tb = pl.moves, {}, 0.0
            else:
                t0 = time.perf_counter(); mv, inf = batch_plan_fast(occ, pl.moves, cfg, tgt, window=w)
                tb = time.perf_counter() - t0
            key = f"core{mc}w{w}"
            check(occ, mv, cfg, tgt, f"{key} {model} {p} {seed}")
            out["cands"][key] = CompactDigest.of(digest(occ, mv, tgt, cfg))
            out["ms"][key] = (t_rt + tb) * 1e3
            out["info"][key] = dict(mode=pl.info.get("mode"), **{k: v for k, v in inf.items()})
    for name in CONF["refs"]:
        t0 = time.perf_counter(); pl = get_planner(name)(occ, tgt, cfg); dt = time.perf_counter() - t0
        check(occ, pl.moves, cfg, tgt, f"{name} {model} {p} {seed}", need_fill=False)
        out["cands"][name] = CompactDigest.of(digest(occ, pl.moves, tgt, cfg))
        out["ms"][name] = dt * 1e3
    # timing-independence spot check (the basis for planning once): core and lr1 at barredo-like config
    if seed % 20 == 0:
        slow = cfg.replace(t_pick=300e-6, t_drop=300e-6, a_max=80.0)
        for mc in CONF["core_mc"]:
            a = plan_rt(occ, tgt, cfg, mc=mc).moves; b = plan_rt(occ, tgt, slow, mc=mc).moves
            out["info"][f"indep_core{mc}"] = repr(a) == repr(b)
        out["info"]["indep_lr1"] = repr(get_planner("lr1")(occ, tgt, cfg).moves) == repr(get_planner("lr1")(occ, tgt, slow).moves)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "heldout"], required=True)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--seeds", type=int, default=None)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    S, I = CONF["sets"][a.set], CONF["instances"]
    jobs = [(m, p, S["seed_offset"] + s, I["N"], I["ratio"]) for m in I["models"] for p in I["p"]
            for s in range(a.seeds or S["seeds_per_cell"])]
    print(f"M3 candidates set={a.set}: {len(jobs)} instances, {a.procs} procs", flush=True)
    res, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs, chunksize=2)):
            res.append(r)
            if (k + 1) % max(1, len(jobs) // 20) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    tag = f"_s{a.seeds}" if a.seeds else ""
    path = os.path.join(OUT, f"cands_{a.set}{tag}.pkl")
    pickle.dump(dict(conf=CONF, results=res), open(path, "wb"))
    bad = [(r["model"], r["p"], r["seed"], k) for r in res for k, v in r["info"].items() if k.startswith("indep") and not v]
    print("wrote", path, "| timing-dependent plans found:", bad or "none", flush=True)


if __name__ == "__main__":
    main()
