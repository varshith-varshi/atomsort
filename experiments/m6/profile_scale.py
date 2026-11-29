"""
M6 Step 0: profile the frozen v5 (and the references Tetris, psca-multi) from ~1k to ~100k atoms. DEV data only
(seed range 510000+, never used for the final test set). Nothing here changes a planner.

  python -m experiments.m6.profile_scale            # all sizes, each run in its own process with a time limit
  python -m experiments.m6.profile_scale --report   # PROFILE tables from results/m6/profile_runs.jsonl

Per (planner, model, N, seed, timing): planning time (wall clock, after warm-up on a small array, in a fresh process),
peak RSS, #moves, #pick-ups, sort time, charged loss (tau = 30 s), noiseless fill, legality (strict checker for
N <= 200; above that the replay is skipped for time and only the digest is computed).
"""
from __future__ import annotations
import argparse, json, math, os, resource, subprocess, sys, time
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m6")
SIZES = {1000: 45, 2500: 71, 5000: 100, 10000: 141, 20000: 200, 50000: 316, 100000: 447}   # atoms ~ 0.5 N^2
SEEDS = {1000: 3, 2500: 3, 5000: 3, 10000: 3, 20000: 2, 50000: 1, 100000: 1}
PLANNERS = ["v5", "tetris", "psca-multi"]
LIMIT_S = {1000: 120, 2500: 180, 5000: 300, 10000: 600, 20000: 900, 50000: 1200, 100000: 1800}


def one(planner, model, N, seed, timing):
    from atomsort.config_v2 import V2Config
    from atomsort.model import random_occupancy, centered_square, side_for_ratio
    from atomsort.model.v2_eval import v2_validate
    from atomsort.v5.timemodel import digest, CompactDigest
    from atomsort.eval.benchmark import get_planner
    from atomsort.v5.planner import plan_v5
    from experiments.m1.report_timemodel_check import profiles
    prof = profiles()[1][timing]
    cfg = V2Config(uniform_displacement=(model == "U"), **prof.planner_overrides())
    rng = np.random.default_rng([seed, N, 500, 600])
    occ = random_occupancy(N, 0.5, rng)
    tgt = centered_square(N, side_for_ratio(N, 0.6))
    fn = (lambda o, t: plan_v5(o, t, cfg, prof)) if planner == "v5" else (lambda o, t: get_planner(planner)(o, t, cfg))
    w_occ = random_occupancy(24, 0.5, 1); w_tgt = centered_square(24, 14)
    fn(w_occ, w_tgt); fn(w_occ, w_tgt)                       # compile / warm up (not timed)
    t0 = time.perf_counter(); pl = fn(occ, tgt); tp = time.perf_counter() - t0
    out = dict(planner=planner, model=model, N=N, seed=seed, timing=timing, atoms=int(occ.sum()),
               target=int(tgt.sum()), plan_s=tp, chosen=pl.info.get("chosen", planner))
    if N <= 200:
        v = v2_validate(occ, pl.moves, cfg, tgt)
        out["legal"] = bool(v["legal"])
    cd = CompactDigest.of(digest(occ, pl.moves, tgt, cfg))
    e = cd.evaluate(prof, tp)
    out.update(moves=cd.n_moves, pickups=cd.n_handoffs, distance=cd.atom_distance, filled=bool(cd.filled),
               sort_ms=e["sort_time_ms"], E=e["exp_losses"], E_ch=e["exp_losses_plan"],
               peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one", nargs=5)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--max-atoms", type=int, default=100000)
    ap.add_argument("--timings", default="spec,barredo")
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    if a.one:
        p, m, N, s, t = a.one
        print("RESULT " + json.dumps(one(p, m, int(N), int(s), t)), flush=True)
        return
    if a.report:
        return report()
    path = os.path.join(OUT, "profile_runs.jsonl")
    done = set()
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line); done.add((r["planner"], r["model"], r["N"], r["seed"], r["timing"]))
    for atoms, N in SIZES.items():
        if atoms > a.max_atoms:
            continue
        for s in range(SEEDS[atoms]):
            seed = 510000 + s
            for model in "PU":
                for timing in a.timings.split(","):
                    for planner in PLANNERS:
                        key = (planner, model, N, seed, timing)
                        if key in done or (planner != "v5" and timing != a.timings.split(",")[0]):
                            continue                  # references do not read the timing: plan once per array
                        t0 = time.time()
                        try:
                            r = subprocess.run([sys.executable, "-m", "experiments.m6.profile_scale", "--one", planner, model,
                                                str(N), str(seed), timing], capture_output=True, text=True,
                                               timeout=LIMIT_S[atoms])
                            line = [l for l in r.stdout.splitlines() if l.startswith("RESULT ")]
                            res = json.loads(line[0][7:]) if line else dict(planner=planner, model=model, N=N, seed=seed,
                                                                             timing=timing, error=r.stderr[-300:])
                        except subprocess.TimeoutExpired:
                            res = dict(planner=planner, model=model, N=N, seed=seed, timing=timing,
                                       error=f"timeout > {LIMIT_S[atoms]} s")
                        open(path, "a").write(json.dumps(res) + "\n")
                        print(f"{planner:10s} {model} N={N:4d} {timing:8s} seed {seed}: "
                              + (f"plan {res['plan_s'] * 1e3:9.1f} ms, moves {res['moves']}, pick-ups {res['pickups']}, "
                                 f"E_ch {res['E_ch']:.1f}, rss {res['peak_rss_mb']:.0f} MB, {res['chosen']}"
                                 if "error" not in res else res["error"][-120:]) + f"  [{time.time() - t0:.0f}s]", flush=True)


def fit(x, y):
    x, y = np.log(np.asarray(x, float)), np.log(np.asarray(y, float))
    A = np.vstack([x, np.ones_like(x)]).T
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    s2 = float(((y - A @ coef) ** 2).sum()) / max(1, len(x) - 2)
    return float(coef[0]), float(math.sqrt(s2 * np.linalg.inv(A.T @ A)[0, 0]))


def hotspots(N, model, timing="spec", top=12):
    """cProfile of one v5 plan (after warm-up): functions by own time."""
    import cProfile, pstats, io
    from atomsort.config_v2 import V2Config
    from atomsort.model import random_occupancy, centered_square, side_for_ratio
    from atomsort.v5.planner import plan_v5
    from experiments.m1.report_timemodel_check import profiles
    prof = profiles()[1][timing]
    cfg = V2Config(uniform_displacement=(model == "U"), **prof.planner_overrides())
    occ = random_occupancy(N, 0.5, np.random.default_rng([510000, N, 500, 600]))
    tgt = centered_square(N, side_for_ratio(N, 0.6))
    plan_v5(random_occupancy(24, 0.5, 1), centered_square(24, 14), cfg, prof)
    pr = cProfile.Profile(); pr.enable(); pl = plan_v5(occ, tgt, cfg, prof); pr.disable()
    st = pstats.Stats(pr); st.sort_stats("tottime")
    tot = sum(v[2] for v in st.stats.values())
    rows = sorted(((v[2], v[3], v[1], k) for k, v in st.stats.items()), reverse=True)[:top]
    return pl.info.get("chosen"), tot, [(f"{os.path.relpath(k[0], ROOT) if k[0].startswith(ROOT) else os.path.basename(k[0])}:{k[1]} {k[2]}",
                                       tt, ct, nc) for tt, ct, nc, k in rows]


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def report():
    import math as _m
    rows = [json.loads(l) for l in open(os.path.join(OUT, "profile_runs.jsonl"))]
    rows = [r for r in rows if r["N"] <= 200]          # scope: 1k-20k atoms (50k-100k runs exist but are out of scope)
    ok = [r for r in rows if "error" not in r]
    err = [r for r in rows if "error" in r]
    L = ["# Profile of AtomSort v5 (frozen) and references from ~1k to ~100k atoms (Step 0 of v6)", "",
         "DEV data only: random loading p = 0.5, centred square target of side 0.6 N, seeds 510000+ (never used for the final "
         "test set). One planner run per (planner, model, array, timing) in a fresh process after a warm-up plan on a small "
         "array; planning time is a single wall-clock measurement on a 16-thread laptop CPU (i7-13620H) while other light "
         "work ran, so treat it as indicative (the final benchmark uses idle medians). Charged loss with tau = 30 s. "
         "Script: `python -m experiments.m6.profile_scale` (+ `--report`). Scope: ~1k to ~20k atoms (N = 45 to 200); runs at "
         "50k-100k atoms were made before the scope changed and are not reported.", "",
         "## Medians per size", "",
         "| planner | model | timing | N | atoms | runs | plan ms | moves | pick-ups | sort ms | E_ch | E_ch / atoms | S1 choice | peak RSS MB |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    groups = {}
    for r in ok:
        groups.setdefault((r["planner"], r["model"], r["timing"], r["N"]), []).append(r)
    for key in sorted(groups, key=lambda k: (k[0], k[1], k[2], k[3])):
        g = groups[key]
        med = lambda f: float(np.median([x[f] for x in g]))
        ch = ",".join(sorted({x["chosen"] for x in g}))
        L.append(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {med('atoms'):.0f} | {len(g)} | {med('plan_s') * 1e3:.1f} | "
                 f"{med('moves'):.0f} | {med('pickups'):.0f} | {med('sort_ms'):.1f} | {med('E_ch'):.1f} | "
                 f"{med('E_ch') / med('atoms') * 100:.2f} % | {ch} | {med('peak_rss_mb'):.0f} |")
    if err:
        L += ["", "Runs that did not finish: " + "; ".join(f"{r['planner']} {r['model']} N={r['N']} {r['timing']}: "
                                                         f"{r['error'][-60:]}" for r in err) + "."]
    L += ["", "## Fitted scaling exponents (log-log least squares over all sizes available, vs number of atoms)", "",
          "| planner | model | timing | planning time | sort time | moves | pick-ups | sizes |", "|---|---|---|---|---|---|---|---|"]
    FITS = {}
    for (pl, m, t) in sorted({k[:3] for k in groups}):
        ks = sorted(k for k in groups if k[:3] == (pl, m, t))
        if len(ks) < 3:
            continue
        xs = [np.median([x["atoms"] for x in groups[k]]) for k in ks]
        f = {}
        for fld in ("plan_s", "sort_ms", "moves", "pickups"):
            f[fld] = fit(xs, [np.median([x[fld] for x in groups[k]]) for k in ks])
        FITS[(pl, m, t)] = f
        L.append(f"| {pl} | {m} | {t} | N^{f['plan_s'][0]:.2f} ± {f['plan_s'][1]:.2f} | N^{f['sort_ms'][0]:.2f} ± {f['sort_ms'][1]:.2f} | "
                 f"N^{f['moves'][0]:.2f} ± {f['moves'][1]:.2f} | N^{f['pickups'][0]:.2f} ± {f['pickups'][1]:.2f} | "
                 f"{min(xs):.0f}–{max(xs):.0f} |")
    json.dump({"|".join(k): v for k, v in FITS.items()}, open(os.path.join(OUT, "profile_fits.json"), "w"), indent=1)
    L += ["", "(N here = number of atoms. Literature reference points: Tetris reports ~N^1.03 parallel displacements and PSCA "
          "~N^0.39–0.48 moves in their own settings; see results/m4/PSCA_REPRODUCTION.md.)", "",
          "## Where v5 spends its planning time (cProfile, one plan after warm-up, functions by own time)", ""]
    for N, model in ((141, "U"), (141, "P"), (200, "U"), (200, "P")):
        ch, tot, hs = hotspots(N, model)
        L += [f"**N = {N} ({model} model, spec timing; S1 chose {ch}; total profiled {tot * 1e3:.0f} ms)**", "",
              "| function | own time ms | cumulative ms | calls |", "|---|---|---|---|"]
        L += [f"| `{nm}` | {tt * 1e3:.1f} | {ct * 1e3:.1f} | {nc} |" for nm, tt, ct, nc in hs] + [""]
    open(os.path.join(OUT, "PROFILE_tables.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
