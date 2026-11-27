"""
M3 step 2: tune T2 (mc, S2 window per overhead bin kappa) and the S1 gate on the NEW DEV set only.

  python -m experiments.m3.tune_dev            -> atomsort/v5/policy.json, results/m3/dev_tuning.md

Objective: mean charged loss E_ch = E + n (1 - exp(-t_plan/tau)) over every (dev instance, time profile) pair, profiles =
the M1 grid (192) + 6 named settings. Planning times are the dev run's (under load, per-cell medians to cut noise):
they only rank candidates here; reported times come from the idle pass on held-out.
"""
from __future__ import annotations
import itertools, json, math, os, pickle
from collections import defaultdict
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.v5.planner import overhead_ratio
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import CONF, OUT, HERE

TAU = CONF["tau_s"]
BINS = [0.05, 0.15, 0.4, 1.0, 2.5, 6.0, math.inf]     # kappa upper bounds (fixed before looking at results)


def load(set_="dev"):
    d = pickle.load(open(os.path.join(OUT, f"cands_{set_}.pkl"), "rb"))
    return d["results"]


def build(res, profs, t_ms=None):
    """Arrays: L[name] shape (I, P) charged loss; kappa (I, P); feats per instance."""
    cfg = {m: V2Config(uniform_displacement=(m == "U")) for m in "UP"}
    names = list(res[0]["cands"].keys())
    if t_ms is None:                                     # per-cell median planning time
        cell = defaultdict(lambda: defaultdict(list))
        for r in res:
            for n in names:
                cell[(r["model"], r["p"])][n].append(r["ms"][n])
        t_ms = {(c, n): float(np.median(v)) for c, d in cell.items() for n, v in d.items()}
    I, P = len(res), len(profs)
    L = {n: np.empty((I, P)) for n in names}
    E = {n: np.empty((I, P)) for n in names}
    K = np.empty((I, P))
    for i, r in enumerate(res):
        for j, pr in enumerate(profs):
            K[i, j] = overhead_ratio(r["atoms"], cfg[r["model"]], pr)
            for n in names:
                ev = r["cands"][n].evaluate(pr, t_ms[((r["model"], r["p"]), n)] / 1e3 if isinstance(t_ms, dict) and
                                            ((r["model"], r["p"]), n) in t_ms else 0.0)
                L[n][i, j] = ev["exp_losses_plan"]; E[n][i, j] = ev["exp_losses"]
    feats = dict(model=np.array([r["model"] for r in res]), hole_frac=np.array([r["holes"] / r["target"] for r in res]),
                 n_atoms=np.array([r["atoms"] for r in res]), p=np.array([r["p"] for r in res]))
    return names, L, E, K, feats, t_ms


def bin_of(K):
    return np.searchsorted(np.array(BINS[:-1]), K, side="right")


def tune_t2(L, K, feats, mcs, wins):
    """Per model and kappa bin: the (mc, window) with the lowest mean charged loss."""
    pol_mc, pol_w, core = {}, {}, {}
    B = bin_of(K)
    for m in "UP":
        rows = feats["model"] == m
        tm, tw, prev = [], [], None
        for b in range(len(BINS)):
            mask = (B == b) & rows[:, None]
            if not mask.any():                      # no dev data in this bin: inherit the nearest lower bin
                choice = prev if prev is not None else (2, 16)
            else:
                choice = min(itertools.product(mcs, wins), key=lambda c: L[f"core{c[0]}w{c[1]}"][mask].mean())
            prev = choice
            tm.append([BINS[b], choice[0]]); tw.append([BINS[b], choice[1]])
        core[m] = [int(((B == b) & rows[:, None]).sum()) for b in range(len(BINS))]
        pol_mc[m], pol_w[m] = tm, tw
    print("dev (instance, profile) pairs per kappa bin:", core)
    return pol_mc, pol_w


def core_matrix(L, K, feats, pol_mc, pol_w):
    B = bin_of(K)
    out = np.empty_like(K)
    for i in range(K.shape[0]):
        m = feats["model"][i]
        for j in range(K.shape[1]):
            b = B[i, j]
            out[i, j] = L[f"core{pol_mc[m][b][1]}w{pol_w[m][b][1]}"][i, j]
    return out


def tune_gate(C, L, K, feats):
    """Rules: up to two ordered rules 'kappa >= k and hole_frac >= h -> X' (X in tetris, lr1), else core.
    Exhaustive over quantile thresholds; objective = total charged loss."""
    gate = {}
    for m in "UP":
        rows = np.flatnonzero(feats["model"] == m)
        Cm, Km = C[rows], K[rows]
        H = np.repeat(feats["hole_frac"][rows][:, None], K.shape[1], 1)
        alts = {x: L[x][rows] for x in ("tetris", "lr1")}
        kq = sorted(set(np.round(np.quantile(Km, np.linspace(0, 1, 25)), 4).tolist())) + [math.inf]
        hq = sorted(set(np.round(np.quantile(H[:, 0], np.linspace(0, 1, 13)), 4).tolist())) + [0.0]
        best = (Cm.sum(), [])
        rules1 = [(k, h, x) for k in kq for h in hq for x in alts]
        cache = {}
        for (k, h, x) in rules1:
            msk = (Km >= k) & (H >= h)
            tot = np.where(msk, alts[x], Cm)
            cache[(k, h, x)] = (msk, tot)
            if tot.sum() < best[0] - 1e-9:
                best = (tot.sum(), [(k, h, x)])
        # second rule on top of the best first rule
        if best[1]:
            msk1, tot1 = cache[best[1][0]]
            for (k, h, x) in rules1:
                msk = (Km >= k) & (H >= h) & ~msk1
                tot = np.where(msk, alts[x], tot1)
                if tot.sum() < best[0] - 1e-6 * abs(best[0]):
                    best = (tot.sum(), best[1][:1] + [(k, h, x)])
        gate[m] = [{"if": [["kappa", ">=", float(k)], ["hole_frac", ">=", float(h)]], "then": x} for k, h, x in best[1]]
    return gate


def gate_matrix(C, L, K, feats, gate):
    out = C.copy(); choice = np.full(K.shape, "core", object)
    H = np.repeat(feats["hole_frac"][:, None], K.shape[1], 1)
    for m in "UP":
        rows = feats["model"] == m
        done = np.zeros(K.shape, bool)
        for rule in gate[m]:
            msk = np.ones(K.shape, bool)
            for key, op, val in rule["if"]:
                X = K if key == "kappa" else H
                msk &= (X < val) if op == "<" else (X >= val)
            msk &= rows[:, None] & ~done
            out[msk] = L[rule["then"]][msk]; choice[msk] = rule["then"]; done |= msk
    return out, choice


def main():
    res = load("dev")
    grid, named = profiles()
    profs = list(grid.values()) + list(named.values())
    names, L, E, K, feats, t_ms = build(res, profs)
    pol_mc, pol_w = tune_t2(L, K, feats, CONF["core_mc"], CONF["core_window"])
    C = core_matrix(L, K, feats, pol_mc, pol_w)
    gate = tune_gate(C, L, K, feats)
    G, choice = gate_matrix(C, L, K, feats, gate)
    policy = dict(_doc="Tuned on NEW DEV only (experiments/m3/tune_dev.py). t2_mc / s2_window: [kappa_upper, value] per "
                       "model. gate: ordered rules, first match wins, else 'core'.",
                  kappa_bins=BINS[:-1], t2_mc={m: pol_mc[m] for m in "UP"}, s2_window={m: pol_w[m] for m in "UP"},
                  s2_window_default=16, gate=gate)
    policy = json.loads(json.dumps(policy, default=float).replace("Infinity", "1e9"))
    from atomsort.v5.planner import POLICY_PATH
    json.dump(policy, open(POLICY_PATH, "w"), indent=1)
    # dev summary (tuning set: indicative only)
    lines = ["# M3 dev tuning (NEW DEV set, 60 seeds/cell; tuning data, not a result)", "",
             f"Profiles: {len(profs)} (M1 grid + named). Mean charged loss over all (instance, profile) pairs.", "",
             "| model | v4-rt | T2 only (no S2) | S2 only (mc2,w16) | T2+S2 core | +S1 gate | S1 picks core/lr1/tetris | best fixed ref (tetris) |",
             "|---|---|---|---|---|---|---|---|"]
    T2only = core_matrix(L, K, feats, pol_mc, {m: [[b, 0] for b, _ in pol_w[m]] for m in "UP"})
    for m in "UP":
        r = feats["model"] == m
        ch = choice[r]
        frac = "/".join(f"{100 * (ch == x).mean():.0f}%" for x in ("core", "lr1", "tetris"))
        lines.append(f"| {m} | {L['core2w0'][r].mean():.2f} | {T2only[r].mean():.2f} | {L['core2w16'][r].mean():.2f} | "
                     f"{C[r].mean():.2f} | {G[r].mean():.2f} | {frac} | {L['tetris'][r].mean():.2f} |")
    lines += ["", "Policy: " + json.dumps(policy["t2_mc"]) + "  windows " + json.dumps(policy["s2_window"]),
              "", "Gate: " + json.dumps(gate)]
    open(os.path.join(OUT, "dev_tuning.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
