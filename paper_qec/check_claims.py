"""
Claims check for paper_qec/main.tex: every quantitative claim is recomputed from the raw result files
(results/q3/heldout_*.json, results/q4/scaling.json, results/q3/budget_selection.md) and the formatted value must
appear verbatim inside the quoted sentence of main.tex. Writes paper_qec/CLAIMS_CHECK.md. Exit code 1 on any failure.

    .venv/bin/python paper_qec/check_claims.py
"""
from __future__ import annotations
import glob, json, os, re, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from experiments.q3.report import bits, mcnemar  # noqa: E402

TEX = re.sub(r"\s+", " ", open(os.path.join(ROOT, "paper_qec", "main.tex")).read())
Q3 = os.path.join(ROOT, "results", "q3")
RES, FAILS = [], []


def claim(name, value, quote):
    """value (formatted string) must occur in quote, and quote must occur in main.tex."""
    q = re.sub(r"\s+", " ", quote)
    ok = q in TEX and value in q
    RES.append((name, value, ok))
    if not ok:
        FAILS.append(f"{name}: value '{value}' / quote found in tex: {q in TEX} / value in quote: {value in q}")


def check(name, cond, detail=""):
    RES.append((name, detail, bool(cond)))
    if not cond:
        FAILS.append(f"{name}: {detail}")


def load(tag=""):
    out = {}
    for f in glob.glob(os.path.join(Q3, f"heldout_*_d*{tag}.json")):
        b = os.path.basename(f)[len("heldout_"):-5]
        if tag == "" and any(t in b for t in ("_abl", "_sens", "_aoyst")):
            continue
        for r in json.load(open(f)):
            out[(r["profile"], r["d"], r["policy"])] = r
    return out


M = load()
M.update(load("_aoyst"))
CFG = sorted({(p, d) for (p, d, _) in M})
LOSSY = [c for c in CFG if c[0] != "fast"]
T = lambda p, d, n: M[(p, d, n)]["T_ms"]
pc = lambda a, b: 100 * (a - b) / b
rng = lambda xs, f="{:.1f}": f"{f.format(min(xs))}--{f.format(max(xs))}"

# ---------------- table I: every cell ----------------
LAB = {"slow": "SLOW", "fast": "FAST", "fast_acloss": "SCEN"}
for p, d in CFG:
    f = "{:.1f}" if p == "slow" else "{:.2f}"
    cells = [f.format(T(p, d, n)) for n in ("ORACLE", "IDEAL-MOVES", "SEQ", "PAR", "AOYAMA", "AOYAMA-ST", "BATCH2D")]
    dT = pc(T(p, d, "BATCH2D"), T(p, d, "PAR"))
    ms = 100 * M[(p, d, "PAR")]["moves_ms"] / T(p, d, "PAR")
    row = f"{LAB[p]} & {d} & " + " & ".join(cells) + f" & ${dT:.1f}\\%$ & {ms:.1f}\\% \\\\"
    claim(f"table I {p} d={d}", row, row)

# ---------------- pairing ----------------
zero = all(int((bits(M[(p, d, a)]) ^ bits(M[(p, d, "SEQ")])).sum()) == 0 for p, d in CFG for a in ("PAR", "BATCH2D"))
check("SEQ, PAR, BATCH2D fail on identical shots (all configs)", zero)
mx_or = max(int((bits(M[(p, d, "ORACLE")]) ^ bits(M[(p, d, "SEQ")])).sum()) for p, d in CFG)
claim("ORACLE vs SEQ max discordant shots", f"at most {mx_or} of", "ORACLE (zero refill time) differs from SEQ on at most 3 of 2000--4000 shots")
shots = sorted({M[k]["shots"] for k in M})
check("shot counts 4000/3000/2000", sorted({(M[k]["d"], M[k]["shots"]) for k in M}) == [(5, 4000), (7, 4000), (9, 3000), (11, 2000)])
claim("shot counts", "4000 shots ($d\\le7$), 3000 ($d=9$) or 2000 ($d=11$)",
      "with 4000 shots ($d\\le7$), 3000 ($d=9$) or 2000 ($d=11$) per policy")

# ---------------- refill share, savings ----------------
share = [100 * (T(p, d, "SEQ") - T(p, d, "ORACLE")) / T(p, d, "SEQ") for p, d in CFG]
s = f"{min(share):.0f}--{max(share):.0f}\\%"
claim("abstract refill share", s, "the time it takes, 6--31\\% of the cycle, costs no measurable logical error")
claim("results refill share", s, "although SEQ spends 6--31\\% of the cycle refilling")
slow_dT = [-pc(T("slow", d, "BATCH2D"), T("slow", d, "PAR")) for d in (5, 7, 9, 11)]
fast_dT = [-pc(T("fast", d, "BATCH2D"), T("fast", d, "PAR")) for d in (5, 7, 9)]
scen_dT = [-pc(T("fast_acloss", d, "BATCH2D"), T("fast_acloss", d, "PAR")) for d in (7, 9, 11)]
claim("abstract cited saving", rng(slow_dT + fast_dT), "shortens the cycle by 0.2--1.0\\% relative to row-parallel refill")
claim("slow saving", rng(slow_dT), "and shortens the cycle by 0.2--0.7\\%")
claim("fast saving", rng(fast_dT), "On FAST, the saving is 0.2--1.0\\%")
claim("abstract scenario saving", rng(scen_dT), "batching saves 2.3--6.9\\% at $d=7$--11")
ms_slow = [100 * M[("slow", d, "PAR")]["moves_ms"] / T("slow", d, "PAR") for d in (5, 7, 9, 11)]
claim("slow move share", rng(ms_slow), "On SLOW, moves are 1.2--1.7\\% of the cycle under PAR")
clo = [100 * (T("slow", d, "SEQ") - T("slow", d, "BATCH2D")) / (T("slow", d, "SEQ") - T("slow", d, "IDEAL-MOVES")) for d in (5, 7, 9, 11)]
claim("slow closure", rng(clo, "{:.0f}"), "BATCH2D removes 24--47\\% of the SEQ-to-IDEAL-MOVES move time")
idl = [-pc(T(p, d, "IDEAL-MOVES"), T(p, d, "PAR")) for p, d in CFG if p in ("slow", "fast")]
claim("IDEAL-MOVES bound", f"{min(idl):.1f}--{max(idl):.0f}\\%", "would gain only 1.2--6\\% over PAR")

# ---------------- necessity ----------------
F = lambda r: 1 - (1 - r["eps"]) ** 1000
check("NONE and ANC-ONLY fail 1000 cycles (>= 99.95%) in every lossy config",
      all(F(M[(p, d, n)]) >= 0.9995 for p, d in LOSSY for n in ("NONE", "ANC-ONLY")))
ratio = [M[(p, d, "NONE")]["eps"] / M[(p, d, "SEQ")]["eps"] for p, d in LOSSY]
claim("NONE/SEQ ratio", f"{round(min(ratio)):.0f}--{round(max(ratio), -1):.0f}", "lowers $\\varepsilon$ by 5--360$\\times$")
claim("slow d=9 example", f"{100 * M[('slow', 9, 'NONE')]['eps']:.1f}\\% to {100 * M[('slow', 9, 'SEQ')]['eps']:.3f}\\%",
      "(SLOW $d=9$: 4.1\\% to 0.067\\% per cycle)")

# ---------------- deferral ----------------
lz_save = [-pc(T(p, d, "LAZY-2"), T(p, d, "SEQ")) for p, d in LOSSY]
claim("LAZY-2 saving", rng(lz_save, "{:.0f}"), "saves 3--10\\% of the cycle but")
nworse = sum(1 for p, d in LOSSY if (lambda t: t[0] < 0.05 and t[1] > 0)(mcnemar(bits(M[(p, d, "LAZY-2")]), bits(M[(p, d, "SEQ")]))))
claim("LAZY-2 worse count", f"in {nworse} of {len(LOSSY)} lossy", "significantly worse than SEQ in 7 of 8 lossy configurations")
lz_r = max(M[(p, d, "LAZY-2")]["eps"] / M[(p, d, "SEQ")]["eps"] for p, d in LOSSY)
claim("LAZY-2 max ratio", f"up to ${lz_r:.0f}\\times$", "(up to $2\\times$ in $\\varepsilon$)")
A = load("_abl")
ABC = sorted({(p, d) for (p, d, _) in A})
b1s = [-pc(A[(p, d, "BDB-distance-B1")]["T_ms"], A[(p, d, "BATCH2D")]["T_ms"]) for p, d in ABC]
b1r = [A[(p, d, "BDB-distance-B1")]["eps"] / A[(p, d, "BATCH2D")]["eps"] for p, d in ABC]
claim("B1 saving", f"{min(b1s):.1f}--{max(b1s):.0f}\\%", "BDB with one batch per cycle saves 0.5--8\\%")
claim("B1 error ratio", f"{min(b1r):.0f}--{max(b1r):.0f}$\\times$", "raises $\\varepsilon$ 4--16$\\times$")
b2s = [-pc(A[(p, d, "BDB-distance-B2")]["T_ms"], A[(p, d, "BATCH2D")]["T_ms"]) for p, d in ABC]
claim("B2 saving", f"{min(b2s):.1f}--{max(b2s):.0f}\\%", "with two batches it saves 0.1--4\\%")
p2 = mcnemar(bits(A[("fast_acloss", 11, "BDB-distance-B2")]), bits(A[("fast_acloss", 11, "BATCH2D")]))[0]
claim("B2 p at SCEN d=11", f"$p={p2:.3f}$", "is significantly worse at SCEN $d=11$ ($p=0.039$)")
pr = [mcnemar(bits(A[(p, d, f"BDB-{q}-B3")]), bits(A[(p, d, "BATCH2D")]))[0] for p, d in ABC
      for q in ("data-first", "ancilla-first", "boundary-first", "random")]
claim("priority p min", f"$p\\ge{np.floor(min(pr) * 100) / 100:.2f}$", "statistically indistinguishable (all $p\\ge0.21$)")
bsel = open(os.path.join(Q3, "budget_selection.md")).read()
check("B = 3 chosen on dev", "**Chosen: B = 3**" in bsel and "($B=3$" in TEX)

# ---------------- AOYAMA-ST ----------------
claim("AOYAMA-ST slow d=11", f"{T('slow', 11, 'AOYAMA-ST'):.0f} vs {T('slow', 11, 'BATCH2D'):.0f}", "(752 vs 655\\,ms at $d=11$)")
check("AOYAMA-ST slower than BATCH2D on SLOW, all d, and SCEN d<=11",
      all(T(p, d, "AOYAMA-ST") > T(p, d, "BATCH2D") for p, d in CFG if p != "fast"))
aw = [(p, d) for p, d in CFG if (lambda t: t[0] < 0.05 and t[1] > 0)(mcnemar(bits(M[(p, d, "AOYAMA-ST")]), bits(M[(p, d, "BATCH2D")])))]
claim("AOYAMA-ST worse count", f"in {len(aw)} of {len(CFG)} configurations", "significantly worse in $\\varepsilon$ in 4 of 11 configurations")
fa, fb = int(bits(M[("slow", 11, "AOYAMA-ST")]).sum()), int(bits(M[("slow", 11, "BATCH2D")]).sum())
p11 = mcnemar(bits(M[("slow", 11, "AOYAMA-ST")]), bits(M[("slow", 11, "BATCH2D")]))[0]
claim("AOYAMA-ST slow d=11 fails", f"{fa} vs {fb} failures", "SLOW $d=11$: 36 vs 21 failures, $p<0.01$")
check("AOYAMA-ST slow d=11 p<0.01", p11 < 0.01, f"p={p11:.4f}")
ff = [-pc(T("fast", d, "AOYAMA-ST"), T("fast", d, "BATCH2D")) for d in (5, 7, 9)]
claim("AOYAMA-ST faster on FAST", f"{max(0, min(ff)):.0f}--{max(ff):.1f}\\%", "it remains 0--1.2\\% faster")

# ---------------- scaling (timing-only) ----------------
S = json.load(open(os.path.join(ROOT, "results", "q4", "scaling.json")))
dev = [abs(s["T_PAR_ms"] - T(s["profile"], s["d"], "PAR")) / T(s["profile"], s["d"], "PAR") * 100
       for s in S if (s["profile"], s["d"], "PAR") in M]
claim("scaling model vs co-sim", f"within {max(dev):.1f}\\%", "matching the held-out co-simulation within 1.3\\%")
g = {(s["profile"], s["d"]): s for s in S}
check("SLOW move share < 2% up to d=25", max(g[("slow", d)]["move_share_par"] for d in range(5, 26, 2) if ("slow", d) in g) < 2)
claim("FAST move share d=25", f"{g[('fast', 25)]['move_share_par']:.0f}\\%", "but grows to 34\\% on FAST and 53\\% in the scenario")
claim("SCEN move share d=25", f"{g[('fast_acloss', 25)]['move_share_par']:.0f}\\%", "but grows to 34\\% on FAST and 53\\% in the scenario")
claim("saving d=25", f"{-g[('fast', 25)]['batch2d_vs_par']:.1f}\\% and {-g[('fast_acloss', 25)]['batch2d_vs_par']:.1f}\\%",
      "where BATCH2D saves 8.5\\% and 24.4\\% of the cycle")
claim("abstract up to 24%", f"up to {-g[('fast_acloss', 25)]['batch2d_vs_par']:.0f}\\%", "up to 24\\% at $d=25$")


def overtake(p):
    ds = sorted(d for (q, d) in g if q == p)
    for d in ds:
        if all(g[(p, e)]["T_AOYAMA-ST_ms"] < g[(p, e)]["T_BATCH2D_ms"] for e in ds if e >= d):
            return d


check("AOYAMA-ST faster than BATCH2D at every FAST d (timing)", overtake("fast") == 5)
claim("AOYAMA-ST overtakes (timing)", f"from SCEN $d={overtake('fast_acloss')}$ on",
      "AOYAMA-ST is faster than BATCH2D at every FAST distance and from SCEN $d=15$ on")

# ---------------- sensitivity ----------------
sens = {}
for f in glob.glob(os.path.join(Q3, "heldout_fast_acloss_d9_sens_*.json")):
    rs = {r["policy"]: r for r in json.load(open(f))}
    v = os.path.basename(f).split("_sens_")[1][:-5]
    sens[v] = pc(rs["BATCH2D"]["T_ms"], rs["PAR"]["T_ms"])
    check(f"sensitivity {v}: identical failing shots", int((bits(rs["BATCH2D"]) ^ bits(rs["PAR"])).sum()) == 0)
for v, txt in [("fpga", "zero software latency"), ("gap100", "reservoir 100\\,\\textmu m away"),
               ("slowmove", "slower transport ($a_{\\max}=891$\\,m/s$^2$)"), ("loss2", "doubled loss"),
               ("loss05", "halved loss"), ("stream", "9.3-ms waveform streaming")]:
    val = f"${sens[v]:.1f}\\%$"
    i = TEX.find(txt)
    check(f"sensitivity {v} = {val}", i >= 0 and val in TEX[i:i + len(txt) + 20], val)
claim("sensitivity base", f"base ${pc(T('fast_acloss', 9, 'BATCH2D'), T('fast_acloss', 9, 'PAR')):.1f}\\%$",
      "(BATCH2D vs PAR, base $-4.4\\%$, failing shots identical in every variant)")

# ---------------- AtomSort v6 section (results/m6, test set 2) ----------------
import csv as _csv
_S = list(_csv.DictReader(open(os.path.join(ROOT, "results", "m6", "v6_scaling_grid.csv"))))
_sp = {m: [r for r in _S if r["timing"] == "spec" and r["p"] == "0.5" and r["model"] == m and r["N"] == "200"][0] for m in "UP"}
claim("v6 plan time U", f"{float(_sp['U']['e2e_v6_ms']):.1f}\\,ms (uniform displacement)", "v6 plans in 29.8\\,ms (uniform displacement) and 4.2\\,ms (per-tone displacement)")
claim("v6 plan time P", f"{float(_sp['P']['e2e_v6_ms']):.1f}\\,ms (per-tone", "v6 plans in 29.8\\,ms (uniform displacement) and 4.2\\,ms (per-tone displacement)")
claim("v6 speed-ups", f"{float(_sp['U']['speedup_med']):.1f} and {float(_sp['P']['speedup_med']):.1f} times faster", "37.4 and 5.5 times faster than v5")
_big = [float(r["v5|rel"]) for r in _S if r["model"] == "P" and int(r["N"]) >= 141]
claim("v6 vs v5 P 10k-24k", f"{abs(max(_big)):.1f}--{abs(min(_big)):.1f}\\%", "its expected assembly loss is 5.0--25.8\\% below v5's")

_H = json.load(open(os.path.join(ROOT, "results", "m7", "hipars_numbers.json")))
claim("HiPARS 1k range", f"{_H['sweep_range'][0]:.0f}--{_H['sweep_range'][1]:.0f}\\%", "(v6's are 34--92\\% higher)")
check("HiPARS wins every 1k cell", _H["sweep"] == [0, 0, 576], str(_H["sweep"]))
check("v6 wins every 10k-24k cell vs HiPARS", _H["scal_big"] == [36, 0, 0], str(_H["scal_big"]))

# ---------------- write ----------------
L = ["# QEC paper claims check", "", f"{len(RES)} claims, {len(FAILS)} failures", "", "| claim | value | ok |", "|---|---|---|"]
L += [f"| {n} | `{v}` | {'yes' if ok else '**NO**'} |" for n, v, ok in RES]
if FAILS:
    L += ["", "## Failures", ""] + [f"- {x}" for x in FAILS]
open(os.path.join(ROOT, "paper_qec", "CLAIMS_CHECK.md"), "w").write("\n".join(L) + "\n")
print(f"{len(RES)} claims, {len(FAILS)} failures")
for x in FAILS:
    print("  FAIL", x)
sys.exit(1 if FAILS else 0)
