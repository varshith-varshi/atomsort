"""
Figures for RESULTS.md (static PNG, light theme).

    python -m atomsort.eval.plots

Colour follows the planner (fixed order, never cycled); at most 8 series per
panel; every series also has its own marker and a legend entry, so identity
never depends on colour alone.  One y-axis per panel.
"""
from __future__ import annotations
import os
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .table import read_csv

HERE = os.path.dirname(__file__)
RES = os.path.abspath(os.path.join(HERE, "..", "..", "results"))
FIG = os.path.join(RES, "figures")

# fixed planner -> (colour, marker); reference palette slots 1..8
STYLE = {
    "lr1":                 ("#2a78d6", "o"),
    "tetris":              ("#eb6834", "s"),
    "hungarian":           ("#1baf7a", "^"),
    "shuttle":             ("#eda100", "D"),
    "endres":              ("#e87ba4", "v"),
    "parhungarian":        ("#008300", "P"),
    "amv-BCv2":            ("#6250d6", "X"),
    "amv-ParallelHungarian": ("#e34948", "*"),
}
SHOW = list(STYLE)
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e7e5df"


def _style_ax(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def _series(rows, model, metric, x="N", p=None, ratio=None, planners=SHOW):
    out = {}
    for name in planners:
        pts = [(r[x], r[metric], r.get(metric + "_std", 0.0), r["n_seeds"]) for r in rows
               if r["planner"] == name and r["model"] == model
               and (p is None or abs(r["p"] - p) < 1e-9) and (ratio is None or abs(r["ratio"] - ratio) < 1e-9)
               and isinstance(r.get(metric), float)]
        if pts:
            out[name] = sorted(pts)
    return out


def line_panels(rows, metric, ylabel, fname, p=0.55, ratio=0.6, logy=False, x="N", xlabel="grid side N"):
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, model in zip(axs, ("U", "P")):
        ser = _series(rows, model, metric, x, p, ratio)
        for name, pts in ser.items():
            c, mk = STYLE[name]
            xs = np.array([q[0] for q in pts]); ys = np.array([q[1] for q in pts])
            se = np.array([q[2] / math.sqrt(max(q[3], 1)) for q in pts])
            ax.plot(xs, ys, color=c, marker=mk, ms=6, lw=2, label=name)
            ax.fill_between(xs, ys - 2 * se, ys + 2 * se, color=c, alpha=0.12, lw=0)
        _style_ax(ax)
        if logy:
            ax.set_yscale("log")
        ax.set_title(f"{model} move model" + (" (spec default)" if model == "U" else " (per-tone AOD)"),
                     fontsize=10, color=INK)
        ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    axs[0].set_ylabel(ylabel, color=MUTED, fontsize=9)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=8, frameon=False, fontsize=8)
    fig.suptitle(f"{ylabel}  (p = {p}, target side = {ratio}·N, mean ± 2 s.e.)", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, fname), dpi=150)
    plt.close(fig)


def _scaling_points(raw):
    """mean planning time per (model, planner, N) with mean atom count as x."""
    from collections import defaultdict
    g = defaultdict(list)
    for r in raw:
        g[(r["model"], r["planner"], r["N"])].append((r["atoms"], r["plan_time_ms"]))
    return [dict(model=k[0], planner=k[1], N=k[2], atoms=float(np.mean([a for a, _ in v])),
                 plan_time_ms=float(np.mean([t for _, t in v]))) for k, v in g.items()]


def scaling_plot(rows, fname="planning_time_scaling.png"):
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    pl = ["lr1", "tetris", "hungarian", "shuttle", "endres"]
    for ax, model in zip(axs, ("U", "P")):
        for name in pl:
            pts = sorted((r["atoms"], r["plan_time_ms"]) for r in rows if r["planner"] == name and r["model"] == model)
            if not pts:
                continue
            c, mk = STYLE[name]
            xs, ys = np.array(pts).T
            b = np.polyfit(np.log(xs[xs > 400]), np.log(ys[xs > 400]), 1)[0] if (xs > 400).sum() > 2 else float("nan")
            ax.plot(xs, ys, color=c, marker=mk, ms=6, lw=2, label=f"{name} (∝ n^{b:.2f})")
        ax.axhline(10, color=MUTED, lw=1, ls="--")
        ax.text(60, 11, "10 ms target", color=MUTED, fontsize=8)
        ax.set_xscale("log"); ax.set_yscale("log")
        _style_ax(ax)
        ax.set_title(f"{model} move model", fontsize=10, color=INK)
        ax.set_xlabel("number of atoms (p = 0.5)", color=MUTED, fontsize=9)
        ax.legend(frameon=False, fontsize=7.5)
    axs[0].set_ylabel("planning time per plan [ms]", color=MUTED, fontsize=9)
    fig.suptitle("Planning time scaling (single core, mean over seeds)", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(os.path.join(FIG, fname), dpi=150)
    plt.close(fig)


def pareto_plot(rows, N, fname, p=0.55):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4))
    for ax, model in zip(axs, ("U", "P")):
        for r in rows:
            if r["model"] != model or r["N"] != N or abs(r["p"] - p) > 1e-9:
                continue
            name = r["planner"]
            if name not in STYLE:
                continue
            c, mk = STYLE[name]
            ax.scatter(r["sort_time_ms"], r["exp_losses"], color=c, marker=mk, s=60, label=name, zorder=3)
            ax.annotate(name, (r["sort_time_ms"], r["exp_losses"]), fontsize=7, color=MUTED,
                        xytext=(4, 3), textcoords="offset points")
        ax.set_xscale("log"); ax.set_yscale("log")
        _style_ax(ax)
        ax.set_title(f"{model} model, N = {N}, p = {p}", fontsize=10, color=INK)
        ax.set_xlabel("sorting time [ms]  (lower is better)", color=MUTED, fontsize=9)
        ax.set_ylabel("expected atoms lost  (lower is better)", color=MUTED, fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname), dpi=150)
    plt.close(fig)


def _load(name):
    for cand in (f"{name}_heldout_summary.csv", f"{name}_summary.csv"):
        path = os.path.join(RES, cand)
        if os.path.exists(path):
            return read_csv(path)
    return []


def main():
    rows = _load("main") + _load("large70")
    if rows:
        line_panels(rows, "sort_time_ms", "sorting time [ms]", "sort_time_vs_N.png", logy=True)
        line_panels(rows, "exp_losses", "expected atoms lost", "losses_vs_N.png", logy=True)
        line_panels(rows, "success_fb", "fill success (≤3 rounds)", "success_vs_N.png")
        line_panels(rows, "n_steps", "AOD moves (parallel steps)", "steps_vs_N.png", logy=True)
        line_panels(rows, "plan_time_ms", "planning time [ms]", "plan_time_vs_N.png", logy=True)
        for N in (30,):
            pareto_plot(rows, N, f"pareto_N{N}.png")
    for cand in ("scaling_heldout_raw.csv", "scaling_raw.csv"):
        sp = os.path.join(RES, cand)
        if os.path.exists(sp):
            scaling_plot(_scaling_points(read_csv(sp)))
            break
    if _load("large"):
        pareto_plot(_load("large"), 46, "pareto_N46.png")
    if _load("large70"):
        pareto_plot(_load("large70"), 70, "pareto_N70.png")
    print("figures in", FIG)


if __name__ == "__main__":
    main()
