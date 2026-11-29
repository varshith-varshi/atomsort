"""
v6: plan every candidate on an instance set and store digests (timing-independent plans, evaluated later under every
time profile, as in M3).

  python -m experiments.m6.gen_set --set dev  --what frontier --procs 8      (dev: 10k-20k atoms, tuning)
  python -m experiments.m6.gen_set --set test --what heldout|scaling|targets  (FINAL numbers only)

Candidates (held-out N = 46 also gets M3's other fast references tetris-rr3, endres, shuttle, hungarian, so that "best
of the reference planners" is computed on the test set itself): v5's core variants (plan_rt with mc in {2, 4, 10}, S2 window in {0, 8, 16, 32, 64}: every value v5's
policy can pick), lr1, tetris, tetris-repair, psca-multi (references), the v6 line planners lp2, lp3 and the ablation
variants lp2-rm0, lp2-w0, lp-pscaexec, lp3-exact. For target shapes: v5 and v5's core told each named profile
(v5's selector reads the profile), as in M4. Every plan is replayed through the strict checker.
Output results/m6/<set>_<what>.pkl (git-ignored).
"""
from __future__ import annotations
import argparse, os, pickle, time
from multiprocessing import Pool

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.batching import batch_plan_fast
from atomsort.v5.timemodel import digest, CompactDigest
from experiments.m3.gen_candidates import check
from experiments.m6.gen_dev import VARIANTS
from experiments.m6.sets import jobs, make_instance

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m6")
MCS, WINS = [2, 4, 10], [0, 8, 16, 32, 64]
REFS = ["lr1", "tetris", "tetris-repair", "psca-multi"]
NAMED = ["spec", "darmstadt", "barredo"]


def run_lp(job):
    """Re-plan only the v6 line-planner variants (cheap; used after every line-planner change)."""
    what, model, N, p, seed, shape = job
    cfg = V2Config(uniform_displacement=(model == "U"))
    occ, tgt = make_instance(what, model, N, p, seed, shape)
    out = dict(key=(model, N, p, seed, shape), cands={}, ms={}, complete={})
    for name, fn in VARIANTS.items():
        t0 = time.perf_counter(); pl = fn(occ, tgt, cfg)
        check(occ, pl.moves, cfg, tgt, f"{name} {model} {N} {p} {seed} {shape}", need_fill=False)
        out["cands"][name] = CompactDigest.of(digest(occ, pl.moves, tgt, cfg)); out["ms"][name] = (time.perf_counter() - t0) * 1e3
        out["complete"][name] = bool(pl.info.get("complete"))
    return out


def run(job):
    what, model, N, p, seed, shape = job
    cfg = V2Config(uniform_displacement=(model == "U"))
    occ, tgt = make_instance(what, model, N, p, seed, shape)
    out = dict(what=what, model=model, N=N, p=p, seed=seed, shape=shape, atoms=int(occ.sum()),
               holes=int((tgt & ~occ).sum()), target=int(tgt.sum()), cands={}, ms={}, complete={}, errors={})
    from experiments.m6.avoidable import handling_bound
    out["lb"] = handling_bound(occ, tgt, cfg)          # (h, EMD lower bound, kind, LB_h): planner-independent

    def add(name, moves, ms, complete=None, need_fill=False):
        check(occ, moves, cfg, tgt, f"{name} {model} {N} {p} {seed} {shape}", need_fill=need_fill)
        out["cands"][name] = CompactDigest.of(digest(occ, moves, tgt, cfg)); out["ms"][name] = ms
        if complete is not None:
            out["complete"][name] = complete

    if what == "targets":
        from experiments.m1.report_timemodel_check import profiles
        from atomsort.v5.planner import plan_v5
        from atomsort.v6.planner import plan_v6
        named = profiles()[1]
        for pn in NAMED:
            for nm, fn in (("v5", lambda: plan_v5(occ, tgt, cfg, named[pn])),
                           ("v5core", lambda: plan_v5(occ, tgt, cfg, named[pn], s1=None))):
                try:
                    t0 = time.perf_counter(); pl = fn(); add(f"{nm}@{pn}", pl.moves, (time.perf_counter() - t0) * 1e3)
                except ValueError as e:
                    out["errors"][f"{nm}@{pn}"] = str(e)
        names = ["tetris", "tetris-repair", "psca-multi"]
    else:
        for mc in MCS:
            t0 = time.perf_counter(); pl = plan_rt(occ, tgt, cfg, mc=mc); trt = time.perf_counter() - t0
            for w in WINS:
                if w:
                    t0 = time.perf_counter(); mv = batch_plan_fast(occ, pl.moves, cfg, tgt, window=w)[0]
                    tb = time.perf_counter() - t0
                else:
                    mv, tb = pl.moves, 0.0
                add(f"core{mc}w{w}", mv, (trt + tb) * 1e3, need_fill=True)
        names = REFS + (["tetris-rr3", "endres", "shuttle", "hungarian"] if what == "heldout" else [])
    for name in names:
        try:
            t0 = time.perf_counter(); pl = get_planner(name)(occ, tgt, cfg)
            add(name, pl.moves, (time.perf_counter() - t0) * 1e3, bool(pl.info.get("complete")))
        except ValueError as e:                       # rectangle-only implementations on odd shapes
            out["errors"][name] = str(e)
    for name, fn in VARIANTS.items():
        t0 = time.perf_counter(); pl = fn(occ, tgt, cfg)
        add(name, pl.moves, (time.perf_counter() - t0) * 1e3, bool(pl.info.get("complete")))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test", "test2", "test3"], required=True)
    ap.add_argument("--what", required=True)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--only-lp", action="store_true", help="re-plan only the v6 line-planner variants into the existing pkl")
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    js = jobs(a.set, a.what)
    if a.only_lp:
        path = os.path.join(OUT, f"{a.set}_{a.what}.pkl")
        if a.set == "dev" and a.what in ("heldout", "scaling", "targets"):
            path = os.path.join(OUT, f"dev_{a.what}.pkl")          # dev sets made by gen_dev.py
        data = pickle.load(open(path, "rb"))
        by = {(r["model"], r["N"], r["p"], r["seed"], r.get("shape")): r for r in data["results"]}
        t0 = time.time()
        with Pool(a.procs) as pool:
            for r in pool.imap_unordered(run_lp, js, chunksize=2):
                tgt = by[r["key"]]
                for k in ("cands", "ms", "complete"):
                    tgt[k] = {kk: vv for kk, vv in tgt[k].items() if kk not in VARIANTS}
                    tgt[k].update(r[k])
        pickle.dump(data, open(path, "wb"))
        print("re-planned line variants:", a.set, a.what, len(js), f"({time.time() - t0:.0f}s)", flush=True)
        return
    print(f"v6 gen {a.set} {a.what}: {len(js)} instances", flush=True)
    res, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, js, chunksize=1)):
            res.append(r)
            if (k + 1) % max(1, len(js) // 10) == 0:
                print(f"  {k + 1}/{len(js)} ({time.time() - t0:.0f}s)", flush=True)
    pickle.dump(dict(results=res), open(os.path.join(OUT, f"{a.set}_{a.what}.pkl"), "wb"))
    print("wrote", a.set, a.what, f"({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
