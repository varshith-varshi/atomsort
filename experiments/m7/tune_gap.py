"""
v7 gap-transport rule (DEV only): which of GT3-S, GT3-L, v6 to run on hardware with gap transport (P model).
Dev arrays: seeds 530000+ (the v6 frontier dev range; never used by any test set), N = 46 ... 200, loading 0.5-0.6,
the six named timings.  Planning times measured in one process on this machine (performance profile).
Rule: n <= n_s -> GT3-S; elif n <= n_l or kappa <= k_l -> GT3-L; else v6.  Objective: mean charged loss relative to
the best of the three per item; guard: every dev cell (N x loading x timing) within 1 % of v6.

  python -m experiments.m7.tune_gap            -> results/m7/gap_dev.json, TUNING_GAP.md, atomsort/v7/policy.json
"""
from __future__ import annotations
import itertools, json, math, os, time
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.v5.planner import overhead_ratio
from atomsort.v5.timemodel import digest, CompactDigest
from atomsort.v6.planner import plan_v6
from atomsort.v7.gt3 import plan_gt3
from atomsort.v7.planner import GT3_S, GT3_L
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import instance

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = os.path.join(ROOT, "results", "m7")
SIZES = {46: 20, 71: 8, 100: 6, 141: 4, 173: 3, 200: 3}
NAMED = ["spec", "psca_atlas", "darmstadt", "darmstadt_cj", "caltech", "barredo"]
MARGIN = 0.01


def collect():
    named = profiles()[1]
    rows = []
    warm = instance(0.5, 1, 46, 0.6)
    for pn in NAMED:
        cfg = V2Config(uniform_displacement=False, gap_transport=True, gap_empty_onto_occupied=True, **named[pn].planner_overrides())
        plan_gt3(*warm, cfg, **GT3_S); plan_gt3(*warm, cfg, **GT3_L); plan_v6(*warm, cfg, named[pn])
    for N, ns in SIZES.items():
        t0 = time.time()
        for s in range(ns):
            for p in (0.5, 0.55, 0.6):
                occ, tgt = instance(p, 530000 + s, N, 0.6)
                for pn in NAMED:
                    prof = named[pn]
                    cfg = V2Config(uniform_displacement=False, gap_transport=True, gap_empty_onto_occupied=True, **prof.planner_overrides())
                    row = dict(N=N, p=p, seed=530000 + s, prof=pn, atoms=int(occ.sum()), kappa=overhead_ratio(int(occ.sum()), cfg, prof))
                    for nm, fn in (("gt3-s", lambda: plan_gt3(occ, tgt, cfg, **GT3_S)), ("gt3-l", lambda: plan_gt3(occ, tgt, cfg, **GT3_L)),
                                   ("v6", lambda: plan_v6(occ, tgt, cfg, prof))):
                        t = time.perf_counter(); pl = fn(); dt = time.perf_counter() - t
                        cd = CompactDigest.of(digest(occ, pl.moves, tgt, cfg))
                        row[nm] = cd.evaluate(prof, dt)["exp_losses_plan"] if cd.filled else float("inf")
                        row[nm + "_ms"] = dt * 1e3
                    rows.append(row)
        print(f"N={N} done ({time.time() - t0:.0f}s)", flush=True)
    json.dump(rows, open(os.path.join(OUT, "gap_dev.json"), "w"))
    return rows


def choose(r, p):
    if r["atoms"] <= p["n_s"]:
        return "gt3-s"
    if r["atoms"] <= p["n_l"] or r["kappa"] <= p["k_l"]:
        return "gt3-l"
    return "v6"


def main():
    path = os.path.join(OUT, "gap_dev.json")
    rows = json.load(open(path)) if os.path.exists(path) else collect()
    GN = [0, 1500, 2500, 4000, 6000, 9000, 13000, math.inf]
    GK = [0.0, 0.5, 1, 2, 4, 8, 16, math.inf]
    cells = {}
    for i, r in enumerate(rows):
        cells.setdefault((r["N"], r["p"], r["prof"]), []).append(i)
    best = None
    for ns, nl, kl in itertools.product(GN, GN, GK):
        p = dict(n_s=ns, n_l=nl, k_l=kl)
        ch = [choose(r, p) for r in rows]
        e = np.array([r[c] for r, c in zip(rows, ch)])
        b = np.array([min(r["gt3-s"], r["gt3-l"], r["v6"]) for r in rows])
        obj = float(np.mean(e / b - 1))
        worst = max(np.mean([e[i] for i in ix]) / np.mean([rows[i]["v6"] for i in ix]) - 1 for ix in cells.values())
        if worst <= MARGIN and (best is None or obj < best[0] - 1e-12):
            best = (obj, p, worst)
    obj, p, worst = best
    L = ["# v7 gap-transport rule (DEV only)", "",
         "Dev arrays: seeds 530000+, N = " + ", ".join(f"{n} ({k} seeds)" for n, k in SIZES.items()) + ", loading 0.5/0.55/0.6, "
         "named timings " + ", ".join(NAMED) + "; in-process planning times. Script `experiments/m7/tune_gap.py`.", "",
         f"Chosen: n_s = {p['n_s']}, n_l = {p['n_l']}, k_l = {p['k_l']} (mean regret {100 * obj:.2f} %, worst dev cell vs v6 {100 * worst:+.2f} %).", "",
         "| N | atoms | timing | GT3-S | GT3-L | v6 | chosen |", "|---|---|---|---|---|---|---|"]
    for (N, pp, pn), ix in sorted(cells.items()):
        if pp != 0.55:
            continue
        m = lambda k: np.mean([rows[i][k] for i in ix])
        L.append(f"| {N} | {m('atoms'):.0f} | {pn} | {m('gt3-s'):.1f} | {m('gt3-l'):.1f} | {m('v6'):.1f} | {choose(rows[ix[0]], p)} |")
    open(os.path.join(OUT, "TUNING_GAP.md"), "w").write("\n".join(L) + "\n")
    pol = json.load(open(os.path.join(ROOT, "atomsort", "v7", "policy.json")))
    pol["gap_rule"] = {k: (None if v == math.inf else v) for k, v in p.items()}
    json.dump(pol, open(os.path.join(ROOT, "atomsort", "v7", "policy.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
