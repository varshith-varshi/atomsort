"""v4 held-out Pareto figure: mean sort time vs mean planning-charged expected loss.
    python -m atomsort.v4.plots  ->  results/figures/v4_pareto_heldout.png"""
from __future__ import annotations
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = os.path.join(os.path.dirname(__file__), "..", "..", "results")
ORDER = ["v4-rt", "v4-any10", "v3b", "lr1", "tetris", "tetris-rr3"]
COL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]     # fixed categorical order
MK = {0.5: "o", 0.55: "s", 0.6: "^"}


def main():
    d = pd.read_csv(os.path.join(RES, "v4_large_heldout_raw.csv"))
    g = d.groupby(["model", "p", "planner"]).agg(sort=("sort_time_ms", "mean"), loss=("exp_losses_plan", "mean")).reset_index()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=150)
    for ax, model in zip(axes, ("U", "P")):
        for pl, c in list(zip(ORDER, COL))[::-1]:                 # v4-rt drawn last (on top)
            for p, mk in MK.items():
                r = g[(g.model == model) & (g.p == p) & (g.planner == pl)]
                ax.scatter(r["sort"], r["loss"], s=46, marker=mk, color=c, edgecolor="white", linewidth=1.5, zorder=3,
                           label=pl if p == 0.5 else None)
            r = g[(g.model == model) & (g.planner == pl)].sort_values("p")
            ax.plot(r["sort"], r["loss"], color=c, lw=1.2, alpha=0.6, zorder=2)
        r = g[(g.model == model) & (g.planner == "v4-rt") & (g.p == 0.55)]
        ax.annotate("v4-rt", (float(r["sort"].iloc[0]), float(r["loss"].iloc[0])), xytext=(8, -14),
                    textcoords="offset points", fontsize=9, color="#222")
        ax.set_title(f"{model} move model", fontsize=11, color="#222")
        ax.set_xlabel("mean sort time [ms]", color="#444"); ax.set_ylabel("planning-charged expected atoms lost", color="#444")
        ax.grid(color="#e6e6e6", lw=0.8); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color("#bbb")
        ax.tick_params(colors="#555")
    h, l = axes[0].get_legend_handles_labels()
    h = h[::-1]
    from matplotlib.lines import Line2D
    h += [Line2D([], [], marker=m, ls="", color="#666", label=f"p = {p}") for p, m in MK.items()]
    fig.legend(handles=h, loc="lower center", ncol=9, frameon=False, fontsize=9)
    fig.suptitle("Held-out, N = 46 (~1060-1270 atoms), 200 seeds per point; lower-left is better", fontsize=11, color="#222")
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    os.makedirs(os.path.join(RES, "figures"), exist_ok=True)
    out = os.path.join(RES, "figures", "v4_pareto_heldout.png")
    fig.savefig(out, facecolor="white")
    print("wrote", out)


if __name__ == "__main__":
    main()
