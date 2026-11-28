"""
v6 S1 selector tuning on the DEV sets only (former held-out N = 46 set with all 198 timing profiles, scaling set with
the 4 named timings, target set with 3 named timings). Writes atomsort/v6/policy.json and results/m6/TUNING.md.

  python -m experiments.m6.tune_selector

Rule (per move model; v6 only ever picks OUR planners: v5's core, lr1, LP2, LP3):
    if target is not a full rectangle:   LP if kappa >= k_shape else core
    elif n_atoms >= n_big:               LP
    elif kappa >= k_lp:                  LP
    else: v5's own gate (core / lr1; its 'tetris' choice is replaced by LP)
    LP = LP2 (shared engine, more multi-line batching) if U model and n_atoms <= n_eng,
         else LP4 (LP3 in the better of two orientations) if n_atoms <= n_orient, else LP3 (fast paths).
kappa = v5's move-overhead ratio (vacuum loss of one extra move / hand-off loss of one pick-up pair).
Parameters are chosen on a small grid by the mean regret E_ch(v6) / E_ch(best candidate) - 1, equal weight per set.
Overfitting check: 2-fold cross-validation over dev seeds (fit on even seeds, evaluate on odd, and vice versa).
"""
from __future__ import annotations
import csv, itertools, json, math, os, pickle
from collections import defaultdict
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.v5.planner import overhead_ratio, load_policy, gate_choice, _lookup
from experiments.m1.report_timemodel_check import profiles
from experiments.m4.psca_common import load_idle_heldout, load_idle_scaling, M3, M4

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m6")
POLICY_OUT = os.path.join(os.path.dirname(__file__), "..", "..", "atomsort", "v6", "policy.json")
CFGS = {m: V2Config(uniform_displacement=(m == "U")) for m in "UP"}
GRID = dict(k_shape=[0.0, 0.5, 1, 2, 4, math.inf], n_big=[1500, 2500, 4000, 6000, 9000, math.inf],
            k_lp=[0.0, 0.25, 0.5, 1, 2, 4, math.inf], n_eng=[0, 1500, 3000], n_orient=[0, 1500, 3000, 6000, math.inf])
CANDS = ["core", "lr1", "lp2", "lp3", "lp4"]


def _idle(path, keys):
    T = {}
    for r in csv.DictReader(open(path)):
        T[tuple(r[k] if k in ("model", "shape") else (float(r[k]) if k == "p" else int(r[k])) for k in keys)] = \
            {k: float(v) for k, v in r.items() if k not in keys + ("shape",) and v not in ("", None)}
    return T


def items():
    """List of dicts: set, model, seed, features, E[cand] (charged), plus v5 and psca-multi for reference."""
    grid, named = profiles()
    pol = load_policy()
    out = []
    lp_idle = {w: _idle(os.path.join(OUT, f"idle_dev_{w}.csv"), ("model", "N", "p", "seed"))
               for w in ("heldout", "scaling")}
    lp_idle_t = {}
    for r in csv.DictReader(open(os.path.join(OUT, "idle_dev_targets.csv"))):
        lp_idle_t[(r["model"], r["shape"], int(r["seed"]))] = {k: float(r[k]) for k in ("lp2", "lp3", "lp4")}

    def v5_parts(model, atoms, holes, target, t, prof, scaling=False):
        k = overhead_ratio(atoms, CFGS[model], prof)
        f = dict(model=model, kappa=k, hole_frac=holes / target, n_atoms=atoms, fill=0)
        mc = _lookup(pol["t2_mc"][model], k); w = _lookup(pol["s2_window"][model], k)
        if scaling and mc not in (2, 10):
            mc = 10 if mc > 2 else 2
        core = (f"core{mc}w{w}", t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0.0))
        return k, gate_choice(f, pol), core, t["gate"]

    # ---- held-out N = 46 (all 198 profiles)
    m3 = {(r["model"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M3, "cands_heldout.pkl"), "rb"))["results"]}
    ps = {(r["model"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M4, "psca_heldout.pkl"), "rb"))["results"]}
    dv = {(r["model"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(OUT, "dev_heldout.pkl"), "rb"))["results"]}
    idle = load_idle_heldout()
    for key, a in m3.items():
        t = idle[key]; d = dv[key]; li = lp_idle["heldout"][(key[0], 46, key[1], key[2])]
        for prof in list(grid.values()) + list(named.values()):
            k, g, core, gate = v5_parts(key[0], a["atoms"], a["holes"], a["target"], t, prof)
            E = lambda cd, ms: cd.evaluate(prof, ms / 1e3)["exp_losses_plan"]
            e = dict(core=E(a["cands"][core[0]], core[1] + gate), lr1=E(a["cands"]["lr1"], t["lr1"] + gate),
                     lp2=E(d["cands"]["lp2"], li["lp2"] + gate), lp3=E(d["cands"]["lp3"], li["lp3"] + gate),
                     lp4=E(d["cands"]["lp4"], li["lp4"] + gate))
            ref = dict(v5=E(a["cands"][core[0] if g == "core" else g], (core[1] if g == "core" else t[g]) + gate),
                       psca=E(ps[key]["cands"]["psca-multi"], t["psca-multi"]),
                       tetris=E(a["cands"]["tetris"], t["tetris"]))
            out.append(dict(set="heldout", model=key[0], seed=key[2], prof=prof.name, kappa=k, n_atoms=a["atoms"], N=46, p=key[1],
                            rect=True, gate=g, E=e, ref=ref))
    # ---- scaling (named timings)
    m3 = {(r["model"], r["N"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M3, "scaling_heldout.pkl"), "rb"))["results"]}
    ps = {(r["model"], r["N"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M4, "psca_scaling.pkl"), "rb"))["results"]}
    dv = {(r["model"], r["N"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(OUT, "dev_scaling.pkl"), "rb"))["results"]}
    T = load_idle_scaling()
    for key, a in m3.items():
        t = T[key]; d = dv[key]; li = lp_idle["scaling"][key]
        for pn in ("spec", "psca_atlas", "darmstadt", "barredo"):
            prof = named[pn]
            k, g, core, gate = v5_parts(key[0], a["atoms"], a["holes"], a["target"], t, prof, scaling=True)
            E = lambda cd, ms: cd.evaluate(prof, ms / 1e3)["exp_losses_plan"]
            e = dict(core=E(a["cands"][core[0]], core[1] + gate), lr1=E(a["cands"]["lr1"], t["lr1"] + gate),
                     lp2=E(d["cands"]["lp2"], li["lp2"] + gate), lp3=E(d["cands"]["lp3"], li["lp3"] + gate),
                     lp4=E(d["cands"]["lp4"], li["lp4"] + gate))
            ref = dict(v5=E(a["cands"][core[0] if g == "core" else g], (core[1] if g == "core" else t[g]) + gate),
                       psca=E(ps[key]["cands"]["psca-multi"], t["psca-multi"]), tetris=E(a["cands"]["tetris"], t["tetris"]))
            out.append(dict(set="scaling", model=key[0], seed=key[3], prof=pn, kappa=k, n_atoms=a["atoms"], p=key[2], rect=True,
                            gate=g, E=e, ref=ref, N=key[1]))
    # ---- targets (named timings; v5 plans per profile; 'core' = v5 without selector)
    res = pickle.load(open(os.path.join(M4, "psca_targets.pkl"), "rb"))["results"]
    dv = {(r["model"], r["shape"], r["seed"]): r for r in pickle.load(open(os.path.join(OUT, "dev_targets.pkl"), "rb"))["results"]}
    it = {}
    for r in csv.DictReader(open(os.path.join(M4, "psca_idle_targets.csv"))):
        it[(r["model"], r["shape"], int(r["seed"]))] = {k: float(v) for k, v in r.items() if k not in ("model", "p", "seed", "shape") and v != ""}
    for r in res:
        key = (r["model"], r["shape"], r["seed"]); t = it[key]; d = dv[key]; li = lp_idle_t[key]
        rect = r["shape"] in ("square28", "rect20x40")
        for pn in ("spec", "darmstadt", "barredo"):
            prof = named[pn]
            k = overhead_ratio(r["atoms"], CFGS[r["model"]], prof)
            E = lambda cd, ms: cd.evaluate(prof, ms / 1e3)["exp_losses_plan"]
            e = dict(core=E(r["cands"][f"v5core@{pn}"], t[f"v5core@{pn}"]),
                     lp2=E(d["cands"]["lp2"], li["lp2"]), lp3=E(d["cands"]["lp3"], li["lp3"]), lp4=E(d["cands"]["lp4"], li["lp4"]))
            e["lr1"] = E(r["cands"][f"v5@{pn}"], t[f"v5@{pn}"]) if rect else e["core"]   # rectangles: v5 as is
            ref = dict(v5=E(r["cands"][f"v5@{pn}"], t[f"v5@{pn}"]), psca=E(r["cands"]["psca-multi"], t["psca-multi"]))
            out.append(dict(set="targets", model=r["model"], seed=r["seed"], prof=pn, kappa=k, n_atoms=r["atoms"], N=46, p=0.55,
                            rect=rect, gate="lr1" if rect else "core", E=e, ref=ref, shape=r["shape"]))
    # ---- frontier dev set (10k-20k atoms; 4 named timings)
    fr = pickle.load(open(os.path.join(OUT, "dev_frontier.pkl"), "rb"))["results"]
    TF = {}
    for r in csv.DictReader(open(os.path.join(OUT, "idle_dev_frontier_full.csv"))):
        TF[(r["model"], int(r["N"]), float(r["p"]), int(r["seed"]))] = {k: float(v) for k, v in r.items()
                                                                         if k not in ("model", "N", "p", "seed", "shape") and v != ""}
    for a in fr:
        key = (a["model"], a["N"], a["p"], a["seed"]); t = TF[key]
        for pn in ("spec", "psca_atlas", "darmstadt", "barredo"):
            prof = named[pn]
            k, g, core, gate = v5_parts(a["model"], a["atoms"], a["holes"], a["target"], t, prof)
            E = lambda cd, ms: cd.evaluate(prof, ms / 1e3)["exp_losses_plan"]
            e = dict(core=E(a["cands"][core[0]], core[1] + gate), lr1=E(a["cands"]["lr1"], t["lr1"] + gate),
                     lp2=E(a["cands"]["lp2"], t["lp2"] + gate), lp3=E(a["cands"]["lp3"], t["lp3"] + gate),
                     lp4=E(a["cands"]["lp4"], t["lp4"] + gate))
            ref = dict(v5=E(a["cands"][core[0] if g == "core" else g], (core[1] if g == "core" else t[g]) + gate),
                       psca=E(a["cands"]["psca-multi"], t["psca-multi"]),
                       tetris=E(a["cands"]["tetris"], t.get("tetris", 0.0)))        # reference only, not used for tuning
            out.append(dict(set="frontier", model=a["model"], seed=a["seed"], prof=pn, kappa=k, n_atoms=a["atoms"], p=a["p"],
                            rect=True, gate=g, E=e, ref=ref, N=a["N"]))
    return out


class Arr:
    """Item table as numpy arrays (vectorised selection)."""
    def __init__(self, its):
        self.model = np.array([i["model"] for i in its])
        self.set = np.array([i["set"] for i in its])
        self.seed = np.array([i["seed"] for i in its])
        self.kappa = np.array([i["kappa"] for i in its], float)
        self.n = np.array([i["n_atoms"] for i in its], float)
        self.rect = np.array([i["rect"] for i in its], bool)
        self.gate = np.array([i["gate"] for i in its])
        self.E = np.array([[i["E"][c] for c in CANDS] for i in its], float)
        self.best = self.E.min(1)
        self.v5 = np.array([i["ref"]["v5"] for i in its], float)
        self.psca = np.array([i["ref"]["psca"] for i in its], float)

    def sub(self, mask):
        o = object.__new__(Arr)
        for k, v in self.__dict__.items():
            setattr(o, k, v[mask])
        return o


def choose_vec(A, p):
    """index into CANDS for every item under parameters p (one model)."""
    lp = np.where(A.model == "U", np.where(A.n <= p["n_eng"], 2, np.where(A.n <= p["n_orient"], 4, 3)),
                  np.where(A.n <= p["n_orient"], 4, 3))
    g = np.where(A.gate == "core", 0, np.where(A.gate == "lr1", 1, lp))          # v5 gate ('tetris' -> LP)
    use_lp = (A.n >= p["n_big"]) | (A.kappa >= p["k_lp"])
    rect_choice = np.where(use_lp, lp, g)
    shape_choice = np.where(A.kappa >= p["k_shape"], lp, 0)
    return np.where(A.rect, rect_choice, shape_choice)


def regret_vec(A, p, what=None):
    c = choose_vec(A, p)
    e = A.E[np.arange(len(c)), c] if what is None else what
    r = e / A.best - 1
    return float(np.mean([r[A.set == s].mean() for s in np.unique(A.set)]))


def fit_vec(A):
    best = None
    for ks, nb, kl, ne, no in itertools.product(GRID["k_shape"], GRID["n_big"], GRID["k_lp"],
                                                GRID["n_eng"], GRID["n_orient"]):
        p = dict(k_shape=ks, n_big=nb, k_lp=kl, n_eng=ne, n_orient=no)
        r = regret_vec(A, p)
        if best is None or r < best[0] - 1e-12:
            best = (r, p)
    return best


def main():
    its = items()
    print("items", len(its), flush=True)
    A = Arr(its)
    L = ["# v6 selector tuning (DEV sets only)", "",
         "Rule and grid: see `experiments/m6/tune_selector.py`. Regret = mean over items of E_ch(choice) / E_ch(best "
         "of core, lr1, LP2, LP3 on that item) − 1, equal weight per set (held-out N = 46 × 198 timing profiles; "
         "scaling × 4 named timings; targets × 3 named timings; frontier (10k-20k atoms) × 4 named timings).", "",
         "## 2-fold cross-validation over dev seeds (overfitting check)", "",
         "| model | fold | params fitted on the other half | regret on fit half | regret on held-back half |", "|---|---|---|---|---|"]
    for model in "UP":
        for fold in (0, 1):
            Af = A.sub((A.model == model) & (A.seed % 2 == fold))
            Ae = A.sub((A.model == model) & (A.seed % 2 != fold))
            r_fit, P = fit_vec(Af)
            r_ev = regret_vec(Ae, P)
            L.append(f"| {model} | fit on {'even' if fold == 0 else 'odd'} seeds | {P} | {100 * r_fit:.2f} % | {100 * r_ev:.2f} % |")
    final = {}
    L += ["", "## Final parameters (fitted on all dev seeds)", "", "| model | params | v6 regret | v5's regret on the same items | psca-multi's regret |", "|---|---|---|---|---|"]
    for model in "UP":
        Am = A.sub(A.model == model)
        r, P = fit_vec(Am)
        final[model] = P
        r5 = regret_vec(Am, P, what=Am.v5)
        rp = regret_vec(Am, P, what=Am.psca)
        L.append(f"| {model} | {P} | {100 * r:.2f} % | {100 * r5:.2f} % | {100 * rp:.2f} % |")
    # choice shares
    from collections import Counter
    L += ["", "## How often each planner is chosen on dev (final parameters)", "", "| model | set | core | lr1 | lp2 | lp3 | lp4 |", "|---|---|---|---|---|---|---|"]
    for model in "UP":
        for st in ("heldout", "scaling", "targets", "frontier"):
            As = A.sub((A.model == model) & (A.set == st))
            c = np.bincount(choose_vec(As, final[model]), minlength=len(CANDS))
            L.append(f"| {model} | {st} | " + " | ".join(f"{100 * c[j] / c.sum():.0f} %" for j in range(len(CANDS))) + " |")
    pol = {m: {k: (None if v == math.inf else v) for k, v in P.items()} for m, P in final.items()}
    pol["_doc"] = "v6 S1 parameters (experiments/m6/tune_selector.py, DEV sets only). None = infinity."
    json.dump(pol, open(POLICY_OUT, "w"), indent=1)
    open(os.path.join(OUT, "TUNING.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
