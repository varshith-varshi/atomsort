"""
Acceptance report: checks the "definition of done" performance targets.

    python -m atomsort.eval.report [--raw results/large_heldout_raw.csv] [--method lr1]

For every (move model, N, p) group with >= 1000 atoms on average:
  * reference set = every planner that is not ours (our own variants and
    ablations are excluded), including every atommovr algorithm;
  * the best reference is chosen separately for each metric;
  * paired comparison (same seeds) with a bootstrap 95% CI of the
    relative difference.
Metrics: sort_time_ms (lower), exp_losses (lower), success_fb (higher),
plan_time_ms (lower).  Writes results/acceptance_<name>.md and .csv.
"""
from __future__ import annotations
import argparse
import os
from collections import defaultdict
import numpy as np

from .table import read_csv, write_csv

OURS = {"lr1", "lr1-loss", "lr1-contig", "lr1-min", "lr1-res", "lr1-single", "lr1-norepair", "hung-batch",
        "lr1-portfolio3"}
METRICS = [("sort_time_ms", "lower"), ("exp_losses", "lower"), ("success_fb", "higher"), ("plan_time_ms", "lower")]


def _boot_rel(a, b, n=2000, rng=None):
    """Paired bootstrap of (mean(a) - mean(b)) / mean(b); returns (est, lo, hi)."""
    rng = np.random.default_rng(rng or 0)
    a = np.asarray(a, float); b = np.asarray(b, float)
    mb = b.mean()
    if mb == 0:
        return (0.0, 0.0, 0.0) if a.mean() == 0 else (np.inf, np.inf, np.inf)
    est = (a.mean() - mb) / mb
    idx = rng.integers(0, a.size, (n, a.size))
    bs = (a[idx].mean(1) - b[idx].mean(1)) / np.maximum(b[idx].mean(1), 1e-300)
    return float(est), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def _pvalue(metric, mine, ref):
    """Paired two-sided test: exact McNemar (binomial on discordant pairs) for the
    binary success, Wilcoxon signed-rank for continuous metrics."""
    from scipy.stats import binomtest, wilcoxon
    mine = np.asarray(mine, float); ref = np.asarray(ref, float)
    if metric == "success_fb":
        n10 = int(((mine > 0.5) & (ref < 0.5)).sum()); n01 = int(((mine < 0.5) & (ref > 0.5)).sum())
        if n10 + n01 == 0:
            return 1.0
        return float(binomtest(n10, n10 + n01, 0.5).pvalue)
    d = mine - ref
    if np.allclose(d, 0):
        return 1.0
    return float(wilcoxon(mine, ref).pvalue)


def _boot_diff(a, b, n=2000, rng=0):
    """Paired bootstrap of mean(a) - mean(b) (absolute; used for proportions)."""
    r = np.random.default_rng(rng)
    a = np.asarray(a, float); b = np.asarray(b, float)
    idx = r.integers(0, a.size, (n, a.size))
    bs = a[idx].mean(1) - b[idx].mean(1)
    return float(a.mean() - b.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def _holm(pvals):
    order = np.argsort(pvals)
    m = len(pvals)
    adj = np.empty(m)
    running = 0.0
    for k, i in enumerate(order):
        running = max(running, min(1.0, (m - k) * pvals[i]))
        adj[i] = running
    return adj


def acceptance(raw, method="lr1", min_atoms=1000):
    groups = defaultdict(lambda: defaultdict(dict))
    for r in raw:
        groups[(r["model"], r["N"], r["p"], r["ratio"])][r["planner"]][r["seed"]] = r
    out = []
    for key, per in sorted(groups.items()):
        if method not in per:
            continue
        seeds = sorted(per[method])
        atoms = np.mean([per[method][s]["atoms"] for s in seeds])
        if atoms < min_atoms:
            continue
        rec = dict(model=key[0], N=key[1], p=key[2], ratio=key[3], atoms=round(float(atoms)), n_seeds=len(seeds))
        refs = [p for p in per if p not in OURS]
        rec["excluded_refs"] = ";".join(sorted(p for p in refs if len(per[p]) < len(seeds)))
        for metric, sense in METRICS:
            mine = np.array([float(per[method][s].get(metric, np.nan)) for s in seeds])
            best, bval = None, None
            for p in refs:
                common = [s for s in seeds if s in per[p] and per[p][s].get(metric) not in ("", None)]
                if len(common) < len(seeds):
                    continue                    # reference not run on all instances (too slow) -> listed separately
                v = np.mean([float(per[p][s][metric]) for s in common])
                if bval is None or (v < bval if sense == "lower" else v > bval):
                    best, bval = p, v
            rec[f"{metric}_ours"] = float(np.nanmean(mine))
            rec[f"{metric}_best_ref"] = best
            rec[f"{metric}_best_val"] = bval
            if best is not None:
                ref = np.array([float(per[best][s][metric]) for s in seeds])
                if metric == "success_fb":
                    est, lo, hi = _boot_diff(mine, ref)          # difference in proportions
                else:
                    est, lo, hi = _boot_rel(mine, ref)
                rec[f"{metric}_rel"] = est
                rec[f"{metric}_rel_lo"] = lo
                rec[f"{metric}_rel_hi"] = hi
                rec[f"{metric}_p"] = _pvalue(metric, mine, ref)
        # atommovr best per metric
        amv = [p for p in per if p.startswith("amv-") and len(per[p]) >= len(seeds)]
        for metric, sense in METRICS[:3]:
            vals = {p: np.mean([float(per[p][s][metric]) for s in seeds]) for p in amv}
            if vals:
                bp = min(vals, key=vals.get) if sense == "lower" else max(vals, key=vals.get)
                rec[f"{metric}_amv_best"] = bp
                rec[f"{metric}_amv_val"] = float(vals[bp])
        # combined target: time -15%  OR  (loss -15% at equal-or-better time vs the best-loss reference)
        t_ok = rec.get("sort_time_ms_rel_hi", 1) <= -0.15
        lref = rec.get("exp_losses_best_ref")
        loss_ok = False
        if lref is not None:
            tref = np.mean([float(per[lref][s]["sort_time_ms"]) for s in seeds])
            loss_ok = rec["exp_losses_rel_hi"] <= -0.15 and rec["sort_time_ms_ours"] <= tref
            rec["loss_ref_time"] = float(tref)
        rec["target_time_or_loss"] = bool(t_ok or loss_ok)
        rec["target_fill_point"] = bool(rec.get("success_fb_ours", 0) >= rec.get("success_fb_best_val", 0) - 1e-12)
        rec["target_plan_10ms"] = bool(rec.get("plan_time_ms_ours", 1e9) < 10.0)
        am = all(
            (rec.get(f"{m}_amv_val") is None) or
            (rec[f"{m}_ours"] <= rec[f"{m}_amv_val"] + 1e-12 if s == "lower" else rec[f"{m}_ours"] >= rec[f"{m}_amv_val"] - 1e-12)
            for m, s in METRICS[:3])
        rec["target_vs_atommovr_all"] = bool(am)
        out.append(rec)
    # Holm correction over every test in the report (groups x metrics)
    keys = [(i, m) for i, r in enumerate(out) for m, _ in METRICS if f"{m}_p" in r]
    if keys:
        adj = _holm(np.array([out[i][f"{m}_p"] for i, m in keys]))
        for (i, m), a in zip(keys, adj):
            out[i][f"{m}_p_holm"] = float(a)
    for r in out:
        worse = (r.get("success_fb_rel", 0) < 0) and (r.get("success_fb_p_holm", 1.0) < 0.05)
        r["target_fill"] = bool(r.get("target_fill_point", False) or not worse)
    return out


def to_markdown(rows, method):
    L = [f"# Acceptance report for `{method}` (groups with ≥1000 atoms)\n",
         "Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI "
         "(for fill success: difference in proportions). Negative = ours lower. p = paired test "
         "(exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests "
         "in this report. The best reference is the post-hoc best of ~20 reference methods on the "
         "same data, which biases comparisons *against* our method.\n"]
    for r in rows:
        L.append(f"## {r['model']} model, N={r['N']}, p={r['p']}, target {r['ratio']}·N  "
                 f"(~{r['atoms']} atoms, {r['n_seeds']} seeds)\n")
        L.append("| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |")
        L.append("|---|---|---|---|---|---|---|---|")
        for m, _ in METRICS:
            rel = r.get(f"{m}_rel")
            if rel is None:
                rel_s = "–"
            elif m == "success_fb":
                rel_s = f"{rel:+.3f} [{r[m + '_rel_lo']:+.3f}, {r[m + '_rel_hi']:+.3f}]"
            else:
                rel_s = f"{rel:+.1%} [{r[m + '_rel_lo']:+.1%}, {r[m + '_rel_hi']:+.1%}]"
            bv = r.get(f"{m}_best_val")
            av = r.get(f"{m}_amv_val")
            ph = r.get(f"{m}_p_holm")
            L.append(f"| {m} | {r[m + '_ours']:.4g} | {r.get(m + '_best_ref')} | "
                     f"{'' if bv is None else format(bv, '.4g')} | {rel_s} | "
                     f"{'–' if ph is None else format(ph, '.2g')} | {r.get(m + '_amv_best', '–')} | "
                     f"{'' if av is None else format(av, '.4g')} |")
        L.append("")
        L.append(f"* time −15% OR loss −15% at ≤ time of the best-loss reference: **{r['target_time_or_loss']}**")
        L.append(f"* fill success ≥ best reference (point estimate): **{r['target_fill_point']}**; "
                 f"not significantly worse (Holm p ≥ 0.05): **{r['target_fill']}**")
        if r.get("excluded_refs"):
            L.append(f"* references NOT run on all seeds here (too slow), excluded from 'best': {r['excluded_refs']}")
        L.append(f"* planning < 10 ms: **{r['target_plan_10ms']}**")
        L.append(f"* ≥ atommovr best on time, loss and success: **{r['target_vs_atommovr_all']}**\n")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    here = os.path.join(os.path.dirname(__file__), "..", "..", "results")
    ap.add_argument("--raw", default=os.path.join(here, "large_heldout_raw.csv"))
    ap.add_argument("--method", default="lr1")
    a = ap.parse_args(argv)
    rows = acceptance(read_csv(a.raw), a.method)
    base = os.path.splitext(os.path.basename(a.raw))[0].replace("_raw", "")
    write_csv(os.path.join(here, f"acceptance_{base}_{a.method}.csv"), rows)
    md = to_markdown(rows, a.method)
    with open(os.path.join(here, f"acceptance_{base}_{a.method}.md"), "w") as f:
        f.write(md)
    print(md)


if __name__ == "__main__":
    main()
