"""Render results/m6/V6_BENCHMARK.md (+ figures, v6_numbers.json) from results/m6/v6_report_data.pkl."""
from __future__ import annotations
import json, math, os
from collections import Counter
import numpy as np


def _fmt(r, lab):
    return f"{r[f'{lab}|rel']:+.1f} [{r[f'{lab}|lo']:+.1f}, {r[f'{lab}|hi']:+.1f}]"


def _fit(x, y):
    x, y = np.log(np.asarray(x, float)), np.log(np.asarray(y, float))
    A = np.vstack([x, np.ones_like(x)]).T
    c, *_ = np.linalg.lstsq(A, y, rcond=None)
    s2 = float(((y - A @ c) ** 2).sum()) / max(1, len(x) - 2)
    return float(c[0]), float(math.sqrt(s2 * np.linalg.inv(A.T @ A)[0, 0]))


def render(D, OUT, NUM, tag=""):
    H, Hn, picks, S, G, A = D["H"], D["Hn"], D["picks"], D["S"], D["G"], D["A"]
    CL = None
    clp = os.path.join(OUT, f"v6_closedloop{tag}.md")
    if os.path.exists(clp):
        CL = open(clp).read()
    L = [("# AtomSort v6 — TEST SET 1 (round-1 selector; the run that revealed the selector issue)" if tag else
          "# AtomSort v6 — final benchmark on TEST SET 2 (1k–20k atoms)"), "",
         "Scope: arrays of ~1,000 to ~20,000 atoms, the frontier of current experiments; design choices were optimised for "
         "10k–20k. All numbers below come from the TEST seeds (`experiments/seedsets.json` → `" + ("v6_test" if tag else "v6_test2") + "`, registered before "
         "the run and not looked at during development). v6 was developed and tuned only on the DEV sets (the former "
         "held-out sets and a 10k–20k frontier dev set); v5 is the frozen baseline (git tag `v5-baseline-psca`).", "",
         "Metric: charged loss E_ch = expected atoms lost while sorting + atoms lost to vacuum while planning (τ = 30 s), "
         "with idle-machine planning times. Δ = v6 relative to the planner named (negative: v6 loses fewer atoms), paired "
         "bootstrap 95% CI. W/T/L = CI below 0 / spanning 0 / above 0. Where v6 picks the same plan as v5, the two differ only "
         "by v6's selector overhead (microseconds; |Δ| < 0.01 %), which the paired CI still resolves as a 'loss'; the summary "
         "therefore also gives counts with |Δ| < 0.1 % treated as a tie. Simulation only.", "",
         "What v6 is: v5 plus a new line planner (LP: row phase that sends atoms preferentially to rows with target holes, "
         "collapsed to one order-preserving move per line; minimal-movers column map; compiled executor that merges "
         "nested lines; optional orientation choice) and a retuned selector that picks among OUR planners only (v5 core, "
         "lr1, LP2, LP3, LP4). Tetris and psca-multi are never chosen by v6.", ""]
    # ---- summary numbers
    G192 = [r for r in H if not r["named"]]
    def cnt(rows, lab, m):
        return Counter(r[f"{lab}|wtl"] for r in rows if r["model"] == m)
    L += ["## Summary", ""]
    for m in "UP":
        for lab, nm in (("v5", "v5"), ("psca", "psca-multi"), ("bestref", "best reference incl. psca-multi")):
            c = cnt(G192, lab, m)
            NUM[f"sweep|{lab}|{m}"] = [c["win"], c["tie"], c["loss"]]
        cu = cnt(G192, "v5", m); cp = cnt(G192, "psca", m); cb = cnt(G192, "bestref", m)
        pe = Counter(("tie" if abs(r["v5|rel"]) < 0.1 else r["v5|wtl"]) for r in G192 if r["model"] == m)
        NUM[f"sweep|v5|{m}|pe"] = [pe["win"], pe["tie"], pe["loss"]]
        L.append(f"- **{m} model, 1k atoms, timing sweep (192 settings × 3 loadings):** v6 vs v5 W/T/L "
                 f"{cu['win']}/{cu['tie']}/{cu['loss']} (counting |Δ| < 0.1 % as a tie: {pe['win']}/{pe['tie']}/{pe['loss']}); vs psca-multi {cp['win']}/{cp['tie']}/{cp['loss']}; vs the best "
                 f"reference in each cell (incl. psca-multi) {cb['win']}/{cb['tie']}/{cb['loss']}.")
    big = [r for r in S if r["N"] >= 141]
    if not S:
        L.append("- **1k–20k scaling set: not evaluated for test set 1** (its idle timing was stopped because it overlapped "
                 "the test-set-2 planning jobs, so the timings were not idle; the headline scaling results are from test set 2).")
    for m in "UP" if S else ():
        rs = [r for r in big if r["model"] == m]
        for lab in ("v5", "psca", "bestref"):
            c = Counter(r[f"{lab}|wtl"] for r in rs)
            NUM[f"frontier|{lab}|{m}"] = [c["win"], c["tie"], c["loss"]]
        cv, cp_ = Counter(r["v5|wtl"] for r in rs), Counter(r["psca|wtl"] for r in rs)
        pv = Counter(("tie" if abs(r["v5|rel"]) < 0.1 else r["v5|wtl"]) for r in rs)
        NUM[f"frontier|v5|{m}|pe"] = [pv["win"], pv["tie"], pv["loss"]]
        L.append(f"- **{m} model, 10k–20k atoms (4 timings × 3 sizes × 3 loadings = {len(rs)} cells):** v6 vs v5 "
                 f"{cv['win']}/{cv['tie']}/{cv['loss']} (|Δ| < 0.1 % as tie: {pv['win']}/{pv['tie']}/{pv['loss']}), Δ {min(r['v5|rel'] for r in rs):+.1f} … {max(r['v5|rel'] for r in rs):+.1f} %; "
                 f"vs psca-multi {cp_['win']}/{cp_['tie']}/{cp_['loss']}, Δ {min(r['psca|rel'] for r in rs):+.1f} … "
                 f"{max(r['psca|rel'] for r in rs):+.1f} %.")
    sp = [r for r in S if "speedup_med" in r and r["timing"] == "spec" and r["p"] == 0.5]
    if sp:
        L.append("- **Planning speed (same machine, same arrays, end-to-end, idle medians, spec timing, p = 0.5):** " +
                 "; ".join(f"{r['model']} {r['atoms']:.0f} atoms: v5 {r['e2e_v5_ms']:.1f} ms → v6 {r['e2e_v6_ms']:.1f} ms "
                           f"(×{r['speedup_med']:.1f})" for r in sorted(sp, key=lambda r: (r['model'], r['N']))) + ".")
    L.append("")
    # ---- held-out named
    L += ["## 1. ~1,000 atoms (N = 46), named hardware timings", "",
          "| timing | model | p | E_ch v6 | v5 | psca-multi | best of the 17 (which) | Δ vs v5 | Δ vs psca-multi | Δ vs best of the 17 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(Hn, key=lambda r: (r["profile"], r["model"], r["p"])):
        if r["profile"] not in ("spec", "darmstadt", "barredo"):
            continue
        L.append(f"| {r['profile']} | {r['model']} | {r['p']} | {r['E|v6']:.2f} | {r['E|v5']:.2f} | {r['E|psca-multi']:.2f} | "
                 f"{r['E|best17']:.2f} ({r['best17']}) | {_fmt(r, 'v5')} | {_fmt(r, 'psca')} | {_fmt(r, 'best17')} |")
        for lab in ("v5", "psca", "best17"):
            NUM[f"named|{r['profile']}|{r['model']}|{r['p']}|{lab}"] = r[f"{lab}|rel"]
    L += ["", "v6's choices on these arrays (share of array × named timing): " + "; ".join(
        f"{m} {pn}: " + ", ".join(f"{k} {v}" for (mm, pp, k), v in sorted(picks.items()) if mm == m and pp == pn)
        for m in "UP" for pn in ("spec", "darmstadt", "barredo")) + ".", ""]
    # ---- scaling
    L += ["## 2. 1k–20k atoms (N = 46 … 200), four named timings", "",
          "| timing | model | N | atoms | E_ch v6 | v5 | psca-multi | Δ vs v5 | Δ vs psca-multi | Δ vs best ref | v6 picks |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in S:
        if r["p"] != 0.55:
            continue
        L.append(f"| {r['timing']} | {r['model']} | {r['N']} | {r['atoms']:.0f} | {r['E|v6']:.1f} | {r['E|v5']:.1f} | "
                 f"{r['E|psca-multi']:.1f} | {_fmt(r, 'v5')} | {_fmt(r, 'psca')} | {_fmt(r, 'bestref')} | "
                 + ", ".join(f"{k} {v}" for k, v in r["v6_choice"].items()) + " |")
    L += ["", "Rows: loading 0.55; all three loadings are in `results/m6/v6_scaling_grid.csv`.", "",
          "## 3. Planning speed, time to first move, sorting", "",
          "End-to-end planning time of plan_v5 and plan_v6 on the same arrays (idle machine, 1 process, median of 3 per array, "
          "then median over arrays), spec timing; speedup = median of per-array ratios with a bootstrap 95% CI. "
          "`LP3 flat` = v6's line planner returning flat move buffers (the AOD schedule) without Python Move objects. "
          "Time to first move = the global row assignment (after it, the first line's moves are known; v5 has no "
          "pipelining, its first move is known only when its plan is done).", "",
          "| model | N | atoms | v5 ms | v6 ms | speedup [95% CI] | LP3 flat ms | v6 time to first move (ms) | moves v5 / v6 / psca | pick-ups v5 / v6 / psca | sort ms v5 / v6 / psca |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted([r for r in S if r["timing"] == "spec" and r["p"] == 0.5], key=lambda r: (r["model"], r["N"])):
        if "speedup_med" not in r:
            continue
        L.append(f"| {r['model']} | {r['N']} | {r['atoms']:.0f} | {r['e2e_v5_ms']:.1f} | {r['e2e_v6_ms']:.1f} | "
                 f"×{r['speedup_med']:.1f} [{r['speedup_lo']:.1f}, {r['speedup_hi']:.1f}] | {r['lp3flat_ms']:.2f} | {r['ttfm_ms']:.2f} | "
                 f"{r['moves|v5']:.0f} / {r['moves|v6']:.0f} / {r['moves|psca-multi']:.0f} | "
                 f"{r['pick|v5']:.0f} / {r['pick|v6']:.0f} / {r['pick|psca-multi']:.0f} | "
                 f"{r['sort|v5']:.1f} / {r['sort|v6']:.1f} / {r['sort|psca-multi']:.1f} |")
        NUM[f"speed|{r['model']}|{r['N']}"] = [r["e2e_v5_ms"], r["e2e_v6_ms"], r["speedup_med"]]
    # fits
    L += ["", "Scaling fits over 1k–20k atoms (spec timing, p = 0.5; log-log vs atoms):", "",
          "| model | v5 planning | v6 planning | v6 sort time | v6 moves | psca-multi sort time |", "|---|---|---|---|---|---|"]
    for m in "UP":
        rs = sorted([r for r in S if r["timing"] == "spec" and r["p"] == 0.5 and r["model"] == m and "speedup_med" in r], key=lambda r: r["N"])
        if len(rs) < 3:
            continue
        x = [r["atoms"] for r in rs]
        f5, f6 = _fit(x, [r["e2e_v5_ms"] for r in rs]), _fit(x, [r["e2e_v6_ms"] for r in rs])
        fs, fm, fp = _fit(x, [r["sort|v6"] for r in rs]), _fit(x, [r["moves|v6"] for r in rs]), _fit(x, [r["sort|psca-multi"] for r in rs])
        L.append(f"| {m} | N^{f5[0]:.2f} ± {f5[1]:.2f} | N^{f6[0]:.2f} ± {f6[1]:.2f} | N^{fs[0]:.2f} ± {fs[1]:.2f} | "
                 f"N^{fm[0]:.2f} ± {fm[1]:.2f} | N^{fp[0]:.2f} ± {fp[1]:.2f} |")
    # ---- targets
    L += ["", "## 4. Non-rectangular targets (N = 46, p = 0.55, 30 test arrays per shape)", "",
          "| timing | model | shape | E_ch v6 | v5 | psca-multi | Δ vs v5 | Δ vs psca-multi |", "|---|---|---|---|---|---|---|---|"]
    for r in G:
        L.append(f"| {r['timing']} | {r['model']} | {r['shape']} | {r['E|v6']:.1f} | {r.get('E|v5', float('nan')):.1f} | "
                 f"{r['E|psca-multi']:.1f} | {_fmt(r, 'v5') if 'v5|rel' in r else '—'} | {_fmt(r, 'psca')} |")
    # ---- ablation
    L += ["", "## 5. Ablation (test set): what each change of the line planner contributes", "",
          "Mean charged loss (atoms) of each line-planner variant alone (no selector). psca-multi = lean PSCA; "
          "lp-pscaexec = + row order by target holes + minimal-movers column map (PSCA's own execution); lp2-rm0 / "
          "lp2-w0 = lp2 without the row order / without the column map; lp2 = + rows collapsed to one move per line + "
          "shared engine; lp3-exact / lp3 = compiled fast executor without / with nested-line merging; lp4 = lp3 + "
          "orientation choice.", "",
          "| set | timing | model | atoms | psca-multi | lp-pscaexec | lp2-rm0 | lp2-w0 | lp2 | lp3-exact | lp3 | lp4 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in A:
        L.append(f"| {r['set']} | {r['timing']} | {r['model']} | {r['atoms']:.0f} | " + " | ".join(
            f"{r[n]:.2f}" for n in ("psca-multi", "lp-pscaexec", "lp2-rm0", "lp2-w0", "lp2", "lp3-exact", "lp3", "lp4")) + " |")
    if CL:
        L += ["", CL]
    # ---- where v6 loses
    losses = [r for r in G192 if r["bestref|wtl"] == "loss"] + [r for r in S if r["bestref|wtl"] == "loss"]
    L += ["", "## 6. Where v6 still loses", ""]
    if not losses:
        L.append("v6 is not beaten by any reference in any test cell (sweep at 1k atoms, scaling 1k–20k).")
    else:
        c = Counter((r["model"], r.get("timing", r.get("profile")), r.get("N", 46)) for r in losses)
        L.append(f"v6 loses to the best reference (with CI above 0) in {len(losses)} cells: " +
                 "; ".join(f"{m} {t} N={N}: {n}" for (m, t, N), n in sorted(c.items())) + ".")
    tl = [r for r in G if r["psca|wtl"] == "loss"]
    if tl:
        L.append("Non-rectangular targets where psca-multi is better: " + "; ".join(
            f"{r['model']} {r['timing']} {r['shape']} ({r['psca|rel']:+.1f} %)" for r in tl) + ".")
    open(os.path.join(OUT, f"V6_BENCHMARK{tag}.md"), "w").write("\n".join(L) + "\n")
    json.dump(NUM, open(os.path.join(OUT, f"v6_numbers{tag}.json"), "w"), indent=0, sort_keys=True)
    print("\n".join(L[:40]))
