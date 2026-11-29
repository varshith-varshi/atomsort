"""
v6 FINAL evaluation on the TEST sets (seeds registered in experiments/seedsets.json "v6_test" before any v6 run).

  python -m experiments.m6.report_test   -> results/m6/V6_BENCHMARK.md, v6_*.csv, fig_v6_*.png, v6_numbers.json

Definitions as in M3/M4: charged loss E_ch = E + n (1 - e^(-t_plan / tau)), tau = 30 s, t_plan from idle-machine
component timings (experiments/m6/idle_set.py), composed by each planner's own rule:
  v5: M3 rule (S1 gate -> core(mc, window) or lr1; component times + gate);
  v6: atomsort/v6/planner.decide (its chosen candidate's time + its gate).
End-to-end planning times of plan_v5 / plan_v6 measured on the same arrays give the speedups (named timings).
Delta = (mean E_ch(v6) - mean E_ch(X)) / mean E_ch(X), paired bootstrap 95% CI; win/tie/loss = CI below 0 /
spanning 0 / above 0. "Best of the references" = the reference with the lowest mean E_ch in that cell, chosen in
hindsight, among those run on the test set (held-out: Tetris, Tetris + repair, tetris-rr3, Endres, shuttle, Hungarian,
psca-multi; scaling: Tetris, Tetris + repair, psca-multi).
"""
from __future__ import annotations
import csv, json, math, os, pickle
from collections import Counter, defaultdict
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.eval.report import _boot_rel
from atomsort.v5.planner import overhead_ratio, load_policy as load_v5, gate_choice, _lookup
from atomsort.v6.planner import decide, load_policy as load_v6
from experiments.m1.report_timemodel_check import profiles
from experiments.m6.avoidable import charged_lower_bound

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "..", "..", "results", "m6")
CFGS = {m: V2Config(uniform_displacement=(m == "U")) for m in "UP"}
NUM = {}
SET = "test"                       # "test" = test set 1 (round-1 policy), "test2" = test set 2 (final); set by --set


def tag():
    return "_test1" if SET == "test" else ""
REFS_H = ["tetris", "tetris-repair", "tetris-rr3", "endres", "shuttle", "hungarian", "psca-multi"]
REFS_S = ["tetris", "tetris-repair", "psca-multi"]


def wtl(lo, hi):
    return "win" if hi < 0 else ("loss" if lo > 0 else "tie")


def load(what):
    res = pickle.load(open(os.path.join(OUT, f"{SET}_{what}.pkl"), "rb"))["results"]
    T = {}
    for r in csv.DictReader(open(os.path.join(OUT, f"idle_{SET}_{what}_full.csv"))):
        key = (r["model"], int(r["N"]), float(r["p"]), int(r["seed"]), r["shape"] or None)
        T[key] = {k: float(v) for k, v in r.items() if k not in ("model", "N", "p", "seed", "shape") and v not in ("", "nan")}
    return res, T


def key_of(r):
    return (r["model"], r["N"], r["p"], r["seed"], r.get("shape"))


def feat(r, prof):
    k = overhead_ratio(r["atoms"], CFGS[r["model"]], prof)
    return dict(model=r["model"], kappa=k, hole_frac=r["holes"] / r["target"], n_atoms=r["atoms"],
                fill=r["atoms"] / (r["N"] * r["N"]))


def v5_pick(r, t, prof, pol5):
    f = feat(r, prof)
    mc = _lookup(pol5["t2_mc"][r["model"]], f["kappa"]); w = _lookup(pol5["s2_window"][r["model"]], f["kappa"])
    g = gate_choice(f, pol5)
    if g == "core":
        return f"core{mc}w{w}", t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0.0) + t["gate"]
    return g, t[g] + t["gate"]


def v6_pick(r, t, prof, pol6, pol5, rect=True):
    f = feat(r, prof)
    ch, _ = decide(f, rect, pol6, pol5)
    if ch == "core":
        mc = _lookup(pol5["t2_mc"][r["model"]], f["kappa"]); w = _lookup(pol5["s2_window"][r["model"]], f["kappa"])
        return f"core{mc}w{w}", t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0.0) + t["gate6"], ch
    return ch, t[ch] + t["gate6"], ch


def ev(cd, prof, ms):
    e = cd.evaluate(prof, ms / 1e3)
    return e["exp_losses_plan"], e["sort_time_ms"], cd.n_moves, cd.n_handoffs, e["exp_losses"]


# ------------------------------------------------------------------------------------------------ held-out N = 46
def heldout(pol5, pol6):
    res, T = load("heldout")
    grid, named = profiles()
    cells = defaultdict(list)
    for r in res:
        cells[(r["model"], r["p"])].append(r)
    rows, named_rows, picks = [], [], Counter()
    for prof in list(grid.values()) + list(named.values()):
        for cell, rs in sorted(cells.items()):
            V = defaultdict(list)
            for r in rs:
                t = T[key_of(r)]
                k5, ms5 = v5_pick(r, t, prof, pol5)
                k6, ms6, ch = v6_pick(r, t, prof, pol6, pol5)
                if prof.name in named:
                    picks[(cell[0], prof.name, ch)] += 1
                V["v6"].append(ev(r["cands"][k6], prof, ms6)); V["v5"].append(ev(r["cands"][k5], prof, ms5))
                for n in REFS_H:
                    V[n].append(ev(r["cands"][n], prof, t[n]))
                lb = charged_lower_bound(r["atoms"], r["lb"][0], r["lb"][3], prof)
                V["LB"].append((lb, 0, 0, 0, lb))
            V = {n: np.array(v) for n, v in V.items()}
            bestref = min(REFS_H, key=lambda n: V[n][:, 0].mean())
            best17 = min([n for n in REFS_H if n != "psca-multi"], key=lambda n: V[n][:, 0].mean())
            row = dict(profile=prof.name, named=prof.name in named, model=cell[0], p=cell[1], best17=best17, bestref=bestref)
            for lab, n in (("v5", "v5"), ("psca", "psca-multi"), ("best17", best17), ("bestref", bestref), ("tetris", "tetris")):
                est, lo, hi = _boot_rel(V["v6"][:, 0], V[n][:, 0])
                row[f"{lab}|rel"], row[f"{lab}|lo"], row[f"{lab}|hi"], row[f"{lab}|wtl"] = 100 * est, 100 * lo, 100 * hi, wtl(lo, hi)
            for n in ("v6", "v5", "psca-multi", best17):
                row[f"E|{n}"] = V[n][:, 0].mean()
                row[f"A|{n}"] = V[n][:, 0].mean() - V["LB"][:, 0].mean()        # avoidable loss
            row["E|best17"] = V[best17][:, 0].mean(); row["A|best17"] = row["E|best17"] - V["LB"][:, 0].mean()
            row["LB"] = V["LB"][:, 0].mean()
            rows.append(row)
            if prof.name in named:
                named_rows.append(dict(row, V={n: V[n].mean(0) for n in V}))
    with open(os.path.join(OUT, f"v6_heldout_grid{tag()}.csv"), "w", newline="") as fh:
        keys = list(dict.fromkeys(k for r in rows for k in r))
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    return rows, named_rows, picks


# ------------------------------------------------------------------------------------------------ scaling 1k-20k
def scaling(pol5, pol6):
    res, T = load("scaling")
    _, named = profiles()
    cells = defaultdict(list)
    for r in res:
        cells[(r["model"], r["N"], r["p"])].append(r)
    rows = []
    for pn in ("spec", "psca_atlas", "darmstadt", "barredo"):
        prof = named[pn]
        for (m, N, p), rs in sorted(cells.items()):
            V = defaultdict(list); spd = []; ttfm = []; e2e5 = []; e2e6 = []; chs = Counter()
            for r in rs:
                t = T[key_of(r)]
                k5, ms5 = v5_pick(r, t, prof, pol5)
                k6, ms6, ch = v6_pick(r, t, prof, pol6, pol5)
                chs[ch] += 1
                V["v6"].append(ev(r["cands"][k6], prof, ms6)); V["v5"].append(ev(r["cands"][k5], prof, ms5))
                for n in REFS_S:
                    V[n].append(ev(r["cands"][n], prof, t[n]))
                lb = charged_lower_bound(r["atoms"], r["lb"][0], r["lb"][3], prof)
                V["LB"].append((lb, 0, 0, 0, lb))
                if f"e2e_v5@{pn}" in t and f"e2e_v6@{pn}" in t:
                    e2e5.append(t[f"e2e_v5@{pn}"]); e2e6.append(t[f"e2e_v6@{pn}"])
                    spd.append(t[f"e2e_v5@{pn}"] / t[f"e2e_v6@{pn}"])
                ttfm.append(t.get("ttfm_lp3", float("nan")))
            V = {n: np.array(v) for n, v in V.items()}
            best = min(REFS_S, key=lambda n: V[n][:, 0].mean())
            row = dict(timing=pn, model=m, N=N, p=p, atoms=float(np.mean([r["atoms"] for r in rs])), n=len(rs), best_ref=best,
                       v6_choice=dict(chs))
            for lab, n in (("v5", "v5"), ("psca", "psca-multi"), ("bestref", best), ("tetris", "tetris")):
                est, lo, hi = _boot_rel(V["v6"][:, 0], V[n][:, 0])
                row[f"{lab}|rel"], row[f"{lab}|lo"], row[f"{lab}|hi"], row[f"{lab}|wtl"] = 100 * est, 100 * lo, 100 * hi, wtl(lo, hi)
            row["LB"] = V["LB"][:, 0].mean()
            row["lb_kind"] = rs[0]["lb"][2]
            for n in ("v6", "v5", "psca-multi", "tetris"):
                row[f"A|{n}"] = V[n][:, 0].mean() - row["LB"]
                row[f"E|{n}"] = V[n][:, 0].mean(); row[f"sort|{n}"] = V[n][:, 1].mean()
                row[f"moves|{n}"] = V[n][:, 2].mean(); row[f"pick|{n}"] = V[n][:, 3].mean()
            if spd:
                sp = np.array(spd)
                bs = [np.median(sp[np.random.default_rng(b).integers(0, len(sp), len(sp))]) for b in range(1000)]
                row.update({"e2e_v5_ms": float(np.median(e2e5)), "e2e_v6_ms": float(np.median(e2e6)),
                            "speedup_med": float(np.median(sp)), "speedup_lo": float(np.percentile(bs, 2.5)),
                            "speedup_hi": float(np.percentile(bs, 97.5))})
            row["ttfm_ms"] = float(np.nanmedian(ttfm))
            for n in ("psca-multi", "tetris", "tetris-repair"):
                row[f"ms|{n}"] = float(np.median([T[key_of(r)][n] for r in rs if n in T[key_of(r)]]))
            row["lp3flat_ms"] = float(np.median([T[key_of(r)]["lp3flat"] for r in rs]))
            rows.append(row)
    with open(os.path.join(OUT, f"v6_scaling_grid{tag()}.csv"), "w", newline="") as fh:
        keys = list(dict.fromkeys(k for r in rows for k in r))
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    return rows


# ------------------------------------------------------------------------------------------------ targets
def targets(pol5, pol6):
    res, T = load("targets")
    _, named = profiles()
    from atomsort.v6.planner import is_rect
    from experiments.m4.psca_gen import target_shapes
    shapes = target_shapes(46)
    rows = []
    for pn in ("spec", "darmstadt", "barredo"):
        prof = named[pn]
        for m in "UP":
            for sh in shapes:
                rs = [r for r in res if r["model"] == m and r["shape"] == sh]
                rect = is_rect(shapes[sh])
                V = defaultdict(list); err5 = 0
                for r in rs:
                    t = T[key_of(r)]
                    f = feat(r, prof)
                    ch, _ = decide(f, rect, pol6, pol5)
                    if ch == "core":
                        cd, ms = r["cands"][f"v5core@{pn}"], t[f"e2e_v6@{pn}"]
                    elif ch == "lr1":
                        cd, ms = r["cands"][f"v5@{pn}"], t[f"e2e_v6@{pn}"]
                    else:
                        cd, ms = r["cands"][ch], t[ch] + t["gate6"]
                    V["v6"].append(ev(cd, prof, ms))
                    if f"v5@{pn}" in r["cands"]:
                        V["v5"].append(ev(r["cands"][f"v5@{pn}"], prof, t[f"e2e_v5@{pn}"]))   # no silent 0-ms default
                    else:
                        err5 += 1
                    V["psca-multi"].append(ev(r["cands"]["psca-multi"], prof, t["psca-multi"]))
                row = dict(timing=pn, model=m, shape=sh, n=len(rs), v5_errors=err5,
                           **{f"E|{n}": float(np.mean([x[0] for x in v])) for n, v in V.items()})
                est, lo, hi = _boot_rel(np.array([x[0] for x in V["v6"]]), np.array([x[0] for x in V["psca-multi"]]))
                row.update({"psca|rel": 100 * est, "psca|lo": 100 * lo, "psca|hi": 100 * hi, "psca|wtl": wtl(lo, hi)})
                if len(V["v5"]) == len(V["v6"]):
                    est, lo, hi = _boot_rel(np.array([x[0] for x in V["v6"]]), np.array([x[0] for x in V["v5"]]))
                    row.update({"v5|rel": 100 * est, "v5|lo": 100 * lo, "v5|hi": 100 * hi, "v5|wtl": wtl(lo, hi)})
                rows.append(row)
    return rows


def ablation():
    """Line-planner variants on the test sets (plain + charged loss, planning time); no selector."""
    _, named = profiles()
    out = []
    for what in ("heldout", "scaling"):
        if not os.path.exists(os.path.join(OUT, f"idle_{SET}_{what}_full.csv")):
            continue
        res, T = load(what)
        for pn in ("spec", "barredo"):
            prof = named[pn]
            for m in "UP":
                for Ns in ((46,), (141, 173, 200)) if what == "scaling" else ((46,),):
                    rs = [r for r in res if r["model"] == m and r["N"] in Ns]
                    if not rs:
                        continue
                    row = dict(set=what, timing=pn, model=m, atoms=float(np.mean([r["atoms"] for r in rs])), n=len(rs))
                    for n in ("psca-multi", "lp-pscaexec", "lp2-rm0", "lp2-w0", "lp2", "lp3-exact", "lp3", "lp4"):
                        ms = [T[key_of(r)].get(n, T[key_of(r)].get("lp3", 0.0)) for r in rs]
                        row[n] = float(np.mean([ev(r["cands"][n], prof, x)[0] for r, x in zip(rs, ms)]))
                    out.append(row)
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["test", "test2", "test3"], default="test")
    a = ap.parse_args(argv)
    global SET
    SET = a.set
    pol5, pol6 = load_v5(), load_v6()
    H, Hn, picks = heldout(pol5, pol6)
    have_s = os.path.exists(os.path.join(OUT, f"idle_{SET}_scaling_full.csv"))
    S = scaling(pol5, pol6) if have_s else []
    G = targets(pol5, pol6)
    A = ablation()
    pickle.dump(dict(H=H, Hn=Hn, picks=picks, S=S, G=G, A=A), open(os.path.join(OUT, f"v6_report_data{tag()}.pkl"), "wb"))
    print("data written; tables in write_md()")
    write_md()


def write_md():
    D = pickle.load(open(os.path.join(OUT, f"v6_report_data{tag()}.pkl"), "rb"))
    from experiments.m6.report_md import render
    render(D, OUT, NUM, tag())


if __name__ == "__main__":
    main()
