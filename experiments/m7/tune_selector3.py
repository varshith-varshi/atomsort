"""
v7 U-model selector fix (DEV sets only).  v6's round-2 rule has one loading threshold (f_split = 0.525) for the U model;
at loading 0.55 it never uses the line planner, which loses to psca-multi at 10k-20k atoms on fast timings (v6 test set
2).  v7 rule (policy "_version": 3): three loading bands f < f1 <= f < f2 <= f, each with its own n_big and k_lp.
Objective: mean regret against the best candidate per dev item (equal weight per dev set), subject to a per-cell guard
against v6 (round-2 rule): in every dev cell mean E_ch(v7) <= (1 + 1 %) mean E_ch(v6).  Bands are independent (a dev cell
has one loading), so each band is tuned separately.  P-model parameters are v6's, unchanged.

  python -m experiments.m7.tune_selector3   -> atomsort/v7/policy_v6rule.json, results/m7/TUNING3.md
"""
from __future__ import annotations
import itertools, json, math, os
import numpy as np

from experiments.m6.tune_selector import items, CANDS
from experiments.m6.tune_selector2 import Arr2, choose as choose_v2

MARGIN = 0.01
F1, F2 = 0.525, 0.575
GN = [1500, 2500, 4000, 6000, 9000, math.inf]
GK = [0.0, 0.25, 0.5, 1, 2, 4, math.inf]
ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = os.path.join(ROOT, "results", "m7")


def choose3(A, p):
    lp = np.where(A.model == "U", np.where(A.n <= p["n_eng"], 2, 4), 4)
    g = np.where(A.gate == "core", 0, np.where(A.gate == "lr1", 1, lp))
    band = np.where(A.fill < p["f1"], 0, np.where(A.fill < p["f2"], 1, 2))
    nb = np.array(p["n_big"])[band]; kl = np.array(p["k_lp"])[band]; km = np.array(p["k_max"])[band]
    use = ((A.n >= nb) & (A.kappa <= km)) | (A.kappa >= kl)
    rect = np.where(use, lp, g)
    shape = np.where(A.kappa >= p["k_shape"], lp, 0)
    return np.where(A.rect, rect, shape)


def main():
    pv2 = json.load(open(os.path.join(ROOT, "atomsort", "v6", "policy_v2.json")))
    inf = lambda v: math.inf if v is None else v
    A = Arr2(items())
    Au = A.sub(A.model == "U")
    U2 = {k: inf(v) for k, v in pv2["U"].items()}
    base = choose_v2(Au, dict(k_shape=U2["k_shape"], n_eng=U2["n_eng"], f_split=U2["f_split"], k_lp_lo=U2["k_lp_lo"],
                              k_lp_hi=U2["k_lp_hi"], n_big_lo=U2["n_big_lo"], n_big_hi=U2["n_big_hi"]))
    e6 = Au.E[np.arange(len(base)), base]
    band_of = np.where(Au.fill < F1, 0, np.where(Au.fill < F2, 1, 2))
    best = {}
    L = ["# v7 U-model selector fix (DEV sets only)", "",
         f"Three loading bands (f < {F1}, {F1} ≤ f < {F2}, f ≥ {F2}); per band the line-planner thresholds n_big and k_LP; "
         f"guard: every dev cell ≤ (1 + {100 * MARGIN:.0f} %) × v6 (round-2 rule). Script `experiments/m7/tune_selector3.py`.", "",
         "| band | n_big | k_LP | k_max (size rule) | objective (band) | v6 objective (band) | worst cell vs v6 |", "|---|---|---|---|---|---|---|"]
    for b in (0, 1, 2):
        m = band_of == b
        if not m.any():
            continue
        cand = []
        for nb, kl, km in itertools.product(GN, GK, GK):
            p = dict(k_shape=U2["k_shape"], n_eng=U2["n_eng"], f1=F1, f2=F2, n_big=[nb] * 3, k_lp=[kl] * 3, k_max=[km] * 3)
            c = choose3(Au, p)
            e = Au.E[np.arange(len(c)), c]
            obj = float((Au.w[m] * (e[m] / Au.best[m] - 1)).sum())
            s7 = np.bincount(Au.cell[m], e[m], Au.ncell); s6 = np.bincount(Au.cell[m], e6[m], Au.ncell)
            k = np.bincount(Au.cell[m], minlength=Au.ncell) > 0
            worst = float((s7[k] / s6[k] - 1).max())
            if worst <= MARGIN:
                cand.append((obj, nb, kl, km, worst))
        cand.sort()
        obj, nb, kl, km, worst = cand[0]
        o6 = float((Au.w[m] * (e6[m] / Au.best[m] - 1)).sum())
        best[b] = (nb, kl, km)
        L.append(f"| {b} | {nb} | {kl} | {km} | {100 * obj:.3f} % | {100 * o6:.3f} % | {100 * worst:+.2f} % |")
    pol = json.loads(json.dumps(pv2))
    pol["_version"] = 3
    pol["U"] = dict(k_shape=pv2["U"]["k_shape"], n_eng=pv2["U"]["n_eng"], f1=F1, f2=F2, n_orient=None,
                    n_big=[None if best[b][0] == math.inf else best[b][0] for b in (0, 1, 2)],
                    k_lp=[None if best[b][1] == math.inf else best[b][1] for b in (0, 1, 2)],
                    k_max=[None if best[b][2] == math.inf else best[b][2] for b in (0, 1, 2)])
    P2 = pv2["P"]
    pol["P"] = dict(k_shape=P2["k_shape"], n_eng=P2["n_eng"], f1=P2["f_split"], f2=P2["f_split"], n_orient=None,
                    n_big=[P2["n_big_lo"], P2["n_big_hi"], P2["n_big_hi"]], k_lp=[P2["k_lp_lo"], P2["k_lp_hi"], P2["k_lp_hi"]],
                    k_max=[None, None, None])
    pol["_doc"] = "v7 selector for the no-gap hardware: v6 round-2 rule with three loading bands in the U model (DEV only)."
    json.dump(pol, open(os.path.join(ROOT, "atomsort", "v7", "policy_v6rule.json"), "w"), indent=1)
    open(os.path.join(OUT, "TUNING3.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L)); print(pol["U"])


if __name__ == "__main__":
    main()
