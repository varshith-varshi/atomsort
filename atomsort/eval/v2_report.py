"""
v2 acceptance report (wraps v1 eval/report.py without modifying it).

    python -m atomsort.eval.v2_report --raw results/v2_dev_raw.csv [--extra results/large_heldout_raw.csv]
        [--methods v2o-relay-b,v2o-port,v2x-relay]

Everything named lr1*, v2* or v3* counts as OURS (never a reference).  With --extra,
v1 rows (same instances / seeds, e.g. the v1 held-out acceptance set including
atommovr) are merged so that every reference of v1 competes too.
"""
from __future__ import annotations
import argparse
import os
import numpy as np

from . import report as R
from .table import read_csv, write_csv


def is_ours(name):
    return name in R.OURS or name.startswith("v2") or name.startswith("v3") or name.startswith("lr1")


def summary_table(rows, methods):
    from collections import defaultdict
    g = defaultdict(list)
    for r in rows:
        g[(r["model"], r["p"], r["planner"])].append(r)
    keys = sorted({(m, p) for (m, p, _) in g})
    names = sorted({n for (_, _, n) in g}, key=lambda n: (not is_ours(n), n))
    L = ["| model | p | planner | n | sort time [ms] | exp. atoms lost | pick-ups | fill ≤3 rounds | plan [ms] |",
         "|---|---|---|---|---|---|---|---|---|"]
    for (m, p) in keys:
        for n in names:
            rs = g.get((m, p, n))
            if not rs:
                continue
            f = lambda k: np.mean([float(r[k]) for r in rs if r.get(k) not in ("", None)])
            L.append(f"| {m} | {p} | {n}{' *' if is_ours(n) else ''} | {len(rs)} | {f('sort_time_ms'):.1f} | "
                     f"{f('exp_losses'):.2f} | {f('n_atom_moves'):.0f} | {f('success_fb'):.3f} | {f('plan_time_ms'):.1f} |")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--extra", default=None, help="v1 raw CSV with the same instances (merged as references)")
    ap.add_argument("--methods", default="v2o-relay-b,v2o-port,v2x-relay,v2x-port,v2o-lr1r")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = read_csv(a.raw)
    if a.extra and os.path.exists(a.extra):
        have = {(r["model"], r["N"], r["p"], r["seed"], r["planner"]) for r in rows}
        extra = [r for r in read_csv(a.extra) if (r["model"], r["N"], r["p"], r["seed"], r["planner"]) not in have]
        rows = rows + extra
    R.OURS = {n for n in {r["planner"] for r in rows} if is_ours(n)}
    md = ["# v2 acceptance report\n", "Planners marked * are ours (v1 lr1* and all v2*); every other planner is a reference.\n",
          "## Means per configuration\n", summary_table(rows, None), ""]
    for m in a.methods.split(","):
        acc = R.acceptance(rows, m)
        if acc:
            md.append(R.to_markdown(acc, m).replace("# Acceptance report", "## Acceptance report"))
    text = "\n".join(md)
    out = a.out or os.path.join(os.path.dirname(a.raw), "v2_acceptance_" + os.path.basename(a.raw).replace("_raw.csv", ".md"))
    with open(out, "w") as f:
        f.write(text)
    print(text[:6000])
    print("... wrote", out)


if __name__ == "__main__":
    main()
