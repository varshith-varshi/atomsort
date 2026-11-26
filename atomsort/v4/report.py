"""
v4 acceptance report: wraps the frozen eval/v2_report + eval/report statistics
(paired bootstrap CIs, exact McNemar / Wilcoxon, Holm) without modifying them.

    python -m atomsort.v4.report --raw results/v4_large_heldout_raw.csv [--extra v1_raw.csv]

Writes two reports:
  *_charged.md : PRIMARY - 'exp_losses' replaced by the planning-charged loss
                 exp_losses_plan = exp_losses + atoms*(1-exp(-t_plan/tau))
  *_plain.md   : the v1-v3 definition (planning time not charged)
Everything named v4-*, v3*, v2*, lr1* is OURS (never a reference).
"""
from __future__ import annotations
import argparse
import os

from ..eval import v2_report as V
from ..eval import report as R
from ..eval.table import read_csv


def is_ours(name):
    return name.startswith("v4") or V.is_ours.__wrapped__(name) if hasattr(V.is_ours, "__wrapped__") else \
        (name.startswith("v4") or name in R.OURS or name.startswith(("v2", "v3", "lr1")))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--extra", default=None)
    ap.add_argument("--methods", default="v4-rt,v4-any10")
    a = ap.parse_args(argv)
    rows = read_csv(a.raw)
    if a.extra and os.path.exists(a.extra):
        have = {(r["model"], r["N"], r["p"], r["seed"], r["planner"]) for r in rows}
        rows += [r for r in read_csv(a.extra) if (r["model"], r["N"], r["p"], r["seed"], r["planner"]) not in have]
    V.is_ours = lambda n: n.startswith(("v4", "v2", "v3", "lr1")) or n in R._OURS0
    base = os.path.join(os.path.dirname(a.raw), "v4_acceptance_" + os.path.basename(a.raw).replace("_raw.csv", ""))
    for tag in ("charged", "plain"):
        rr = []
        for r in rows:
            r = dict(r)
            if tag == "charged":
                if r.get("exp_losses_plan") in (None, ""):
                    continue                              # v1 rows without a planning charge cannot compete here
                r["exp_losses"] = r["exp_losses_plan"]
            rr.append(r)
        R.OURS = {n for n in {r["planner"] for r in rr} if V.is_ours(n)}
        md = [f"# v4 acceptance report ({tag})\n",
              ("**exp_losses below = planning-charged expected loss** (primary v4 metric).\n" if tag == "charged"
               else "exp_losses = v1 definition (planning time NOT charged).\n"),
              "Planners marked * are ours (v4-*, v3*, v2*, lr1*); every other planner is a reference. "
              "Planning times were measured under heavy machine load (see RESULTS.md, idle pass).\n",
              "## Means per configuration\n", V.summary_table(rr, None), ""]
        for m in a.methods.split(","):
            acc = R.acceptance(rr, m)
            if acc:
                md.append(R.to_markdown(acc, m).replace("# Acceptance report", "## Acceptance report"))
        with open(f"{base}_{tag}.md", "w") as f:
            f.write("\n".join(md))
        print("wrote", f"{base}_{tag}.md")


if __name__ == "__main__":
    import atomsort.eval.report as _R
    _R._OURS0 = set(_R.OURS)
    main()
