"""
M2 step 2: robustness report.

  python -m experiments.m2.report_m2 --settings oat     (one-at-a-time; writes results/m2/grid2.json)
  python -m experiments.m2.report_m2 --settings grid2   (two-parameter grid)

Planners: v5 (T2+S2+S1 gate, frozen policy), frozen v4-rt, and the fast references; best reference per cell by charged
loss. Planning charge: idle-machine component medians per (model, p) cell from M3 (results/m3/idle_timing_heldout.csv);
p = 0.7 has no idle timing and uses the p = 0.6 medians (stated in the report). Win/tie/loss: paired bootstrap 95% CI.
"""
from __future__ import annotations
import argparse, csv, json, math, os, pickle
from collections import defaultdict, Counter
import numpy as np

from atomsort.eval.report import _boot_rel
from atomsort.v5.planner import overhead_ratio, load_policy, _lookup, gate_choice
from atomsort.v5.timemodel import TimeProfile
from experiments.m1.report_timemodel_check import profiles
from experiments.m2.gen_m2 import CONF, OUT, cfg_of, REFS

FAST_REFS = REFS[1:]


def idle_medians():
    cell = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(os.path.join(OUT, "..", "m3", "idle_timing_heldout.csv"))):
        for k, v in r.items():
            if k not in ("model", "p", "seed") and v != "":
                cell[(r["model"], float(r["p"]))][k].append(float(v))
    med = {c: {k: float(np.median(v)) for k, v in d.items()} for c, d in cell.items()}
    for m in "UP":
        med[(m, 0.7)] = med[(m, 0.6)]
    return med


def evaluate(res, sets, timings):
    pol = load_policy()
    _, named = profiles()
    T = idle_medians()
    rows = []
    cells = sorted({(r["model"], r["p"]) for r in res})
    for s in sets:
        for tn in timings:
            base = named[tn]
            prof = TimeProfile(name=tn, t_pick=base.t_pick, t_drop=base.t_drop, a_max=base.a_max, v_max=base.v_max,
                               shape=base.shape, tau=s["tau_vacuum"])
            for cell in cells:
                rs = [r for r in res if (r["model"], r["p"]) == cell]
                t = T[cell]
                cfg = cfg_of(cell[0], s)
                V = defaultdict(list); picks = Counter()
                for r in rs:
                    c = r["by"][s["name"]]
                    k = overhead_ratio(r["atoms"], cfg, prof)
                    f = dict(model=cell[0], kappa=k, hole_frac=r["holes"] / r["target"], n_atoms=r["atoms"])
                    mc = _lookup(pol["t2_mc"][cell[0]], k); w = _lookup(pol["s2_window"][cell[0]], k)
                    ch = gate_choice(f, pol); picks[ch] += 1
                    core_t = t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0.0)
                    key, ms = (f"core{mc}w{w}", core_t) if ch == "core" else (ch, t[ch])
                    V["v5"].append(c[key].evaluate(prof, (ms + t["gate"]) / 1e3)["exp_losses_plan"])
                    V["v4-rt"].append(c["core2w0"].evaluate(prof, t["rt2"] / 1e3)["exp_losses_plan"])
                    for n in REFS:
                        V[n].append(c[n].evaluate(prof, t[n] / 1e3)["exp_losses_plan"])
                V = {k: np.array(v) for k, v in V.items()}
                best = min(FAST_REFS, key=lambda n: V[n].mean())
                row = dict(setting=s["name"], s_pair=s["s_pair"], s_transport=s["s_transport_per_site"],
                           tau=s["tau_vacuum"], timing=tn, model=cell[0], p=cell[1], n=len(rs), best_ref=best,
                           best_ref_charged=V[best].mean(), v5_charged=V["v5"].mean(), v4_charged=V["v4-rt"].mean(),
                           pick_core=picks["core"] / len(rs), pick_lr1=picks["lr1"] / len(rs),
                           pick_tetris=picks["tetris"] / len(rs))
                for n in ("v5", "v4-rt"):
                    est, lo, hi = _boot_rel(V[n], V[best])
                    row[f"{n}_rel"], row[f"{n}_lo"], row[f"{n}_hi"] = 100 * est, 100 * lo, 100 * hi
                    row[f"{n}_wtl"] = "win" if hi < 0 else ("loss" if lo > 0 else "tie")
                rows.append(row)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--settings", default="oat")
    a = ap.parse_args(argv)
    d = pickle.load(open(os.path.join(OUT, f"cands_{a.settings}.pkl"), "rb"))
    res, sets = d["results"], d["settings"]
    rows = evaluate(res, sets, CONF["timings"])
    with open(os.path.join(OUT, f"robustness_{a.settings}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    nd = Counter()
    for r in res:
        for k, v in r["n_distinct_plans"].items():
            nd[k] += v > 1
    L = [f"# M2 robustness ({a.settings}) — v5 vs best fast reference, charged loss, NEW HELD-OUT "
         f"({CONF['seeds_per_cell']} seeds/cell)", "",
         "Δ in %, negative = v5 loses fewer atoms. W/T/L from paired bootstrap 95% CI. p = 0.7 is outside the tuning "
         "range (extrapolation) and uses p = 0.6 planning times.", "",
         "Plans that changed with the loss setting (instances): " + ", ".join(f"{k} {v}" for k, v in sorted(nd.items())), ""]
    for model in "UP":
        L += [f"## {model} model", "", "| setting | timing | " + " | ".join(f"p={p}" for p in CONF["p"]) +
              " | v4-rt (same cells) |", "|---|---|" + "---|" * len(CONF["p"]) + "---|"]
        for s in sets:
            for tn in CONF["timings"]:
                rs = sorted([r for r in rows if r["setting"] == s["name"] and r["timing"] == tn and r["model"] == model],
                            key=lambda r: r["p"])
                cell = [f"{r['v5_rel']:+.1f} ({r['v5_wtl'][0].upper()})" for r in rs]
                L.append(f"| {s['name']} | {tn} | " + " | ".join(cell) + " | " +
                         " / ".join(f"{r['v4-rt_rel']:+.0f}" for r in rs) + " |")
        L.append("")
    c5, c4 = Counter(r["v5_wtl"] for r in rows), Counter(r["v4-rt_wtl"] for r in rows)
    L += [f"**All rows:** v5 win/tie/loss {c5['win']}/{c5['tie']}/{c5['loss']}; frozen v4-rt "
          f"{c4['win']}/{c4['tie']}/{c4['loss']} (of {len(rows)})."]
    for model in "UP":
        c = Counter(r["v5_wtl"] for r in rows if r["model"] == model)
        L.append(f"- {model}: v5 {c['win']}/{c['tie']}/{c['loss']}; losses at: " +
                 (", ".join(sorted({f"{r['setting']}·{r['timing']}·p{r['p']}" for r in rows
                                    if r["model"] == model and r["v5_wtl"] == "loss"})) or "none"))
    if a.settings == "oat":
        # influence: max change of v5's margin when one parameter moves away from its default (any timing, cell)
        dflt = {(r["timing"], r["model"], r["p"]): r["v5_rel"] for r in rows if r["setting"] == "default"}
        infl = defaultdict(float)
        for r in rows:
            if r["setting"] == "default":
                continue
            par = r["setting"].split("=")[0]
            infl[par] = max(infl[par], abs(r["v5_rel"] - dflt[(r["timing"], r["model"], r["p"])]))
        # timing and loading are also parameters: their spread at the default loss setting
        rows0 = [r for r in rows if r["setting"] == "default"]
        for par, key in (("timing", "timing"), ("p", "p")):
            spread = defaultdict(list)
            for r in rows0:
                other = tuple(r[k] for k in ("timing", "model", "p") if k != key)
                spread[other].append(r["v5_rel"])
            infl[par] = max(max(v) - min(v) for v in spread.values())
        top = sorted(infl, key=lambda k: -infl[k])
        L += ["", "## Influence (max change of v5's margin, percentage points)", "",
              "| parameter | max |Δmargin| |", "|---|---|"] + [f"| {k} | {infl[k]:.1f} |" for k in top]
        g1, g2 = top[0], top[1]
        L += ["", f"Two most influential: **{g1}**, **{g2}** → two-parameter grid."]
        json.dump(dict(influence=infl, top=[g1, g2]), open(os.path.join(OUT, "influence.json"), "w"), indent=1)
        loss_pars = {"s_pair": [0.98, 0.99, 0.995, 0.999], "s_transport_per_site": [0.9999, 0.999, 0.998],
                     "tau_vacuum": [10.0, 30.0, 100.0, 1000.0]}
        g = {k: loss_pars[k] for k in (g1, g2) if k in loss_pars}
        if len(g) == 2:
            json.dump(g, open(os.path.join(OUT, "grid2.json"), "w"), indent=1)
            L.append("Both are loss parameters: re-planned grid in robustness_grid2.*")
        else:
            L.append("At least one is timing or loading, which the OAT data already crosses with every loss setting: "
                     "the grid is read from the table above (no extra planning needed); see robustness figure.")
    open(os.path.join(OUT, f"robustness_{a.settings}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[-30:]))


if __name__ == "__main__":
    main()
