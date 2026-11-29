# Executed by check_claims.py (exec) — AtomSort v6, TEST SET 2 numbers only.
# Every value is recomputed from results/m6/v6_heldout_grid.csv / v6_scaling_grid.csv / v6_targets? (report CSVs written by
# experiments/m6/report_test.py --set test2) and must appear verbatim in the quoted text of the document named by doc=.
# Ids (prefix 6): 6R* = README, Q* = results/m6/V6_REPORT.md and WHAT_CHANGED, D* = deck source (submission/build_deck.py),
# J* = judges' video source (demo/make_judges_video.py), W* = live paper/main.tex (added with the paper update).
import csv as _csv
from collections import Counter as _C6

_M6 = os.path.join(RES, "m6")
_HG = os.path.join(_M6, "v6_heldout_grid.csv")
_SG = os.path.join(_M6, "v6_scaling_grid.csv")
if os.path.exists(_HG) and os.path.exists(_SG):
    _H = [r for r in _csv.DictReader(open(_HG)) if r["named"] == "False"]          # 192 timing settings
    _HN = [r for r in _csv.DictReader(open(_HG)) if r["named"] == "True"]
    _S = list(_csv.DictReader(open(_SG)))
    _BIG = [r for r in _S if int(r["N"]) >= 141]
    _RM, _RP, _WC = "README.md", "results/m6/V6_REPORT.md", "results/m6/WHAT_CHANGED_v5_to_v6.md"
    _DK, _VD = "submission/build_deck.py", "demo/make_judges_video.py"

    def _w(rows, lab, m):
        c = _C6(r[f"{lab}|wtl"] for r in rows if r["model"] == m)
        return f"{c['win']} / {c['tie']} / {c['loss']}"

    def _pe(rows, m):
        c = _C6(("tie" if abs(float(r["v5|rel"])) < 0.1 else r["v5|wtl"]) for r in rows if r["model"] == m)
        return f"{c['win']}/{c['tie']}/{c['loss']}"

    def _rng(rows, lab, m, f="{:+.1f}"):
        v = [float(r[f"{lab}|rel"]) for r in rows if r["model"] == m]
        return min(v), max(v)

    def _sp(m):
        r = [r for r in _S if r["timing"] == "spec" and r["p"] == "0.5" and r["model"] == m and r["N"] == "200"][0]
        return float(r["e2e_v5_ms"]), float(r["e2e_v6_ms"]), float(r["speedup_med"]), float(r["speedup_lo"]), float(r["speedup_hi"])

    def _m(x):                      # unicode minus as written in the docs
        return f"{x:+.1f}".replace("-", "−")

    psU, psP = _w(_H, "psca", "U"), _w(_H, "psca", "P")
    b17U, b17P = _w(_H, "best17", "U"), _w(_H, "best17", "P")
    claim("6R1", "README v6 table", f"| ~1k atoms, 576 timing cells: W/T/L vs psca-multi | {psU} | {psP} |", [psU, psP], _HG + " (psca|wtl)", doc=_RM)
    claim("6R2", "README v6 table", f"| ~1k atoms: W/T/L vs best of the 17 earlier references | {b17U} | {b17P} |", [b17U, b17P], _HG + " (best17|wtl)", doc=_RM)
    lo, hi = _rng(_BIG, "v5", "P")
    pe = _pe(_BIG, "P").replace("/", "/")
    claim("6R3", "README v6 table, 10k-20k vs v5 (P)", f"{_m(lo)} … {_m(hi)} % ({pe})", [_m(lo), _m(hi), pe], _SG + " (N >= 141)", doc=_RM)
    lo, hi = _rng(_BIG, "v5", "U")
    claim("6R4", "README v6 table, 10k-20k vs v5 (U)", f"{_m(lo)} … {hi:.1f} % (W/T/L {_pe(_BIG, 'U')} with", [_m(lo), f"{hi:.1f}", _pe(_BIG, "U")], _SG, doc=_RM)
    lo, hi = _rng(_BIG, "psca", "U")
    claim("6R5", "README v6 table, 10k-20k vs psca (U)", f"{_w(_BIG, 'psca', 'U')} (Δ {_m(lo)} … {_m(hi)} %)", [_w(_BIG, "psca", "U"), _m(lo), _m(hi)], _SG, doc=_RM)
    lo, hi = _rng(_BIG, "psca", "P")
    claim("6R6", "README v6 table, 10k-20k vs psca (P)", f"{_w(_BIG, 'psca', 'P')} (Δ {_m(lo)} … {_m(hi)} %)", [_w(_BIG, "psca", "P"), _m(lo), _m(hi)], _SG, doc=_RM)
    a5, a6, x, xl, xh = _sp("U")
    claim("6R7", "README speed U", f"{a5:.1f} → {a6:.1f} ms (**×{x:.1f}**)", [f"{a5:.1f}", f"{a6:.1f}", f"{x:.1f}"], _SG + " (spec, p=0.5, N=200)", doc=_RM)
    b5, b6, y, _, _ = _sp("P")
    claim("6R8", "README speed P", f"{b5:.1f} → {b6:.1f} ms (×{y:.1f})", [f"{b5:.1f}", f"{b6:.1f}", f"{y:.1f}"], _SG, doc=_RM)
    worst = max(float(r["psca|rel"]) for r in _BIG if r["model"] == "U")
    claim("6R9", "README losses", f"psca-multi better by up to {worst:.0f} %", [f"{worst:.0f}"], _SG, doc=_RM)
    # ---- V6_REPORT.md
    claim("6Q1", "report headline", f"| **{psU.replace(' ', ' ')}** | **{psP}** |".replace("**576 / 0 / 0**", "**576 / 0 / 0**"),
          [psU, psP], _HG, doc=_RP)
    claim("6Q2", "report speed", f"v5 {a5:.1f} ms → v6 {a6:.1f} ms (**×{x:.1f}**, CI {xl:.1f}–{xh:.1f})", [f"{a5:.1f}", f"{a6:.1f}", f"{x:.1f}", f"{xl:.1f}", f"{xh:.1f}"], _SG, doc=_RP)
    reg = [r for r in _S if float(r["v5|rel"]) > 0.1 and r["v5|wtl"] == "loss"]
    claim("6Q3", "report regression vs v5", f"**+{float(reg[0]['v5|rel']):.1f} % [+{float(reg[0]['v5|lo']):.1f}, +{float(reg[0]['v5|hi']):.1f}] vs v5**",
          [f"{float(reg[0]['v5|rel']):.1f}", f"{float(reg[0]['v5|lo']):.1f}", f"{float(reg[0]['v5|hi']):.1f}"], _SG + f" (only cell: {reg[0]['timing']} {reg[0]['model']} N={reg[0]['N']} p={reg[0]['p']})", doc=_RP)
    claim("6Q3b", "report: exactly one scaling cell worse than v5", "In the 1k–20k scaling set one cell is", [str(len(reg)).replace("1", "one") if len(reg) == 1 else "MISMATCH"], _SG, doc=_RP)
    us = sorted([r for r in _BIG if r["model"] == "U" and r["timing"] == "spec" and r["p"] == "0.55"], key=lambda r: int(r["N"]))
    vals = [f"+{float(r['psca|rel']):.1f}" for r in us]
    claim("6Q4", "report gap 1", f"psca-multi is better by {' / '.join(vals)} %", vals, _SG + " (U, spec, p = 0.55)", doc=_RP)
    pe1 = _pe(_H, "U"); pe2 = _pe(_H, "P")
    claim("6Q5", "report: |Δ| < 0.1 % ties", f"| ~1k atoms: v6 vs v5, \\|Δ\\| < 0.1 % counted as a tie | {pe1.replace('/', ' / ')} | {pe2.replace('/', ' / ')} |",
          [pe1.replace("/", " / "), pe2.replace("/", " / ")], _HG, doc=_RP)
    # ---- WHAT_CHANGED page
    claim("6Q6", "what-changed result", f"Planning is ×{x:.0f} faster", [f"{x:.0f}"], _SG, doc=_WC)
    # ---- deck (source text of submission/build_deck.py) and video card
    lo, hi = _rng(_BIG, "psca", "P")
    claim("6D1", "deck benchmark card", f'("−{abs(hi):.0f} to −{abs(lo):.0f} %", "vs PSCA at 10k–20k atoms in the P model: all 36 settings won',
          [f"{abs(hi):.0f}", f"{abs(lo):.0f}"], _SG, doc=_DK)
    claim("6D2", "deck stat", f'("×{x:.0f} faster", "planning than v5 at 20,000 atoms', [f"{x:.0f}"], _SG, doc=_DK)
    b = [float(r["best17|rel"]) for r in _HN if r["profile"] in ("spec", "darmstadt", "barredo")]
    claim("6D3", "deck stat", f'("−{abs(max(b)):.0f} to −{abs(min(b)):.0f} %", "atoms lost vs the best of 17', [f"{abs(max(b)):.0f}", f"{abs(min(b)):.0f}"], _HG, doc=_DK)
    pp = {(r["profile"], r["model"]): float(r["psca|rel"]) for r in _HN if r["p"] == "0.55" and r["profile"] in ("spec", "darmstadt", "barredo")}
    cu = ", ".join(f"{pp[(t, 'U')]:.1f}" for t in ("spec", "darmstadt", "barredo"))
    cp = ", ".join(f"{pp[(t, 'P')]:.1f}" for t in ("spec", "darmstadt", "barredo"))
    claim("6D4", "deck chart U", f'cd.add_series("U model", ({cu}))', [cu], _HG + " (psca|rel, p = 0.55)", doc=_DK)
    claim("6D5", "deck chart P", f'cd.add_series("P model", ({cp}))', [cp], _HG, doc=_DK)
    claim("6J1", "video results card", f"Planning {x:.0f}× faster than v5 at 20,000 atoms", [f"{x:.0f}"], _SG, doc=_VD)
    claim("6J2", "video results card", f"lower loss than PSCA in all 36 settings (−{abs(hi):.0f} to −{abs(lo):.0f} %)", [f"{abs(hi):.0f}", f"{abs(lo):.0f}"], _SG, doc=_VD)

    # ---- live paper/main.tex (W ids): abstract and Sec. v6
    _TX = "paper/main.tex"
    nU = _C6(r["psca|wtl"] for r in _H if r["model"] == "U")["win"]; nP = _C6(r["psca|wtl"] for r in _H if r["model"] == "P")["win"]
    claim("W1", "abstract", f"in all {nU} timing settings of the uniform-displacement model and {nP} of 576 in the per-tone model", [str(nU), str(nP)], _HG, doc=_TX)
    claim("W2", "abstract", f"and {abs(max(b)):.0f}--{abs(min(b)):.0f}\\% lower than the best of the other 17 references", [f"{abs(max(b)):.0f}", f"{abs(min(b)):.0f}"], _HG, doc=_TX)
    lo, hi = _rng(_BIG, "psca", "P"); l5, h5 = _rng(_BIG, "v5", "P")
    claim("W3", "abstract", f"it is better than PSCA in all 36 settings (by {abs(hi):.0f}--{abs(lo):.0f}\\%) and than v5 by {abs(h5):.0f}--{abs(l5):.0f}\\%", [f"{abs(hi):.0f}", f"{abs(lo):.0f}", f"{abs(h5):.0f}", f"{abs(l5):.0f}"], _SG, doc=_TX)
    claim("W4", "abstract", f"it plans {x:.0f} times faster than v5 at 20\\,000 atoms in the uniform model ({a6:.0f}\\,ms)", [f"{x:.0f}", f"{a6:.0f}"], _SG, doc=_TX)
    wU = max(float(r["psca|rel"]) for r in _BIG if r["model"] == "U")
    claim("W5", "abstract", f"(by up to {wU:.0f}\\%)", [f"{wU:.0f}"], _SG, doc=_TX)
    claim("W6", "Sec. v6", f"$+4.3$, $+10.4$ and $+22.1\\%$ at 10\\,900", [v.lstrip("+") for v in vals], _SG, doc=_TX)
    claim("W7", "Sec. v6", f"$\\times{x:.1f}$ [{xl:.1f}, {xh:.1f}] at 20\\,000 ({a5:.1f}\\,ms $\\to$ {a6:.1f}\\,ms)", [f"{x:.1f}", f"{xl:.1f}", f"{xh:.1f}", f"{a5:.1f}", f"{a6:.1f}"], _SG, doc=_TX)
    claim("W8", "Sec. v6", f"$+{float(reg[0]['v5|rel']):.1f}\\%$ [{float(reg[0]['v5|lo']):.1f}, {float(reg[0]['v5|hi']):.1f}]",
          [f"{float(reg[0]['v5|rel']):.1f}", f"{float(reg[0]['v5|lo']):.1f}", f"{float(reg[0]['v5|hi']):.1f}"], _SG, doc=_TX)
    lo, hi = _rng(_BIG, "psca", "P")
    claim("W9", "Sec. v6", f"v6 is better than PSCA in all 36 cells by {abs(hi):.1f}--{abs(lo):.1f}\\%, than v5 by {abs(h5):.1f}--{abs(l5):.1f}\\%",
          [f"{abs(hi):.1f}", f"{abs(lo):.1f}", f"{abs(h5):.1f}", f"{abs(l5):.1f}"], _SG, doc=_TX)
    pl = [r for r in _H if r["model"] == "P" and r["psca|wtl"] == "loss"][0]
    claim("W10", "Sec. v6", f"($+{float(pl['psca|rel']):.1f}\\%$ [{float(pl['psca|lo']):.1f}, {float(pl['psca|hi']):.1f}]",
          [f"{float(pl['psca|rel']):.1f}", f"{float(pl['psca|lo']):.1f}", f"{float(pl['psca|hi']):.1f}"], _HG + f" ({pl['profile']})", doc=_TX)

    # ---- HiPARS (results/m7, test set 2)
    _HN = os.path.join(RES, "m7", "hipars_numbers.json")
    if os.path.exists(_HN):
        _J = _json6 = __import__("json").load(open(_HN))
        sw = _J["sweep"]; rg = _J["sweep_range"]; bg = _J["scal_big"]; bgr = _J["scal_big_range"]; sm = _J["scal_small"]
        claim("H6R1", "README HiPARS 1k", f"| ~1k atoms, 576 timing cells | {sw[0]} / {sw[1]} / {sw[2]} | +{rg[0]:.1f} … +{rg[1]:.1f} %",
              [f"{rg[0]:.1f}", f"{rg[1]:.1f}"], "results/m7/hipars_numbers.json", doc="README.md")
        claim("H6R2", "README HiPARS 1k-5.5k", f"| 1k–5.5k atoms, 72 cells | {sm[0]} / {sm[1]} / {sm[2]} |", [str(sm[2])], "hipars_numbers.json", doc="README.md")
        claim("H6R3", "README HiPARS 10k+", f"| 10k–24k atoms, 36 cells | {bg[0]} / {bg[1]} / {bg[2]} | {_m(bgr[0])} … {_m(bgr[1])} %",
              [_m(bgr[0]), _m(bgr[1])], "hipars_numbers.json", doc="README.md")
        claim("H6W1", "paper HiPARS", f"v6 loses {rg[0]:.0f}--{rg[1]:.0f}\\% more atoms than HiPARS", [f"{rg[0]:.0f}", f"{rg[1]:.0f}"], "hipars_numbers.json", doc="paper/main.tex")
        claim("H6W2", "paper HiPARS", f"v6 wins all 36 cells by {abs(bgr[1]):.0f}--{abs(bgr[0]):.0f}\\%", [f"{abs(bgr[1]):.0f}", f"{abs(bgr[0]):.0f}"], "hipars_numbers.json", doc="paper/main.tex")
        claim("H6W3", "paper HiPARS", f"(v6 wins {sm[0]}, ties {sm[1]} and loses {sm[2]} of the 72 cells", [str(sm[0]), str(sm[2])], "hipars_numbers.json", doc="paper/main.tex")
