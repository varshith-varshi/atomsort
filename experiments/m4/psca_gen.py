"""
PSCA benchmark (Step 2), part 1: plan every PSCA variant on the SAME instances as the v5 results and store digests.

  python -m experiments.m4.psca_gen --what heldout --procs 8     # 1200 new held-out arrays (M3 set, seeds 300000+)
  python -m experiments.m4.psca_gen --what scaling --procs 8     # M3 held-out scaling set (N = 32..120, seeds 310000+)
  python -m experiments.m4.psca_gen --what targets --procs 8     # non-rectangular targets (new seeds 320000+)

Instances come from experiments.m3.gen_candidates.instance (identical generator and seeds), so every PSCA plan is
paired with the v5 / Tetris plans already stored in results/m3/cands_heldout.pkl and scaling_heldout.pkl. Every plan
is replayed through the strict checker (v2_validate). Planning times recorded here are under load and are NOT
reported; the charge uses experiments/m4/psca_idle_timing.py. Nothing in AtomSort v5 is changed or re-tuned.
Output: results/m4/psca_<what>.pkl (git-ignored; regenerate with this script).
"""
from __future__ import annotations
import argparse, json, os, pickle, time
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v5.timemodel import digest, CompactDigest
from experiments.m3.gen_candidates import CONF as M3CONF, instance, check
from experiments.m3.gen_scaling import SC, OFFS

HERE = os.path.dirname(__file__)
CONF = json.load(open(os.path.join(HERE, "psca_config.json")))
OUT = os.path.join(HERE, "..", "..", "results", "m4")


def variants(kind):
    v = CONF["variants"][kind]
    return v + [n + "-repair" for n in v if n.startswith("psca")]


def target_shapes(N=46):
    from atomsort.v4 import targets as T
    S = CONF["targets"]["shapes"]
    out = {}
    for k, (fn, args) in S.items():
        out[k] = getattr(T, fn)(N, N, *args) if fn != "zones" else T.zones(N, N, [tuple(a) for a in args])
    return out


def _profiles():
    from experiments.m1.report_timemodel_check import profiles
    return profiles()[1]


def plan_one(occ, tgt, cfg, name):
    """name 'v5@<profile>' = shipped v5 told that profile; 'v5core@<profile>' = v5 without the S1 selector
    (T2 + S2 core only; used where the selector picks a rectangle-only planner)."""
    t0 = time.perf_counter()
    if "@" in name:
        from atomsort.v5.planner import plan_v5
        kind, pn = name.split("@")
        pl = plan_v5(occ, tgt, cfg, _profiles()[pn], s1="gate" if kind == "v5" else None)
    else:
        pl = get_planner(name)(occ, tgt, cfg)
    return pl, (time.perf_counter() - t0) * 1e3


def run(job):
    what, model, N, p, seed, shape = job
    cfg = V2Config(uniform_displacement=(model == "U"))
    if what == "targets":
        occ = np.random.default_rng([seed, N, int(p * 1000), 777]).random((N, N)) < p
        tgt = target_shapes(N)[shape]
        names = variants("targets") + [f"{k}@{pn}" for k in ("v5", "v5core") for pn in CONF["named_report"]]
    else:
        occ, tgt = instance(p, seed, N, M3CONF["instances"]["ratio"])
        names = variants(what)
    out = dict(model=model, N=N, p=p, seed=seed, shape=shape, atoms=int(occ.sum()), holes=int((tgt & ~occ).sum()),
               target=int(tgt.sum()), cands={}, ms={}, complete={}, errors={})
    for name in names:
        try:
            pl, ms = plan_one(occ, tgt, cfg, name)
        except ValueError as e:              # a planner that cannot handle this target shape (recorded, reported)
            out["errors"][name] = str(e)
            continue
        check(occ, pl.moves, cfg, tgt, f"{name} {model} {N} {p} {seed} {shape}", need_fill=False)
        out["cands"][name] = CompactDigest.of(digest(occ, pl.moves, tgt, cfg))
        out["ms"][name] = ms
        out["complete"][name] = bool(pl.info.get("complete"))
    return out


def jobs_for(what, seeds=None):
    if what == "heldout":
        S, I = M3CONF["sets"]["heldout"], M3CONF["instances"]
        return [(what, m, I["N"], p, S["seed_offset"] + s, None) for m in I["models"] for p in I["p"]
                for s in range(seeds or S["seeds_per_cell"])]
    if what == "scaling":
        return [(what, m, N, p, OFFS["heldout"] + s, None) for N in sorted(SC["N"], reverse=True) for m in ("U", "P")
                for p in SC["p"] for s in range(seeds or SC["seeds_per_cell_heldout"])]
    T = CONF["targets"]
    return [(what, m, 46, T["p"], T["seed_offset"] + s, sh) for m in ("U", "P") for sh in T["shapes"]
            for s in range(seeds or T["seeds"])]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--what", choices=["heldout", "scaling", "targets"], required=True)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--seeds", type=int, default=None)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    jobs = jobs_for(a.what, a.seeds)
    print(f"PSCA {a.what}: {len(jobs)} instances x {len(variants(a.what))} variants, {a.procs} procs", flush=True)
    res, t0 = [], time.time()
    with Pool(a.procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run, jobs, chunksize=2)):
            res.append(r)
            if (k + 1) % max(1, len(jobs) // 10) == 0:
                print(f"  {k + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    tag = f"_s{a.seeds}" if a.seeds else ""
    pickle.dump(dict(conf=CONF, results=res), open(os.path.join(OUT, f"psca_{a.what}{tag}.pkl"), "wb"))
    print("wrote", a.what, f"({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
