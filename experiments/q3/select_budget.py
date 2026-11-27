"""
Q3: choose BDB's batch budget B on the DEV set only. Rule (fixed before running): among B in {1, 2, 3}, take the one
with the largest mean cycle-time saving vs BATCH2D across the dev configurations, subject to its logical error NOT
being significantly worse than BATCH2D in ANY configuration (one-sided exact McNemar on paired shots, p < 0.05).

  python -m experiments.q3.select_budget     -> results/q3/budget_selection.md (+ prints the chosen B)
"""
from __future__ import annotations
import glob, json, os
import numpy as np
from scipy.stats import binomtest
from experiments.q3.report import bits

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "q3")


def main():
    rows = []
    for f in sorted(glob.glob(os.path.join(OUT, "dev_*_d*.json"))):
        rows += json.load(open(f))
    cfgs = sorted({(r["profile"], r["d"]) for r in rows})
    L = ["# BDB budget selection (DEV seeds only)", "",
         "| config | B | ΔT vs BATCH2D | fails B / BATCH2D | one-sided McNemar p (B worse) |", "|---|---|---|---|---|"]
    ok, save = {}, {}
    for B in (1, 2, 3):
        ok[B], save[B] = True, []
        for c in cfgs:
            rs = {r["policy"]: r for r in rows if (r["profile"], r["d"]) == c}
            a, b = rs[f"BDB-distance-B{B}"], rs["BATCH2D"]
            fa, fb = bits(a), bits(b)
            n10 = int((fa & ~fb).sum()); n01 = int((~fa & fb).sum())
            p = binomtest(n10, n10 + n01, 0.5, alternative="greater").pvalue if n10 + n01 else 1.0
            dT = (a["T_ms"] - b["T_ms"]) / b["T_ms"]
            save[B].append(-dT)
            if p < 0.05:
                ok[B] = False
            L.append(f"| {c[0]} d={c[1]} | {B} | {100 * dT:+.2f}% | {a['fails']} / {b['fails']} | {p:.3f} |")
    passing = [B for B in (1, 2, 3) if ok[B]]
    choice = max(passing, key=lambda B: np.mean(save[B])) if passing else None
    L += ["", "Passing budgets: " + ", ".join(f"B={B} (mean saving {100 * np.mean(save[B]):.2f}%)" for B in passing),
          f"**Chosen: B = {choice}**" if choice else "**No budget passes: use BATCH2D (no deferral).**"]
    open(os.path.join(OUT, "budget_selection.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
