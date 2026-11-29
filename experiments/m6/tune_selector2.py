"""
v6 selector, second tuning (after test set 1 revealed that the first rule lost to v5 at loading 0.6 in the U model).
DEV sets only. Writes atomsort/v6/policy_v2.json (v2 rule; becomes policy.json after test set 1 is finished) and results/m6/TUNING2.md.

  python -m experiments.m6.tune_selector2

Changes from the first tuning (experiments/m6/tune_selector.py):
1. Feature: the loading fraction f = n_atoms / n_sites (measured from the occupancy image at run time). The thresholds
   for "use the line planner" (k_LP on kappa and n_big on the number of atoms) are tuned separately for f < f_split and
   f >= f_split; f_split is tuned too.
2. Objective: minimise the mean regret (as before) SUBJECT TO a per-cell guard against v5: in every dev cell,
   mean E_ch(v6) <= (1 + MARGIN) mean E_ch(v5). Cells: N = 46 set = model x timing profile (198) x loading; scaling and
   frontier sets = model x N x loading x named timing; targets = model x shape x named timing. The guard is always
   satisfiable: the grid contains the rule that reproduces v5's choices exactly (no line planner).
MARGIN = 1 %: about twice the 95 % CI half-width of a 200-array dev cell (+-0.5 %), so the guard is not triggered by
noise in the large cells but forbids systematic regressions; for the 10-30-array cells it is a firm constraint.
"""
from __future__ import annotations
import itertools, json, math, os
from collections import defaultdict
import numpy as np

from experiments.m6.tune_selector import items, Arr, CANDS, POLICY_OUT, OUT

MARGIN = 0.01
GRID = dict(k_shape=[0.0, 0.5, 1, 2, 4, math.inf], n_big=[1500, 2500, 4000, 6000, 9000, math.inf],
            k_lp=[0.0, 0.25, 0.5, 1, 2, 4, math.inf], n_eng=[0, 1500, 3000], f_split=[0.525, 0.575])


class Arr2(Arr):
    def __init__(self, its):
        super().__init__(its)
        self.fill = np.array([i["n_atoms"] / (i["N"] * i["N"]) for i in its], float)
        keys = [(i["set"], i["model"], i["prof"], i.get("N"), i.get("p"), i.get("shape")) for i in its]
        uniq = {k: j for j, k in enumerate(dict.fromkeys(keys))}
        self.cell = np.array([uniq[k] for k in keys])
        self.ncell = len(uniq)
        sets = np.unique(self.set)
        size = {s: (self.set == s).sum() for s in sets}
        self.w = np.array([1.0 / (len(sets) * size[s]) for s in self.set])      # equal weight per set

    def sub(self, mask):
        o = object.__new__(Arr2)
        for k, v in self.__dict__.items():
            setattr(o, k, v[mask] if isinstance(v, np.ndarray) and v.shape[:1] == mask.shape else v)
        # re-index cells and weights within the subset
        uniq = {c: j for j, c in enumerate(dict.fromkeys(o.cell.tolist()))}
        o.cell = np.array([uniq[c] for c in o.cell.tolist()], int); o.ncell = len(uniq)
        sets = np.unique(o.set); size = {s: (o.set == s).sum() for s in sets}
        o.w = np.array([1.0 / (len(sets) * size[s]) for s in o.set])
        return o


def lp_index(A, p):
    return np.where(A.model == "U", np.where(A.n <= p["n_eng"], 2, 4), 4)        # LP2 (U, small) else LP4


def choose(A, p):
    lp = lp_index(A, p)
    g = np.where(A.gate == "core", 0, np.where(A.gate == "lr1", 1, lp))
    hi = A.fill >= p["f_split"]
    kl = np.where(hi, p["k_lp_hi"], p["k_lp_lo"]); nb = np.where(hi, p["n_big_hi"], p["n_big_lo"])
    use = (A.n >= nb) | (A.kappa >= kl)
    rect = np.where(use, lp, g)
    shape = np.where(A.kappa >= p["k_shape"], lp, 0)
    return np.where(A.rect, rect, shape)


def evaluate(A, p, mask=None):
    """(objective contribution, worst cell ratio v6/v5 - 1) over the items in mask."""
    c = choose(A, p)
    e = A.E[np.arange(len(c)), c]
    m = np.ones(len(c), bool) if mask is None else mask
    obj = float((A.w[m] * (e[m] / A.best[m] - 1)).sum())
    s6 = np.bincount(A.cell[m], e[m], A.ncell); s5 = np.bincount(A.cell[m], A.v5[m], A.ncell)
    k = np.bincount(A.cell[m], minlength=A.ncell) > 0
    worst = float((s6[k] / s5[k] - 1).max()) if k.any() else -1.0
    return obj, worst


def fit(A):
    """Separable search: non-rectangular items depend only on (k_shape, n_eng); rectangular ones on the rest."""
    rect, nonrect = A.rect, ~A.rect
    best = None
    for ne in GRID["n_eng"]:
        bs = None
        for ks in GRID["k_shape"]:
            p = dict(k_shape=ks, n_eng=ne, f_split=0.55, k_lp_lo=math.inf, k_lp_hi=math.inf, n_big_lo=math.inf, n_big_hi=math.inf)
            o, w = evaluate(A, p, nonrect)
            if w <= MARGIN and (bs is None or o < bs[0] - 1e-12):
                bs = (o, ks)
        br = None
        for fs, kl, kh, nl, nh in itertools.product(GRID["f_split"], GRID["k_lp"], GRID["k_lp"], GRID["n_big"], GRID["n_big"]):
            p = dict(k_shape=0.0, n_eng=ne, f_split=fs, k_lp_lo=kl, k_lp_hi=kh, n_big_lo=nl, n_big_hi=nh)
            o, w = evaluate(A, p, rect)
            if w <= MARGIN and (br is None or o < br[0] - 1e-12):
                br = (o, p)
        if bs is None or br is None:
            continue
        p = dict(br[1]); p["k_shape"] = bs[1]
        tot = bs[0] + br[0]
        if best is None or tot < best[0] - 1e-12:
            best = (tot, p)
    return best


def main():
    its = items()
    A = Arr2(its)
    L = ["# v6 selector tuning, round 2 (DEV sets only)", "",
         "Why: on test set 1 the round-1 rule (κ and array size only) lost to v5 at loading 0.6 in the U model "
         "(results/m6/V6_BENCHMARK.md, test set 1). Round 2 adds the loading fraction f = atoms / sites (from the image) and "
         f"a per-cell guard: in every dev cell v6's mean charged loss must be ≤ (1 + {100 * MARGIN:.0f} %) × v5's. Rule and "
         "grid: `experiments/m6/tune_selector2.py`.", "",
         f"Margin {100 * MARGIN:.0f} %: about twice the 95 % CI half-width of a 200-array dev cell (±0.5 %); smaller margins "
         "would be driven by noise in the 200-array cells, larger ones would allow systematic regressions against v5.", "",
         "## 2-fold cross-validation over dev seeds", "",
         "| model | fit half | params | objective (fit) | objective (held back) | worst cell vs v5 (held back) |", "|---|---|---|---|---|---|"]
    for model in "UP":
        for fold in (0, 1):
            Af = A.sub((A.model == model) & (A.seed % 2 == fold))
            Ae = A.sub((A.model == model) & (A.seed % 2 != fold))
            o, p = fit(Af)
            oe, we = evaluate(Ae, p)
            L.append(f"| {model} | {'even' if fold == 0 else 'odd'} | {p} | {100 * o:.2f} % | {100 * oe:.2f} % | {100 * we:+.2f} % |")
    final = {}
    L += ["", "## Final parameters (all dev seeds)", "",
          "| model | params | objective | worst dev cell vs v5 | cells within 0.1 % of the guard | round-1 rule: objective / worst cell |",
          "|---|---|---|---|---|---|"]
    import json as _j
    old = _j.load(open(POLICY_OUT))
    for model in "UP":
        Am = A.sub(A.model == model)
        o, p = fit(Am)
        final[model] = p
        c = choose(Am, p); e = Am.E[np.arange(len(c)), c]
        s6 = np.bincount(Am.cell, e, Am.ncell); s5 = np.bincount(Am.cell, Am.v5, Am.ncell)
        ratio = s6 / s5 - 1
        po = old[model]
        p_old = dict(k_shape=po["k_shape"] if po["k_shape"] is not None else math.inf, n_eng=po["n_eng"] or 0, f_split=0.5,
                     k_lp_lo=po["k_lp"] if po["k_lp"] is not None else math.inf, k_lp_hi=po["k_lp"] if po["k_lp"] is not None else math.inf,
                     n_big_lo=po["n_big"] if po["n_big"] is not None else math.inf, n_big_hi=po["n_big"] if po["n_big"] is not None else math.inf)
        oo, wo = evaluate(Am, p_old)
        L.append(f"| {model} | {p} | {100 * o:.2f} % | {100 * ratio.max():+.2f} % | {int((ratio > MARGIN - 0.001).sum())} of {Am.ncell} | "
                 f"{100 * oo:.2f} % / {100 * wo:+.2f} % |")
    L += ["", "## Choice shares on dev (final parameters)", "", "| model | set | core | lr1 | lp2 | lp3 | lp4 |", "|---|---|---|---|---|---|---|"]
    for model in "UP":
        for st in ("heldout", "scaling", "targets", "frontier"):
            As = A.sub((A.model == model) & (A.set == st))
            cc = np.bincount(choose(As, final[model]), minlength=len(CANDS))
            L.append(f"| {model} | {st} | " + " | ".join(f"{100 * cc[j] / cc.sum():.0f} %" for j in range(len(CANDS))) + " |")
    pol = {m: dict({k: (None if v == math.inf else v) for k, v in P.items()}, n_orient=None) for m, P in final.items()}
    pol["_doc"] = ("v6 S1 parameters, round 2 (experiments/m6/tune_selector2.py, DEV sets only; loading-aware with a 1 % "
                   "per-cell guard against v5). None = infinity.")
    pol["_version"] = 2
    json.dump(pol, open(POLICY_OUT.replace("policy.json", "policy_v2.json"), "w"), indent=1)
    open(os.path.join(OUT, "TUNING2.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
