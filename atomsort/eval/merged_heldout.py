"""
Merged held-out comparison (paper, Phase A2): v4 planners vs EVERY reference
of the v1 held-out run (endres, tetris, tetris-repair, shuttle, hungarian,
parhungarian, all atommovr algorithms) on identical instances
(N = 46, p in {0.5, 0.55, 0.6}, U and P, seeds 100000-100199).

    python -m atomsort.eval.merged_heldout

Inputs (both frozen outputs, nothing is re-run):
  results/v4_large_heldout_raw.csv   (v3/v4 harness: tetris, tetris-rr3, lr1, v3b, v4-rt, v4-any10)
  results/large_heldout_raw.csv      (v1 harness: all v1 baselines + atommovr)

Harness consistency (checked here and asserted): for planners present in both
files (tetris, lr1) exp_losses and sort_time_ms are bit-identical per instance.
The v1 rows get the same planning charge as the v3/v4 harness,
    exp_losses_plan = exp_losses + atoms * (1 - exp(-plan_time_ms / tau)),
from their own recorded plan_time_ms (also measured under load, no warm-up).
Fill success (success_fb) is NOT comparable across the two harnesses (the v3
harness also charges planning time inside feedback rounds and uses another
RNG stream), so v1-only rows have success_fb blanked in the merged statistics.

Outputs:
  results/merged_heldout_charged.md / _plain.md  (frozen eval/report statistics)
  results/merged_heldout_pairs.csv / .md         (v4-rt vs each reference, paired bootstrap CIs)
"""
from __future__ import annotations
import math
import os
from collections import defaultdict
import numpy as np

from . import report as R
from . import v2_report as V
from .table import read_csv, write_csv

HERE = os.path.join(os.path.dirname(__file__), "..", "..", "results")
TAU = 30.0
OURS_PREFIX = ("v4", "v3", "v2", "lr1")


def is_ours(n):
    return n.startswith(OURS_PREFIX) or n == "hung-batch"


def load():
    v4 = read_csv(os.path.join(HERE, "v4_large_heldout_raw.csv"))
    v1 = read_csv(os.path.join(HERE, "large_heldout_raw.csv"))
    key = lambda r: (r["model"], r["N"], r["p"], r["seed"], r["planner"])
    d4 = {key(r): r for r in v4}
    nchk = 0
    for r in v1:
        q = d4.get(key(r))
        if q is not None:
            assert float(r["exp_losses"]) == float(q["exp_losses"]), key(r)
            assert float(r["sort_time_ms"]) == float(q["sort_time_ms"]), key(r)
            nchk += 1
    extra = []
    for r in v1:
        if key(r) in d4:
            continue
        r = dict(r)
        r["exp_losses_plan"] = float(r["exp_losses"]) + float(r["atoms"]) * (1 - math.exp(-float(r["plan_time_ms"]) * 1e-3 / TAU))
        r["success_fb_v1harness"] = r.get("success_fb", "")
        r["success_fb"] = ""
        extra.append(r)
    return v4, extra, nchk


def pairs(rows, ours="v4-rt"):
    g = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        g[(r["model"], r["p"])][r["planner"]][r["seed"]] = r
    out = []
    for (m, p), per in sorted(g.items()):
        seeds = sorted(per[ours])
        for ref in sorted(per):
            if ref == ours:
                continue
            if any(s not in per[ref] for s in seeds):
                continue
            rec = dict(model=m, p=p, ours=ours, ref=ref, ref_is_ours=is_ours(ref), n=len(seeds))
            for met in ("exp_losses_plan", "exp_losses", "sort_time_ms", "n_atom_moves", "plan_time_ms"):
                a = np.array([float(per[ours][s][met]) for s in seeds])
                b = np.array([float(per[ref][s][met]) for s in seeds])
                est, lo, hi = R._boot_rel(a, b)
                rec[f"{met}_ours"] = float(a.mean()); rec[f"{met}_ref"] = float(b.mean())
                rec[f"{met}_rel"] = est; rec[f"{met}_lo"] = lo; rec[f"{met}_hi"] = hi
            out.append(rec)
    return out


def pairs_md(pr):
    L = ["# v4-rt vs every reference on the held-out large set (N = 46, 200 seeds per cell)\n",
         "Relative difference (v4-rt − ref)/ref of the mean, paired bootstrap 95% CI (2000 resamples, "
         "eval/report._boot_rel). Negative = v4-rt lower. `charged` = planning-charged expected loss "
         "(τ = 30 s); `plain` = expected loss without the charge. Planning times of the references are "
         "those of their reference implementations (atommovr: the library's Python code + our adapter), "
         "measured under load; the plain column is implementation-independent.\n"]
    for m in ("U", "P"):
        for p in sorted({r["p"] for r in pr}):
            L.append(f"\n## {m} model, p = {p}\n")
            L.append("| reference | charged loss ref | Δ charged [95% CI] | plain loss ref | Δ plain [95% CI] | sort time ref [ms] | Δ sort time [95% CI] | plan ref [ms] |")
            L.append("|---|---|---|---|---|---|---|---|")
            rs = [r for r in pr if r["model"] == m and r["p"] == p]
            if not rs:
                continue
            r0 = rs[0]
            L.append(f"| **v4-rt (ours)** | {r0['exp_losses_plan_ours']:.2f} | – | {r0['exp_losses_ours']:.2f} | – | "
                     f"{r0['sort_time_ms_ours']:.1f} | – | {r0['plan_time_ms_ours']:.1f} |")
            for r in sorted(rs, key=lambda r: r["exp_losses_plan_ref"]):
                f = lambda k: f"{r[k + '_rel']:+.1%} [{r[k + '_lo']:+.1%}, {r[k + '_hi']:+.1%}]"
                L.append(f"| {r['ref']}{' (ours)' if r['ref_is_ours'] else ''} | {r['exp_losses_plan_ref']:.2f} | {f('exp_losses_plan')} | "
                         f"{r['exp_losses_ref']:.2f} | {f('exp_losses')} | {r['sort_time_ms_ref']:.1f} | {f('sort_time_ms')} | "
                         f"{r['plan_time_ms_ref']:.1f} |")
    return "\n".join(L) + "\n"


def main():
    v4, extra, nchk = load()
    rows = v4 + extra
    print(f"harness check: {nchk} shared (instance, planner) rows bit-identical in exp_losses and sort_time_ms")
    V.is_ours = is_ours
    # success_fb is not comparable across harnesses -> the merged report covers time, loss, planning
    # time only (fill success: same-harness report results/v4_acceptance_v4_large_heldout_*.md).
    # With this list, the frozen 'target_vs_atommovr_all' line means: time, loss AND planning time.
    R.METRICS = [("sort_time_ms", "lower"), ("exp_losses", "lower"), ("plan_time_ms", "lower")]
    for tag in ("charged", "plain"):
        rr = []
        for r in rows:
            r = dict(r)
            if tag == "charged":
                r["exp_losses"] = r["exp_losses_plan"]
            rr.append(r)
        R.OURS = {n for n in {r["planner"] for r in rr} if is_ours(n)}
        md = [f"# Merged held-out acceptance report ({tag})\n",
              "Inputs: results/v4_large_heldout_raw.csv + results/large_heldout_raw.csv (v1 references incl. atommovr). "
              + ("**exp_losses = planning-charged expected loss.** " if tag == "charged" else "exp_losses = plain (no planning charge). ")
              + "Fill success of v1-harness rows is blanked (not comparable across harnesses), so the success "
                "metric is omitted from the acceptance blocks below (see results/v4_acceptance_v4_large_heldout_*.md for "
                "same-harness fill success). In the blocks, '≥ atommovr best on time, loss and success' means "
                "time, loss and PLANNING TIME here. Planners marked * are ours.\n",
              "## Means per configuration\n", V.summary_table(rr, None), ""]
        for m in ("v4-rt", "v4-any10"):
            acc = R.acceptance(rr, m)
            md.append(R.to_markdown(acc, m).replace("# Acceptance report", "## Acceptance report"))
        with open(os.path.join(HERE, f"merged_heldout_{tag}.md"), "w") as f:
            f.write("\n".join(md))
        print("wrote", f"merged_heldout_{tag}.md")
    pr = pairs(rows)
    write_csv(os.path.join(HERE, "merged_heldout_pairs.csv"), pr)
    with open(os.path.join(HERE, "merged_heldout_pairs.md"), "w") as f:
        f.write(pairs_md(pr))
    print("wrote merged_heldout_pairs.{csv,md}")


if __name__ == "__main__":
    main()
