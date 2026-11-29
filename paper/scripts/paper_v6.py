"""
Paper tables and figure for v6 (test-set numbers only), from results/m6/v6_report_data.pkl.

  .venv/bin/python paper/scripts/paper_v6.py   (after python -m experiments.m6.report_test)

Writes paper/generated/tab_v6_main.tex, tab_v6_scaling.tex, tab_v6_speed.tex, tab_v6_ablation.tex,
paper/figures/fig_v6_scaling.pdf and paper/generated/numbers_v6.json.
"""
from __future__ import annotations
import json, math, os, pickle
from collections import Counter
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
M6 = os.path.join(ROOT, "results", "m6")
GEN = os.path.join(ROOT, "paper", "generated")
FIG = os.path.join(ROOT, "paper", "figures")


def ci(r, lab):
    return f"${r[f'{lab}|rel']:+.1f}$ [{r[f'{lab}|lo']:+.1f}, {r[f'{lab}|hi']:+.1f}]"


def fit(x, y):
    x, y = np.log(np.asarray(x, float)), np.log(np.asarray(y, float))
    A = np.vstack([x, np.ones_like(x)]).T
    c, *_ = np.linalg.lstsq(A, y, rcond=None)
    s2 = float(((y - A @ c) ** 2).sum()) / max(1, len(x) - 2)
    return float(c[0]), float(math.sqrt(s2 * np.linalg.inv(A.T @ A)[0, 0]))


def main():
    D = pickle.load(open(os.path.join(M6, "v6_report_data.pkl"), "rb"))
    H, Hn, S, G, A = D["H"], D["Hn"], D["S"], D["G"], D["A"]
    N = {}
    # ---------------- main table: ~1000 atoms, three named timings
    L = [r"\begin{tabular}{lll rrrr lll}", r"\hline",
         r"timing & model & $p$ & $E_\mathrm{ch}$ v6 & v5 & psca-multi & best of 17 & $\Delta$ vs v5 (\%) & $\Delta$ vs psca-multi (\%) & $\Delta$ vs best of 17 (\%) \\",
         r"\hline"]
    names = {"spec": "fast (spec)", "darmstadt": "Darmstadt-like", "barredo": "Barredo-like"}
    for pn in ("spec", "darmstadt", "barredo"):
        for m in "UP":
            for r in sorted([r for r in Hn if r["profile"] == pn and r["model"] == m], key=lambda r: r["p"]):
                L.append(f"{names[pn]} & {m} & {r['p']} & {r['E|v6']:.2f} & {r['E|v5']:.2f} & {r['E|psca-multi']:.2f} & "
                         f"{r['E|best17']:.2f} & {ci(r, 'v5')} & {ci(r, 'psca')} & {ci(r, 'best17')} \\\\")
                for lab in ("v5", "psca", "best17"):
                    N[f"main|{pn}|{m}|{r['p']}|{lab}"] = round(r[f"{lab}|rel"], 1)
                N[f"main|{pn}|{m}|{r['p']}|E"] = [round(r["E|v6"], 2), round(r["E|v5"], 2), round(r["E|psca-multi"], 2)]
    L += [r"\hline", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_v6_main.tex"), "w").write("\n".join(L) + "\n")
    # sweep counts
    G192 = [r for r in H if not r["named"]]
    for m in "UP":
        for lab in ("v5", "psca", "bestref", "best17"):
            c = Counter(r[f"{lab}|wtl"] for r in G192 if r["model"] == m)
            N[f"sweep|{lab}|{m}"] = [c["win"], c["tie"], c["loss"]]
    # ---------------- scaling table (p = 0.55)
    L = [r"\begin{tabular}{llr r rrr ll rrr}", r"\hline",
         r"timing & model & $N$ & atoms & $E_\mathrm{ch}$ v6 & v5 & psca-multi & $\Delta$ vs v5 (\%) & $\Delta$ vs psca-multi (\%) & \multicolumn{3}{c}{avoidable: v6 / v5 / psca-multi} \\",
         r"\hline"]
    for r in S:
        if r["p"] != 0.55 or r["timing"] not in ("spec", "barredo"):
            continue
        L.append(f"{names[r['timing']]} & {r['model']} & {r['N']} & {r['atoms']:.0f} & {r['E|v6']:.1f} & {r['E|v5']:.1f} & "
                 f"{r['E|psca-multi']:.1f} & {ci(r, 'v5')} & {ci(r, 'psca')} & {r['A|v6']:.1f} & {r['A|v5']:.1f} & {r['A|psca-multi']:.1f} \\\\")
    L += [r"\hline", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_v6_scaling.tex"), "w").write("\n".join(L) + "\n")
    for m in "UP":
        for big in (True, False):
            rs = [r for r in S if r["model"] == m and ((r["N"] >= 141) == big)]
            for lab in ("v5", "psca", "bestref", "tetris"):
                c = Counter(r[f"{lab}|wtl"] for r in rs)
                N[f"scal|{'big' if big else 'small'}|{lab}|{m}"] = [c["win"], c["tie"], c["loss"], len(rs)]
                N[f"scal|{'big' if big else 'small'}|{lab}|{m}|range"] = [round(min(r[f"{lab}|rel"] for r in rs), 1),
                                                                         round(max(r[f"{lab}|rel"] for r in rs), 1)]
    # ---------------- speed table (spec, p = 0.5)
    L = [r"\begin{tabular}{lrr rrl rr rrr}", r"\hline",
         r"model & $N$ & atoms & v5 (ms) & v6 (ms) & speed-up [95\% CI] & LP3 flat (ms) & first move (ms) & moves v5 / v6 / psca & pick-ups v5 / v6 / psca & sort ms v5 / v6 / psca \\",
         r"\hline"]
    sp = sorted([r for r in S if r["timing"] == "spec" and r["p"] == 0.5 and "speedup_med" in r], key=lambda r: (r["model"], r["N"]))
    for r in sp:
        L.append(f"{r['model']} & {r['N']} & {r['atoms']:.0f} & {r['e2e_v5_ms']:.1f} & {r['e2e_v6_ms']:.1f} & "
                 f"$\\times${r['speedup_med']:.1f} [{r['speedup_lo']:.1f}, {r['speedup_hi']:.1f}] & {r['lp3flat_ms']:.2f} & "
                 f"{r['ttfm_ms']:.2f} & {r['moves|v5']:.0f} / {r['moves|v6']:.0f} / {r['moves|psca-multi']:.0f} & "
                 f"{r['pick|v5']:.0f} / {r['pick|v6']:.0f} / {r['pick|psca-multi']:.0f} & "
                 f"{r['sort|v5']:.1f} / {r['sort|v6']:.1f} / {r['sort|psca-multi']:.1f} \\\\")
        N[f"speed|{r['model']}|{r['N']}"] = dict(v5=round(r["e2e_v5_ms"], 1), v6=round(r["e2e_v6_ms"], 1),
                                                  x=round(r["speedup_med"], 1), lo=round(r["speedup_lo"], 1),
                                                  hi=round(r["speedup_hi"], 1), ttfm=round(r["ttfm_ms"], 2),
                                                  flat=round(r["lp3flat_ms"], 2), atoms=round(r["atoms"]))
    L += [r"\hline", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_v6_speed.tex"), "w").write("\n".join(L) + "\n")
    for m in "UP":
        rs = [r for r in sp if r["model"] == m]
        if len(rs) >= 3:
            x = [r["atoms"] for r in rs]
            for key, fld in (("v5", "e2e_v5_ms"), ("v6", "e2e_v6_ms"), ("sort_v6", "sort|v6"), ("moves_v6", "moves|v6"),
                             ("sort_psca", "sort|psca-multi"), ("psca_ms", "ms|psca-multi")):
                e, se = fit(x, [r[fld] for r in rs])
                N[f"fit|{m}|{key}"] = [round(e, 2), round(se, 2)]
    # ---------------- ablation table
    L = [r"\begin{tabular}{lllr rrrrrrrr}", r"\hline",
         r"set & timing & model & atoms & psca-multi & +hole order, min.\ movers & LP2 w/o hole order & LP2 w/o min.\ movers & LP2 & LP3 exact merge & LP3 & LP4 \\",
         r"\hline"]
    for r in A:
        lab = ("1k (held-out cells)" if r["set"] == "heldout" else "1k (size set)") if r["atoms"] < 3000 else "10k--20k"
        L.append(f"{lab} & {names[r['timing']]} & {r['model']} & {r['atoms']:.0f} & " +
                 " & ".join(f"{r[n]:.1f}" for n in ("psca-multi", "lp-pscaexec", "lp2-rm0", "lp2-w0", "lp2", "lp3-exact", "lp3", "lp4")) + r" \\")
        N[f"abl|{r['set']}|{r['timing']}|{r['model']}"] = {n: round(r[n], 2) for n in
                                                            ("psca-multi", "lp-pscaexec", "lp2-rm0", "lp2-w0", "lp2", "lp3-exact", "lp3", "lp4")}
    L += [r"\hline", r"\end{tabular}"]
    open(os.path.join(GEN, "tab_v6_ablation.tex"), "w").write("\n".join(L) + "\n")
    # ---------------- figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8), constrained_layout=True)
    for m, mk in (("U", "o"), ("P", "s")):
        rs = sorted([r for r in sp if r["model"] == m], key=lambda r: r["atoms"])
        x = [r["atoms"] for r in rs]
        for fld, lab, col in (("e2e_v5_ms", "v5", "#7f7f7f"), ("e2e_v6_ms", "v6", "#c40000"), ("ms|psca-multi", "psca-multi", "#1f77b4"),
                              ("ms|tetris", "Tetris", "#2ca02c")):
            ax[0].plot(x, [r[fld] for r in rs], marker=mk, color=col, ls="-" if m == "P" else "--", label=f"{lab} ({m})")
    from matplotlib.ticker import NullFormatter
    ax[0].set_xscale("log"); ax[0].set_yscale("log"); ax[0].xaxis.set_minor_formatter(NullFormatter()); ax[0].set_xlabel("atoms"); ax[0].set_ylabel("planning time (ms), spec timing, p = 0.5")
    ax[0].legend(fontsize=6, ncol=2)
    for k, (lab, title) in enumerate((("v5", "v6 vs v5"), ("psca", "v6 vs psca-multi"))):
        a = ax[k + 1]
        for (m, pn), col in ((("U", "spec"), "#ff7f0e"), (("P", "spec"), "#c40000"), (("U", "barredo"), "#9467bd"), (("P", "barredo"), "#1f77b4")):
            rs = sorted([r for r in S if r["model"] == m and r["timing"] == pn and r["p"] == 0.55], key=lambda r: r["atoms"])
            x = [r["atoms"] for r in rs]; y = [r[f"{lab}|rel"] for r in rs]
            e = [[r[f"{lab}|rel"] - r[f"{lab}|lo"] for r in rs], [r[f"{lab}|hi"] - r[f"{lab}|rel"] for r in rs]]
            a.errorbar(x, y, yerr=e, marker="o", ms=3, capsize=2, color=col, label=f"{m}, {pn}")
        a.axhline(0, color="k", lw=0.8); a.set_xscale("log"); a.set_xlabel("atoms")
        from matplotlib.ticker import NullFormatter
        a.xaxis.set_minor_formatter(NullFormatter())
        a.set_ylabel(f"Δ charged loss (%), {title}"); a.legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "fig_v6_scaling.pdf")); fig.savefig(os.path.join(M6, "fig_v6_scaling.png"), dpi=130)
    json.dump(N, open(os.path.join(GEN, "numbers_v6.json"), "w"), indent=1, sort_keys=True)
    print("wrote tables, figure, numbers_v6.json")


if __name__ == "__main__":
    main()
