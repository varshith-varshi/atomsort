"""
M3 scaling report: frozen v4-rt (before) vs v5 (after) vs the best reference, N = 32..120 (~500-8600 atoms),
NEW held-out scaling seeds (30 per cell). Charged loss with idle-machine planning time.

  python -m experiments.m3.report_scaling   -> results/m3/SCALING.md, scaling_grid.csv, fig_m3_scaling.png
"""
from __future__ import annotations
import csv, math, os, pickle
from collections import defaultdict, Counter
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.eval.report import _boot_rel
from atomsort.v5.planner import overhead_ratio, load_policy, _lookup, gate_choice
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import OUT

REFS = ["tetris", "tetris-repair"]
TIMINGS = ["spec", "psca_atlas", "darmstadt", "barredo"]


def main():
    res = pickle.load(open(os.path.join(OUT, "scaling_heldout.pkl"), "rb"))["results"]
    T = {}
    for r in csv.DictReader(open(os.path.join(OUT, "idle_timing_scaling.csv"))):
        T[(r["model"], int(r["N"]), float(r["p"]), int(r["seed"]))] = {k: float(v) for k, v in r.items()
                                                                       if k not in ("model", "N", "p", "seed")}
    pol = load_policy()
    _, named = profiles()
    cells = defaultdict(list)
    for r in res:
        cells[(r["model"], r["N"], r["p"])].append(r)
    rows = []
    for tn in TIMINGS:
        prof = named[tn]
        for (m, N, p), rs in sorted(cells.items()):
            cfg = V2Config(uniform_displacement=(m == "U"))
            V = defaultdict(list); picks = Counter(); pt = defaultdict(list)
            for r in rs:
                t = T[(m, N, p, r["seed"])]
                k = overhead_ratio(r["atoms"], cfg, prof)
                f = dict(model=m, kappa=k, hole_frac=r["holes"] / r["target"], n_atoms=r["atoms"])
                mc = _lookup(pol["t2_mc"][m], k); w = _lookup(pol["s2_window"][m], k)
                if mc not in (2, 10):
                    mc = 10 if mc > 2 else 2                 # scaling candidates: mc in {2, 10} (policy uses only these)
                ch = gate_choice(f, pol); picks[ch] += 1
                key, ms = ((f"core{mc}w{w}", t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0)) if ch == "core" else (ch, t[ch]))
                ms += t["gate"]
                V["v5"].append(r["cands"][key].evaluate(prof, ms / 1e3)["exp_losses_plan"]); pt["v5"].append(ms)
                V["v4-rt"].append(r["cands"]["core2w0"].evaluate(prof, t["rt2"] / 1e3)["exp_losses_plan"]); pt["v4-rt"].append(t["rt2"])
                for n in REFS + ["lr1"]:
                    V[n].append(r["cands"][n].evaluate(prof, t[n] / 1e3)["exp_losses_plan"]); pt[n].append(t[n])
            V = {k: np.array(v) for k, v in V.items()}
            best = min(REFS, key=lambda n: V[n].mean())
            row = dict(timing=tn, model=m, N=N, p=p, atoms=float(np.mean([r["atoms"] for r in rs])), n=len(rs),
                       best_ref=best, best_ref_charged=V[best].mean(),
                       pick_core=picks["core"] / len(rs), pick_lr1=picks["lr1"] / len(rs), pick_tetris=picks["tetris"] / len(rs))
            for n in ("v5", "v4-rt", "lr1"):
                est, lo, hi = _boot_rel(V[n], V[best])
                row[f"{n}_charged"] = V[n].mean(); row[f"{n}_rel"] = 100 * est; row[f"{n}_lo"] = 100 * lo; row[f"{n}_hi"] = 100 * hi
                row[f"{n}_plan_ms"] = float(np.median(pt[n]))
                row[f"{n}_wtl"] = "win" if hi < 0 else ("loss" if lo > 0 else "tie")
            row["best_ref_plan_ms"] = float(np.median(pt[best]))
            rows.append(row)
    with open(os.path.join(OUT, "scaling_grid.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    L = ["# M3 scaling: before (frozen v4-rt) vs after (v5) across array sizes", "",
         "NEW held-out scaling instances (30 seeds per cell, target side 0.6 N). Δ = charged loss vs the best of "
         "tetris / tetris-repair (the best reference in every N = 46 cell); paired bootstrap 95% CI; "
         "W/T/L = win/tie/loss. Planning time: idle machine, median of 3. S1 picks = share core/lr1/tetris.", ""]
    for tn in TIMINGS:
        L += [f"## {tn} timing", "", "| model | N | atoms | v4-rt Δ | v5 Δ | v5 picks core/lr1/tetris | plan ms v4-rt / v5 / ref |",
              "|---|---|---|---|---|---|---|"]
        for r in [r for r in rows if r["timing"] == tn and r["p"] == 0.5] + [r for r in rows if r["timing"] == tn and r["p"] == 0.6]:
            L.append(f"| {r['model']} p={r['p']} | {r['N']} | {r['atoms']:.0f} | {r['v4-rt_rel']:+.1f} ({r['v4-rt_wtl'][0].upper()}) | "
                     f"{r['v5_rel']:+.1f} [{r['v5_lo']:+.1f}, {r['v5_hi']:+.1f}] ({r['v5_wtl'][0].upper()}) | "
                     f"{100 * r['pick_core']:.0f}/{100 * r['pick_lr1']:.0f}/{100 * r['pick_tetris']:.0f}% | "
                     f"{r['v4-rt_plan_ms']:.1f} / {r['v5_plan_ms']:.1f} / {r['best_ref_plan_ms']:.1f} |")
        L.append("")
    c5, c4 = Counter(r["v5_wtl"] for r in rows), Counter(r["v4-rt_wtl"] for r in rows)
    L += [f"**All {len(rows)} (timing × cell) rows:** v5 win/tie/loss {c5['win']}/{c5['tie']}/{c5['loss']}; "
          f"frozen v4-rt {c4['win']}/{c4['tie']}/{c4['loss']}."]
    for m in "UP":
        big = [r for r in rows if r["model"] == m and r["atoms"] >= 4500]
        L.append(f"- {m}, ≥4500 atoms ({len(big)} rows): v5 Δ {min(r['v5_rel'] for r in big):+.1f}…{max(r['v5_rel'] for r in big):+.1f}%, "
                 f"v4-rt Δ {min(r['v4-rt_rel'] for r in big):+.1f}…{max(r['v4-rt_rel'] for r in big):+.1f}%.")
    open(os.path.join(OUT, "SCALING.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    figure(rows)


def figure(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    col = {"spec": "#003134", "darmstadt": "#007173", "barredo": "#3CCB9A"}
    for ax, m in zip(axes, "UP"):
        for tn, c in col.items():
            rs = sorted([r for r in rows if r["timing"] == tn and r["model"] == m and r["p"] == 0.5], key=lambda r: r["atoms"])
            x = [r["atoms"] for r in rs]
            ax.plot(x, [r["v4-rt_rel"] for r in rs], "o--", color=c, mfc="white", label=f"v4-rt, {tn}")
            ax.plot(x, [r["v5_rel"] for r in rs], "s-", color=c, label=f"v5, {tn}")
        ax.axhline(0, color="#888", lw=1); ax.set_xscale("log"); ax.grid(alpha=.3)
        ax.set_title(f"{m} model, p = 0.5"); ax.set_xlabel("atoms loaded")
    axes[0].set_ylabel("charged loss vs best reference (%)"); axes[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_m3_scaling.png"), dpi=150)


if __name__ == "__main__":
    main()
