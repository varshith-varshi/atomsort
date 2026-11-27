"""M2 robustness figure: v5's margin vs the best reference for every one-at-a-time setting × timing × p.

  python -m experiments.m2.figure_m2     -> results/m2/fig_m2_robustness.png
"""
from __future__ import annotations
import csv, os
import numpy as np
from experiments.m2.gen_m2 import CONF, OUT


def main():
    rows = list(csv.DictReader(open(os.path.join(OUT, "robustness_oat.csv"))))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm
    settings = list(dict.fromkeys(r["setting"] for r in rows))
    cols = [(t, p) for t in CONF["timings"] for p in CONF["p"]]
    fig, axes = plt.subplots(1, 2, figsize=(15, 0.42 * len(settings) + 2.2))
    for ax, m in zip(axes, "UP"):
        A = np.full((len(settings), len(cols)), np.nan); W = np.empty(A.shape, object)
        for r in rows:
            if r["model"] != m:
                continue
            i = settings.index(r["setting"]); j = cols.index((r["timing"], float(r["p"])))
            A[i, j] = float(r["v5_rel"]); W[i, j] = r["v5_wtl"]
        im = ax.imshow(A, cmap="RdBu_r", norm=TwoSlopeNorm(0, vmin=min(-20, np.nanmin(A)), vmax=max(20, np.nanmax(A))),
                       aspect="auto")
        for i in range(A.shape[0]):
            for j in range(A.shape[1]):
                ax.text(j, i, f"{A[i, j]:+.0f}{'' if W[i, j] == 'win' else ('=' if W[i, j] == 'tie' else '!')}",
                        ha="center", va="center", fontsize=7, color="black")
        ax.set_yticks(range(len(settings))); ax.set_yticklabels(settings, fontsize=8)
        ax.set_xticks(range(len(cols))); ax.set_xticklabels([f"{t}\np={p}" for t, p in cols], fontsize=6.5, rotation=90)
        ax.set_title(f"{m} model: v5 charged loss vs best reference (%)\nblue = v5 better; '=' tie, '!' v5 worse (95% CI)",
                     fontsize=9)
        fig.colorbar(im, ax=ax, shrink=0.7)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_m2_robustness.png"), dpi=150)
    print("wrote fig_m2_robustness.png")


if __name__ == "__main__":
    main()
