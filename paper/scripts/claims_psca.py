# Executed by check_claims.py (exec) — PSCA reference benchmark (reference planner #18, Tian et al. 2023).
# Every value is recomputed from the data files named in `source` and must appear verbatim in the quoted text of the
# report named by doc= (results/m4/PSCA_REPRODUCTION.md, results/m4/PSCA_BENCHMARK.md, README.md).
# Uses claim() from check_claims.py. PS-ids. psca_numbers.json is written by experiments/m4/psca_report.py from
# psca_closedloop.csv / the plan digests and is used only where recomputation needs the full bootstrap pipeline.
import csv as _csv, json as _json, pickle as _pk
from collections import Counter as _Cn

_M4 = os.path.join(RES, "m4")
_REP, _BEN, _RMD = "results/m4/PSCA_REPRODUCTION.md", "results/m4/PSCA_BENCHMARK.md", "README.md"
if os.path.exists(os.path.join(_M4, "psca_reproduction.json")) and os.path.exists(os.path.join(ROOT, _BEN)):
    _R = _json.load(open(os.path.join(_M4, "psca_reproduction.json")))
    _D = "calibrated (one transfer/row, exact balance) [default]"
    _paper = {2: 160.0, 3: 110, 5: 65, 10: 40, 15: 29.61}
    _worst = 0.0
    for _dop, _pid in ((2, "PS1"), (15, "PS2")):
        _v = _R["f2c"][_D][str(_dop)]
        _d = 100 * (_v["mean"] / _paper[_dop] - 1)
        claim(_pid, f"Fig. 2c, DOP {_dop}", f"{_v['mean']:.2f} ± {_v['se']:.2f} | {_d:+.1f} %",
              [f"{_v['mean']:.2f}", f"{_v['se']:.2f}", f"{_d:+.1f}"], "results/m4/psca_reproduction.json (f2c, default reading)",
              doc=_REP)
    _worst = max(abs(100 * (_R["f2c"][_D][str(d)]["mean"] / _paper[d] - 1)) for d in _paper)
    claim("PS3", "Fig. 2c, worst deviation", f"Largest deviation from the paper over the five DOPs it reports: **{_worst:.1f} %**",
          [f"{_worst:.1f}"], "results/m4/psca_reproduction.json", doc=_REP)
    (_e1, _s1), (_e2, _s2) = _R["paper_f3a_digitized"]["fits"]["power"], _R["paper_f3a_digitized"]["fits"]["power_offset"]
    claim("PS4", "Fig. 3a fits of the paper's own points", f"| **paper, read off Fig. 3a** | {_e1:.3f} ± {_s1:.3f} | {_e2:.2f} ± {_s2:.2f} |",
          [f"{_e1:.3f}", f"{_e2:.2f}"], "results/m4/psca_reproduction.json (paper_f3a_digitized)", doc=_REP)

    # ---- timing sweep (psca_sweep_grid.csv)
    _G = list(_csv.DictReader(open(os.path.join(_M4, "psca_sweep_grid.csv"))))

    def _wtl(lab, m):
        return _Cn(r[f"{lab}|wtl"] for r in _G if r["model"] == m)

    def _rng(lab, m):
        v = [float(r[f"{lab}|rel"]) for r in _G if r["model"] == m]
        return min(v), max(v)

    for _pid, _name, _lab in (("PS5", "PSCA best (oracle per cell)", "psca_best"), ("PS6", "PSCA DOP 7", "psca_dop7")):
        cu, cp = _wtl(_lab, "U"), _wtl(_lab, "P")
        (au, bu), (ap, bp) = _rng(_lab, "U"), _rng(_lab, "P")
        snip = (f"| {_name} | {cu['win']}/{cu['tie']}/{cu['loss']} | {cp['win']}/{cp['tie']}/{cp['loss']} | "
                f"{au:+.1f}…{bu:+.1f}% | {ap:+.1f}…{bp:+.1f}% |")
        claim(_pid, "Sec. 3 sweep table", snip, [cu["win"], cp["win"], cp["loss"], f"{ap:+.1f}", f"{bp:+.1f}"],
              "results/m4/psca_sweep_grid.csv", doc=_BEN)
    cp = _wtl("psca_best", "P"); cu = _wtl("psca_best", "U")
    claim("PS7", "Summary", f"**P model v5 wins only {cp['win']}, ties {cp['tie']} and loses {cp['loss']}**",
          [cp["win"], cp["tie"], cp["loss"]], "results/m4/psca_sweep_grid.csv", doc=_BEN)
    _slow = [r for r in _G if r["model"] == "P" and float(r["p"]) <= 0.55 and float(r["ramp_us"]) >= 175]
    _sl = sum(r["psca_best|wtl"] == "loss" for r in _slow)
    claim("PS8", "Summary", f"with ramps ≥ 175 µs, PSCA-multi wins {_sl} of {len(_slow)} cells", [_sl, len(_slow)],
          "results/m4/psca_sweep_grid.csv", doc=_BEN)
    # ---- scaling (psca_scaling_grid.csv)
    _S = list(_csv.DictReader(open(os.path.join(_M4, "psca_scaling_grid.csv"))))
    _bp = [r for r in _S if r["model"] == "P" and float(r["atoms"]) > 2500]
    _bl = sum(r["psca_best|wtl"] == "loss" for r in _bp)
    _bm = max(float(r["psca_best|rel"]) for r in _bp)
    claim("PS9", "Summary", f"PSCA-multi beats v5 in {_bl} of the {len(_bp)} P-model scaling cells with more than 2500 atoms, by up to {_bm:+.1f} %",
          [_bl, len(_bp), f"{_bm:+.1f}"], "results/m4/psca_scaling_grid.csv", doc=_BEN)
    # ---- pick-ups / moves vs Tetris (plan digests, if present locally)
    _pk1, _pk2 = os.path.join(RES, "m3", "cands_heldout.pkl"), os.path.join(_M4, "psca_heldout.pkl")
    if os.path.exists(_pk1) and os.path.exists(_pk2):
        _a = {(r["model"], r["p"], r["seed"]): r for r in _pk.load(open(_pk1, "rb"))["results"]}
        _b = _pk.load(open(_pk2, "rb"))["results"]
        _hd, _mv = [], []
        for _p in (0.5, 0.55, 0.6):
            _rs = [r for r in _b if r["model"] == "P" and r["p"] == _p]
            _t = np.mean([_a[("P", _p, r["seed"])]["cands"]["tetris"].n_handoffs for r in _rs])
            _hd.append(100 * (1 - np.mean([r["cands"]["psca-multi"].n_handoffs for r in _rs]) / _t))
            _tm = np.mean([_a[("P", _p, r["seed"])]["cands"]["tetris"].n_moves for r in _rs])
            _mv.append(100 * (1 - np.mean([r["cands"]["psca-multi"].n_moves for r in _rs]) / _tm))
        claim("PS10", "Summary", f"It needs {min(_hd):.0f}–{max(_hd):.0f} % fewer pick-ups than our Tetris re-implementation",
              [f"{min(_hd):.0f}", f"{max(_hd):.0f}"], "results/m3/cands_heldout.pkl + results/m4/psca_heldout.pkl (n_handoffs)", doc=_BEN)
        claim("PS11", "Summary", f"in the P model, {min(_mv):.0f}–{max(_mv):.0f} % fewer AOD moves",
              [f"{min(_mv):.0f}", f"{max(_mv):.0f}"], "same pickles (n_moves)", doc=_BEN)
    # ---- named presets, closed loop, targets (psca_numbers.json, written by psca_report.py)
    _N = _json.load(open(os.path.join(_M4, "psca_numbers.json")))
    _k = "named|darmstadt|P|0.5|psca-multi|"
    claim("PS12", "Sec. 1 Darmstadt P", f"{_N[_k + 'rel']:+.1f} [{_N[_k + 'lo']:+.1f}, {_N[_k + 'hi']:+.1f}]",
          [f"{_N[_k + 'rel']:+.1f}"], "results/m4/psca_numbers.json (from the held-out digests and idle timing)", doc=_BEN)
    claim("PS13", "Summary", f"Barredo {int(_N['cl|barredo|win'])}/{int(_N['cl|barredo|tie'])}/{int(_N['cl|barredo|loss'])}",
          [int(_N["cl|barredo|loss"])], "results/m4/psca_numbers.json (from results/m4/psca_closedloop.csv)", doc=_BEN)
    claim("PS14", "Summary", f"and so does v5 ({int(_N['targets|v5_errors'])} errors in {int(_N['targets|v5_cases'])} (array, timing) cases)",
          [int(_N["targets|v5_errors"]), int(_N["targets|v5_cases"])], "results/m4/psca_numbers.json (from results/m4/psca_targets.pkl)", doc=_BEN)
    # ---- README paragraph
    _d7 = [float(r["psca_dop7|rel"]) for r in _G]
    claim("PS15", "README results", f"(v5 −{abs(max(_d7)):.0f} to −{abs(min(_d7)):.0f} %)", [f"{abs(max(_d7)):.0f}", f"{abs(min(_d7)):.0f}"],
          "results/m4/psca_sweep_grid.csv (psca_dop7|rel)", doc=_RMD)
    claim("PS16", "README results", f"**P model v5 wins only {cp['win']} of 576 timing cells, ties {cp['tie']} and loses {cp['loss']}**",
          [cp["win"], cp["tie"], cp["loss"]], "results/m4/psca_sweep_grid.csv", doc=_RMD)
    claim("PS17", "README results", f"(by up to {_rng('psca_best', 'P')[1]:.0f} %, mostly", [f"{_rng('psca_best', 'P')[1]:.0f}"],
          "results/m4/psca_sweep_grid.csv", doc=_RMD)
    claim("PS18", "README results", f"(by up to {_bm:.0f} %). In the U model v5", [f"{_bm:.0f}"], "results/m4/psca_scaling_grid.csv", doc=_RMD)
    claim("PS19", "README results", f"wins {cu['win']} of 576.", [cu["win"]], "results/m4/psca_sweep_grid.csv", doc=_RMD)
