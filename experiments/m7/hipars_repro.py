"""
HiPARS (Winklmann & Schulz, arXiv:2509.12083) — reproduction check with the AUTHORS' code
(external/resorting, commit 6322030, built with resorting_cpp/Makefile; LGPL-2.1).

Paper's headline (Sec. VI): for a 400-site target at initial filling f = 0.75 (total array 1.5x the target side), HiPARS
sequences execute in about 5.5 ms under t_m(d) = 120 us + d / (0.13 um/us) with 4.49 um spacing, vs ~13 ms for PSCA;
planning run time ~2.8 ms at n_t = 225, f = 0.75. We re-run the authors' own benchmark procedure
(resorting_cpp/test/main.cpp, test iteration 8: offset 120 us, linear cost 4.49/0.55 us per site, 16x16 tones, 256 traps;
config file scripts/sortingConfig.cfg) and evaluate the same two time functions the benchmark records.

  .venv/bin/python -m experiments.m7.hipars_repro      -> results/m7/hipars_repro.json, HIPARS_REPRODUCTION.md
"""
from __future__ import annotations
import json, math, os, sys, time
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HIP = os.path.join(ROOT, "external", "resorting")
sys.path.insert(0, os.path.join(HIP, "resorting_pip", "hipars"))
import resorting_cpp  # noqa: E402

OUT = os.path.join(ROOT, "results", "m7")


def configure(linear=4.49 / 0.55, between=True, multi=None):
    c = resorting_cpp.Config()
    c.readConfig(os.path.join(HIP, "scripts", "sortingConfig.cfg"))
    c.moveCostOffset = 120.0
    c.moveCostScalingLinear = linear
    c.aodRowLimit = 16; c.aodColLimit = 16; c.aodTotalLimit = 256
    c.allowMovesBetweenRows = between; c.allowMovesBetweenCols = between
    if multi is not None:
        c.allowMultipleMovesPerAtom = multi
    c.logLevel = "off"
    return c


def move_time_us(moves, speed_um_per_us, spacing=4.49):
    """The authors' benchmark: per move 120 us + spacing/speed x sum over sub-steps of the Euclidean norm of the
    largest row and largest column displacement of that sub-step."""
    tot, dist, cnt = 0.0, 0.0, 0
    for mv in moves:
        t = 120.0
        st = mv.steps
        for a, b in zip(st[:-1], st[1:]):
            dr = max((abs(x - y) for x, y in zip(b.rowSelection, a.rowSelection)), default=0.0)
            dc = max((abs(x - y) for x, y in zip(b.colSelection, a.colSelection)), default=0.0)
            d = math.hypot(dr, dc)
            t += spacing / speed_um_per_us * d
            dist += d
        tot += t; cnt += 1
    return tot, dist, cnt


def run(sub, f, iters, seed=12345, factor=1.5, **cfg):
    configure(**cfg)
    rng = np.random.default_rng([seed, sub, int(f * 100)])
    total = int(sub * factor + 0.5)
    lo = (total - sub) // 2
    tgt = np.ones((sub, sub), bool)
    T13, T55, M, D, RT, ok = [], [], [], [], [], 0
    for _ in range(iters):
        occ = rng.random((total, total)) < f
        t0 = time.perf_counter()
        res = resorting_cpp.sortParallel(occ, lo, lo + sub, lo, lo + sub, tgt)
        RT.append((time.perf_counter() - t0) * 1e3)
        if res is None:
            continue
        ok += 1
        t13, d, c = move_time_us(res, 0.13); t55, _, _ = move_time_us(res, 0.55)
        T13.append(t13 / 1e3); T55.append(t55 / 1e3); M.append(c); D.append(d)
    s = lambda v: (float(np.mean(v)), float(np.std(v)))
    return dict(n_t=sub * sub, f=f, iters=iters, success=ok / iters, moves=s(M), dist_sites=s(D), t13_ms=s(T13),
                t55_ms=s(T55), runtime_ms=s(RT))


def main():
    os.makedirs(OUT, exist_ok=True)
    R = {}
    # warm-up (first call loads the library / allocates)
    run(7, 0.5, 5)
    R["headline_400_f075"] = run(20, 0.75, 300)
    R["runtime_225_f075"] = run(15, 0.75, 300)
    R["f050_400"] = run(20, 0.5, 300)
    R["no_between_400_f075"] = run(20, 0.75, 300, between=False)
    json.dump(R, open(os.path.join(OUT, "hipars_repro.json"), "w"), indent=1)
    h = R["headline_400_f075"]
    dev = 100 * (h["t13_ms"][0] / 5.5 - 1)
    L = ["# HiPARS reproduction (authors' code)", "",
         "Winklmann & Schulz, *HiPARS: Highly-Parallel Atom Rearrangement Sequencer*, IEEE QCE 2025, arXiv:2509.12083. "
         "Code: https://github.com/jonaswinklmann/resorting (commit 6322030, LGPL-2.1), built unchanged in `external/resorting`. "
         "Script: `experiments/m7/hipars_repro.py`.", "",
         "Procedure = the authors' benchmark (`resorting_cpp/test/main.cpp`, iteration 8): target n_t sites, total array 1.5× "
         "the target side, filling f, cost offset 120 µs, linear cost 4.49/0.55 µs per site, 16 × 16 tones, ≤ 256 traps, "
         "`scripts/sortingConfig.cfg` otherwise. Execution time t_m(d) = 120 µs + 4.49 µm × d / v per move, d = Σ over "
         "sub-steps of the Euclidean norm of the largest row and column displacement.", "",
         "| case | n_t | f | success | moves | distance (sites) | exec. time, v = 0.13 µm/µs (ms) | v = 0.55 (ms) | planning (ms) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, r in R.items():
        L.append(f"| {k} | {r['n_t']} | {r['f']} | {r['success']:.3f} | {r['moves'][0]:.1f} ± {r['moves'][1]:.1f} | "
                 f"{r['dist_sites'][0]:.0f} | {r['t13_ms'][0]:.2f} ± {r['t13_ms'][1]:.2f} | {r['t55_ms'][0]:.2f} | {r['runtime_ms'][0]:.2f} |")
    L += ["", f"**Headline check:** paper ≈ 5.5 ms for n_t = 400, f = 0.75 at v = 0.13 µm/µs; ours "
          f"{h['t13_ms'][0]:.2f} ms ({dev:+.1f} %). Planning time at n_t = 225, f = 0.75: paper ≈ 2.8 ms (i7-1165G7); ours "
          f"{R['runtime_225_f075']['runtime_ms'][0]:.2f} ms (i7-13620H)."]
    open(os.path.join(OUT, "HIPARS_REPRODUCTION.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
