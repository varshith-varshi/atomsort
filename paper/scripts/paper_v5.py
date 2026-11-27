"""
Paper inputs for the v5 results (Milestones 1-4). Every number comes from a results file; nothing is typed by hand.

  .venv/bin/python paper/scripts/paper_v5.py     -> paper/generated/tab_v5_*.tex, numbers_v5.json, paper/figures/*.png

Sources:
  results/m1/timemodel_named.csv, timemodel_grid.csv, idle_timing_summary.csv, overlap_T3.csv   (frozen v4, OLD held-out)
  results/m3/heldout_grid.csv, idle_timing_heldout.csv, scaling_grid.csv, closedloop_check.csv   (v5, NEW held-out)
  results/m2/robustness_oat.csv, imaging.md; results/m4/slm_compare.csv
"""
from __future__ import annotations
import csv, json, math, os, shutil
from collections import Counter, defaultdict
import numpy as np

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..", "..")
R = lambda *p: os.path.join(ROOT, "results", *p)
GEN = os.path.join(HERE, "..", "generated")
FIG = os.path.join(HERE, "..", "figures")
NUM = {}
NAMED = ["spec", "psca_atlas", "darmstadt", "darmstadt_cj", "caltech", "barredo"]
LABEL = {"spec": "spec (15\\,$\\mu$s, 6400)", "psca_atlas": "PSCA/ATLAS-like", "darmstadt": "Darmstadt-like",
         "darmstadt_cj": "Darmstadt, const.\\ jerk", "caltech": "Caltech-like", "barredo": "Barredo 2016-like"}


def rows(path):
    return list(csv.DictReader(open(path)))


def f(x):
    return float(x)


def pm(v, lo=None, hi=None, d=1):
    s = f"${v:+.{d}f}$"
    return s.replace("+", "{+}") if lo is None else s + f" $[{lo:+.{d}f}, {hi:+.{d}f}]$"


def tab_timemodel():
    """Named settings: frozen v4-rt (old held-out, M1) and v5 (new held-out, M3), Δ vs best reference."""
    m1 = {(r["profile"], r["model"], f(r["p"])): r for r in rows(R("m1", "timemodel_named.csv"))}
    m3 = {(r["profile"], r["model"], f(r["p"])): r for r in rows(R("m3", "heldout_grid.csv")) if r["named"] == "True"}
    L = [r"\begin{tabular}{llrrr}", r"\toprule",
         r"setting & model & $p$ & v4-rt $\Delta$ (old held-out) & v5 $\Delta$ [95\% CI] (new held-out) \\",
         r"\midrule"]
    out = []
    for nm in NAMED:
        for m in "UP":
            for p in (0.5, 0.55, 0.6):
                a, b = m1[(nm, m, p)], m3[(nm, m, p)]
                out.append(dict(profile=nm, model=m, p=p, v4=f(a["v4-rt_rel"]), v4_lo=f(a["v4-rt_lo"]), v4_hi=f(a["v4-rt_hi"]),
                                v5=f(b["v5|rel"]), v5_lo=f(b["v5|lo"]), v5_hi=f(b["v5|hi"]),
                                v4_new=f(b["v4-rt|rel"])))
                L.append(f"{LABEL[nm] if (m == 'U' and p == 0.5) else ''} & {m} & {p} & {pm(f(a['v4-rt_rel']))} & "
                         f"{pm(f(b['v5|rel']), f(b['v5|lo']), f(b['v5|hi']))} & \\\\")
        L.append(r"\midrule" if nm != NAMED[-1] else r"\bottomrule")
    L.append(r"\end{tabular}")
    open(os.path.join(GEN, "tab_v5_timemodel.tex"), "w").write("\n".join(L).replace("& \\\\", "\\\\") + "\n")
    NUM["named"] = out


def tab_grid():
    g = [r for r in rows(R("m3", "heldout_grid.csv")) if r["named"] == "False"]
    names = ["v4-rt", "T2 only", "S2 only", "T2+S2 core", "lr1", "v5"]
    L = [r"\begin{tabular}{lrrrr}", r"\toprule",
         r"planner & U win/tie/loss & P win/tie/loss & U $\Delta$ range (\%) & P $\Delta$ range (\%) \\", r"\midrule"]
    out = {}
    for n in names:
        c = {}
        for m in "UP":
            rs = [r for r in g if r["model"] == m]
            k = Counter("win" if f(r[f"{n}|hi"]) < 0 else ("loss" if f(r[f"{n}|lo"]) > 0 else "tie") for r in rs)
            c[m] = (k["win"], k["tie"], k["loss"], min(f(r[f"{n}|rel"]) for r in rs), max(f(r[f"{n}|rel"]) for r in rs))
        out[n] = c
        L.append(f"{n.replace('T2+S2 core', 'T2+S2 (core)')} & {c['U'][0]}/{c['U'][1]}/{c['U'][2]} & {c['P'][0]}/{c['P'][1]}/{c['P'][2]} & "
                 f"${c['U'][3]:+.1f}$ to ${c['U'][4]:+.1f}$ & ${c['P'][3]:+.1f}$ to ${c['P'][4]:+.1f}$ \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_v5_grid.tex"), "w").write("\n".join(L) + "\n")
    NUM["grid"] = out
    NUM["grid_n_profiles"] = len({r["profile"] for r in g})


def tab_idle():
    m1 = rows(R("m1", "idle_timing_summary.csv"))
    t = rows(R("m3", "idle_timing_heldout.csv"))
    pol = json.load(open(os.path.join(ROOT, "atomsort", "v5", "policy.json")))
    out = {}
    for m in "UP":
        for p in ("0.5", "0.55", "0.6"):
            rs = [x for x in t if x["model"] == m and x["p"] == p]
            out[(m, p)] = {k: float(np.median([f(x[k]) for x in rs])) for k in ("rt2", "rt10", "s2_2_16", "s2_10_64", "lr1", "tetris", "gate")}
    NUM["idle_m3"] = {f"{k[0]}{k[1]}": v for k, v in out.items()}
    NUM["idle_m1"] = [{k: v for k, v in r.items()} for r in m1 if r["planner"] in ("v4-rt", "tetris")]
    L = [r"\begin{tabular}{lllll}", r"\toprule",
         r"component (median ms, idle CPU) & U, $p=0.5$ & U, $0.6$ & P, $0.5$ & P, $0.6$ \\", r"\midrule"]
    for k, lab in (("rt2", "core planner (v4-rt)"), ("s2_2_16", "S2 batching alone (window 16)"),
                   ("s2_10_64", "S2 batching alone (window 64, mc 10)"), ("lr1", "lr1"), ("tetris", "Tetris"), ("gate", "S1 gate")):
        vals = [out[(m, p)][k] for m, p in (("U", "0.5"), ("U", "0.6"), ("P", "0.5"), ("P", "0.6"))]
        L.append(f"{lab} & " + " & ".join(f"{v:.3f}" if v < 0.1 else f"{v:.1f}" for v in vals) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_v5_idle.tex"), "w").write("\n".join(L) + "\n")


def tab_scaling():
    s = rows(R("m3", "scaling_grid.csv"))
    L = [r"\begin{tabular}{lrrrrrr}", r"\toprule",
         r"model, $p$ & atoms & spec: v4-rt & spec: v5 & Darmstadt: v4-rt & Darmstadt: v5 & v5 plan (ms) \\", r"\midrule"]
    out = []
    for m in "UP":
        for p in ("0.5", "0.6"):
            for N in sorted({int(r["N"]) for r in s}):
                a = next(r for r in s if r["timing"] == "spec" and r["model"] == m and r["p"] == p and int(r["N"]) == N)
                b = next(r for r in s if r["timing"] == "darmstadt" and r["model"] == m and r["p"] == p and int(r["N"]) == N)
                out.append(dict(model=m, p=p, N=N, atoms=f(a["atoms"]), spec_v4=f(a["v4-rt_rel"]), spec_v5=f(a["v5_rel"]),
                                dar_v4=f(b["v4-rt_rel"]), dar_v5=f(b["v5_rel"]), v5_plan=f(a["v5_plan_ms"]),
                                spec_v5_wtl=a["v5_wtl"], dar_v5_wtl=b["v5_wtl"]))
                L.append(f"{m}, {p} & {f(a['atoms']):.0f} & {pm(f(a['v4-rt_rel']))} & {pm(f(a['v5_rel']))} & "
                         f"{pm(f(b['v4-rt_rel']))} & {pm(f(b['v5_rel']))} & {f(a['v5_plan_ms']):.1f} \\\\")
            L.append(r"\midrule")
    L[-1] = r"\bottomrule"
    L.append(r"\end{tabular}")
    open(os.path.join(GEN, "tab_v5_scaling.tex"), "w").write("\n".join(L) + "\n")
    NUM["scaling"] = out


def numbers_m2_m4():
    if os.path.exists(R("m2", "robustness_oat.csv")):
        rr = rows(R("m2", "robustness_oat.csv"))
        c = Counter(r["v5_wtl"] for r in rr)
        NUM["m2"] = dict(n=len(rr), win=c["win"], tie=c["tie"], loss=c["loss"],
                         losses=sorted({f"{r['setting']}|{r['timing']}|{r['model']}|{r['p']}" for r in rr if r["v5_wtl"] == "loss"}))
    if os.path.exists(R("m4", "slm_compare.csv")):
        NUM["m4_rows"] = len(rows(R("m4", "slm_compare.csv")))


def figures():
    for src, dst in ((R("m1", "fig_m1_gain_vs_amax.png"), "fig_m1_gain_vs_amax.png"),
                     (R("m3", "fig_m3_scaling.png"), "fig_m3_scaling.png"),
                     (R("m2", "fig_m2_robustness.png"), "fig_m2_robustness.png"),
                     (R("m4", "fig_m4_regimes.png"), "fig_m4_regimes.png")):
        if os.path.exists(src):
            shutil.copy(src, os.path.join(FIG, dst))


def main():
    os.makedirs(GEN, exist_ok=True)
    tab_timemodel(); tab_grid(); tab_idle(); tab_scaling(); numbers_m2_m4(); figures()
    json.dump(NUM, open(os.path.join(GEN, "numbers_v5.json"), "w"), indent=1, default=str)
    print("wrote tab_v5_{timemodel,grid,idle,scaling}.tex, numbers_v5.json")


if __name__ == "__main__":
    main()
