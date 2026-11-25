"""
Generate the markdown tables used in RESULTS.md directly from the CSV outputs
(so the document can be regenerated and checked against the data):

    python -m atomsort.eval.tables   ->  results/tables.md
"""
from __future__ import annotations
import math
import os
from collections import defaultdict
import numpy as np

from .table import read_csv

RES = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "results"))
ORDER = ["lr1", "lr1-loss", "lr1-contig", "lr1-portfolio3", "lr1-single", "lr1-norepair", "hung-batch",
         "tetris", "tetris-repair", "endres", "shuttle", "hungarian", "parhungarian",
         "amv-Hungarian", "amv-Hungarian+m", "amv-ParallelHungarian", "amv-ParallelHungarian+m",
         "amv-ParallelLBAP", "amv-ParallelLBAP+m", "amv-BalanceAndCompact", "amv-BalanceAndCompact+m",
         "amv-BCv2", "amv-BCv2+m", "amv-GeneralizedBalance", "amv-GeneralizedBalance+m"]


def _load(name):
    p = os.path.join(RES, name)
    return read_csv(p) if os.path.exists(p) else []


def _ms(vals, fmt="{:.3g}"):
    v = np.asarray([x for x in vals if isinstance(x, (int, float)) and not (isinstance(x, float) and math.isnan(x))], float)
    if v.size == 0:
        return "–"
    if v.size == 1:
        return fmt.format(v[0])
    return f"{fmt.format(v.mean())} ± {fmt.format(v.std(ddof=1) / math.sqrt(v.size))}"


def group(raw, keys):
    g = defaultdict(list)
    for r in raw:
        g[tuple(r[k] for k in keys)].append(r)
    return g


COLS = [("sort_time_ms", "sort time [ms]"), ("n_steps", "AOD moves"), ("n_atom_moves", "pick-ups"),
        ("exp_losses", "exp. atoms lost"), ("p_success_1round", "P(1 round)"), ("success_fb", "fill ≤3 rounds"),
        ("plan_time_ms", "plan [ms] (round 1)"), ("plan_time_later_max_ms", "plan [ms] (later rounds, max)"),
        ("gap_time", "time / LB"), ("gap_dist", "travel / EMD"), ("gap_hand", "target pick-ups / holes")]


def _derive(r):
    r = dict(r)
    r["gap_time"] = r["sort_time_ms"] / r["time_lb_ms"] if r.get("time_lb_ms") else float("nan")
    emd = r.get("emd")
    r["gap_dist"] = r["atom_distance"] / emd if isinstance(emd, float) and emd and not math.isnan(emd) else float("nan")
    r["gap_hand"] = r["target_handoffs"] / r["holes"] if r.get("holes") else float("nan")
    return r


def planner_table(raw, title, filt):
    rows = [_derive(r) for r in raw if filt(r)]
    if not rows:
        return ""
    by = group(rows, ["planner"])
    n_inst = max(len(v) for v in by.values())
    L = [f"#### {title}  (mean ± s.e.m. over seeds; n = {n_inst} unless marked)\n",
         "| planner | " + " | ".join(c[1] for c in COLS) + " |",
         "|---|" + "---|" * len(COLS)]
    for name in ORDER:
        if (name,) not in by:
            continue
        rs = by[(name,)]
        mark = "" if len(rs) == n_inst else f" (n={len(rs)})"
        fmt = lambda c: "{:.3f}" if c in ("success_fb",) else ("{:.2e}" if c == "p_success_1round" else "{:.3g}")
        L.append(f"| {name}{mark} | " + " | ".join(_ms([r.get(c) for r in rs], fmt(c)) for c, _ in COLS) + " |")
    return "\n".join(L) + "\n"


def main():
    out = ["# Generated tables (python -m atomsort.eval.tables)\n"]
    for fname, N, label in (("large_heldout_raw.csv", 46, "Acceptance set (200 seeds)"),
                            ("large70_heldout_raw.csv", 70, "Supplementary large set (50 seeds)")):
        large = _load(fname)
        for model in ("U", "P"):
            for p in (0.5, 0.55, 0.6):
                out.append(planner_table(large, f"{label} — {model} model, N={N}, p={p}, target 0.6·N",
                                         lambda r, m=model, q=p: r["model"] == m and abs(r["p"] - q) < 1e-9))
    main_ = _load("main_heldout_raw.csv")
    for model in ("U", "P"):
        for N in (10, 20, 30, 50):
            out.append(planner_table(main_, f"Main sweep — {model} model, N={N}, p=0.55, target 0.6·N",
                                     lambda r, m=model, n=N: r["model"] == m and r["N"] == n and abs(r["p"] - 0.55) < 1e-9
                                     and abs(r["ratio"] - 0.6) < 1e-9))
    tg = _load("targets_heldout_raw.csv")
    if tg:
        out.append("### Target-size sweep (N = 30): fill success ≤3 rounds / sort time [ms] / exp. atoms lost\n")
        for model in ("U", "P"):
            g = group([r for r in tg if r["model"] == model], ["p", "ratio", "planner"])
            ratios = sorted({k[1] for k in g})
            for p in sorted({k[0] for k in g}):
                out.append(f"\n**{model} model, p = {p}**\n")
                out.append("| planner | " + " | ".join(f"L = {r}·N" for r in ratios) + " |")
                out.append("|---|" + "---|" * len(ratios))
                for name in ORDER:
                    cells = []
                    for ra in ratios:
                        rs = g.get((p, ra, name))
                        if not rs:
                            cells.append("–"); continue
                        cells.append(f"{np.mean([r['success_fb'] for r in rs]):.2f} / "
                                     f"{np.mean([r['sort_time_ms'] for r in rs]):.3g} / "
                                     f"{np.mean([r['exp_losses'] for r in rs]):.3g}")
                    if any(c != "–" for c in cells):
                        out.append(f"| {name} | " + " | ".join(cells) + " |")
    ex = _load("exact_raw.csv")
    if ex:
        out.append("\n### Tiny grids vs exhaustive optimum (U model)\n")
        out.append("| N, L | planner | AOD moves | optimum moves | gap (moves) | time / optimum (exactly solved only) | n |")
        out.append("|---|---|---|---|---|---|---|")
        g = group(ex, ["N", "L", "planner"])
        for (N, L, name), rs in sorted(g.items()):
            tr = [r["time_ratio"] for r in rs if isinstance(r["time_ratio"], float) and not math.isnan(r["time_ratio"])]
            out.append(f"| {N}, {L} | {name} | {np.mean([r['moves'] for r in rs]):.2f} | "
                       f"{np.mean([r['opt_moves'] for r in rs]):.2f} | "
                       f"{np.nanmean([r['gap_moves'] for r in rs]):.2f} | "
                       f"{(np.mean(tr) if tr else float('nan')):.2f} (n={len(tr)}) | {len(rs)} |")
    sc = _load("scaling_heldout_raw.csv")
    if sc:
        out.append("\n### Planning-time scaling (p = 0.5, target 0.6·N, 4 processes on 16 cores)\n")
        g = group(sc, ["model", "planner", "N"])
        Ns = sorted({k[2] for k in g})
        for model in ("U", "P"):
            out.append(f"\n**{model} model** — median [max] planning time in ms; header = mean atom count\n")
            hdr = []
            for N in Ns:
                at = [r["atoms"] for k, v in g.items() if k[0] == model and k[2] == N for r in v]
                hdr.append(f"{int(np.mean(at))}")
            out.append("| planner | " + " | ".join(hdr) + " |")
            out.append("|---|" + "---|" * len(Ns))
            for name in ORDER:
                cells = []
                for N in Ns:
                    rs = g.get((model, name, N))
                    cells.append("–" if not rs else
                                 f"{np.median([r['plan_time_ms'] for r in rs]):.1f} [{np.max([r['plan_time_ms'] for r in rs]):.0f}]")
                if any(c != "–" for c in cells):
                    out.append(f"| {name} | " + " | ".join(cells) + " |")
    path = os.path.join(RES, "tables.md")
    with open(path, "w") as f:
        f.write("\n".join(x for x in out if x))
    print("wrote", path)


if __name__ == "__main__":
    main()
