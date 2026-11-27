"""
Every figure and every generated table of the paper, computed from the result CSVs.

    .venv/bin/python paper/scripts/paper_data.py

Inputs (all under results/): v4_large_heldout_raw.csv, large_heldout_raw.csv (v1 references,
via atomsort.eval.merged_heldout.load), timemodel_<setting>_raw.csv, v4_timing_raw.csv,
timing5k_raw.csv, v4_scaling.csv, v4_profiles.csv, v4_targets.csv, v4_closedloop.csv, v4_reload.csv.
Outputs: paper/figures/*.pdf, paper/generated/*.tex, paper/generated/numbers.json.
Statistics: paired bootstrap of the relative mean difference (eval/report._boot_rel, 2000 resamples,
seed 0), exact McNemar for paired success, Holm over the six success tests.  Missing inputs are skipped.
"""
from __future__ import annotations
import json
import math
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from atomsort.eval import report as R               # noqa: E402
from atomsort.eval.merged_heldout import load        # noqa: E402

RES = os.path.join(ROOT, "results")
FIG = os.path.join(ROOT, "paper", "figures")
GEN = os.path.join(ROOT, "paper", "generated")
os.makedirs(FIG, exist_ok=True); os.makedirs(GEN, exist_ok=True)
NUM = {}

# validated categorical palette (dataviz skill, light mode; slots 1-5 in fixed order)
C_OURS, C_TWO, C_HUNG, C_AMV, C_SHUT = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
INK, INK2, GRID = "#222222", "#555555", "#e6e6e6"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "pdf.fonttype": 42, "font.family": "DejaVu Sans"})
OURS = ("v4", "v3", "v2", "lr1", "hung-batch")
is_ours = lambda n: n.startswith(OURS)


def style(ax):
    ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#aaaaaa")
    ax.tick_params(colors=INK2)


def pct(x, lo, hi, d=1):
    return f"${x * 100:+.{d}f}\\%$ $[{lo * 100:+.{d}f}, {hi * 100:+.{d}f}]$"


def tex_name(n):
    return n.replace("_", "\\_")


def family(n):
    if is_ours(n):
        return "ours"
    if n.startswith("amv-"):
        return "atommovr"
    if n in ("hungarian", "parhungarian"):
        return "hungarian"
    if n == "shuttle":
        return "shuttle"
    return "two-phase"


FAM = {"ours": (C_OURS, "o", "ours (v4-rt; v3b, lr1 lighter)"), "two-phase": (C_TWO, "s", "two-phase (Tetris, Endres)"),
       "hungarian": (C_HUNG, "^", "Hungarian + domino"), "atommovr": (C_AMV, "D", "atommovr algorithms"),
       "shuttle": (C_SHUT, "v", "unit-step shuttle")}


# ----------------------------------------------------------------------------- merged held-out
def merged():
    v4, extra, nchk = load()
    d = pd.DataFrame(v4 + extra)
    for c in ("exp_losses_plan", "exp_losses", "sort_time_ms", "plan_time_ms", "n_atom_moves", "atoms"):
        d[c] = d[c].astype(float)
    NUM["harness_shared_rows_identical"] = nchk
    NUM["n_planners_merged"] = int(d.planner.nunique())
    NUM["n_references"] = int(sum(not is_ours(p) for p in d.planner.unique()))
    NUM["atoms_mean"] = {f"{m}{p}": float(x) for (m, p), x in d[d.planner == "v4-rt"].groupby(["model", "p"]).atoms.mean().items()}
    NUM["atoms_range"] = [int(d[d.planner == "v4-rt"].atoms.min()), int(d[d.planner == "v4-rt"].atoms.max())]
    return d


def paired(d, model, p, a, b, metric):
    x = d[(d.model == model) & (d.p == p)]
    A = x[x.planner == a].set_index("seed")[metric]
    B = x[x.planner == b].set_index("seed")[metric].reindex(A.index)
    return R._boot_rel(A.values, B.values)


def main_table(d):
    rows, out = [], []
    v4 = pd.read_csv(os.path.join(RES, "v4_large_heldout_raw.csv"))
    succ_p = []
    for model in ("U", "P"):
        for p in (0.5, 0.55, 0.6):
            x = d[(d.model == model) & (d.p == p)]
            g = x.groupby("planner").agg(ch=("exp_losses_plan", "mean"), pl=("exp_losses", "mean"), st=("sort_time_ms", "mean"))
            refs = g[[not is_ours(n) for n in g.index]]
            bch = refs.ch.idxmin(); bpl = refs.pl.idxmin(); bst = refs.st.idxmin()
            ech = paired(d, model, p, "v4-rt", bch, "exp_losses_plan")
            epl = paired(d, model, p, "v4-rt", bpl, "exp_losses")
            est = paired(d, model, p, "v4-rt", bch, "sort_time_ms")
            y = v4[(v4.model == model) & (v4.p == p)]
            a = y[y.planner == "v4-rt"].set_index("seed").success_fb.astype(float)
            b = y[y.planner == "tetris-rr3"].set_index("seed").success_fb.astype(float).reindex(a.index)
            sd = R._boot_diff(a.values, b.values)
            sp = R._pvalue("success_fb", a.values, b.values)
            succ_p.append(sp)
            rec = dict(model=model, p=p, v4_charged=g.ch["v4-rt"], best_charged=bch, best_charged_val=g.ch[bch], d_charged=ech,
                       v4_plain=g.pl["v4-rt"], best_plain=bpl, best_plain_val=g.pl[bpl], d_plain=epl,
                       v4_sort=g.st["v4-rt"], ref_sort=g.st[bch], d_sort=est, fastest=bst, fastest_sort=g.st[bst],
                       fastest_loss=g.ch[bst], succ_v4=a.mean(), succ_rr3=b.mean(), d_succ=sd, p_succ=sp)
            out.append(rec)
    holm = R._holm(np.array(succ_p))
    for r, h in zip(out, holm):
        r["p_succ_holm"] = float(h)
    L = [r"\begin{tabular}{llrllllr@{\,/\,}ll}", r"\toprule",
         r" & & \multicolumn{3}{c}{charged loss (atoms)} & \multicolumn{2}{c}{plain loss} & \multicolumn{2}{c}{sort time (ms)} & fill $\le$3 rounds \\",
         r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}\cmidrule(lr){8-9}\cmidrule(lr){10-10}",
         r"model & $p$ & v4-rt & best ref. & $\Delta$ [95\% CI] & best ref. & $\Delta$ [95\% CI] & v4-rt & ref. & $\Delta$ vs tetris-rr3 \\",
         r"\midrule"]
    for r in out:
        L.append(f"{r['model']} & {r['p']} & {r['v4_charged']:.2f} & {tex_name(r['best_charged'])} {r['best_charged_val']:.2f} & "
                 f"{pct(*r['d_charged'])} & {tex_name(r['best_plain'])} & {pct(*r['d_plain'])} & {r['v4_sort']:.1f} & "
                 f"{r['ref_sort']:.1f} & ${r['d_succ'][0]:+.3f}$ ({r['succ_v4']:.2f}; $p_\\mathrm{{H}}{{=}}{r['p_succ_holm']:.2f}$) \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_main.tex"), "w").write("\n".join(L).replace("{+}", "+") + "\n")
    NUM["main"] = [{k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items()} for r in out]
    return out


def refs_table(d, p=0.55):
    L = [r"\begin{tabular}{lrrrrrrrr}", r"\toprule",
         r" & \multicolumn{4}{c}{U model} & \multicolumn{4}{c}{P model} \\ \cmidrule(lr){2-5}\cmidrule(lr){6-9}",
         r"planner & charged & plain & sort [ms] & plan [ms] & charged & plain & sort [ms] & plan [ms] \\", r"\midrule"]
    x = d[d.p == p]
    g = x.groupby(["planner", "model"]).agg(ch=("exp_losses_plan", "mean"), pl=("exp_losses", "mean"),
                                           st=("sort_time_ms", "mean"), pt=("plan_time_ms", "median")).unstack("model")
    keep = ["v4-rt", "v4-any10", "v3b", "lr1"] + sorted([n for n in g.index if not is_ours(n)], key=lambda n: g.loc[n, ("ch", "U")])
    for n in keep:
        f = lambda c, m, fmt: format(g.loc[n, (c, m)], fmt)
        nm = tex_name(n) + (r"$^\ast$" if is_ours(n) else "")
        L.append(f"{nm} & {f('ch','U','.1f')} & {f('pl','U','.1f')} & {f('st','U','.1f')} & {f('pt','U','.1f')} & "
                 f"{f('ch','P','.1f')} & {f('pl','P','.1f')} & {f('st','P','.1f')} & {f('pt','P','.1f')} \\\\")
        if n == "lr1":
            L.append(r"\midrule")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_refs.tex"), "w").write("\n".join(L) + "\n")


def pareto_fig(d, p=0.55):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.1))
    x = d[d.p == p]
    for ax, model in zip(axes, ("U", "P")):
        y = x[x.model == model]
        g = y.groupby("planner").agg(st=("sort_time_ms", "mean"), ch=("exp_losses_plan", "mean"),
                                     sst=("sort_time_ms", "std"), sch=("exp_losses_plan", "std"), n=("seed", "size"))
        g = g[[(not is_ours(n)) or n in ("v4-rt", "v3b", "lr1") for n in g.index]]
        for n, r in g.iterrows():
            c, mk, _ = FAM[family(n)]
            alpha = 1.0 if (not is_ours(n) or n == "v4-rt") else 0.45
            ex, ey = 1.96 * r.sst / math.sqrt(r.n), 1.96 * r.sch / math.sqrt(r.n)
            ax.errorbar(r.st, r.ch, xerr=ex, yerr=ey, fmt=mk, ms=6 if n == "v4-rt" else 4.5, color=c, mec="white", mew=0.8,
                        ecolor=c, elinewidth=0.8, alpha=alpha, zorder=4 if n == "v4-rt" else 3)
        # hand-placed labels (offset in points, horizontal alignment) per panel; atommovr cluster named via legend
        # hand-placed labels (offset in points, horizontal alignment) per panel. Every plotted planner of ours and
        # every two-phase reference is labelled (v5 fix: v3b, lr1 and Endres were unlabelled in the P panel;
        # v3b and v4-rt plot on top of each other, so they share one label).
        LAB = {"U": {"v4-rt": ("v4-rt, v3b", (14, -1), "left"), "lr1": ("lr1", (-8, 9), "right"),
                     "tetris": ("Tetris", (2, 12), "center"), "endres": ("Endres", (9, -1), "left"),
                     "hungarian": ("Hungarian", (9, -3), "left"), "shuttle": ("shuttle", (9, 0), "left"),
                     "amv-BCv2+m": ("amv-BCv2+m", (0, 11), "center"),
                     "amv-ParallelHungarian": ("amv-ParallelHungarian", (-9, 0), "right")},
               "P": {"v4-rt": ("v4-rt, v3b", (14, -1), "left"), "lr1": ("lr1", (-14, -12), "right"),
                     "tetris": ("Tetris", (-10, 9), "right"), "endres": ("Endres", (10, 6), "left"),
                     "hungarian": ("Hungarian", (9, -3), "left"), "shuttle": ("shuttle", (9, 0), "left"),
                     "amv-BCv2+m": ("amv-BCv2+m", (0, 11), "center"),
                     "amv-ParallelHungarian": ("amv-ParallelHungarian", (-9, 0), "right")}}
        for n, (t, off, ha) in LAB[model].items():
            if n in g.index:
                ax.annotate(t, (g.st[n], g.ch[n]), xytext=off, textcoords="offset points", fontsize=6.5, color=INK, ha=ha,
                            va="center", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85),
                            arrowprops=dict(arrowstyle="-", color="#999999", lw=0.5, shrinkA=0, shrinkB=3), zorder=6)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_ylim(g.ch.min() * 0.75, g.ch.max() * 1.6)
        ax.set_xlabel("mean sort time (ms), log scale"); ax.set_ylabel("planning-charged expected loss (atoms), log")
        ax.set_title(f"{model} move model, $N=46$, $p={p}$ (~{int(y[y.planner=='v4-rt'].atoms.mean())} atoms)", color=INK)
        style(ax)
    h = [Line2D([], [], marker=m, ls="", color=c, mec="white", label=l) for c, m, l in FAM.values()]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.11, 1, 1))
    fig.savefig(os.path.join(FIG, "fig_pareto.pdf")); plt.close(fig)


# ----------------------------------------------------------------------------- time-model check
TM = [("spec", "spec (15/15 µs, 6400 m/s²)"), ("darmstadt", "Darmstadt-derived (175/175 µs, 891 m/s²)"),
      ("darmstadt_tau10", "Darmstadt-derived, τ = 10 s"), ("barredo", "Barredo-derived (300/300 µs, 80 m/s²)")]


def timemodel(d):
    frames = {"spec": d[d.planner.isin(["v4-rt", "v4-any10", "v3b", "lr1", "tetris", "tetris-rr3", "endres", "shuttle",
                                          "hungarian", "amv-BCv2+m"])]}
    for s, _ in TM[1:]:
        f = os.path.join(RES, f"timemodel_{s}_raw.csv")
        if os.path.exists(f):
            frames[s] = pd.read_csv(f)
    out = []
    for s, lab in TM:
        if s not in frames:
            continue
        x = frames[s].copy()
        for c in ("exp_losses_plan", "exp_losses", "sort_time_ms"):
            x[c] = x[c].astype(float)
        for model in ("U", "P"):
            for p in (0.5, 0.55, 0.6):
                y = x[(x.model == model) & (x.p == p)]
                g = y.groupby("planner").agg(ch=("exp_losses_plan", "mean"), pl=("exp_losses", "mean"), st=("sort_time_ms", "mean"))
                refs = g[[not is_ours(n) for n in g.index]]
                b = refs.ch.idxmin(); bp = refs.pl.idxmin()
                out.append(dict(setting=s, model=model, p=p, v4=g.ch["v4-rt"], ref=b, refv=g.ch[b], d=paired(x, model, p, "v4-rt", b, "exp_losses_plan"),
                                refp=bp, dp=paired(x, model, p, "v4-rt", bp, "exp_losses"),
                                v4_sort=g.st["v4-rt"], ref_sort=g.st[b], v4_plain=g.pl["v4-rt"]))
    if not out:
        return
    NUM["timemodel"] = [{k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items()} for r in out]
    L = [r"\begin{tabular}{llrrlrrr}", r"\toprule",
         r"setting & model, $p$ & v4-rt & best ref. & & $\Delta$ charged [95\% CI] & sort v4-rt & sort ref. \\", r"\midrule"]
    names = dict(spec="spec", darmstadt="Darmstadt", darmstadt_tau10=r"Darmstadt, $\tau{=}10$\,s", barredo="Barredo")
    prev = None
    for r in out:
        if prev is not None and r["setting"] != prev:
            L.append(r"\midrule")
        prev = r["setting"]
        L.append(f"{names[r['setting']]} & {r['model']}, {r['p']} & {r['v4']:.2f} & {r['refv']:.2f} & {tex_name(r['ref'])} & "
                 f"{pct(*r['d'])} & {r['v4_sort']:.0f} & {r['ref_sort']:.0f} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_timemodel.tex"), "w").write("\n".join(L).replace("{+}", "+") + "\n")
    # figure: relative charged loss vs best reference per setting
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.6), sharey=True)
    cols = [C_OURS, C_TWO, C_HUNG, C_AMV]; mks = ["o", "s", "^", "D"]
    for ax, model in zip(axes, ("U", "P")):
        for k, (s, lab) in enumerate(TM):
            rs = [r for r in out if r["setting"] == s and r["model"] == model]
            if not rs:
                continue
            xs = np.array([0.5, 0.55, 0.6]) + (k - 1.5) * 0.008
            ys = np.array([r["d"][0] for r in rs]) * 100
            lo = ys - np.array([r["d"][1] for r in rs]) * 100; hi = np.array([r["d"][2] for r in rs]) * 100 - ys
            ax.errorbar(xs, ys, yerr=[lo, hi], fmt=mks[k] + "-", color=cols[k], ms=4.5, lw=1.2, elinewidth=0.8, mec="white",
                        mew=0.6, label=lab)
        ax.axhline(0, color="#999999", lw=0.8)
        ax.axhline(-15, color="#999999", lw=0.8, ls=":")
        ax.set_xticks([0.5, 0.55, 0.6]); ax.set_xlabel("loading probability $p$")
        ax.set_title(f"{model} move model", color=INK); style(ax)
    axes[0].set_ylabel("v4-rt vs best reference:\ncharged loss difference (%)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    fig.savefig(os.path.join(FIG, "fig_timemodel.pdf")); plt.close(fig)


# ----------------------------------------------------------------------------- timing (idle pass)
def timing():
    f = os.path.join(RES, "v4_timing_raw.csv")
    if not os.path.exists(f):
        return
    t = pd.read_csv(f)
    acc = t[t.suite == "acceptance"]
    res = {}
    L = [r"\begin{tabular}{llrrrr}", r"\toprule", r"planner & model & median [ms] & p95 [ms] & max [ms] & share $<10$\,ms \\", r"\midrule"]
    for name in ["v4-rt", "v4-any10", "v3b", "lr1", "tetris", "tetris-rr3"]:
        for model in ("U", "P"):
            v = acc[(acc.planner == name) & (acc.model == model)].plan_ms.values
            if not len(v):
                continue
            res[f"{name}|{model}"] = dict(median=float(np.median(v)), p95=float(np.percentile(v, 95)), max=float(v.max()),
                                          frac10=float((v < 10).mean()), n=int(len(v)), atoms=[int(acc.atoms.min()), int(acc.atoms.max())])
            r = res[f"{name}|{model}"]
            L.append(f"{tex_name(name)} & {model} & {r['median']:.2f} & {r['p95']:.2f} & {r['max']:.2f} & {r['frac10']:.2f} \\\\")
    f5 = os.path.join(RES, "timing5k_raw.csv")
    if os.path.exists(f5):
        t5 = pd.read_csv(f5)
        L.append(r"\midrule")
        L.append(r"\multicolumn{6}{l}{$N=100$, $p=0.5$ (" + f"{int(t5.atoms.min())}--{int(t5.atoms.max())}" + r" atoms)} \\")
        for name in t5.planner.unique():
            for model in ("U", "P"):
                v = t5[(t5.planner == name) & (t5.model == model)].plan_ms.values
                if not len(v):
                    continue
                res[f"5k|{name}|{model}"] = dict(median=float(np.median(v)), p95=float(np.percentile(v, 95)), max=float(v.max()),
                                                 frac10=float((v < 10).mean()), n=int(len(v)))
                r = res[f"5k|{name}|{model}"]
                L.append(f"{tex_name(name)} & {model} & {r['median']:.1f} & {r['p95']:.1f} & {r['max']:.1f} & {r['frac10']:.2f} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_timing.tex"), "w").write("\n".join(L) + "\n")
    NUM["timing"] = res
    sc = t[t.suite == "scaling"]
    NUM["timing_scaling"] = {f"{m}|{n}|{N}": float(v) for (m, n, N), v in sc.groupby(["model", "planner", "N"]).plan_ms.median().items()}
    summ = os.path.join(RES, "v4_timing_summary.txt")
    if os.path.exists(summ):
        NUM["timing_load"] = open(summ).readline().strip()


# ----------------------------------------------------------------------------- scaling (dev seeds, under load)
def scaling():
    s = pd.read_csv(os.path.join(RES, "v4_scaling.csv"))
    tfile = os.path.join(RES, "v4_timing_raw.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7))
    cols = {"v4-rt": C_OURS, "v3b": C_HUNG, "tetris": C_TWO}
    mk = {"U": "o", "P": "s"}
    g = s.groupby(["model", "planner", "N"]).agg(atoms=("atoms", "mean"), pt=("plan_time_ms", "median"),
                                                 ch=("exp_losses_plan", "mean")).reset_index()
    ax = axes[0]
    src = "dev seeds, under load"
    if os.path.exists(tfile):
        t = pd.read_csv(tfile); t = t[t.suite == "scaling"]
        g2 = t.groupby(["model", "planner", "N"]).agg(atoms=("atoms", "mean"), pt=("plan_ms", "median")).reset_index()
        src = "held-out seeds, idle machine, median of 5"
    else:
        g2 = g
    for (m, n), r in g2.groupby(["model", "planner"]):
        if n not in cols:
            continue
        ax.plot(r.atoms, r.pt, marker=mk[m], color=cols[n], ls="-" if m == "U" else "--", ms=4, lw=1.2, mec="white", mew=0.6,
                label=f"{n} ({m})")
    ax.axhline(10, color="#999999", lw=0.8, ls=":")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("atoms in the array"); ax.set_ylabel("planning time (ms)")
    ax.set_title(f"planning time ({src})", color=INK); style(ax)
    ax.legend(frameon=False, ncol=2)
    ax = axes[1]
    for m in ("U", "P"):
        a = g[(g.model == m) & (g.planner == "v4-rt")].set_index("N")
        b = g[(g.model == m) & (g.planner == "tetris")].set_index("N")
        ax.plot(a.atoms, (a.ch / b.ch - 1) * 100, marker=mk[m], color=C_OURS, ls="-" if m == "U" else "--", ms=4.5, lw=1.2,
                mec="white", mew=0.6, label=f"{m} model")
        NUM.setdefault("scaling_ratio", {})[m] = {int(N): [float(a.atoms[N]), float(a.ch[N]), float(b.ch[N])] for N in a.index}
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_xscale("log"); ax.set_xlabel("atoms in the array")
    ax.set_ylabel("v4-rt vs Tetris:\ncharged loss difference (%)")
    ax.set_title("loss vs Tetris (dev seeds, 3 per size)", color=INK); style(ax); ax.legend(frameon=False)
    from matplotlib.ticker import FixedLocator, NullLocator, FuncFormatter
    for ax in axes:
        ax.xaxis.set_major_locator(FixedLocator([200, 500, 1000, 2000, 5000]))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v)}"))
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_scaling.pdf")); plt.close(fig)


# ----------------------------------------------------------------------------- profiles, targets, reload
def profiles():
    pr = pd.read_csv(os.path.join(RES, "v4_profiles.csv"))
    g = pr.groupby(["profile", "planner"]).exp_losses_plan.mean().unstack()
    n = pr.groupby("profile").seed.nunique()
    NUM["profiles"] = {k: {kk: float(vv) for kk, vv in v.items() if not pd.isna(vv)} for k, v in g.iterrows()}
    NUM["profiles_seeds"] = {k: int(v) for k, v in n.items()}
    cols = [c for c in ["v4-rt", "v4-any10", "v4-any50", "lr1", "tetris", "hungarian"] if c in g.columns]
    names = {"spec_default": r"spec default ($\tau{=}30$\,s)", "cryo_pasqal_2026": r"cryogenic, 1 tweezer \cite{lim2026}",
             "darmstadt_mla_2026": r"Darmstadt, P, $\le$50 tones \cite{sturm2026}", "rt_rb_single_tweezer": r"Barredo-like, 1 tweezer \cite{barredo2016}",
             "rt_schymik_2020": r"Schymik-like, 1 tweezer \cite{schymik2020}"}
    L = [r"\begin{tabular}{l" + "r" * len(cols) + "}", r"\toprule", "profile & " + " & ".join(tex_name(c) for c in cols) + r" \\", r"\midrule"]
    for prof in ["spec_default", "cryo_pasqal_2026", "darmstadt_mla_2026", "rt_rb_single_tweezer", "rt_schymik_2020"]:
        if prof not in g.index:
            continue
        v = g.loc[prof, cols]; best = v.min()
        L.append(names[prof] + " & " + " & ".join(("\\textbf{%.2f}" if round(x, 2) == round(best, 2) else "%.2f") % x for x in v) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_profiles.tex"), "w").write("\n".join(L) + "\n")


def targets():
    t = pd.read_csv(os.path.join(RES, "v4_targets.csv"))
    ok = t[t.error.isna()]
    g = ok.groupby(["model", "shape", "planner"]).agg(ch=("exp_losses_plan", "mean"), filled=("filled", "mean")).reset_index()
    NUM["targets"] = dict(errors=int(t.error.notna().sum()), errors_by_planner={k: int(v) for k, v in t[t.error.notna()].planner.value_counts().items()},
                          v4_filled=float(ok[ok.planner == "v4-rt"].filled.mean()), seeds=int(t.seed.nunique()),
                          table={f"{m}|{s}|{p}": [float(c), float(f)] for m, s, p, c, f in g.itertuples(index=False)})


def reload_():
    r = pd.read_csv(os.path.join(RES, "v4_reload.csv"))
    g = r.groupby("mode").agg(success=("success", "mean"), cycle=("cycle_time", "mean"), n=("success", "size"))
    NUM["reload"] = {k: dict(success=float(v.success), cycle_s=float(v.cycle), n=int(v.n)) for k, v in g.iterrows()}


# ----------------------------------------------------------------------------- closed loop
def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


def closedloop():
    d = pd.read_csv(os.path.join(RES, "v4_closedloop.csv"))
    d["fdecl"] = d.declared & ~d.success
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.5), sharey=True)
    st = {("v4-rt", "bayes"): (C_OURS, "o", "-"), ("v4-rt", "single"): (C_OURS, "o", ":"),
          ("tetris-rr3", "bayes"): (C_TWO, "s", "-"), ("tetris-rr3", "single"): (C_TWO, "s", ":")}
    res = {}
    for ax, err in zip(axes, sorted(d.err.unique())):
        for (pl, po), (c, mk, ls) in st.items():
            x = d[(d.err == err) & (d.planner == pl) & (d.policy == po)].groupby("k")
            ks = np.array(sorted(x.groups)); ps = np.array([x.get_group(k).success.mean() for k in ks])
            ns = np.array([len(x.get_group(k)) for k in ks])
            ci = np.array([wilson(int(round(p * n)), n) for p, n in zip(ps, ns)])
            off = (0.12 if pl == "v4-rt" else -0.12)
            ax.errorbar(ks + off, ps, yerr=[ps - ci[:, 0], ci[:, 1] - ps], fmt=mk, ls=ls, color=c, ms=4, lw=1.1, elinewidth=0.7,
                        mec="white", mew=0.5, label=f"{pl}, {'Bayes tracker' if po == 'bayes' else 'naive'}")
            res[f"{pl}|{po}|{err}"] = {int(k): dict(P=float(p), n=int(n), coll=float(x.get_group(k).collision_lost.mean()),
                                                    fdecl=float(x.get_group(k).fdecl.mean())) for k, p, n in zip(ks, ps, ns)}
        ax.set_title(f"read error {err * 100:g}% per site", color=INK); ax.set_xlabel("round cap $k$"); ax.set_xticks([3, 4, 6, 8, 12])
        style(ax)
    axes[0].set_ylabel("true fill success")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(os.path.join(FIG, "fig_closedloop.pdf")); plt.close(fig)
    NUM["closedloop"] = res
    NUM["closedloop_seeds"] = int(d.seed.nunique())


# ----------------------------------------------------------------------------- move-model schematic
def schematic():
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.6))
    rng = np.random.default_rng(3)
    occ = rng.random((6, 7)) < 0.5
    for ax, model in zip(axes, ("U", "P")):
        R = [1, 3]; C = [1, 2, 4]
        dC = {1: -1, 2: -1, 4: -1} if model == "U" else {1: -1, 2: 0, 4: 1}
        grid = occ.copy()
        for r in R:
            for c in C:
                grid[r, c] = True
        if model == "P":
            grid[1, 3] = False; grid[3, 3] = False; grid[1, 5] = False; grid[3, 5] = False
        else:
            grid[1, 0] = False; grid[3, 0] = False; grid[1, 3] = False; grid[3, 3] = False   # landing sites must be empty
        for r in R:
            ax.axhspan(r - 0.42, r + 0.42, color=C_OURS, alpha=0.10, lw=0)
        for c in C:
            ax.axvspan(c - 0.42, c + 0.42, color=C_TWO, alpha=0.10, lw=0)
        for r in range(6):
            for c in range(7):
                ax.add_patch(plt.Circle((c, r), 0.30, fill=False, color="#bbbbbb", lw=0.7))
                if grid[r, c]:
                    ax.add_patch(plt.Circle((c, r), 0.18, color=INK, lw=0))
        for r in R:
            for c in C:
                if dC[c] != 0:
                    ax.annotate("", xy=(c + dC[c] * 0.8, r), xytext=(c, r),
                                arrowprops=dict(arrowstyle="-|>", color=C_OURS, lw=1.3, mutation_scale=8))
                ax.add_patch(plt.Circle((c, r), 0.30, fill=False, color=C_OURS, lw=1.3))
        ax.set_xlim(-0.7, 6.7); ax.set_ylim(5.7, -0.7); ax.set_aspect("equal"); ax.axis("off")
        ttl = ("(a) U model: one common displacement" if model == "U"
               else "(b) P model: one displacement per tone, order kept")
        ax.set_title(ttl, fontsize=7.5, color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_moves.pdf")); plt.close(fig)


def main():
    d = merged()
    main_table(d); refs_table(d); pareto_fig(d)
    timemodel(d); timing(); scaling(); profiles(); targets(); reload_(); closedloop(); schematic()
    with open(os.path.join(GEN, "numbers.json"), "w") as f:
        json.dump(NUM, f, indent=1, default=float)
    print("wrote", sorted(os.listdir(FIG)), sorted(os.listdir(GEN)))


if __name__ == "__main__":
    main()
