"""
M3 (b): size-aware fallback for the S1 gate, tuned on NEW DEV only (scaling dev N = 32..120 + the N = 46 dev set).

  python -m experiments.m3.tune_scaling     -> adds "size rules" in front of the gate in atomsort/v5/policy.json
                                               (the pre-scaling policy is kept as atomsort/v5/policy_n46.json)

Rule family per model: 'n_atoms >= A and kappa >= k -> X', X in {tetris, lr1}; up to two rules. Objective: total
charged loss over all (dev instance, profile) pairs, profiles = M1 grid + named (198). Planning time: idle-machine
medians (scaling dev: idle_timing_scaling_dev.csv; N = 46 dev: per-cell medians of the dev run, as in tune_dev).
"""
from __future__ import annotations
import csv, json, math, os, pickle, shutil
from collections import defaultdict
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.v5.planner import overhead_ratio, _lookup, gate_choice
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import OUT, HERE

from atomsort.v5.planner import POLICY_PATH as PATH
BASE = os.path.join(os.path.dirname(PATH), "policy_n46.json")


def rows_scaling():
    res = pickle.load(open(os.path.join(OUT, "scaling_dev.pkl"), "rb"))["results"]
    T = {}
    for r in csv.DictReader(open(os.path.join(OUT, "idle_timing_scaling_dev.csv"))):
        T[(r["model"], int(r["N"]), float(r["p"]), int(r["seed"]))] = {k: float(v) for k, v in r.items()
                                                                       if k not in ("model", "N", "p", "seed")}
    return [(r, T[(r["model"], r["N"], r["p"], r["seed"])]) for r in res]


def rows_n46():
    res = pickle.load(open(os.path.join(OUT, "cands_dev.pkl"), "rb"))["results"]
    cell = defaultdict(lambda: defaultdict(list))
    for r in res:
        for k, v in r["ms"].items():
            cell[(r["model"], r["p"])][k].append(v)
    out = []
    for r in res:
        med = {k: float(np.median(v)) for k, v in cell[(r["model"], r["p"])].items()}
        t = {f"rt{mc}": med[f"core{mc}w0"] for mc in (2, 4, 10)}
        for mc in (2, 4, 10):
            for w in (8, 16, 32, 64):
                t[f"s2_{mc}_{w}"] = med[f"core{mc}w{w}"] - med[f"core{mc}w0"]
        t.update({n: med[n] for n in ("lr1", "tetris", "tetris-repair")}); t["gate"] = 0.05
        out.append((r, t))
    return out


def matrices(data, profs, pol):
    """per (instance, profile): charged loss of the base gate decision, of tetris, of lr1; and features."""
    I, P = len(data), len(profs)
    base, tet, lr1 = np.empty((I, P)), np.empty((I, P)), np.empty((I, P))
    K = np.empty((I, P)); A = np.empty(I); M = np.empty(I, object)
    for i, (r, t) in enumerate(data):
        cfg = V2Config(uniform_displacement=(r["model"] == "U"))
        A[i] = r["atoms"]; M[i] = r["model"]
        for j, pr in enumerate(profs):
            k = overhead_ratio(r["atoms"], cfg, pr); K[i, j] = k
            f = dict(model=r["model"], kappa=k, hole_frac=r["holes"] / r["target"], n_atoms=r["atoms"])
            mc = _lookup(pol["t2_mc"][r["model"]], k); w = _lookup(pol["s2_window"][r["model"]], k)
            ch = gate_choice(f, pol)
            if ch == "core":
                key, ms = f"core{mc}w{w}", t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0.0)
            else:
                key, ms = ch, t[ch]
            base[i, j] = r["cands"][key].evaluate(pr, (ms + t["gate"]) / 1e3)["exp_losses_plan"]
            tet[i, j] = r["cands"]["tetris"].evaluate(pr, t["tetris"] / 1e3)["exp_losses_plan"]
            lr1[i, j] = r["cands"]["lr1"].evaluate(pr, t["lr1"] / 1e3)["exp_losses_plan"]
    return base, tet, lr1, K, A, M


def main():
    if not os.path.exists(BASE):
        shutil.copy(PATH, BASE)
    pol = json.load(open(BASE))
    grid, named = profiles()
    profs = list(grid.values()) + list(named.values())
    data = rows_scaling() + rows_n46()
    base, tet, lr1, K, A, M = matrices(data, profs, pol)
    alts = {"tetris": tet, "lr1": lr1}
    size_rules, L = {}, ["# M3 scaling-selector tuning (NEW DEV: scaling N = 32..120, 10 seeds/cell, + N = 46 dev)", ""]
    for m in "UP":
        rows = M == m
        Am = np.repeat(A[rows][:, None], K.shape[1], 1); Km = K[rows]; Bm = base[rows]
        aq = sorted(set(np.quantile(A[rows], np.linspace(0, 1, 21)).round(0).tolist())) + [1e12]
        kq = [0.0] + sorted(set(np.quantile(Km, np.linspace(0, 1, 11)).round(4).tolist()))
        best = (Bm.sum(), [])
        cur = Bm
        for _ in range(2):
            found = None
            for a in aq:
                for k in kq:
                    for x, X in alts.items():
                        msk = (Am >= a) & (Km >= k)
                        tot = np.where(msk, X[rows], cur).sum()
                        if tot < best[0] - 1e-6 * abs(best[0]):
                            best = (tot, best[1]); found = (a, k, x)
            if not found:
                break
            a, k, x = found
            msk = (Am >= a) & (Km >= k)
            cur = np.where(msk, alts[x][rows], cur)
            best = (cur.sum(), best[1] + [found])
        size_rules[m] = [{"if": [["n_atoms", ">=", float(a)], ["kappa", ">=", float(k)]], "then": x} for a, k, x in best[1]]
        gain = 100 * (1 - best[0] / Bm.sum())
        L.append(f"- {m}: rules {size_rules[m]} → dev mean charged loss {Bm.mean():.2f} → {best[0] / Bm.size:.2f} "
                 f"({gain:.1f}% lower) over {Bm.shape[0]} instances × {Bm.shape[1]} profiles")
    new = dict(pol)
    new["gate"] = {m: size_rules[m] + pol["gate"][m] for m in "UP"}
    new["_doc"] = pol["_doc"] + " Size rules (first in each gate list) added by experiments/m3/tune_scaling.py on dev."
    json.dump(new, open(PATH, "w"), indent=1)
    open(os.path.join(OUT, "dev_tuning_scaling.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
