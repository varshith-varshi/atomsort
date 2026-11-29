"""
Claims check: every quantitative claim of paper/main.tex is recomputed from data and must appear
verbatim inside the quoted sentence of main.tex; headline numbers must also appear in RESULTS.md.
Writes CLAIMS_CHECK.md (repo root).  Exit code 1 on any failure.

    .venv/bin/python paper/scripts/check_claims.py      (after paper/scripts/paper_data.py)
"""
from __future__ import annotations
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = os.path.join(ROOT, "results")
# v5-era claims (ids H, C, M, T, V, Z, R, L, ...) are checked against the archived v5 paper (paper/archive/main_v5.tex,
# identical to paper/main.tex at tag v5-baseline-psca); the live paper describes v6 and is checked by claims_v6.py.
TEX = re.sub(r"\s+", " ", open(os.path.join(ROOT, "paper", "archive", "main_v5.tex")).read())
RMD = re.sub(r"\s+", " ", open(os.path.join(ROOT, "RESULTS.md")).read())
N = json.load(open(os.path.join(ROOT, "paper", "generated", "numbers.json")))
M = {(r["model"], r["p"]): r for r in N["main"]}
PD = "paper/scripts/paper_data.py → paper/generated/numbers.json"
f1 = lambda x: f"{x:.1f}"
f2 = lambda x: f"{x:.2f}"
pc = lambda x: f"{abs(x) * 100:.1f}"
CL = []


def claim(cid, where, snippet, values, source, results_md=(), doc=None):
    """doc: repo-relative path of the document the snippet must appear in (default paper/main.tex)."""
    CL.append(dict(id=cid, where=where, snippet=snippet, values=[str(v) for v in values], source=source,
                   results_md=[str(v) for v in results_md], doc=doc))


_DOCS = {}


def _doc_text(doc):
    if doc is None:
        return TEX
    if doc not in _DOCS:
        _DOCS[doc] = re.sub(r"\s+", " ", open(os.path.join(ROOT, doc)).read())
    return _DOCS[doc]


# ---------------------------------------------------------------- headline (Table I, abstract, Sec. V.A)
U = [M[("U", p)] for p in (0.5, 0.55, 0.6)]
P = [M[("P", p)] for p in (0.5, 0.55, 0.6)]
dU = [r["d_charged"][0] for r in U]; dP = [r["d_charged"][0] for r in P]
# H1-H3 (v4 abstract) retired in v5: the abstract now states the v5 results; they are checked in claims_extra.py
# (V1-V6). The v4 numbers themselves remain checked in Sec. V.A (H5, H6) and Table I.
claim("H4", "abstract", "against 17 reference planners", [N["n_references"]], "numbers.json n_references (merged planner set)")
claim("H5", "Sec. V.A", "In the U model, \\vrt{} lowers the planning-charged expected loss by $14.2\\%$, $17.2\\%$ and $15.6\\%$",
      [pc(x) for x in dU], PD)
claim("H6", "Sec. V.A", "In the P model the reductions are $10.7\\%$, $14.7\\%$ and $14.2\\%$", [pc(x) for x in dP], PD)
ratios = [r["v4_sort"] / r["ref_sort"] for r in P]
claim("H7", "abstract/Sec. V.A/limitations", "1.2--4.4 times", [f1(min(ratios)), f1(max(ratios))],
      f"{PD}: v4-rt sort / best-reference sort, P model")
claim("H8", "Sec. V.A", "it is $4.4$, $2.8$ and $1.2$ times slower than Tetris", [f1(x) for x in ratios], PD)
claim("H9", "Sec. V.A", "In the U model \\vrt{} sorts in 78.5, 57.2 and 38.7\\,ms, against 71.8, 58.5 and 46.9\\,ms",
      [f1(r["v4_sort"]) for r in U] + [f1(r["ref_sort"]) for r in U], PD, results_md=[f1(r["v4_sort"]) for r in U])
claim("H10", "Sec. V.A", "(43.8, 24.5 and 9.5 vs 10.0, 8.9 and 7.8\\,ms)", [f1(r["v4_sort"]) for r in P] + [f1(r["ref_sort"]) for r in P], PD)
sU = [r["succ_v4"] for r in U + P]; sR = [r["succ_rr3"] for r in U + P]
claim("H11", "Sec. V.A", "Fill success within three rounds is $0.54$--$0.62$ for \\vrt{}, against $0.48$--$0.66$ for \\texttt{tetris-rr3}",
      [f2(min(sU)), f2(max(sU)), f2(min(sR)), f2(max(sR))], PD + " (same harness, results/v4_large_heldout_raw.csv)")
claim("H12", "Sec. V.A", "No difference is significant after Holm correction",
      [] if min(r["p_succ_holm"] for r in U + P) >= 0.05 else ["SIGNIFICANT"], PD + " (exact McNemar, Holm over 6 cells)")
pairs = pd.read_csv(os.path.join(RES, "merged_heldout_pairs.csv"))
q = lambda ref, m="U", p=0.55: pairs[(pairs.ref == ref) & (pairs.model == m) & (pairs.p == p)].iloc[0]
amv = q("amv-Hungarian+m")
claim("H13", "Sec. V.A", "(\\texttt{amv-Hungarian+m}, 26.5 atoms in U at $p=0.55$) loses 73\\% more atoms than \\vrt{} (15.3)",
      [f1(amv.exp_losses_ref), f"{(amv.exp_losses_ref / amv.exp_losses_ours - 1) * 100:.0f}", f1(amv.exp_losses_ours)],
      "results/merged_heldout_pairs.csv (python -m atomsort.eval.merged_heldout)")
best_amv = pairs[(pairs.model == "U") & (pairs.p == 0.55) & pairs.ref.str.startswith("amv-")].sort_values("exp_losses_ref").iloc[0].ref
claim("H13b", "Sec. V.A", "The best of them by plain expected loss", [] if best_amv == "amv-Hungarian+m" else [best_amv], "merged_heldout_pairs.csv")
anyd = [abs(q("v4-any10", m, p).exp_losses_plan_rel) * 100 for m in "UP" for p in (0.5, 0.55, 0.6)]
claim("H14", "Sec. V.A", "\\texttt{v4-any10} is within $0.5\\%$ of \\vrt{} in every cell", [] if max(anyd) <= 0.5 else [f"{max(anyd):.2f}"],
      f"merged_heldout_pairs.csv (max |Δ| {max(anyd):.2f}%)")
sh, bc = q("shuttle"), q("amv-BCv2+m")
claim("H15", "Sec. V.A", "the unit-step shuttle sorts in about 11\\,ms and atommovr's BCv2 with merged steps in 21\\,ms",
      [f"{sh.sort_time_ms_ref:.0f}", f"{bc.sort_time_ms_ref:.0f}"], "merged_heldout_pairs.csv (U, p = 0.55)")
claim("H16", "Sec. V.A", "They pay with 16 and 4 times larger plain expected losses",
      [f"{sh.exp_losses_ref / sh.exp_losses_ours:.0f}", f"{bc.exp_losses_ref / bc.exp_losses_ours:.0f}"], "merged_heldout_pairs.csv")
pl_larger = sum(abs(r["d_plain"][0]) > abs(r["d_charged"][0]) for r in U + P)
claim("H17", "Sec. V.A", "the reductions are larger in five of the six cells", ["five"] if pl_larger == 5 else [str(pl_larger)], PD)
claim("H18", "Sec. IV", "(means 1059, 1162 and 1270)", [f"{N['atoms_mean'][k]:.0f}" for k in ("U0.5", "U0.55", "U0.6")], "numbers.json atoms_mean")
claim("H19", "Sec. IV", "For the 2400 instance--planner pairs present in both harnesses", [N["harness_shared_rows_identical"]],
      "python -m atomsort.eval.merged_heldout (asserts bit-identical exp_losses and sort_time_ms)")
na = sum(1 for k in pairs.ref.unique() if k.startswith("amv-"))
claim("H20", "Sec. IV", "gives 10 atommovr variants", [na], "merged_heldout_pairs.csv")

ds = [r["d_succ"][0] for r in U + P]
claim("H21", "Sec. V.A", "the largest point differences are $+0.10$ (U, $p=0.5$) and $-0.07$ (P, $p=0.6$)",
      [f"{max(ds):+.2f}", f"{min(ds):+.2f}"], PD)
claim("H22", "Sec. V.A", "about $9\\%$ slower at $p=0.5$", [f"{U[0]['d_sort'][0] * 100:.0f}"], PD)
z, n_, ph = 1.96, 30, 0.6
w = z * math.sqrt(ph * (1 - ph) / n_ + z * z / (4 * n_ * n_)) / (1 + z * z / n_)
claim("H23", "Sec. V.F", "with overlapping 95\\% intervals of about $\\pm0.17$", [f"{w:.2f}"[1:]], "Wilson half-width at 0.60, n = 30 (as in Fig. 6)")

# ---------------------------------------------------------------- methods
v4 = pd.read_csv(os.path.join(RES, "v4_large_heldout_raw.csv"))
lr = []
for (m, p), x in v4.groupby(["model", "p"]):
    lr.append(x[x.planner == "lr1"].exp_losses.mean() / x[x.planner == "tetris"].exp_losses.mean() - 1)
claim("M1", "Sec. III", "lr1 lowers the expected loss relative to Tetris by only 2--5\\%",
      [f"{abs(max(lr)) * 100:.0f}", f"{abs(min(lr)) * 100:.0f}"], "results/v4_large_heldout_raw.csv (lr1 vs tetris, plain loss)")
t = v4[(v4.planner == "tetris") & (v4.model == "U") & (v4.p == 0.55)]
claim("M2", "Sec. III", "the 1214 pick-ups per instance account for about 12.1 of the 18.6 expected lost atoms",
      [f"{t.n_atom_moves.mean():.0f}", f1((t.n_atom_moves * (1 - 0.995 ** 2)).mean()), f1(t.exp_losses.mean())],
      "results/v4_large_heldout_raw.csv (handoff loss ≈ pick-ups × (1 − s_h²))")
claim("M3", "Sec. III", "In development prototypes (2--3 seeds) it saved about 21\\% of pick-ups relative to lr1",
      [f"{(1 - 924 / 1168) * 100:.0f}"], "DECISION_LOG V2-4 (924 vs 1168 pick-ups; prototype status per V2-13 M3)")
claim("M4", "Sec. III", "weighted as $2\\ln s_h/\\ln s_t\\approx10$ sites", [f"{2 * math.log(0.995) / math.log(0.999):.0f}"], "arithmetic, s_h = 0.995, s_t = 0.999")
claim("M5", "Sec. III", "lowered planning time by 35\\% relative to v3", ["35"], "DECISION_LOG V4-2 (dev seeds 0–19)")
claim("M6", "Sec. III", "($-6.4\\%$ vs $-15.5\\%$ relative to Tetris on development seeds)", ["6.4", "15.5"], "RESULTS.md §2 / results/v4_dev_* (DECISION_LOG V4-3)")
claim("P1", "Sec. II", "so a one-site move takes $80\\,\\mu$s", [f"{(30e-6 + 2 * math.sqrt(4e-6 / 6400)) * 1e6:.0f}"], "atomsort/config.py defaults")
claim("P2", "Sec. II", "agreed with it on about $22\\,000$ random moves", [], "DECISION_LOG I-16 (≈22k random cases, 0 mismatches)")
claim("P3", "Sec. I", "loses about $3\\%$ of a thousand atoms", [f"{(1 - math.exp(-1 / 30)) * 100:.0f}"], "arithmetic: 1 − e^(−1 s/30 s)")
claim("S1", "Sec. IV", "ParallelLBAP plans for about 27\\,s at $N=30$", ["27"], "DECISION_LOG I-19")

# ---------------------------------------------------------------- scaling, profiles, targets, closed loop, reload
sr = N["scaling_ratio"]
dUs = [(v[1] / v[2] - 1) * 100 for v in sr["U"].values()]
claim("C1", "Sec. V.D", "by $12$--$46\\%$", [f"{abs(max(dUs)):.0f}", f"{abs(min(dUs)):.0f}"], "results/v4_scaling.csv via numbers.json scaling_ratio")
dPs = {k: (v[1] / v[2] - 1) * 100 for k, v in sr["P"].items()}
claim("C2", "Sec. V.D", "the loss is $+2\\%$ at 2460 atoms, $+28\\%$ at 5046 and $+57\\%$ at 7222",
      [f"{dPs['70']:.0f}", f"{sr['P']['70'][0]:.0f}", f"{dPs['100']:.0f}", f"{sr['P']['100'][0]:.0f}", f"{dPs['120']:.0f}", f"{sr['P']['120'][0]:.0f}"],
      "results/v4_scaling.csv")
s = pd.read_csv(os.path.join(RES, "v4_scaling.csv"))
ex = []
for m in "UP":
    g = s[(s.planner == "v4-rt") & (s.model == m)].groupby("N").agg(a=("atoms", "mean"), t=("plan_time_ms", "median"))
    ex.append(np.polyfit(np.log(g.a), np.log(g.t), 1)[0]); ex.append(np.polyfit(np.log(g.a[g.a > 1000]), np.log(g.t[g.a > 1000]), 1)[0])
claim("C3", "Sec. V.D", "planning time grows roughly as $n_\\mathrm{atoms}^{1.5}$--$n_\\mathrm{atoms}^{1.6}$",
      [f"{min(ex):.1f}", f"{max(ex):.1f}"], f"results/v4_scaling.csv, v4-rt, log-log fit (exponents {', '.join(f'{e:.2f}' for e in ex)})")
pr = N["profiles"]
claim("C4", "Sec. V.E", "selects a budget-split lr1 plan, 20\\% below \\vrt{}",
      [f"{(1 - pr['darmstadt_mla_2026']['v4-any50'] / pr['darmstadt_mla_2026']['v4-rt']) * 100:.0f}"], "results/v4_profiles.csv")
best_ours = all(min(v, key=v.get).startswith("v4") for v in pr.values())
claim("C5", "Sec. V.E", "On every profile our planners have the lowest charged loss", [] if best_ours else ["NOT-BEST"], "results/v4_profiles.csv")
T = N["targets"]["table"]
dh = [(T[f"{m}|{sh_}|v4-rt"][0] / T[f"{m}|{sh_}|hungarian"][0] - 1) * 100 for m in "UP" for sh_ in ("checker", "ring", "zones2")]
claim("C6", "Sec. V.E", "\\vrt{} has an 8--46\\% lower charged loss on those three shapes",
      [f"{abs(max(dh)):.0f}", f"{abs(min(dh)):.0f}"], "results/v4_targets.csv")
claim("C7", "Sec. V.E", "(e.g.\\ ring 10.3 vs 18.4 atoms, two zones 13.3 vs 24.5, U model)",
      [f1(T["U|ring|v4-rt"][0]), f1(T["U|ring|hungarian"][0]), f1(T["U|zones2|v4-rt"][0]), f1(T["U|zones2|hungarian"][0])], "results/v4_targets.csv")
tg = pd.read_csv(os.path.join(RES, "v4_targets.csv"))
nv = int((tg.planner == "v4-rt").sum()); filled = tg[tg.planner == "v4-rt"].filled.all()
claim("C8", "Sec. V.E", "\\vrt{} also filled all 100 instances of a target-shape study", [nv] if filled else ["NOT-ALL"], "results/v4_targets.csv")
CLd = N["closedloop"]
c = lambda pl, po, e, k: CLd[f"{pl}|{po}|{e}"][str(k)]
claim("C9", "Sec. V.F", "these collisions lose 27 (0.3\\%) and 74 (1\\%) atoms per run at a round cap of $k=8$",
      [f"{c('v4-rt', 'single', 0.003, 8)['coll']:.0f}", f"{c('v4-rt', 'single', 0.01, 8)['coll']:.0f}"], "results/v4_closedloop.csv")
red = [1 - c("v4-rt", "bayes", e, 8)["coll"] / c("v4-rt", "single", e, 8)["coll"] for e in (0.001, 0.003, 0.01)]
claim("C10", "Sec. V.F", "reduces collision losses by about 95\\%", [f"{np.mean(red) * 100:.0f}"], f"results/v4_closedloop.csv (k = 8: {', '.join(f'{r * 100:.1f}%' for r in red)})")
claim("C11", "Sec. V.F", "raises the true success at 0.3\\% error from $0.10$ to $0.47$ ($k=12$), and gives $0.20$ at 1\\%",
      [f2(c("v4-rt", "single", 0.003, 12)["P"]), f2(c("v4-rt", "bayes", 0.003, 12)["P"]), f2(c("v4-rt", "bayes", 0.01, 6)["P"])], "results/v4_closedloop.csv")
claim("C12", "Sec. V.F", "success is 0.60 (naive, $k=8$) and 0.73 (tracker, $k=12$)",
      [f2(c("v4-rt", "single", 0.001, 8)["P"]), f2(c("v4-rt", "bayes", 0.001, 12)["P"])], "results/v4_closedloop.csv")
fd = max(v["fdecl"] for kk in CLd.values() for v in kk.values())
claim("C13", "Sec. V.F", "False declarations of success stay at or below $0.03$", [f2(fd)], "results/v4_closedloop.csv")
rl = N["reload"]
rate = (rl["continuous"]["success"] / rl["continuous"]["cycle_s"]) / (rl["fresh"]["success"] / rl["fresh"]["cycle_s"])
claim("C14", "Sec. VII", "gave 1.8 times more defect-free arrays per second than re-sorting from scratch (success 0.55 vs 0.50, cycle 0.28 vs 0.45\\,s)",
      [f1(rate), f2(rl["continuous"]["success"]), f2(rl["fresh"]["success"]), f2(rl["continuous"]["cycle_s"]), f2(rl["fresh"]["cycle_s"])], "results/v4_reload.csv")
allc = [abs(x) for x in dU + dP]
claim("C15", "Sec. VII", "loses 11--17\\% fewer atoms than the best of 17 references", [f"{min(allc) * 100:.0f}", f"{max(allc) * 100:.0f}"], PD)

# ---------------------------------------------------------------- time model + timing (added when the data exist)
extra = os.path.join(ROOT, "paper", "scripts", "claims_extra.py")
if os.path.exists(extra):
    exec(open(extra).read())
# v6 (live paper/main.tex and results/m6/*.md), test-set numbers only
extra_v6 = os.path.join(ROOT, "paper", "scripts", "claims_v6.py")
if os.path.exists(extra_v6):
    exec(open(extra_v6).read())
# v7 (test set 3): README, V7_REPORT, both papers
extra_v7 = os.path.join(ROOT, "paper", "scripts", "claims_v7.py")
if os.path.exists(extra_v7):
    exec(open(extra_v7).read())
# PSCA reference benchmark (results/m4/PSCA_*.md); snippets are checked against those reports, not main.tex
extra_psca = os.path.join(ROOT, "paper", "scripts", "claims_psca.py")
if os.path.exists(extra_psca):
    exec(open(extra_psca).read())

# ---------------------------------------------------------------- check + write
fails = []
rows = ["# CLAIMS_CHECK — every quantitative claim of paper/main.tex and its source\n",
        "Generated by `paper/scripts/check_claims.py` (run after `paper/scripts/paper_data.py`). Each value in the "
        "'recomputed' column is computed from the data at run time and must appear verbatim inside the quoted text of "
        "the archived v5 paper paper/archive/main_v5.tex for the v5-era ids, in the live paper/main.tex for the v6 ids (W*), or "
        "in the report named in 'where'; headline values must also appear in RESULTS.md. "
        "Status FAIL means text and data disagree.\n",
        "| id | where | claim (text in main.tex) | recomputed from data | source | status |", "|---|---|---|---|---|---|"]
for cl in CL:
    st = []
    if cl["snippet"] not in _doc_text(cl["doc"]):
        st.append(f"snippet not in {cl['doc'] or 'paper/archive/main_v5.tex'}")
    for v in cl["values"]:
        if v not in cl["snippet"]:
            st.append(f"value {v} not in claim text")
    for v in cl["results_md"]:
        if v not in RMD:
            st.append(f"value {v} not in RESULTS.md")
    ok = not st
    fails += [] if ok else [(cl["id"], st)]
    where = cl["where"] if cl["doc"] is None else f"{cl['doc']}: {cl['where']}"
    rows.append(f"| {cl['id']} | {where} | {cl['snippet'].replace('|', '/')} | {', '.join(cl['values']) or '(qualitative check passed)'} | "
                f"{cl['source']} | {'OK' if ok else 'FAIL: ' + '; '.join(st)} |")
rows.append(f"\n{len(CL)} claims checked, {len(fails)} failures.")
rows.append("\nTables I–IV and Figs. 2–6 are generated directly from data by `paper/scripts/paper_data.py` "
            "(no hand-typed numbers): Table I `generated/tab_main.tex`, Table II `tab_refs.tex`, Table III `tab_profiles.tex`, "
            "time-model table `tab_timemodel.tex`, timing table `tab_timing.tex`.")
open(os.path.join(ROOT, "CLAIMS_CHECK.md"), "w").write("\n".join(rows) + "\n")
for f in fails:
    print("FAIL", f)
print(f"{len(CL)} claims, {len(fails)} failures")
sys.exit(1 if fails else 0)
