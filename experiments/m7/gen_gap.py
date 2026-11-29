"""
v7 TEST SET 3, gap-transport hardware (P model): plan digests of GT3-S and GT3-L (per named timing: the planner reads
the hardware timing) and of HiPARS (authors' code; timing-independent).  Every GT3 plan is validated with our legality
checker (gap model on); HiPARS plans are replayed with the checks of experiments/m7/hipars_bench.py.

  python -m experiments.m7.gen_gap --what heldout|scaling|targets --procs 8   -> results/m7/test3_gap_{what}.pkl
"""
from __future__ import annotations
import argparse, os, pickle, time
from multiprocessing import Pool
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m7")
PROFS = ["spec", "darmstadt", "barredo", "psca_atlas"]


def run(job):
    os.environ["OMP_NUM_THREADS"] = "1"
    from atomsort.config_v2 import V2Config
    from atomsort.v5.timemodel import digest, CompactDigest
    from atomsort.model.v2_eval import v2_validate
    from atomsort.v7.gt3 import plan_gt3
    from atomsort.v7.planner import GT3_S, GT3_L
    from experiments.m1.report_timemodel_check import profiles
    from experiments.m6.sets import make_instance
    from experiments.m7.hipars_bench import _lib, plan as hplan, digest as hdigest
    what, m, N, p, seed, shape = job
    named = profiles()[1]
    occ, tgt = make_instance(what, m, N, p, seed, shape)
    out = dict(model=m, N=N, p=p, seed=seed, shape=shape, atoms=int(occ.sum()), target=int(tgt.sum()), cands={}, legal={})
    for pn in PROFS:
        cfg = V2Config(uniform_displacement=False, gap_transport=True, gap_empty_onto_occupied=True, **named[pn].planner_overrides())
        for nm, kw in (("gt3s", GT3_S), ("gt3l", GT3_L)):
            pl = plan_gt3(occ, tgt, cfg, **kw)
            v = v2_validate(occ, pl.moves, cfg, tgt)
            out["legal"][f"{nm}@{pn}"] = bool(v["legal"])
            out["cands"][f"{nm}@{pn}"] = CompactDigest.of(digest(occ, pl.moves, tgt, cfg)) if v["legal"] else None
    lib = _lib()
    res = hplan(lib, occ, tgt)
    if res is None:
        out["cands"]["hipars"] = None; out["hipars_check"] = dict(ok=False, conserved=False, filled=False)
    else:
        cd, chk = hdigest(occ, tgt, res, V2Config(uniform_displacement=False))
        out["cands"]["hipars"] = cd if (chk["ok"] and chk["conserved"]) else None; out["hipars_check"] = chk
    return out


def main(argv=None):
    from experiments.m6.sets import jobs
    ap = argparse.ArgumentParser()
    ap.add_argument("--what", required=True)
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args(argv)
    js = [j for j in jobs("test3", a.what) if j[1] == "P"]
    t0 = time.time()
    with Pool(a.procs) as pool:
        res = pool.map(run, js, chunksize=2)
    bad = sum(1 for r in res for v in r["legal"].values() if not v)
    pickle.dump(dict(results=res), open(os.path.join(OUT, f"test3_gap_{a.what}.pkl"), "wb"))
    print(f"wrote test3 gap {a.what}: {len(res)} arrays, {bad} illegal GT3 plans ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
