# Executed by check_claims.py (exec) — AtomSort v7, TEST SET 3 numbers only (results/m7/v7_numbers.json,
# written by experiments/m7/report_v7.py). Ids: 7R* README, 7Q* V7_REPORT.md, 7W* paper/main.tex, 7X* paper_qec/main.tex.
import json as _j7
_N7 = os.path.join(RES, "m7", "v7_numbers.json")
if os.path.exists(_N7):
    _D7 = _j7.load(open(_N7))
    _SRC7 = "results/m7/v7_numbers.json"

    def _t7(k):
        return " / ".join(str(x) for x in _D7[k])

    def _u7(x):
        return f"{x:+.1f}".replace("-", "−")

    def _r7(k):
        lo, hi = _D7[k + "|range"]
        return _u7(lo), _u7(hi)

    _B = {"1k": "B|heldout|all|hipars", "mid": "B|scaling|1k–5.5k atoms|hipars",
          "big": "B|scaling|10k–24k atoms|hipars", "tg": "B|targets|all|hipars"}
    for cid, lab, k in (("7R1", "~1k atoms (12 cells)", _B["1k"]), ("7R2", "1k–5.5k atoms (36 cells)", _B["mid"]),
                        ("7R4", "odd shapes (12 cells)", _B["tg"])):
        lo, hi = _r7(k)
        claim(cid, "README v7 table", f"| {lab} | {_t7(k)} ({lo} … {hi} %)", [_t7(k), lo, hi], _SRC7, doc="README.md")
    lo, hi = _r7(_B["big"])
    claim("7R3", "README v7 table", f"| 10k–24k atoms (36 cells) | **{_t7(_B['big'])} ({lo} … {hi} %)**", [_t7(_B["big"]), lo, hi], _SRC7, doc="README.md")
    v6lo, v6hi = _D7["B|heldout|all|v6|range"]
    claim("7R5", "README v7 vs v6", f"(v6: −{abs(v6hi):.0f} … −{abs(v6lo):.0f} %)", [f"{abs(v6hi):.0f}", f"{abs(v6lo):.0f}"], _SRC7, doc="README.md")
    nps = sum(_D7[f"A|scal|{m}|{s}|psca"][0] for m in "UP" for s in ("small", "big"))
    claim("7R6", "README without gap", f"beats psca-multi in {nps} of 144 size-series cells", [str(nps)], _SRC7, doc="README.md")
    claim("7R7", "README U gap", f"+{_D7['A|scal|U|big|psca|range'][1]:.1f} % at loading 0.55", [f"{_D7['A|scal|U|big|psca|range'][1]:.1f}"], _SRC7, doc="README.md")
    # ---- V7_REPORT.md
    for cid, row, k in (("7Q1", "**0 / 0 / 12**", _B["1k"]), ("7Q2", "21 / 2 / 13", _B["mid"]), ("7Q3", "**36 / 0 / 0**", _B["big"]), ("7Q4", "4 / 0 / 8", _B["tg"])):
        w = _t7(k)
        claim(cid, "V7 report table", row.replace(row.strip("*"), w), [w], _SRC7, doc="results/m7/V7_REPORT.md")
    claim("7Q5", "V7 report A", f"psca-multi {_t7('A|sweep|U|psca')} (U) and {_t7('A|sweep|P|psca').replace(' / ', '/')} (P)".replace(" / ", "/"),
          [_t7('A|sweep|U|psca').replace(" / ", "/"), _t7('A|sweep|P|psca').replace(" / ", "/")], _SRC7, doc="results/m7/V7_REPORT.md")
    claim("7Q6", "V7 report U fix", f"({_D7['A|scal|U|big|v6|range'][0]:.1f} % vs v6".replace("-", "−"), [f"{abs(_D7['A|scal|U|big|v6|range'][0]):.1f}"], _SRC7, doc="results/m7/V7_REPORT.md")
    # ---- paper/main.tex
    h1, h2 = _D7[_B["1k"] + "|range"]; g1, g2 = _D7[_B["big"] + "|range"]
    claim("7W1", "paper v7 abstract", f"loses {abs(v6hi):.0f}--{abs(v6lo):.0f}\\% fewer atoms than v6 at about 1000 atoms and {abs(g2):.0f}--{abs(g1):.0f}\\% fewer than HiPARS",
          [f"{abs(v6hi):.0f}", f"{abs(v6lo):.0f}", f"{abs(g2):.0f}", f"{abs(g1):.0f}"], _SRC7, doc="paper/main.tex")
    claim("7W2", "paper v7 section", f"loses all 12 cells at about 1000 atoms (by {h1:.1f}--{h2:.1f}\\%", [f"{h1:.1f}", f"{h2:.1f}"], _SRC7, doc="paper/main.tex")
    w, t, l = _D7[_B["mid"]]
    claim("7W3", "paper v7 section", f"({w} wins, {t} ties and {l} losses over 1000--5500 atoms)", [str(w), str(t), str(l)], _SRC7, doc="paper/main.tex")
    claim("7W4", "paper v7 section", f"beats psca-multi in {nps} of 144 cells", [str(nps)], _SRC7, doc="paper/main.tex")
    claim("7W5", "paper v7 section", f"by {abs(g2):.0f}--{abs(g1):.0f}\\%: HiPARS plans", [f"{abs(g2):.0f}", f"{abs(g1):.0f}"], _SRC7, doc="paper/main.tex")
    # ---- paper_qec/main.tex
    claim("7X1", "QEC paper v7", f"it is {abs(v6hi):.0f}--{abs(v6lo):.0f}\\% better than v6 at about 1000 atoms and {abs(g2):.0f}--{abs(g1):.0f}\\% better than HiPARS",
          [f"{abs(v6hi):.0f}", f"{abs(v6lo):.0f}", f"{abs(g2):.0f}", f"{abs(g1):.0f}"], _SRC7, doc="paper_qec/main.tex")
