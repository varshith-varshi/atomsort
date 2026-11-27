# Executed by check_claims.py (exec) — v5 claims (Milestones 1-4). Same rules: every value is recomputed from data
# and must appear verbatim in the quoted text of main.tex. Uses claim(), TEX, f1, f2 from check_claims.py.
import csv as _csv, pickle as _pk
from collections import Counter as _C

_R = lambda *p: os.path.join(RES, *p)
_rows = lambda p: list(_csv.DictReader(open(p)))
_f = float
_M1N = {(r["profile"], r["model"], _f(r["p"])): r for r in _rows(_R("m1", "timemodel_named.csv"))}
_M1G = _rows(_R("m1", "timemodel_grid.csv"))
_M3 = _rows(_R("m3", "heldout_grid.csv"))
_M3N = {(r["profile"], r["model"], _f(r["p"])): r for r in _M3 if r["named"] == "True"}
_M3G = [r for r in _M3 if r["named"] == "False"]
_SC = _rows(_R("m3", "scaling_grid.csv"))
S1 = "results/m1/timemodel_named.csv"; S3 = "results/m3/heldout_grid.csv"; SS = "results/m3/scaling_grid.csv"
_d1 = lambda x: f"{x:.1f}"
_s1 = lambda x: f"{x:+.1f}".replace("+", "")          # '-14.9' -> '-14.9', '+8.2' -> '8.2'

# ---- abstract (v5, new held-out)
spec = [_M3N[("spec", m, p)] for m in "UP" for p in (0.5, 0.55, 0.6)]
U5 = [abs(_f(_M3N[("spec", "U", p)]["v5|rel"])) for p in (0.5, 0.55, 0.6)]
P5 = [abs(_f(_M3N[("spec", "P", p)]["v5|rel"])) for p in (0.5, 0.55, 0.6)]
claim("V1", "abstract", f"v5 lowers it by {_d1(min(U5))}--{_d1(max(U5))}\\% (uniform-displacement model) and {_d1(min(P5))}--{_d1(max(P5))}\\% (per-tone model)",
      [_d1(min(U5)), _d1(max(U5)), _d1(min(P5)), _d1(max(P5))], S3 + " (spec rows, v5|rel)")
_at = [r for r in _pk.load(open(_R("m3", "cands_heldout.pkl"), "rb"))["results"]] if os.path.exists(_R("m3", "cands_heldout.pkl")) else []
if _at:
    a0, a1 = min(r["atoms"] for r in _at), max(r["atoms"] for r in _at)
    claim("V2", "abstract", f"1200 new held-out instances with {a0}--{a1} atoms", [a0, a1], "results/m3/cands_heldout.pkl")
hw = max((_f(r["v5|hi"]) - _f(r["v5|lo"])) / 2 for r in _M3N.values())
claim("V3", "abstract", "95\\% confidence intervals within $\\pm0.9$ points", ["0.9"] if hw <= 0.9 else [f"{hw:.2f}"], S3 + f" (max half-width {hw:.2f})")
EXP = ["psca_atlas", "darmstadt", "darmstadt_cj", "caltech", "barredo"]
SLOW = ["darmstadt", "darmstadt_cj", "caltech", "barredo"]
uexp = [abs(_f(_M3N[(n, "U", p)]["v5|rel"])) for n in EXP for p in (0.5, 0.55, 0.6)]
p06 = [abs(_f(_M3N[(n, "P", 0.6)]["v5|rel"])) for n in EXP]
plow = [abs(_f(_M3N[(n, "P", p)]["v5|rel"])) for n in SLOW for p in (0.5, 0.55)]
claim("V4", "abstract", "the reduction is 9--18\\% in the uniform model and 10--13\\% in the per-tone model at loading 0.6, but only 2--5\\% at loading 0.5--0.55 with ramps of 175\\,$\\mu$s or more",
      [f"{int(min(uexp))}", f"{round(max(uexp))}", f"{int(min(p06))}", f"{round(max(p06))}", f"{int(min(plow))}", f"{round(max(plow))}"],
      S3 + f" (U {min(uexp):.1f}-{max(uexp):.1f}; P p=0.6 {min(p06):.1f}-{max(p06):.1f}; P p<=0.55 slow {min(plow):.1f}-{max(plow):.1f})")
bar = _f(_M1N[("barredo", "P", 0.5)]["v4-rt_rel"])
claim("V5", "abstract", "loses to Tetris by up to 42\\%", [f"{bar:.0f}"], S1 + " (barredo P 0.5, frozen v4-rt)")
claim("V6", "abstract", f"on arrays of up to {max(_f(r['atoms']) for r in _SC):.0f} atoms it never loses to Tetris",
      [f"{max(_f(r['atoms']) for r in _SC):.0f}"], SS + f" (v5 losses: {sum(r['v5_wtl'] == 'loss' for r in _SC)})")

# ---- Sec. V.B (frozen v4, old held-out, M1)
sU = [_s1(_f(_M1N[("spec", "U", p)]["v4-rt_rel"])) for p in (0.5, 0.55, 0.6)]
sP = [_s1(_f(_M1N[("spec", "P", p)]["v4-rt_rel"])) for p in (0.5, 0.55, 0.6)]
claim("T1", "Sec. V.B", f"the specification setting gives ${sU[0]}$, ${sU[1]}$, ${sU[2]}\\%$ (U) and ${sP[0]}$, ${sP[1]}$, ${sP[2]}\\%$ (P)", sU + sP, S1)
wt = {m: _C("win" if _f(r["v4-rt_hi"]) < 0 else ("loss" if _f(r["v4-rt_lo"]) > 0 else "tie") for r in _M1G if r["model"] == m) for m in "UP"}
claim("T2", "Sec. V.B", f"In the U model \\vrt{{}} wins in {wt['U']['win']} of the 576 (profile, cell) combinations and ties in {wt['U']['tie']}",
      [wt["U"]["win"], wt["U"]["tie"]], "results/m1/timemodel_grid.csv")
claim("T3", "Sec. V.B", f"In the P model it wins in {wt['P']['win']}, ties in {wt['P']['tie']} and loses in {wt['P']['loss']}",
      [wt["P"]["win"], wt["P"]["tie"], wt["P"]["loss"]], "results/m1/timemodel_grid.csv")
claim("T4", "Sec. V.B", f"the P-model difference at $p=0.5$ is ${_f(_M1N[('darmstadt', 'P', 0.5)]['v4-rt_rel']):+.1f}\\%$ and ${bar:+.1f}\\%$",
      [f"{_f(_M1N[('darmstadt', 'P', 0.5)]['v4-rt_rel']):+.1f}", f"{bar:+.1f}"], S1)
claim("T5", "Sec. V.B", f"(sort {_f(_M1N[('darmstadt', 'P', 0.5)]['sort_v4']):.0f} vs {_f(_M1N[('darmstadt', 'P', 0.5)]['sort_tetris']):.0f}\\,ms at the Darmstadt setting)",
      [f"{_f(_M1N[('darmstadt', 'P', 0.5)]['sort_v4']):.0f}", f"{_f(_M1N[('darmstadt', 'P', 0.5)]['sort_tetris']):.0f}"], S1)
_dg = _R("m1", "digests_fast.pkl")
if os.path.exists(_dg):
    _D = _pk.load(open(_dg, "rb"))["results"]
    hv, ht, mv, mt = [], [], [], []
    for r in _D:
        if r["model"] == "P" and r["p"] == 0.5:
            a = r["digests"][r["plans"]["v4-rt"][(15.0, 6400.0)]]; b = r["digests"][r["plans"]["tetris"][(15.0, 6400.0)]]
            hv.append(a.n_handoffs); ht.append(b.n_handoffs); mv.append(a.n_moves); mt.append(b.n_moves)
    claim("T6", "Sec. V.B", f"fewer pick-ups than Tetris ({np.mean(hv):.0f} vs {np.mean(ht):.0f}) but about four times more moves ({np.mean(mv):.0f} vs {np.mean(mt):.0f})",
          [f"{np.mean(hv):.0f}", f"{np.mean(ht):.0f}", f"{np.mean(mv):.0f}", f"{np.mean(mt):.0f}"], "results/m1/digests_fast.pkl (P, p = 0.5, spec plans)")

# ---- Sec. V.C (idle timing, M1)
_it = [r for r in _rows(_R("m1", "idle_timing_summary.csv"))]
v4m = [_f(r["median_ms"]) for r in _it if r["planner"] == "v4-rt"]; tem = [_f(r["median_ms"]) for r in _it if r["planner"] == "tetris"]
v4x = max(_f(r["max_ms"]) for r in _it if r["planner"] == "v4-rt")
claim("T7", "Sec. V.C", f"\\vrt{{}} plans in {min(v4m):.1f}--{max(v4m):.1f}\\,ms (median per cell; worst case {v4x:.1f}\\,ms) and Tetris in {min(tem):.1f}--{max(tem):.1f}\\,ms",
      [f"{min(v4m):.1f}", f"{max(v4m):.1f}", f"{v4x:.1f}", f"{min(tem):.1f}", f"{max(tem):.1f}"], "results/m1/idle_timing_summary.csv")
ws = [_f(r["wait_share_spec"]) * 100 for r in _it if r["planner"] == "v4-rt"]
wd = [_f(r["wait_share_darmstadt"]) * 100 for r in _it if r["planner"] == "v4-rt"]
claim("T8", "Sec. V.C", f"during {ws and round(min(ws))}--{round(max(ws))}\\% of the plan-plus-sort cycle at the specification setting, {round(min(wd))}--{round(max(wd))}\\% at the Darmstadt setting",
      [round(min(ws)), round(max(ws)), round(min(wd)), round(max(wd))], "results/m1/idle_timing_summary.csv")
_ov = _rows(_R("m1", "overlap_T3.csv"))
_b = {(r["profile"], r["model"], r["p"]): _f(r["v4_rel"]) for r in _ov if r["overlap_ms"] == "0"}
mx = max(abs(_f(r["v4_rel"]) - _b[(r["profile"], r["model"], r["p"])]) for r in _ov)
claim("T9", "Sec. V.C", "change by at most 0.8 points", ["0.8"] if mx <= 0.8 else [f"{mx:.2f}"], f"results/m1/overlap_T3.csv (max {mx:.2f})")

# ---- Sec. V.D (v5 grid)
def _wtl(n, m):
    c = _C("win" if _f(r[f"{n}|hi"]) < 0 else ("loss" if _f(r[f"{n}|lo"]) > 0 else "tie") for r in _M3G if r["model"] == m)
    return c
claim("G1", "Sec. V.D", f"it lowers the number of P-model losses from {_wtl('v4-rt', 'P')['loss']} to {_wtl('S2 only', 'P')['loss']} and the worst case from ${max(_f(r['v4-rt|rel']) for r in _M3G if r['model'] == 'P'):+.1f}\\%$ to ${max(_f(r['S2 only|rel']) for r in _M3G if r['model'] == 'P'):+.1f}\\%$",
      [_wtl("v4-rt", "P")["loss"], _wtl("S2 only", "P")["loss"], f"{max(_f(r['v4-rt|rel']) for r in _M3G if r['model'] == 'P'):+.1f}", f"{max(_f(r['S2 only|rel']) for r in _M3G if r['model'] == 'P'):+.1f}"], S3)
rU = [_f(r["v5|rel"]) for r in _M3G if r["model"] == "U"]; rP = [_f(r["v5|rel"]) for r in _M3G if r["model"] == "P"]
claim("G2", "Sec. V.D", f"by {abs(max(rU)):.1f}--{abs(min(rU)):.1f}\\% (U) and {abs(max(rP)):.1f}--{abs(min(rP)):.1f}\\% (P)",
      [f"{abs(max(rU)):.1f}", f"{abs(min(rU)):.1f}", f"{abs(max(rP)):.1f}", f"{abs(min(rP)):.1f}"], S3 + f" (v5 losses U {_wtl('v5', 'U')['loss']}, P {_wtl('v5', 'P')['loss']})")
sl = [_f(_M3N[(n, "P", p)]["v5|rel"]) for n in SLOW for p in (0.5, 0.55)]
claim("G3", "Sec. V.D", f"(${max(sl):.1f}$ to ${min(sl):.1f}\\%$ at the Darmstadt, Caltech and Barredo settings",
      [f"{max(sl):.1f}", f"{min(sl):.1f}"], S3)
w1 = {m: sum(_f(r["v5_vs_single|rel"]) > 2 for r in _M3G if r["model"] == m) for m in "UP"}
wm = {m: max(_f(r["v5_vs_single|rel"]) for r in _M3G if r["model"] == m) for m in "UP"}
claim("G4", "Sec. V.D", f"v5 is more than 2\\% worse in {w1['U']} (U) and {w1['P']} (P) of the 576 combinations, by at most ${wm['U']:.1f}\\%$ and ${wm['P']:.1f}\\%$",
      [w1["U"], w1["P"], f"{wm['U']:.1f}", f"{wm['P']:.1f}"], S3)

# ---- Sec. V.E (scaling)
wv = _C(r["v5_wtl"] for r in _SC); w4 = _C(r["v4-rt_wtl"] for r in _SC)
claim("Z1", "Sec. V.E", f"frozen \\vrt{{}} loses in {w4['loss']} of 120 rows (up to ${max(_f(r['v4-rt_rel']) for r in _SC):+.0f}\\%$",
      [w4["loss"], f"{max(_f(r['v4-rt_rel']) for r in _SC):+.0f}"], SS)
claim("Z2", "Sec. V.E", f"v5 wins in {wv['win']} and ties in {wv['tie']}", [wv["win"], wv["tie"]], SS)
p5 = [abs(_f(r["v5_rel"])) for r in _SC if r["model"] == "P" and r["p"] == "0.5" and _f(r["atoms"]) >= 2400]
claim("Z3", "Sec. V.E", f"v5 is only {min(p5):.1f}--{max(p5):.1f}\\% below Tetris", [f"{min(p5):.1f}", f"{max(p5):.1f}"], SS)
u7 = [_f(r["v5_rel"]) for r in _SC if r["model"] == "U" and _f(r["atoms"]) >= 7000]
claim("Z4", "Sec. V.E", f"(${max(u7):.1f}$ to ${min(u7):.1f}\\%$ at 7000--8600 atoms)", [f"{max(u7):.1f}", f"{min(u7):.1f}"], SS)
tp = [_f(r["best_ref_plan_ms"]) for r in _SC if r["model"] == "U" and _f(r["atoms"]) >= 6000]
vp = [_f(r["v5_plan_ms"]) for r in _SC if r["model"] == "U" and _f(r["atoms"]) >= 6000]
claim("Z5", "Sec. V.E", f"({min(tp):.0f}--{max(tp):.0f}\\,ms at 6000--8600 atoms, against {min(vp):.0f}--{max(vp):.0f}\\,ms for v5)",
      [f"{min(tp):.0f}", f"{max(tp):.0f}", f"{min(vp):.0f}", f"{max(vp):.0f}"], SS)

# ---- Sec. V.G robustness (M2)
_O = _rows(_R("m2", "robustness_oat.csv")); _G2 = _rows(_R("m2", "robustness_grid2.csv"))
_wO = {m: _C(r["v5_wtl"] for r in _O if r["model"] == m) for m in "UP"}
claim("R1", "Sec. V.G", f"v5 keeps a lower charged loss than the best reference in all {_wO['U']['win']} combinations",
      [_wO["U"]["win"]], f"results/m2/robustness_oat.csv (U losses {_wO['U']['loss']}, ties {_wO['U']['tie']})")
claim("R2", "Sec. V.G", f"it wins in {_wO['P']['win']}, ties in {_wO['P']['tie']} and loses in {_wO['P']['loss']} of 144",
      [_wO["P"]["win"], _wO["P"]["tie"], _wO["P"]["loss"]], "results/m2/robustness_oat.csv")
_inf = json.load(open(_R("m2", "influence.json")))["influence"]
claim("R3", "Sec. V.G", f"(it moves v5's margin by up to {_inf['s_pair']:.1f} points), followed by the vacuum lifetime ({_inf['tau_vacuum']:.1f}), the time setting ({_inf['timing']:.1f}), the loading probability ({_inf['p']:.1f}) and the transport survival ({_inf['s_transport_per_site']:.1f})",
      [f"{_inf[k]:.1f}" for k in ("s_pair", "tau_vacuum", "timing", "p", "s_transport_per_site")], "results/m2/influence.json")
_l2 = [r for r in _G2 if r["v5_wtl"] == "loss"]
claim("R4", "Sec. V.G", f"On a grid of the two most influential parameters ({len(_G2)} combinations), v5 loses in {len(_l2)}; {sum(r['s_pair'] == '0.999' for r in _l2)} of them",
      [len(_G2), len(_l2), sum(r["s_pair"] == "0.999" for r in _l2)], "results/m2/robustness_grid2.csv")
_p7 = [abs(_f(r["v5_rel"])) for r in _O if r["setting"] == "default" and r["p"] == "0.7"]
claim("R5", "Sec. V.G", f"At $p=0.7$ v5's margin is {min(_p7):.1f}--{max(_p7):.1f}\\%", [f"{min(_p7):.1f}", f"{max(_p7):.1f}"], "results/m2/robustness_oat.csv (default setting)")

# ---- Sec. V.H Monte Carlo check (closed loop)
_cl = open(_R("m3", "closedloop_check.md")).read()
_z = re.search(r"Largest \|MC − analytic\| over all (\d+) groups = ([0-9.]+) standard errors", _cl)
claim("M1", "Sec. V.H", f"agrees with the analytic value in all {_z.group(1)} (planner, cell, setting) groups to within {_z.group(2)} standard errors",
      [_z.group(1), _z.group(2)], "results/m3/closedloop_check.md (A)")
_secC = _cl.split("## C.")[1]
_better = len(re.findall(r"\| v5 better \|", _secC)); _ties = len(re.findall(r"\| tie \|", _secC))
claim("M2", "Sec. V.H", "In the P model at the Barredo setting the small analytic advantage does not survive", [],
      f"results/m3/closedloop_check.md (C): {_better} cells v5 better, {_ties} ties, all ties = P/barredo")

# ---- Sec. V.I SLM model (M4)
_S = _rows(_R("m4", "slm_compare.csv"))
_allslm = all(min(_f(r[k]) for k in r if k.startswith(("lin_constant|", "frame_limited|")) and not k.endswith(("T_ms", "s_star"))) < _f(r["v5_D"])
              and max(_f(r[k]) for k in ("lin_constant|hoare|all_target", "frame_limited|hoare|all_target")) < _f(r["v5_D"]) for r in _S)
claim("L1", "Sec. V.I", f"In every one of the {len(_S)} combinations the SLM model has fewer expected defects, even in its pessimistic setting",
      [len(_S)] if _allslm else ["NOT ALL"], "results/m4/slm_compare.csv")
_ss = [_f(r[k]) for r in _S if _f(r["atoms"]) < 1400 for k in ("lin_constant|s_star", "frame_limited|s_star")]
claim("L2", "Sec. V.I", f"only if its survival per moved atom were below {min(_ss):.2f}--{max(_ss):.2f} at 500--1300 atoms",
      [f"{min(_ss):.2f}", f"{max(_ss):.2f}"], "results/m4/slm_compare.csv")
