"""
PSCA fidelity check (Step 1): reproduce the algorithm-level move counts of Tian et al., PRApplied 19, 034048 (2023).

  python -m experiments.m4.psca_reproduction [--iters 10000]

Move = one AOD move (one line, <= DOP tweezers), the paper's unit.  No loss, no timing.  Per-tone (P) move model,
because that is the paper's hardware.  Instances use their own seed namespace (rng([seed, 2209, L, Lb, 1000 p])),
disjoint from every dev / held-out set.

Paper targets (arXiv:2209.08038 v2):
  F2c  15x15 compact target from a 20x20 base, 75 % loading, 10 000 loadings: <moves> = 160.0(2) at DOP 2 and
       29.61(3) at DOP 15 (histogram also shows DOP 3, 5, 10; we read their centres off the figure: ~110, ~65, ~40).
  F2b  compact targets, 75 % loading, up to 15 tweezers: <moves> ~ N^0.48(2).
  F3a  geometry and loading (55 %) of Ebadi et al. 2021 (MTA1): <moves> ~ N^0.388(2).
Base-array sizes for F2b / F3a are not given in the paper; the assumptions are stated in the report.
"""
from __future__ import annotations
import argparse, json, math, os, time
import numpy as np

from atomsort.config import Config
from atomsort.model import centered_rect
from atomsort.planners.psca import plan_psca

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m4")
CFG = Config(uniform_displacement=False)
READINGS = {
    "calibrated (one transfer/row, exact balance) [default]": dict(balance="exact", transfer="one"),
    "one transfer/row, deficit-only": dict(balance="deficit", transfer="one"),
    "all transfers/row, exact balance": dict(balance="exact", transfer="all"),
    "all transfers/row, deficit-only [psca-multi]": dict(balance="deficit", transfer="all"),
}
DEFAULT = "calibrated (one transfer/row, exact balance) [default]"
PAPER_F2C = {2: (160.0, 0.2, "text"), 15: (29.61, 0.03, "text"), 3: (110, None, "Fig. 2c, read off"),
             5: (65, None, "Fig. 2c, read off"), 10: (40, None, "Fig. 2c, read off")}


def instance(L, Lb_rows, Lb_cols, p, seed, interleaved=False):
    rng = np.random.default_rng([seed, 2209, L, Lb_rows * 1000 + Lb_cols, int(p * 1000)])
    occ = rng.random((Lb_rows, Lb_cols)) < p
    if interleaved:                     # MTA1 layout: target on every other row (rows 1, 3, ...), L columns centred
        t = np.zeros((Lb_rows, Lb_cols), bool)
        c0 = (Lb_cols - L) // 2
        t[1:2 * L:2, c0:c0 + L] = True
        return occ, t
    return occ, centered_rect(Lb_rows, Lb_cols, L, L)


def moves_stats(L, Lb_rows, Lb_cols, p, dop, iters, kw, interleaved=False):
    n, ok = np.empty(iters), np.empty(iters, bool)
    for s in range(iters):
        occ, tgt = instance(L, Lb_rows, Lb_cols, p, s, interleaved)
        pl = plan_psca(occ, tgt, CFG, dop=dop, **kw)
        n[s] = len(pl.moves); ok[s] = pl.info["complete"]
    return dict(mean=float(n.mean()), se=float(n.std(ddof=1) / math.sqrt(iters)), sd=float(n.std(ddof=1)),
                complete=float(ok.mean()), hist=np.bincount(n.astype(int)).tolist())


def fit_exponent(Ns, means):
    x, y = np.log(np.asarray(Ns, float)), np.log(np.asarray(means, float))
    A = np.vstack([x, np.ones_like(x)]).T
    coef, res, *_ = np.linalg.lstsq(A, y, rcond=None)
    dof = max(1, len(x) - 2)
    s2 = float(((y - A @ coef) ** 2).sum()) / dof
    cov = s2 * np.linalg.inv(A.T @ A)
    return float(coef[0]), float(math.sqrt(cov[0, 0]))


# Fig. 3a PSCA points read off the published figure (300 dpi render; about +-0.3 moves). N = 16 ... 400.
PAPER_F3A = {16: 6.2, 25: 8.2, 36: 10.2, 49: 12.1, 64: 14.0, 81: 15.7, 100: 17.4, 121: 19.0, 144: 20.7, 169: 22.3,
             196: 24.0, 225: 25.5, 256: 27.1, 289: 28.6, 324: 30.1, 361: 31.6, 400: 33.1}


def fit_offset(Ns, means):
    """moves = a N^b + c (least squares); returns b and its standard error."""
    from scipy.optimize import curve_fit
    x, y = np.asarray(Ns, float), np.asarray(means, float)
    popt, pcov = curve_fit(lambda n, a_, b_, c_: a_ * n ** b_ + c_, x, y, p0=(2.0, 0.5, 0.0), maxfev=20000)
    return float(popt[1]), float(math.sqrt(pcov[1, 1]))


def fits(pts, Ls):
    """Same procedure for our points and for the digitized paper points: N = 16 ... 400 (L = 4 ... 20, the range of
    the paper's Fig. 3a), pure power law and power law with an additive offset."""
    sel = [L for L in Ls if L >= 4 and L in pts]
    Ns, ms = [pts[L]["N"] for L in sel], [pts[L]["mean"] for L in sel]
    return dict(power=fit_exponent(Ns, ms), power_offset=fit_offset(Ns, ms))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, default=10000)
    ap.add_argument("--scaling-iters", type=int, default=2000)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    plan_psca(*instance(4, 6, 6, 0.75, 0), CFG)          # compile
    R = dict(iters=a.iters, scaling_iters=a.scaling_iters, f2c={}, f2b={}, f3a={})
    # ---- F2c: DOP sweep, every reading ----
    for name, kw in READINGS.items():
        R["f2c"][name] = {}
        dops = (2, 3, 4, 5, 7, 10, 15, 20, None) if name == DEFAULT else (2, 3, 5, 10, 15)
        for dop in dops:
            R["f2c"][name][str(dop)] = moves_stats(15, 20, 20, 0.75, dop, a.iters, kw)
        print(f"F2c {name}: " + ", ".join(f"{k}:{v['mean']:.1f}" for k, v in R["f2c"][name].items()),
              f"({time.time() - t0:.0f}s)", flush=True)
    # ---- F2b: compact targets, 75 %; base side = round(4L/3) (paper: 15 -> 20); DOP 15 (paper) and unlimited ----
    Ls = list(range(2, 21))
    for name in (DEFAULT, "all transfers/row, deficit-only [psca-multi]"):
        for dop in (15, None):
            pts = {}
            for L in Ls:
                Lb = int(round(4 * L / 3))
                st = moves_stats(L, Lb, Lb, 0.75, dop, a.scaling_iters, READINGS[name])
                pts[L] = dict(N=L * L, base=[Lb, Lb], **{k: v for k, v in st.items() if k != "hist"})
            key = f"{name} | DOP {dop or 'unlimited'}"
            R["f2b"][key] = dict(points=pts, fits=fits(pts, Ls))
            print("F2b", key, R["f2b"][key]["fits"], flush=True)
    # ---- F3a: 55 % loading, Ebadi-2021-like geometries (assumptions), DOP unlimited and 15 ----
    geoms = {"2L rows x L cols, target on alternate rows (MTA1 layout)": lambda L: (2 * L, L, True),
             "2L rows x L cols": lambda L: (2 * L, L),
             "2L rows x (L+2) cols": lambda L: (2 * L, L + 2),
             "square, side round(sqrt(2) L)": lambda L: (int(round(math.sqrt(2) * L)),) * 2}
    for gname, g in geoms.items():
        for dop in (None, 15):
            pts = {}
            for L in Ls:
                gg = g(L)
                br, bc = gg[0], gg[1]
                st = moves_stats(L, br, bc, 0.55, dop, a.scaling_iters, READINGS[DEFAULT], len(gg) > 2)
                pts[L] = dict(N=L * L, base=[br, bc], **{k: v for k, v in st.items() if k != "hist"})
            key = f"{gname} | DOP {dop or 'unlimited'}"
            R["f3a"][key] = dict(points=pts, fits=fits(pts, Ls))
            print("F3a", key, R["f3a"][key]["fits"], flush=True)
    R["paper_f3a_digitized"] = dict(points=PAPER_F3A, fits=fits({int(math.isqrt(n)): dict(N=n, mean=v)
                                                                 for n, v in PAPER_F3A.items()}, Ls))
    R["seconds"] = time.time() - t0
    json.dump(R, open(os.path.join(OUT, "psca_reproduction.json"), "w"), indent=1)
    report()                                                # from the JSON (string keys)


def report(R=None):
    if R is None:
        R = json.load(open(os.path.join(OUT, "psca_reproduction.json")))
    f = R["f2c"][DEFAULT]
    L = ["# PSCA reproduction (fidelity check, Step 1)", "",
         "Tian et al., *Parallel assembly of arbitrary defect-free atom arrays with a multitweezer algorithm*, "
         "PRApplied 19, 034048 (2023), arXiv:2209.08038. Our implementation: `atomsort/planners/psca.py`. "
         "Script: `python -m experiments.m4.psca_reproduction` → `results/m4/psca_reproduction.json`.", "",
         "Move = one AOD move (one row or column, at most DOP mobile tweezers), the paper's unit. Per-tone (P) "
         "move model, square lattice (the paper's lattice is triangular; in lattice coordinates the two AOD axes "
         "play the same role, so move *counts* are unaffected, only physical distances). No loss, no timing. "
         f"{R['iters']} random loadings per point (as in the paper), mean ± standard error.", "",
         "## 1. 15 × 15 target from a 20 × 20 base, 75 % loading (paper Fig. 2c)", "",
         "| DOP | paper | ours (default reading) | difference | target filled |", "|---|---|---|---|---|"]
    worst = 0.0
    for dop, v in f.items():
        d = None if dop == "None" else int(dop)
        pp = PAPER_F2C.get(d)
        if pp:
            diff = 100 * (v["mean"] / pp[0] - 1)
            worst = max(worst, abs(diff))
            ptxt = f"{pp[0]}" + (f"({int(round(pp[1] * 10 ** (len(str(pp[0]).split('.')[-1]))))})" if pp[1] else "") + \
                   ("" if pp[2] == "text" else " (read off Fig. 2c)")
            dtxt = f"{diff:+.1f} %"
        else:
            ptxt, dtxt = "—", "—"
        L.append(f"| {dop if d else 'unlimited'} | {ptxt} | {v['mean']:.2f} ± {v['se']:.2f} | {dtxt} | {v['complete']:.4f} |")
    L += ["", f"Largest deviation from the paper over the five DOPs it reports: **{worst:.1f} %** "
          "(criterion: ≤ ~15 %).", "",
          "### Which reading of the row-sorting step", "",
          "The paper describes row sorting in words only (Sec. III A): rows nearest half-filled first, each row sort "
          "\"aims to help the columns that are most in need of atoms\", and afterwards \"each column has the same "
          "number of atoms as required\". Two details are open: how many atoms one row sort transfers, and whether "
          "surplus atoms of target columns are also pushed out (exact balance). We implemented four readings and "
          "chose, BEFORE any benchmark run, the one that reproduces Fig. 2c:", "",
          "| reading | DOP 2 | 3 | 5 | 10 | 15 | worst deviation |", "|---|---|---|---|---|---|---|"]
    for name, rr in R["f2c"].items():
        vals = [rr[str(d)]["mean"] for d in (2, 3, 5, 10, 15)]
        dev = max(abs(100 * (rr[str(d)]["mean"] / PAPER_F2C[d][0] - 1)) for d in (2, 3, 5, 10, 15))
        L.append(f"| {name} | " + " | ".join(f"{x:.1f}" for x in vals) + f" | {dev:.0f} % |")
    L += ["| paper | 160.0 | ~110 | ~65 | ~40 | 29.61 | |", "",
          "Only the default reading is within 15 % at every DOP. The others need *fewer* moves than the paper "
          "reports, so they are not weaker variants of PSCA. The loosest one (`psca-multi`: every transfer a row "
          "allows, deficits only) is benchmarked alongside the default, and \"best PSCA\" is the best of all "
          "variants and DOPs.", "",
          "The remaining gap at low DOP (ours −13 % at DOP 2 and 3) means that the paper's line moves carry slightly "
          "more atoms than ours. The most likely cause is that our row sort shifts fewer atoms per transfer: we take "
          "the donor nearest the receiving column (the paper does not say how it picks donors). At DOP ≥ 5 the "
          "agreement is within 10 %.", "",
          "## 2. Scaling of the number of moves with target size N = L² (75 % loading; paper Fig. 2b)", "",
          "The paper gives no base-array size for this sweep; we keep its 20 : 15 ratio (base side = round(4L/3)). "
          f"{R['scaling_iters']} loadings per point. Exponent b from fits over N = 16…400 (L = 4…20), ± standard "
          "error: pure power law moves = a N^b, and power law with offset moves = a N^b + c.", "",
          "| reading | DOP | b (pure power) | b (with offset) | moves at N = 100 / 225 / 400 | paper |",
          "|---|---|---|---|---|---|"]
    for key, rr in R["f2b"].items():
        name, dop = key.split(" | ")
        (e1, s1), (e2, s2) = rr["fits"]["power"], rr["fits"]["power_offset"]
        P_ = rr["points"]
        L.append(f"| {name} | {dop.replace('DOP ', '')} | {e1:.3f} ± {s1:.3f} | {e2:.2f} ± {s2:.2f} | "
                 f"{P_['10']['mean']:.1f} / {P_['15']['mean']:.1f} / {P_['20']['mean']:.1f} | 0.48(2); "
                 "≈ 16 / ≈ 25 / ≈ 35 read off Fig. 2b |")
    L += ["", "With DOP 15, targets wider than 15 sites need two moves per column compression, so above N = 225 "
          "the count jumps (≈ 53 moves at N = 400). The paper's Fig. 2b shows ≈ 35 at N = 400, which matches our "
          "unlimited-DOP numbers. The paper's \"up to 15 simultaneous mobile tweezers\" most likely describes "
          "how many were used at N = 225, not a cap applied at every N.", "",
          "## 3. Scaling in the MTA1 comparison (55 % loading, Ebadi et al. 2021 geometry; paper Fig. 3a)", "",
          "The paper gives only \"the geometry and initial loading probability (55 %) from Ref. [1]\" (target rows "
          "interleaved with reservoir rows, about 2 sites per target site). PSCA uses a compact central target, so we "
          "tried three base geometries with that 2 : 1 site ratio. We also read the paper's 17 PSCA points off "
          "Fig. 3a and fitted them with exactly the same procedure.", "",
          "| points | b (pure power) | b (with offset) | moves at N = 16 / 100 / 225 / 400 | filled at N = 400 |",
          "|---|---|---|---|---|"]
    pf = R["paper_f3a_digitized"]
    (e1, s1), (e2, s2) = pf["fits"]["power"], pf["fits"]["power_offset"]
    L.append(f"| **paper, read off Fig. 3a** | {e1:.3f} ± {s1:.3f} | {e2:.2f} ± {s2:.2f} | 6.2 / 17.4 / 25.5 / 33.1 | — |")
    for key, rr in R["f3a"].items():
        (e1, s1), (e2, s2) = rr["fits"]["power"], rr["fits"]["power_offset"]
        P_ = rr["points"]
        L.append(f"| ours: {key} | {e1:.3f} ± {s1:.3f} | {e2:.2f} ± {s2:.2f} | "
                 f"{P_['4']['mean']:.1f} / {P_['10']['mean']:.1f} / {P_['15']['mean']:.1f} / {P_['20']['mean']:.1f} | "
                 f"{P_['20']['complete']:.3f} |")
    L += ["", "The paper states N^0.388(2). A pure power-law fit to its own plotted points does not give that number "
          "(row \"paper, read off\"), so the quoted exponent must come from a different fit, most likely one "
          "with an offset. The fair test is therefore our points against the paper's points, fitted the same way."]
    L += ["", "## Note on the task statement", "",
          "The task asked for \"≈ N^0.39 for compact arrays at 75 % loading\". In the paper, N^0.388(2) is the "
          "PSCA exponent in the MTA1 comparison (55 % loading, Ebadi geometry, Fig. 3a). For compact arrays at 75 % "
          "loading (Fig. 2b) the paper reports N^0.48(2). We followed the paper and report both (logged in "
          "DEVIATIONS.md).", ""]
    open(os.path.join(OUT, "PSCA_REPRODUCTION.md"), "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
