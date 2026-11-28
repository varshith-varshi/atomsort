"""
v6 development: plan the v6 line planner (LP2) and its ablation variants on the DEV sets and store digests next to the
existing v5 / reference digests (results/m3, results/m4). DEV ONLY (seeds 300000+, 310000+, 320000+).

  python -m experiments.m6.gen_dev --what heldout|scaling|targets --procs 8

Variants (ablation of what LP2 changes relative to psca-multi):
  lp2        row order by target holes (rm1) + minimal-movers column map (w = pick-up price) + collapsed row map +
             shared line engine (rank-1 multi-line moves in U)
  lp2-rm0    lp2 with PSCA's row order (rows nearest half-filled first)
  lp2-w0     lp2 with a distance-only column map (as PSCA)
  lp-pscaexec  rm1 + w, but PSCA's own per-line execution (no collapsed rows, no multi-line batching)
  lp3        lp2's assignment with the large-N fast paths (O(k log k) window column map; compiled per-line executor
             with subset merging of lines in the U model); identical plans to lp2 in the P model
  lp3-exact  lp3 with exact-signature merging only
  lp4        lp3 in the better of two orientations (rows first, or the transposed problem), by a first-order loss
             estimate under the planner config
Planning times here are under load (8 processes) and used only for development.
Output: results/m6/dev_<what>.pkl (git-ignored).
"""
from __future__ import annotations
import argparse, os, pickle, time
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.v5.timemodel import digest, CompactDigest
from atomsort.v6.line import plan_line, plan_line2, plan_line3, plan_line4
from experiments.m3.gen_candidates import instance, check
from experiments.m4.psca_gen import jobs_for, target_shapes

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m6")
VARIANTS = {
    "lp2": lambda o, t, c: plan_line2(o, t, c),
    "lp2-rm0": lambda o, t, c: plan_line2(o, t, c, row_mode=0),
    "lp2-w0": lambda o, t, c: plan_line2(o, t, c, w_move=1e-6),
    "lp-pscaexec": lambda o, t, c: plan_line(o, t, c, row_mode=1),
    "lp3": lambda o, t, c: plan_line3(o, t, c),
    "lp3-exact": lambda o, t, c: plan_line3(o, t, c, subset=False),
    "lp4": lambda o, t, c: plan_line4(o, t, c),
}


def run(job):
    what, model, N, p, seed, shape = job
    cfg = V2Config(uniform_displacement=(model == "U"))
    if what == "targets":
        occ = np.random.default_rng([seed, N, int(p * 1000), 777]).random((N, N)) < p
        tgt = target_shapes(N)[shape]
    else:
        occ, tgt = instance(p, seed, N, 0.6)
    out = dict(model=model, N=N, p=p, seed=seed, shape=shape, atoms=int(occ.sum()), holes=int((tgt & ~occ).sum()),
               target=int(tgt.sum()), cands={}, ms={}, complete={})
    for name, fn in VARIANTS.items():
        t0 = time.perf_counter(); pl = fn(occ, tgt, cfg); dt = time.perf_counter() - t0
        check(occ, pl.moves, cfg, tgt, f"{name} {model} {N} {p} {seed} {shape}", need_fill=False)
        out["cands"][name] = CompactDigest.of(digest(occ, pl.moves, tgt, cfg))
        out["ms"][name] = dt * 1e3
        out["complete"][name] = bool(pl.info.get("complete"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--what", choices=["heldout", "scaling", "targets"], required=True)
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    jobs = jobs_for(a.what)                                  # identical instance lists to results/m4 (dev seeds)
    print(f"v6 dev {a.what}: {len(jobs)} instances x {len(VARIANTS)} variants", flush=True)
    res, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs, chunksize=2)):
            res.append(r)
            if (k + 1) % max(1, len(jobs) // 10) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    pickle.dump(dict(results=res), open(os.path.join(OUT, f"dev_{a.what}.pkl"), "wb"))
    print("wrote", a.what, f"({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
