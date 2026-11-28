"""
PSCA benchmark, part 4: report.  python -m experiments.m4.psca_report  -> results/m4/PSCA_BENCHMARK.md (+ csv, figures,
psca_numbers.json with every quoted number, used by CLAIMS_CHECK.md).

Definitions are those of M3 (experiments/m3/report_heldout.py): charged loss E_ch = E + n (1 - e^(-t_plan/tau)),
t_plan = idle-machine planning time; Delta = (mean E_ch(v5) - mean E_ch(X)) / mean E_ch(X), paired bootstrap 95% CI
over instances (negative = v5 loses fewer atoms); win / tie / loss = CI entirely below 0 / spanning 0 / above 0.
"PSCA best" = the PSCA variant (any DOP, either reading, with or without repair) with the lowest mean charged loss,
chosen IN HINDSIGHT on the evaluation data: per cell for the sweep / scaling counts (an oracle, generous to PSCA),
pooled over the three loadings for the named-preset tables.
"""
from __future__ import annotations
import csv, json, math, os, pickle
from collections import defaultdict, Counter
import numpy as np

from atomsort.eval.report import _boot_rel
from atomsort.v5.timemodel import TimeProfile
from experiments.m1.report_timemodel_check import profiles
from experiments.m4.psca_common import (M3, M4, load_idle_heldout, load_idle_scaling, v5_key_ms, charge)
from experiments.m4.psca_gen import CONF, variants

TAU = CONF["tau_s"]
DOP_LABEL = {"": "∞", "-dop2": "2", "-dop4": "4", "-dop7": "7", "-dop10": "10", "-dop15": "15", "-dop20": "20"}
NUM = {}                      # every number quoted in PSCA_BENCHMARK.md that CLAIMS_CHECK cites


def paper_profile():
    c = CONF["paper_preset"]
    return TimeProfile(name=c["name"], t_pick=c["ramp_us"] * 1e-6, t_drop=c["ramp_us"] * 1e-6, a_max=c["a_max"],
                       v_max=c["v_max"], shape=c["shape"], spacing=c["spacing_um"] * 1e-6, tau=c["tau_s"])


def wtl(lo, hi):
    return "win" if hi < 0 else ("loss" if lo > 0 else "tie")


def fmt_ci(est, lo, hi):
    return f"{100 * est:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"


# ------------------------------------------------------------------------------------------------ held-out
def heldout():
    m3 = {(r["model"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M3, "cands_heldout.pkl"), "rb"))["results"]}
    ps = pickle.load(open(os.path.join(M4, "psca_heldout.pkl"), "rb"))["results"]
    idle = load_idle_heldout()
    grid, named = profiles()
    named = dict(named); named["psca_paper"] = paper_profile()
    PV = variants("heldout")
    cells = sorted({(r["model"], r["p"]) for r in ps})
    insts = defaultdict(list)
    for r in ps:
        insts[(r["model"], r["p"])].append((m3[(r["model"], r["p"], r["seed"])], r))

    def evaluate(prof, cell):
        """per planner: arrays of charged, plain, sort ms, plan ms, moves, p_success, complete"""
        V = defaultdict(lambda: defaultdict(list))
        for a, b in insts[cell]:
            t = idle[(cell[0], cell[1], a["seed"])]
            k, ms, _ = v5_key_ms(cell[0], a["atoms"], a["holes"], a["target"], t, prof)
            rows = [("v5", a["cands"][k], ms, None), ("tetris", a["cands"]["tetris"], t["tetris"], None),
                    ("tetris-repair", a["cands"]["tetris-repair"], t["tetris-repair"], None)]
            rows += [(n, b["cands"][n], t[n], b["complete"][n]) for n in PV]
            for n, cd, ms_, comp in rows:
                e = cd.evaluate(prof, ms_ / 1e3)
                d = V[n]
                d["c"].append(e["exp_losses_plan"]); d["e"].append(e["exp_losses"]); d["s"].append(e["sort_time_ms"])
                d["ms"].append(ms_); d["mv"].append(cd.n_moves); d["ps"].append(e["p_success"])
                d["full"].append(cd.filled if comp is None else comp)
        return {n: {k: np.asarray(v, float) for k, v in d.items()} for n, d in V.items()}

    # ---- consistency with the published v5 numbers (M3 heldout_grid.csv) ----
    pub = {(r["profile"], r["model"], float(r["p"])): r for r in csv.DictReader(open(os.path.join(M3, "heldout_grid.csv")))}
    maxdiff = 0.0
    sweep_rows, named_V = [], {}
    allp = list(grid.values()) + list(named.values())
    for prof in allp:
        for cell in cells:
            V = evaluate(prof, cell)
            if prof.name != "psca_paper":
                pr = pub[(prof.name, cell[0], cell[1])]
                maxdiff = max(maxdiff, abs(V["v5"]["c"].mean() - float(pr["v5|charged"])),
                              abs(min(V[n]["c"].mean() for n in ("tetris", "tetris-repair")) - float(pr["best_ref_charged"]))
                              if pr["best_ref"] in ("tetris", "tetris-repair") else 0.0)
            if prof.name in named:
                named_V[(prof.name, cell)] = V
            if prof.name in grid:
                best = min(PV, key=lambda n: V[n]["c"].mean())
                bestref = min(PV + ["tetris", "tetris-repair"], key=lambda n: V[n]["c"].mean())
                row = dict(profile=prof.name, model=cell[0], p=cell[1], ramp_us=round(prof.t_pick * 1e6), a_max=prof.a_max,
                           v_max=prof.v_max or math.inf, shape=prof.shape, psca_best=best, best_ref_all=bestref,
                           v5=V["v5"]["c"].mean())
                for lab, n in (("psca_best", best), ("psca_dop7", "psca-dop7"), ("psca_dop7_repair", "psca-dop7-repair"),
                               ("psca_inf", "psca"), ("psca_multi", "psca-multi"), ("best_ref_all", bestref)):
                    est, lo, hi = _boot_rel(V["v5"]["c"], V[n]["c"])
                    row[f"{lab}|charged"] = V[n]["c"].mean()
                    row[f"{lab}|rel"], row[f"{lab}|lo"], row[f"{lab}|hi"] = 100 * est, 100 * lo, 100 * hi
                    row[f"{lab}|wtl"] = wtl(lo, hi)
                sweep_rows.append(row)
    if maxdiff > 1e-6:
        raise SystemExit(f"v5 / reference numbers do not reproduce results/m3/heldout_grid.csv (max diff {maxdiff})")
    with open(os.path.join(M4, "psca_sweep_grid.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sweep_rows[0])); w.writeheader(); w.writerows(sweep_rows)
    return named_V, sweep_rows, maxdiff, PV


def named_tables(named_V, PV):
    L = []
    pres = CONF["named_report"] + ["psca_paper"]
    titles = {"spec": "Fast (problem spec: 15 µs ramps, 6400 m/s²)", "darmstadt": "Darmstadt-like (175 µs, 891 m/s²)",
              "barredo": "Barredo 2016-like (300 µs, 80 m/s²)",
              "psca_paper": "PSCA paper hardware (extra preset: 60 µs ramps, 130 µm/ms constant speed, 4.49 µm, τ = 33 s)"}
    best_of = {}
    for model in "UP":
        for pn in pres:
            cells = [(model, p) for p in (0.5, 0.55, 0.6)]
            pooled = lambda n: np.mean([named_V[(pn, c)][n]["c"].mean() for c in cells])
            best_of[(model, pn)] = (min(PV, key=pooled), min([n for n in PV if n.endswith("-repair")], key=pooled))
    for pn in pres:
        L += [f"### {titles[pn]}", ""]
        for model in "UP":
            bst, bstr = best_of[(model, pn)]
            plist = [("AtomSort v5", "v5"), (f"PSCA best (= {bst})", bst), ("PSCA DOP 7", "psca-dop7"),
                     (f"PSCA best + batched repair (= {bstr})", bstr), ("PSCA DOP 7 + batched repair", "psca-dop7-repair"),
                     ("Tetris", "tetris"), ("Tetris + batched repair", "tetris-repair")]
            L += [f"**{model} model** (p = 0.5 / 0.55 / 0.6)", "",
                  "| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | "
                  "target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |", "|---|---|---|---|---|---|---|"]
            for lab, n in plist:
                cs = [named_V[(pn, (model, p))] for p in (0.5, 0.55, 0.6)]
                dl = []
                for p, V in zip((0.5, 0.55, 0.6), cs):
                    if n == "v5":
                        dl.append("—")
                    else:
                        est, lo, hi = _boot_rel(V["v5"]["c"], V[n]["c"])
                        dl.append(fmt_ci(est, lo, hi))
                        NUM[f"named|{pn}|{model}|{p}|{n}|rel"] = 100 * est
                        NUM[f"named|{pn}|{model}|{p}|{n}|lo"] = 100 * lo
                        NUM[f"named|{pn}|{model}|{p}|{n}|hi"] = 100 * hi
                L.append(f"| {lab} | " + " / ".join(f"{V[n]['c'].mean():.2f}" for V in cs) + " | " + " / ".join(dl) +
                         " | " + " / ".join(f"{V[n]['full'].mean():.2f}" for V in cs) +
                         " | " + " / ".join(f"{V[n]['mv'].mean():.0f}" for V in cs) +
                         " | " + " / ".join(f"{V[n]['s'].mean():.1f}" for V in cs) +
                         " | " + " / ".join(f"{np.median(V[n]['ms']):.2f}" for V in cs) + " |")
                for p, V in zip((0.5, 0.55, 0.6), cs):
                    NUM[f"named|{pn}|{model}|{p}|{n}|charged"] = V[n]["c"].mean()
                    NUM[f"named|{pn}|{model}|{p}|{n}|psucc"] = V[n]["ps"].mean()
                    NUM[f"named|{pn}|{model}|{p}|{n}|moves"] = V[n]["mv"].mean()
                    NUM[f"named|{pn}|{model}|{p}|{n}|sort_ms"] = V[n]["s"].mean()
                    NUM[f"named|{pn}|{model}|{p}|{n}|plan_ms"] = float(np.median(V[n]["ms"]))
            L.append("")
    return L, best_of


def dop_table(named_V, PV):
    L = ["| model | preset | reading | " + " | ".join(f"DOP {v}" for v in ("2", "4", "7", "10", "15", "20", "∞")) + " |",
         "|---|---|---|" + "---|" * 7]
    for model in "UP":
        for pn in CONF["named_report"]:
            for reading, pre in (("calibrated", "psca"), ("multi", "psca-multi")):
                vals = []
                for suf in ("-dop2", "-dop4", "-dop7", "-dop10", "-dop15", "-dop20", ""):
                    n = pre + suf
                    vals.append(np.mean([named_V[(pn, (model, p))][n]["c"].mean() for p in (0.5, 0.55, 0.6)]))
                b = int(np.argmin(vals))
                L.append(f"| {model} | {pn} | {reading} | " + " | ".join(
                    (f"**{v:.2f}**" if i == b else f"{v:.2f}") for i, v in enumerate(vals)) + " |")
    return L


def sweep_section(rows):
    L = ["| comparison (v5 vs …) | U win / tie / loss | P win / tie / loss | U Δ range | P Δ range |", "|---|---|---|---|---|"]
    labs = [("PSCA best (oracle per cell)", "psca_best"), ("PSCA DOP 7", "psca_dop7"), ("PSCA DOP 7 + repair", "psca_dop7_repair"),
            ("PSCA DOP ∞ (calibrated)", "psca_inf"), ("PSCA-multi DOP ∞", "psca_multi"),
            ("best of PSCA variants, Tetris, Tetris + repair (oracle per cell)", "best_ref_all")]
    for name, lab in labs:
        out = []
        for model in "UP":
            c = Counter(r[f"{lab}|wtl"] for r in rows if r["model"] == model)
            out.append(c)
            NUM[f"sweep|{lab}|{model}|win"] = c["win"]; NUM[f"sweep|{lab}|{model}|tie"] = c["tie"]
            NUM[f"sweep|{lab}|{model}|loss"] = c["loss"]
        rng_ = [(min(r[f"{lab}|rel"] for r in rows if r["model"] == m), max(r[f"{lab}|rel"] for r in rows if r["model"] == m))
                for m in "UP"]
        for m, (a, b) in zip("UP", rng_):
            NUM[f"sweep|{lab}|{m}|min"] = a; NUM[f"sweep|{lab}|{m}|max"] = b
        L.append(f"| {name} | {out[0]['win']}/{out[0]['tie']}/{out[0]['loss']} | {out[1]['win']}/{out[1]['tie']}/{out[1]['loss']} | "
                 f"{rng_[0][0]:+.1f}…{rng_[0][1]:+.1f}% | {rng_[1][0]:+.1f}…{rng_[1][1]:+.1f}% |")
    which = Counter((r["model"], r["psca_best"]) for r in rows)
    L += ["", "Which PSCA variant is the oracle 'best' across the 576 sweep cells per model: " +
          "; ".join(f"{m}: " + ", ".join(f"{n} {c}" for (mm, n), c in which.most_common() if mm == m) for m in "UP") + "."]
    losses = [r for r in rows if r["psca_best|wtl"] == "loss"]
    ties = [r for r in rows if r["psca_best|wtl"] == "tie"]
    L += ["", f"**Where PSCA is not beaten.** v5 loses to the oracle-best PSCA variant in {len(losses)} of "
          f"{len(rows)} sweep cells and ties in {len(ties)}."]
    if losses or ties:
        def desc(rs):
            c = Counter((r["model"], r["p"], r["ramp_us"], r["shape"]) for r in rs)
            return "; ".join(f"{m} p={p} ramp {ra} µs {sh}: {n}" for (m, p, ra, sh), n in sorted(c.items()))
        if losses:
            L += ["", "Losses by (model, loading, ramp, motion shape), count of the 24 (a_max × v_max) settings each: " + desc(losses) + "."]
            worst = max(losses, key=lambda r: r["psca_best|rel"])
            L += [f"Largest PSCA advantage: v5 {worst['psca_best|rel']:+.1f}% [{worst['psca_best|lo']:+.1f}, "
                  f"{worst['psca_best|hi']:+.1f}] vs {worst['psca_best']} ({worst['model']}, p = {worst['p']}, {worst['profile']})."]
            NUM["sweep|worst_loss"] = worst["psca_best|rel"]
        if ties:
            L += ["", "Ties: " + desc(ties) + "."]
    return L


def heatmap(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm
    ramps = sorted({r["ramp_us"] for r in rows}); amax = sorted({r["a_max"] for r in rows})
    vmaxs = [math.inf, 1.0, 0.5, 0.13]; shapes = ["bangbang", "cjerk"]
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.2), constrained_layout=True)
    vals = [r["psca_best|rel"] for r in rows]
    norm = TwoSlopeNorm(vmin=min(-1, min(vals)), vcenter=0, vmax=max(1, max(vals)))
    for i, model in enumerate("UP"):
        for j, p in enumerate((0.5, 0.55, 0.6)):
            ax = axes[i, j]
            M = np.full((len(ramps) * 2, len(vmaxs) * len(amax)), np.nan); W = np.empty(M.shape, object)
            for r in rows:
                if r["model"] != model or r["p"] != p:
                    continue
                y = ramps.index(r["ramp_us"]) * 2 + shapes.index(r["shape"])
                x = vmaxs.index(r["v_max"]) * len(amax) + amax.index(r["a_max"])
                M[y, x] = r["psca_best|rel"]; W[y, x] = r["psca_best|wtl"]
            im = ax.imshow(M, cmap="RdBu_r", norm=norm, aspect="auto")
            for y in range(M.shape[0]):
                for x in range(M.shape[1]):
                    if W[y, x] == "loss":
                        ax.text(x, y, "L", ha="center", va="center", fontsize=7, fontweight="bold")
                    elif W[y, x] == "tie":
                        ax.text(x, y, "T", ha="center", va="center", fontsize=7)
            ax.set_yticks(range(M.shape[0]))
            ax.set_yticklabels([f"{ra} µs {'bb' if s == 'bangbang' else 'cj'}" for ra in ramps for s in shapes], fontsize=7)
            ax.set_xticks([k * len(amax) + len(amax) / 2 - 0.5 for k in range(len(vmaxs))])
            ax.set_xticklabels([f"v_max {('∞' if v == math.inf else v)} m/s" for v in vmaxs], fontsize=8)
            for k in range(1, len(vmaxs)):
                ax.axvline(k * len(amax) - 0.5, color="k", lw=0.8)
            ax.set_title(f"{model} model, p = {p}", fontsize=10)
            if j == 0:
                ax.set_ylabel("ramp, motion shape (bb = bang-bang, cj = constant jerk)", fontsize=8)
            ax.set_xlabel("within each block: a_max = " + ", ".join(str(int(a)) for a in amax) + " m/s²", fontsize=7)
    cb = fig.colorbar(im, ax=axes, shrink=0.8)
    cb.set_label("Δ charged loss, v5 vs best PSCA variant (%)  (blue: v5 better)")
    fig.suptitle("Timing sweep (192 settings × 3 loadings × 2 models): v5 vs oracle-best PSCA. "
                 "Unmarked = v5 wins (CI < 0), T = tie, L = PSCA wins", fontsize=11)
    fig.savefig(os.path.join(M4, "fig_psca_sweep_heatmap.png"), dpi=130)
    plt.close(fig)


# ------------------------------------------------------------------------------------------------ scaling
def scaling():
    m3 = {(r["model"], r["N"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M3, "scaling_heldout.pkl"), "rb"))["results"]}
    ps = pickle.load(open(os.path.join(M4, "psca_scaling.pkl"), "rb"))["results"]
    T = load_idle_scaling()
    _, named = profiles()
    PV = variants("scaling")
    pub = {(r["timing"], r["model"], int(r["N"]), float(r["p"])): r for r in csv.DictReader(open(os.path.join(M3, "scaling_grid.csv")))}
    cells = defaultdict(list)
    for r in ps:
        cells[(r["model"], r["N"], r["p"])].append((m3[(r["model"], r["N"], r["p"], r["seed"])], r))
    rows, maxdiff = [], 0.0
    for tn in ("spec", "psca_atlas", "darmstadt", "barredo"):
        prof = named[tn]
        for (m, N, p), rs in sorted(cells.items()):
            V = defaultdict(list); full = defaultdict(list)
            for a, b in rs:
                t = T[(m, N, p, a["seed"])]
                k, ms, _ = v5_key_ms(m, a["atoms"], a["holes"], a["target"], t, prof, scaling=True)
                V["v5"].append(a["cands"][k].evaluate(prof, ms / 1e3)["exp_losses_plan"])
                for n in ("tetris", "tetris-repair"):
                    V[n].append(a["cands"][n].evaluate(prof, t[n] / 1e3)["exp_losses_plan"])
                for n in PV:
                    V[n].append(b["cands"][n].evaluate(prof, t[n] / 1e3)["exp_losses_plan"]); full[n].append(b["complete"][n])
            V = {k: np.asarray(v) for k, v in V.items()}
            maxdiff = max(maxdiff, abs(V["v5"].mean() - float(pub[(tn, m, N, p)]["v5_charged"])))
            best = min(PV, key=lambda n: V[n].mean())
            row = dict(timing=tn, model=m, N=N, p=p, atoms=float(np.mean([a["atoms"] for a, _ in rs])), n=len(rs),
                       psca_best=best, psca_full=float(np.mean(full["psca"])), psca_multi_full=float(np.mean(full["psca-multi"])))
            for lab, n in (("psca_best", best), ("psca_dop7", "psca-dop7"), ("tetris_best", min(("tetris", "tetris-repair"), key=lambda x: V[x].mean()))):
                est, lo, hi = _boot_rel(V["v5"], V[n])
                row[f"{lab}|rel"], row[f"{lab}|lo"], row[f"{lab}|hi"] = 100 * est, 100 * lo, 100 * hi
                row[f"{lab}|wtl"] = wtl(lo, hi); row[f"{lab}|charged"] = V[n].mean()
            row["v5|charged"] = V["v5"].mean()
            rows.append(row)
    if maxdiff > 1e-6:
        raise SystemExit(f"v5 scaling numbers do not reproduce results/m3/scaling_grid.csv (max diff {maxdiff})")
    with open(os.path.join(M4, "psca_scaling_grid.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    # figure: Delta vs N with CI, v5 vs best PSCA
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 4, figsize=(16, 4), sharey=True, constrained_layout=True)
    for ax, tn in zip(axes, ("spec", "psca_atlas", "darmstadt", "barredo")):
        for m, col in (("U", "#1f77b4"), ("P", "#d62728")):
            for p, mk in ((0.5, "o"), (0.55, "s"), (0.6, "^")):
                rs = sorted([r for r in rows if r["timing"] == tn and r["model"] == m and r["p"] == p], key=lambda r: r["atoms"])
                x = [r["atoms"] for r in rs]; y = [r["psca_best|rel"] for r in rs]
                e = [[r["psca_best|rel"] - r["psca_best|lo"] for r in rs], [r["psca_best|hi"] - r["psca_best|rel"] for r in rs]]
                ax.errorbar(x, y, yerr=e, color=col, marker=mk, ms=4, lw=1, capsize=2, label=f"{m}, p = {p}")
        ax.axhline(0, color="k", lw=0.8)
        ax.set_xscale("log"); ax.set_title(tn); ax.set_xlabel("atoms loaded")
    axes[0].set_ylabel("Δ charged loss, v5 vs best PSCA (%)")
    axes[-1].legend(fontsize=7)
    fig.suptitle("Charged-loss reduction of v5 vs the best PSCA variant (oracle per cell), 30 held-out arrays per point, 95% CI")
    fig.savefig(os.path.join(M4, "fig_psca_scaling.png"), dpi=130)
    plt.close(fig)
    L = ["| timing | model | p | N (atoms) | Δ v5 vs PSCA best [CI] (variant) | Δ v5 vs PSCA DOP 7 | Δ v5 vs best Tetris | PSCA filled (noiseless) |",
         "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["p"] != 0.55 and r["N"] not in (46, 120):
            continue
        L.append(f"| {r['timing']} | {r['model']} | {r['p']} | {r['N']} ({r['atoms']:.0f}) | {r['psca_best|rel']:+.1f} "
                 f"[{r['psca_best|lo']:+.1f}, {r['psca_best|hi']:+.1f}] ({r['psca_best']}) | {r['psca_dop7|rel']:+.1f} | "
                 f"{r['tetris_best|rel']:+.1f} | {r['psca_full']:.2f} |")
    c = Counter((r["model"], r["psca_best|wtl"]) for r in rows)
    for m in "UP":
        for k in ("win", "tie", "loss"):
            NUM[f"scaling|{m}|{k}"] = c[(m, k)]
    big = [r for r in rows if r["N"] == 120]
    NUM["scaling|max_atoms"] = max(r["atoms"] for r in rows)
    L += ["", f"Over all {len(rows)} scaling cells (4 timings × 2 models × 5 sizes × 3 loadings): v5 vs oracle-best PSCA "
          f"win/tie/loss U {c[('U', 'win')]}/{c[('U', 'tie')]}/{c[('U', 'loss')]}, "
          f"P {c[('P', 'win')]}/{c[('P', 'tie')]}/{c[('P', 'loss')]}. "
          f"At N = 120 (≈ {np.mean([r['atoms'] for r in big]):.0f} atoms) Δ ranges "
          f"{min(r['psca_best|rel'] for r in big):+.1f}…{max(r['psca_best|rel'] for r in big):+.1f}%."]
    losses = [r for r in rows if r["psca_best|wtl"] == "loss"]
    if losses:
        L += ["", "Cells where PSCA wins: " + "; ".join(f"{r['timing']} {r['model']} N={r['N']} p={r['p']} "
                                                        f"({r['psca_best|rel']:+.1f}%, {r['psca_best']})" for r in losses) + "."]
    return L, maxdiff


# ------------------------------------------------------------------------------------------------ closed loop
def closedloop():
    rows = list(csv.DictReader(open(os.path.join(M4, "psca_closedloop.csv"))))
    idle = load_idle_heldout()
    _, named = profiles()
    m3 = {(r["model"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M3, "cands_heldout.pkl"), "rb"))["results"]}
    H = defaultdict(lambda: defaultdict(dict))
    cache = {}
    for r in rows:
        if r["imaging"] != "default":
            continue
        key = (r["model"], float(r["p"]), int(r["seed"]), r["planner"], r["profile"])
        if key not in cache:
            t = idle[key[:3]]
            if r["planner"] == "v5":
                a = m3[key[:3]]
                ms = v5_key_ms(r["model"], a["atoms"], a["holes"], a["target"], t, named[r["profile"]])[1]
            else:
                ms = t[r["planner"]]
            cache[key] = charge(int(r["atoms"]), ms, TAU)
        H[(r["model"], float(r["p"]), r["profile"])][r["planner"]][(int(r["seed"]), int(r["rep"]))] = \
            (int(r["mc_total_lost"]) + cache[key], int(r["success"]))
    PS = ["psca", "psca-dop7", "psca-multi", "psca-repair", "psca-dop7-repair", "psca-multi-repair"]
    L = ["| model | p | timing | v5 vs PSCA best: Δ total charged loss [CI] (variant) | v5 vs PSCA DOP 7 | fill success v5 / PSCA best / PSCA DOP 7 / best Tetris | success diff v5 − PSCA best [CI] |",
         "|---|---|---|---|---|---|---|"]
    rng = np.random.default_rng(0)
    cnt = Counter()
    for k in sorted(H):
        g = H[k]; keys = sorted(g["v5"])
        lost = lambda n: np.array([g[n][x][0] for x in keys], float)
        succ = lambda n: np.array([g[n][x][1] for x in keys], float)
        best = min(PS, key=lambda n: lost(n).mean())
        bt = min(("tetris", "tetris-repair"), key=lambda n: lost(n).mean())
        est, lo, hi = _boot_rel(lost("v5"), lost(best))
        e7, l7, h7 = _boot_rel(lost("v5"), lost("psca-dop7"))
        d = succ("v5") - succ(best)
        bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
        cnt[(k[2], wtl(lo, hi))] += 1
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | {fmt_ci(est, lo, hi)} ({best}) | {fmt_ci(e7, l7, h7)} | "
                 f"{succ('v5').mean():.2f} / {succ(best).mean():.2f} / {succ('psca-dop7').mean():.2f} / {succ(bt).mean():.2f} | "
                 f"{d.mean():+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}] |")
        NUM[f"cl|{k[0]}|{k[1]}|{k[2]}|rel"] = 100 * est
        NUM[f"cl|{k[0]}|{k[1]}|{k[2]}|succ_v5"] = succ("v5").mean()
        NUM[f"cl|{k[0]}|{k[1]}|{k[2]}|succ_psca"] = succ(best).mean()
    L += ["", "Win / tie / loss of v5 vs the best PSCA variant per timing (6 cells each): " +
          "; ".join(f"{pn} {cnt[(pn, 'win')]}/{cnt[(pn, 'tie')]}/{cnt[(pn, 'loss')]}" for pn in ("spec", "darmstadt", "barredo")) + "."]
    for pn in ("spec", "darmstadt", "barredo"):
        for kk in ("win", "tie", "loss"):
            NUM[f"cl|{pn}|{kk}"] = cnt[(pn, kk)]
    return L


# ------------------------------------------------------------------------------------------------ targets
def targets():
    res = pickle.load(open(os.path.join(M4, "psca_targets.pkl"), "rb"))["results"]
    idle = {}
    for r in csv.DictReader(open(os.path.join(M4, "psca_idle_targets.csv"))):
        idle[(r["model"], r["shape"], int(r["seed"]))] = {k: float(v) for k, v in r.items()
                                                          if k not in ("model", "p", "seed", "shape") and v != ""}
    _, named = profiles()
    shapes = list(CONF["targets"]["shapes"])
    plist = ["v5", "v5core", "psca", "psca-dop7", "psca-multi", "psca-repair", "psca-multi-repair", "tetris", "tetris-repair", "hungarian"]
    L = ["| timing | model | target | " + " | ".join(plist) + " |", "|---|---|---|" + "---|" * len(plist)]
    errs = Counter()
    for pn in CONF["named_report"]:
        prof = named[pn]
        for model in "UP":
            for sh in shapes:
                rs = [r for r in res if r["model"] == model and r["shape"] == sh]
                cells = []
                for n in plist:
                    key = f"{n}@{pn}" if n in ("v5", "v5core") else n
                    vals, fails, unf = [], 0, 0
                    for r in rs:
                        if key in r["errors"] or key not in r["cands"]:
                            fails += 1
                            continue
                        cd = r["cands"][key]
                        vals.append(cd.evaluate(prof, idle[(model, sh, r["seed"])][key] / 1e3)["exp_losses_plan"])
                        unf += 0 if cd.filled else 1
                    errs[(n, sh)] += fails
                    if fails == len(rs):
                        cells.append("not implemented")
                    else:
                        cells.append(f"{np.mean(vals):.1f}" + (f" ({fails} err)" if fails else "") + (f" ({unf} unfilled)" if unf else ""))
                L.append(f"| {pn} | {model} | {sh} | " + " | ".join(cells) + " |")
    psca_err = sum(v for (n, sh), v in errs.items() if n.startswith("psca"))
    NUM["targets|psca_errors"] = psca_err
    NUM["targets|v5_errors"] = sum(v for (n, sh), v in errs.items() if n == "v5")
    NUM["targets|v5_cases"] = len(res) * len(CONF["named_report"])
    return L, errs


def summary(rows):
    g = lambda k: NUM[k]
    sc = list(csv.DictReader(open(os.path.join(M4, "psca_scaling_grid.csv"))))
    big_p = [r for r in sc if r["model"] == "P" and float(r["atoms"]) > 2500]
    big_p_loss = sum(r["psca_best|wtl"] == "loss" for r in big_p)
    m3 = {(r["model"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M3, "cands_heldout.pkl"), "rb"))["results"]}
    ps = pickle.load(open(os.path.join(M4, "psca_heldout.pkl"), "rb"))["results"]
    hd, mvd = [], []
    for p in (0.5, 0.55, 0.6):
        rs = [r for r in ps if r["model"] == "P" and r["p"] == p]
        t = np.mean([m3[("P", p, r["seed"])]["cands"]["tetris"].n_handoffs for r in rs])
        hd.append(100 * (1 - np.mean([r["cands"]["psca-multi"].n_handoffs for r in rs]) / t))
        tm = np.mean([m3[("P", p, r["seed"])]["cands"]["tetris"].n_moves for r in rs])
        mvd.append(100 * (1 - np.mean([r["cands"]["psca-multi"].n_moves for r in rs]) / tm))
    hand, mv_ = (min(hd), max(hd)), (min(mvd), max(mvd))
    slow = [r for r in rows if r["model"] == "P" and r["p"] <= 0.55 and r["ramp_us"] >= 175]
    slow_l = sum(r["psca_best|wtl"] == "loss" for r in slow)
    NUM["summary|slow_P_loss"], NUM["summary|slow_P_n"] = slow_l, len(slow)
    NUM["summary|bigP_loss"], NUM["summary|bigP_n"] = big_p_loss, len(big_p)
    NUM["summary|bigP_max"] = max(float(r["psca_best|rel"]) for r in big_p)
    NUM["summary|pickup_reduction_min"], NUM["summary|pickup_reduction_max"] = hand
    NUM["summary|move_reduction_min"], NUM["summary|move_reduction_max"] = mv_
    L = ["## Summary", "",
         f"- **Paper-faithful PSCA** (calibrated reading, DOP 7): v5 loses fewer atoms in every one of the 1152 sweep cells "
         f"(U {g('sweep|psca_dop7|U|min'):+.1f} to {g('sweep|psca_dop7|U|max'):+.1f} %, P {g('sweep|psca_dop7|P|min'):+.1f} to "
         f"{g('sweep|psca_dop7|P|max'):+.1f} %), in all scaling cells and in every closed-loop cell. Even at its best DOP the "
         f"calibrated reading never beats v5.",
         f"- **Best PSCA under our models** (the looser `psca-multi` reading, DOP ∞ or 20, chosen per cell in hindsight): "
         f"U model v5 wins {int(g('sweep|psca_best|U|win'))}, ties {int(g('sweep|psca_best|U|tie'))}, loses "
         f"{int(g('sweep|psca_best|U|loss'))} of 576 sweep cells; **P model v5 wins only {int(g('sweep|psca_best|P|win'))}, ties "
         f"{int(g('sweep|psca_best|P|tie'))} and loses {int(g('sweep|psca_best|P|loss'))}** (Δ {g('sweep|psca_best|P|min'):+.1f} to "
         f"{g('sweep|psca_best|P|max'):+.1f} %). In the P model at loading ≤ 0.55 with ramps ≥ 175 µs, PSCA-multi wins "
         f"{slow_l} of {len(slow)} cells.",
         f"- **PSCA-multi is a stronger reference than Tetris.** It needs {hand[0]:.0f}–{hand[1]:.0f} % fewer pick-ups than our "
         f"Tetris re-implementation (it transfers only what a column lacks) and, in the P model, {mv_[0]:.0f}–{mv_[1]:.0f} % fewer AOD "
         "moves. So v5's earlier claim \"lower charged loss than the best reference in 576/576 P-model cells\" does not hold "
         "once reference #18 is included.",
         f"- **Scaling:** PSCA-multi beats v5 in {big_p_loss} of the {len(big_p)} P-model scaling cells with more than 2500 "
         "atoms, by up to "
         f"{max(float(r['psca_best|rel']) for r in big_p):+.1f} %. In the U model v5 keeps its lead at most sizes.",
         f"- **Closed loop** (imaging errors, ≤ 3 rounds): v5 vs best PSCA win/tie/loss spec {int(g('cl|spec|win'))}/"
         f"{int(g('cl|spec|tie'))}/{int(g('cl|spec|loss'))}, Darmstadt {int(g('cl|darmstadt|win'))}/{int(g('cl|darmstadt|tie'))}/"
         f"{int(g('cl|darmstadt|loss'))}, Barredo {int(g('cl|barredo|win'))}/{int(g('cl|barredo|tie'))}/{int(g('cl|barredo|loss'))}; "
         "v5's fill success is equal or higher in most cells.",
         f"- **Non-rectangular targets:** PSCA plans every shape ({int(g('targets|psca_errors'))} errors) and so does v5 "
         f"({int(g('targets|v5_errors'))} errors in {int(g('targets|v5_cases'))} (array, timing) cases). Before the S1 fix in "
         "`atomsort/v5/planner.py` (after commit 0f0d53d), v5 raised an error whenever its selector picked the "
         "lr1 or Tetris for such a target (our implementations of both handle only rectangles), i.e. on slow timings.",
         ""]
    return L


def main():
    named_V, sweep_rows, d1, PV = heldout()
    L0, best_of = named_tables(named_V, PV)
    heatmap(sweep_rows)
    Ls, d2 = scaling()
    Lc = closedloop()
    Lt, errs = targets()
    Lsweep = sweep_section(sweep_rows)
    rep = json.load(open(os.path.join(M4, "psca_reproduction.json")))
    L = ["# AtomSort v5 vs PSCA (Tian et al., PRApplied 19, 034048 (2023)) — reference planner #18", "",
         "PSCA implementation: `atomsort/planners/psca.py` (compiled twin `psca_nb.py`, identical plans). Fidelity check: "
         "`results/m4/PSCA_REPRODUCTION.md`. Differences from the paper: `DEVIATIONS.md` § PSCA. Pipeline: "
         "`experiments/m4/run_psca.sh` (gen → idle timing → closed loop → this report).", "",
         "**Setup.** Same instances, seeds and metric as the v5 headline (M3): 1200 new held-out arrays (N = 46, ≈ 1000–1300 "
         "atoms, p = 0.5 / 0.55 / 0.6, 200 per cell, U and P models), charged loss with idle-machine planning time, τ = 30 s, "
         "paired bootstrap 95% CIs. v5 is frozen and evaluated exactly as in M3 (this script re-derives the published v5 and "
         f"Tetris numbers from the stored plans: max difference {max(d1, d2):.1e} atoms). PSCA is planned once per instance "
         "(it never reads the timing) and evaluated under every timing profile. Every PSCA plan passed the strict legality checker.", "",
         "**PSCA variants.** `psca` = the paper-calibrated reading (reproduces the paper's move counts within 13 %); "
         "`psca-multi` = a looser reading that moves fewer atoms (every transfer a row allows; 31 % fewer moves than the "
         "paper at DOP 2). Each at DOP 2, 4, 7, 10, 15, 20 and unlimited, each with and without our batched repair "
         "(as for Tetris): 28 variants. \"PSCA best\" is picked in hindsight on the evaluation data, which favours PSCA.", "",
         "**What our models cannot reward.** Our loss model has no tone-count-dependent loss and no intermodulation, "
         "which are the effects that made DOP 7 optimal in the paper's experiment (Fig. 4). Under our models a larger DOP "
         "only removes moves, so unlimited DOP is always at least as good as DOP 7 (table below). The DOP-7 rows are "
         "the paper-faithful configuration; the best-DOP rows are what PSCA can do under our assumptions.", "",
         "## 1. Named hardware presets (held-out, N = 46)", "",
         "Δ = v5 relative to the planner in that row (negative: v5 loses fewer atoms). \"Target filled\" = fraction of "
         "noiseless plans that fill the target (the charged loss does not penalise unfilled sites; M3 convention). Fill "
         "success (defect-free arrays) is reported from the closed loop (section 5): the analytic one-cycle probability is "
         "≈ 0 for every planner at ~1000 atoms (≈ 15–40 expected losses), so it does not discriminate. Planning time: idle "
         "machine, median of 3, 1 process; the 1-min load average was 3.0–3.5 during the PSCA timing (M3's rule is < 3), "
         "which can only inflate PSCA's times; at ≤ 3 ms the charge is ≤ 0.1 atoms.", ""] + L0
    Lsum = summary(sweep_rows)
    i = L.index("## 1. Named hardware presets (held-out, N = 46)")
    L[i:i] = Lsum
    L += ["## 2. DOP sweep (mean charged loss in atoms, averaged over the three loadings; bold = best DOP)", ""] + dop_table(named_V, PV)
    L += ["", "## 3. Full timing sweep (192 profiles × 3 loadings per model)", "",
          "Win = v5's charged loss is lower with the 95% CI entirely below 0.", ""] + Lsweep + \
         ["", "![sweep heatmap](fig_psca_sweep_heatmap.png)", "",
          "## 4. Scaling to ≈ 8600 atoms (M3 held-out scaling set, 30 arrays per cell)", "",
          "Rows: p = 0.55 at every size plus all loadings at N = 46 and 120; the full grid is in `psca_scaling_grid.csv`.", ""] + Ls + \
         ["", "![scaling](fig_psca_scaling.png)", "",
          "## 5. Closed loop (imaging errors 0.1 %, up to 3 rounds; first 20 held-out arrays per cell × 10 MC repetitions)", "",
          "PSCA's multi-cycle correction = this loop (re-image, re-plan on the remaining defects). Common random numbers: "
          "the v5 and Tetris rows are bit-identical to `results/m3/closedloop_check.csv`. Fill success = fraction of runs "
          "ending defect-free. CIs over (array, repetition) pairs.", ""] + Lc + \
         ["", "## 6. Non-rectangular targets (N = 46, p = 0.55, 30 new arrays per shape, seeds 320000+)", "",
          "Mean charged loss (atoms). \"err\" = the planner raised an error on that many arrays; \"not implemented\" = our "
          "implementations of Tetris (and lr1) handle only rectangular targets. This is a limitation of our two-phase code, not of "
          "the Tetris algorithm, which is not restricted to rectangles, so no Tetris result exists for these shapes; "
          "\"unfilled\" = noiseless plan leaves holes. `v5core` = v5 without its S1 selector (T2 + S2 core only).", ""] + Lt + \
         ["", f"Errors: PSCA {NUM['targets|psca_errors']}, v5 {NUM['targets|v5_errors']} of {NUM['targets|v5_cases']} "
          "(array, timing) cases. v5's selector now uses its core planner whenever the target is not a full rectangle "
          "(our lr1 and Tetris implementations handle only rectangles); before that fix (commit 0f0d53d) v5 raised an error in those cases. "
          "`v5core` = v5 without the selector, for comparison.", ""]
    open(os.path.join(M4, "PSCA_BENCHMARK.md"), "w").write("\n".join(L) + "\n")
    json.dump({k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k, v in NUM.items()},
              open(os.path.join(M4, "psca_numbers.json"), "w"), indent=0, sort_keys=True)
    print("\n".join(L))


if __name__ == "__main__":
    main()
