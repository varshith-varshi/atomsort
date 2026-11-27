"""
M3 scaling: candidates at N = 32..120 (about 500 to 8600 atoms), NEW dev (10 seeds/cell) and NEW held-out (30 seeds/cell)
from experiments/seedsets.json["scaling_cells_M3"]. Same instance generator.

  python -m experiments.m3.gen_scaling --set dev|heldout --procs 8

Candidates: core(mc in {2,10}, window in {0,16,32,64}) (every value the frozen policy can pick), lr1, tetris,
tetris-repair. The slower references (hungarian, endres, shuttle, tetris-rr3, atommovr) are not run at these sizes: at
N = 46 none of them is ever the best reference (M1, M3), and Hungarian alone takes seconds at 5000 atoms.
Also stored for M4 (SLM model): the assignment of atoms to target sites minimising sum d^2 (as Lin et al. 2025) and the
one minimising sum d^8 (a near-bottleneck assignment): their longest displacement d_max (sites) and the number of atoms
that move (d > 0).
Output results/m3/scaling_<set>.pkl (git-ignored).
"""
from __future__ import annotations
import argparse, json, os, pickle, time
from multiprocessing import Pool
import numpy as np
from scipy.optimize import linear_sum_assignment

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v4.rt_core import plan_rt
from atomsort.v5.batching import batch_plan_fast
from atomsort.v5.timemodel import digest, CompactDigest
from experiments.m3.gen_candidates import instance, check, warm, OUT

HERE = os.path.dirname(__file__)
SEEDSETS = json.load(open(os.path.join(HERE, "..", "seedsets.json")))
SC = SEEDSETS["scaling_cells_M3"]
OFFS = {"dev": 210000, "heldout": 310000}            # inside new_dev / new_heldout ranges, disjoint from the N=46 seeds
MCS, WINS, REFS = [2, 10], [0, 16, 32, 64], ["lr1", "tetris", "tetris-repair"]


def _assign(a, t):
    D2 = ((a[:, None, :] - t[None, :, :]) ** 2).sum(-1, dtype=np.float32)
    res = {}
    for k in ("sq", "b8"):
        C = D2 if k == "sq" else (D2 / max(float(D2.max()), 1.0)) ** 4
        r, c = linear_sum_assignment(C)
        res[k] = np.sqrt(D2[r, c].astype(float))
        del C
    return res


def slm_geometry(occ, tgt):
    """Assignment of atoms to target sites as an SLM scheme would compute it. Above ~6e6 matrix entries the problem is
    split into the four quadrants around the target centre (block decomposition, as Lin et al. 2025 describe for
    thousands of atoms); each quadrant's atoms fill that quadrant's target sites."""
    a = np.argwhere(occ).astype(np.float32); t = np.argwhere(tgt).astype(np.float32)
    if len(a) * len(t) <= 6e6:
        parts = [(a, t)]
    else:
        cr, cc = t.mean(0)
        parts = []
        for qr in (0, 1):
            for qc in (0, 1):
                ma = ((a[:, 0] >= cr) == qr) & ((a[:, 1] >= cc) == qc)
                mt = ((t[:, 0] >= cr) == qr) & ((t[:, 1] >= cc) == qc)
                parts.append((a[ma], t[mt]))
        if any(len(pa) < len(pt) for pa, pt in parts):
            return None                                   # a quadrant cannot fill itself: geometry not computed
    d = {"sq": [], "b8": []}
    for pa, pt in parts:
        for k, v in _assign(pa, pt).items():
            d[k].append(v)
    out = {}
    for k in d:
        x = np.concatenate(d[k])
        out[k] = dict(d_max=float(x.max()), n_moved=int((x > 0).sum()), d_sum=float(x.sum()),
                      blocks=len(parts))
    return out


def run(job):
    model, N, p, seed = job
    warm(model)
    occ, tgt = instance(p, seed, N, 0.6)
    cfg = V2Config(uniform_displacement=(model == "U"))
    out = dict(model=model, N=N, p=p, seed=seed, atoms=int(occ.sum()), holes=int((tgt & ~occ).sum()),
               target=int(tgt.sum()), cands={}, ms={})
    for mc in MCS:
        t0 = time.perf_counter(); pl = plan_rt(occ, tgt, cfg, mc=mc); trt = time.perf_counter() - t0
        for w in WINS:
            if w:
                t0 = time.perf_counter(); mv = batch_plan_fast(occ, pl.moves, cfg, tgt, window=w)[0]
                tb = time.perf_counter() - t0
            else:
                mv, tb = pl.moves, 0.0
            check(occ, mv, cfg, tgt, f"core{mc}w{w} {model} {N} {p} {seed}")
            out["cands"][f"core{mc}w{w}"] = CompactDigest.of(digest(occ, mv, tgt, cfg))
            out["ms"][f"core{mc}w{w}"] = (trt + tb) * 1e3
    for name in REFS:
        t0 = time.perf_counter(); pl = get_planner(name)(occ, tgt, cfg); dt = time.perf_counter() - t0
        check(occ, pl.moves, cfg, tgt, f"{name} {model} {N} {p} {seed}", need_fill=False)
        out["cands"][name] = CompactDigest.of(digest(occ, pl.moves, tgt, cfg)); out["ms"][name] = dt * 1e3
    out["slm"] = slm_geometry(occ, tgt) if model == "P" else None      # geometry is model-independent (None if a quadrant is short)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "heldout"], required=True)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--seeds", type=int, default=None)
    a = ap.parse_args(argv)
    ns = a.seeds or (SC["seeds_per_cell_dev"] if a.set == "dev" else SC["seeds_per_cell_heldout"])
    jobs = [(m, N, p, OFFS[a.set] + s) for N in sorted(SC["N"], reverse=True) for m in ("U", "P") for p in SC["p"]
            for s in range(ns)]
    print(f"M3 scaling {a.set}: {len(jobs)} instances", flush=True)
    res, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs)):
            res.append(r)
            if (k + 1) % max(1, len(jobs) // 20) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    tag = f"_s{a.seeds}" if a.seeds else ""
    pickle.dump(dict(results=res), open(os.path.join(OUT, f"scaling_{a.set}{tag}.pkl"), "wb"))
    print("done", flush=True)


if __name__ == "__main__":
    main()
