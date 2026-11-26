"""
v2 figures from the held-out data files (v1 + v2 rows on identical instances).

    python -m atomsort.eval.v2_plots

* results/figures/v2_pareto_<model>.png : sorting time vs expected atoms lost for
  EVERY method (v1, v2, all baselines incl. atommovr), one panel per fill p,
  mean ± 2 s.e. over the held-out seeds.  Lower-left is better.
* results/figures/v2_loss_breakdown.png : expected loss split into handoff,
  transport and vacuum parts for the main methods.

Styling: identity is carried by marker + direct label (there are too many methods
for distinct colours); colour encodes the family only (ours v2 / ours v1 /
published baselines / atommovr), with a fixed family -> colour mapping.
"""
from __future__ import annotations
import math
import os
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .table import read_csv

RES = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "results"))
FIG = os.path.join(RES, "figures")
FAM = {"v2": ("#2a78d6", "ours v2"), "v1": ("#1baf7a", "ours v1"),
       "base": ("#eb6834", "published-style baselines"), "amv": ("#6250d6", "atommovr (raw / +m)")}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e7e5df"


def family(n):
    if n.startswith("v2x") or n.startswith("v2o"):
        return "v2"
    if n.startswith("lr1"):
        return "v1"
    if n.startswith("amv-"):
        return "amv"
    return "base"


def load():
    rows = []
    for f in ("large_heldout_raw.csv", "v2_large_heldout_raw.csv"):
        p = os.path.join(RES, f)
        if os.path.exists(p):
            rows += read_csv(p)
    return rows


def pareto(rows, model):
    ps = sorted({r["p"] for r in rows if r["model"] == model})
    if not ps:
        return
    fig, axs = plt.subplots(1, len(ps), figsize=(5.2 * len(ps), 4.6))
    axs = np.atleast_1d(axs)
    for ax, p in zip(axs, ps):
        g = defaultdict(list)
        for r in rows:
            if r["model"] == model and abs(r["p"] - p) < 1e-9:
                g[r["planner"]].append(r)
        for name, rs in sorted(g.items()):
            x = np.array([r["sort_time_ms"] for r in rs], float)
            y = np.array([r["exp_losses"] for r in rs], float)
            col, _ = FAM[family(name)]
            mk = "D" if name.startswith("v2x") else ("o" if family(name) in ("v1", "v2") else ("s" if family(name) == "base" else "^"))
            ax.errorbar(x.mean(), y.mean(), xerr=2 * x.std(ddof=1) / math.sqrt(len(x)),
                        yerr=2 * y.std(ddof=1) / math.sqrt(len(y)), fmt=mk, color=col, ms=6, lw=1, capsize=0, zorder=3)
            label = name + (" [X1]" if name.startswith("v2x") else "")
            ax.annotate(label, (x.mean(), y.mean()), fontsize=6.5, color=MUTED, xytext=(4, 3), textcoords="offset points")
        ax.set_xscale("log"); ax.set_yscale("log")
        from matplotlib.ticker import ScalarFormatter, NullFormatter
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_major_formatter(ScalarFormatter())
            axis.set_minor_formatter(NullFormatter())
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.set_title(f"{model} model, N = 46, p = {p}", fontsize=10, color=INK)
        ax.set_xlabel("sorting time [ms] (lower is better)", color=MUTED, fontsize=9)
    axs[0].set_ylabel("expected atoms lost (lower is better)", color=MUTED, fontsize=9)
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, label=l) for c, l in FAM.values()]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=8)
    fig.suptitle("Held-out acceptance set (≥1000 atoms): time vs loss for every method; "
                 "[X1] = extended hardware model", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, f"v2_pareto_{model}.png"), dpi=150)
    plt.close(fig)


def breakdown(rows, cfg_s_h=0.995, cfg_s_t=0.999, tau=30.0):
    names = ["tetris", "lr1", "v2o-colrelay", "v2o-relay-b", "v2o-port2", "v2x-relay"]
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    parts = [("pick-up/drop", "#2a78d6"), ("transport", "#eda100"), ("vacuum", "#6250d6")]
    for ax, model in zip(axs, ("U", "P")):
        ys = []
        for n in names:
            rs = [r for r in rows if r["model"] == model and r["planner"] == n]
            if not rs:
                ys.append((0, 0, 0)); continue
            h = np.mean([r["n_atom_moves"] for r in rs]) * (1 - cfg_s_h ** 2)
            t = np.mean([r["atom_distance"] for r in rs]) * (1 - cfg_s_t)
            v = np.mean([r["atoms"] * (1 - math.exp(-r["sort_time_ms"] * 1e-3 / tau)) for r in rs])
            ys.append((h, t, v))
        ys = np.array(ys)
        bottom = np.zeros(len(names))
        for k, (lab, col) in enumerate(parts):
            ax.bar(names, ys[:, k], bottom=bottom, color=col, label=lab, width=0.6, edgecolor="white", linewidth=1.5)
            bottom += ys[:, k]
        ax.set_title(f"{model} model (approx. decomposition, all p)", fontsize=10, color=INK)
        ax.tick_params(axis="x", rotation=30, labelsize=8, colors=MUTED)
        ax.tick_params(axis="y", colors=MUTED)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axs[0].set_ylabel("expected atoms lost", color=MUTED)
    axs[0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "v2_loss_breakdown.png"), dpi=150)
    plt.close(fig)


def main():
    rows = load()
    for m in ("U", "P"):
        pareto(rows, m)
    breakdown(rows)
    print("figures in", FIG)


if __name__ == "__main__":
    main()
