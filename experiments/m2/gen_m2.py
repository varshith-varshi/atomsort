"""
M2 step 1: plan every candidate (v5 components + references) for every loss setting.

  python -m experiments.m2.gen_m2 --procs 8 [--settings oat|grid2]

A loss setting = (s_pair, s_transport_per_site, tau_vacuum); s_handoff = sqrt(s_pair) (pick and drop each).
Output results/m2/cands_<settings>.pkl (git-ignored).
"""
from __future__ import annotations
import argparse, json, math, os, pickle, time
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.batching import batch_plan_fast
from atomsort.v5.timemodel import digest, CompactDigest
from experiments.m3.gen_candidates import CONF as M3, instance, check, warm

HERE = os.path.dirname(__file__)
CONF = json.load(open(os.path.join(HERE, "config.json")))
OUT = os.path.join(HERE, "..", "..", "results", "m2")
REFS = ["lr1", "tetris", "tetris-repair", "tetris-rr3", "endres", "shuttle", "hungarian"]


def settings(kind):
    d = CONF["default"]
    out = [dict(d, name="default")]
    if kind == "oat":
        for k, vals in CONF["oat"].items():
            for v in vals:
                out.append(dict(d, **{k: v}, name=f"{k}={v}"))
    else:
        g = json.load(open(os.path.join(OUT, "grid2.json")))
        (k1, v1s), (k2, v2s) = list(g.items())
        for a in v1s:
            for b in v2s:
                s = dict(d, **{k1: a, k2: b}, name=f"{k1}={a},{k2}={b}")
                if s["name"] not in [x["name"] for x in out]:
                    out.append(s)
    return out


def cfg_of(model, s):
    return V2Config(uniform_displacement=(model == "U"), s_handoff=math.sqrt(s["s_pair"]),
                    s_transport_per_site=s["s_transport_per_site"], tau_vacuum=s["tau_vacuum"])


def run(job):
    model, p, seed, sets = job
    warm(model)
    occ, tgt = instance(p, seed)
    out = dict(model=model, p=p, seed=seed, atoms=int(occ.sum()), holes=int((tgt & ~occ).sum()),
               target=int(tgt.sum()), by={})
    hashes = {}
    for s in sets:
        cfg = cfg_of(model, s)
        c = {}
        for mc in M3["core_mc"]:
            pl = plan_rt(occ, tgt, cfg, mc=mc)
            for w in M3["core_window"]:
                mv = pl.moves if w == 0 else batch_plan_fast(occ, pl.moves, cfg, tgt, window=w)[0]
                check(occ, mv, cfg, tgt, f"core{mc}w{w} {s['name']}")
                c[f"core{mc}w{w}"] = CompactDigest.of(digest(occ, mv, tgt, cfg))
                if w == 0:
                    hashes.setdefault(f"core{mc}", set()).add(repr(mv))
        for name in REFS:
            pl = get_planner(name)(occ, tgt, cfg)
            check(occ, pl.moves, cfg, tgt, f"{name} {s['name']}", need_fill=False)
            c[name] = CompactDigest.of(digest(occ, pl.moves, tgt, cfg))
            hashes.setdefault(name, set()).add(repr(pl.moves))
        out["by"][s["name"]] = c
    out["n_distinct_plans"] = {k: len(v) for k, v in hashes.items()}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--settings", default="oat")
    ap.add_argument("--seeds", type=int, default=None)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    sets = settings(a.settings)
    jobs = [(m, p, CONF["seed_offset"] + s, sets) for m in CONF["models"] for p in CONF["p"]
            for s in range(a.seeds or CONF["seeds_per_cell"])]
    print(f"M2 gen {a.settings}: {len(jobs)} instances x {len(sets)} settings", flush=True)
    res, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs)):
            res.append(r)
            if (k + 1) % max(1, len(jobs) // 20) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    tag = f"_s{a.seeds}" if a.seeds else ""
    pickle.dump(dict(conf=CONF, settings=sets, results=res), open(os.path.join(OUT, f"cands_{a.settings}{tag}.pkl"), "wb"))
    print("done", flush=True)


if __name__ == "__main__":
    main()
