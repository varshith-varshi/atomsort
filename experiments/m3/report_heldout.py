"""
M3 step 4: held-out report for T2 + S2 + S1 (NEW HELD-OUT set, seeds 300000+; touched once).

  python -m experiments.m3.report_heldout

Planning charge: idle-machine component times (experiments/m3/idle_timing.py). A planner's t_plan = sum of the components
it runs. Win/tie/loss: paired bootstrap 95% CI of the relative charged-loss difference entirely below 0 / spanning 0 /
entirely above 0 (the M1 definition). Reference set: the fast references; the slow atommovr/parhungarian references are
checked separately (results/m3/slow_refs_check.md).
"""
from __future__ import annotations
import csv, json, math, os, pickle
from collections import defaultdict, Counter
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.eval.report import _boot_rel
from atomsort.v5.planner import overhead_ratio, load_policy, _lookup, gate_choice
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import CONF, OUT

TAU = CONF["tau_s"]
REFS = CONF["refs"][1:]                     # external fast refs (lr1 is ours)
FAST_REFS = [r for r in REFS]
OURS = ["v4-rt", "T2 only", "S2 only", "T2+S2 core", "v5", "v5-all", "lr1"]


def load_idle():
    idle = {}
    for r in csv.DictReader(open(os.path.join(OUT, "idle_timing_heldout.csv"))):
        idle[(r["model"], float(r["p"]), int(r["seed"]))] = {k: float(v) for k, v in r.items()
                                                              if k not in ("model", "p", "seed") and v != ""}
    fp = os.path.join(OUT, "idle_timing_fscore.csv")      # compiled scorer used by run-all mode (if timed)
    if os.path.exists(fp):
        for r in csv.DictReader(open(fp)):
            idle[(r["model"], float(r["p"]), int(r["seed"]))]["fscore"] = float(r["fscore"])
    return idle


def main():
    res = pickle.load(open(os.path.join(OUT, "cands_heldout.pkl"), "rb"))["results"]
    idle = load_idle()
    pol = load_policy()
    grid, named = profiles()
    allp = list(grid.values()) + list(named.values())
    cfgs = {m: V2Config(uniform_displacement=(m == "U")) for m in "UP"}
    cells = sorted({(r["model"], r["p"]) for r in res})
    by_cell = defaultdict(list)
    for r in res:
        by_cell[(r["model"], r["p"])].append(r)

    def evals(r, prof):
        """charged/plain loss + choice for every planner of interest on one instance and profile."""
        m = r["model"]; t = idle[(m, r["p"], r["seed"])]
        k = overhead_ratio(r["atoms"], cfgs[m], prof)
        f = dict(model=m, kappa=k, hole_frac=r["holes"] / r["target"], n_atoms=r["atoms"], fill=0)
        mc = _lookup(pol["t2_mc"][m], k); w = _lookup(pol["s2_window"][m], k)

        def ev(key, ms):
            e = r["cands"][key].evaluate(prof, ms / 1e3)
            return e["exp_losses_plan"], e["exp_losses"], e["sort_time_ms"], ms, r["cands"][key].n_moves

        core_t = t[f"rt{mc}"] + (t[f"s2_{mc}_{w}"] if w else 0.0)
        out = {"v4-rt": ev("core2w0", t["rt2"]),
               "T2 only": ev(f"core{mc}w0", t[f"rt{mc}"]),
               "S2 only": ev("core2w16", t["rt2"] + t["s2_2_16"]),
               "T2+S2 core": ev(f"core{mc}w{w}", core_t)}
        for n in CONF["refs"]:
            out[n] = ev(n, t[n])
        ch = gate_choice(f, pol)
        key = f"core{mc}w{w}" if ch == "core" else ch
        out["v5"] = ev(key, (core_t if ch == "core" else t[ch]) + t["gate"])
        # run-all: plan core, lr1, tetris; score each; keep lowest plain loss
        cand = {"core": f"core{mc}w{w}", "lr1": "lr1", "tetris": "tetris"}
        best = min(cand, key=lambda c: r["cands"][cand[c]].evaluate(prof)["exp_losses"])
        out["v5-all"] = ev(cand[best], core_t + t["lr1"] + t["tetris"] + 3 * t.get("fscore", t["score"]) + t["gate"])
        orc = min(cand, key=lambda c: out["T2+S2 core" if c == "core" else cand[c]][0])
        return out, ch, best, orc

    grid_rows, picks, picks_all, regret = [], Counter(), Counter(), defaultdict(list)
    for prof in allp:
        for cell in cells:
            rs = by_cell[cell]
            V = defaultdict(lambda: defaultdict(list))
            for r in rs:
                out, ch, best, orc = evals(r, prof)
                for n, (c, pl, st, ms, nm) in out.items():
                    V[n]["c"].append(c); V[n]["p"].append(pl); V[n]["s"].append(st); V[n]["ms"].append(ms)
                    V[n]["mv"].append(nm)
                picks[(cell[0], prof.name in named, ch)] += 1
                picks_all[(cell[0], prof.name in named, best)] += 1
                oc = out["T2+S2 core" if orc == "core" else orc][0]
                regret[cell[0]].append(out["v5"][0] - oc)
            V = {n: {k: np.array(v) for k, v in d.items()} for n, d in V.items()}
            bestref = min(FAST_REFS, key=lambda n: V[n]["c"].mean())
            row = dict(profile=prof.name, named=prof.name in named, model=cell[0], p=cell[1],
                       ramp_us=round(prof.t_pick * 1e6, 6), a_max=prof.a_max, v_max=prof.v_max or math.inf,
                       shape=prof.shape, n=len(rs), best_ref=bestref, best_ref_charged=V[bestref]["c"].mean())
            for n in OURS:
                est, lo, hi = _boot_rel(V[n]["c"], V[bestref]["c"])
                row[f"{n}|charged"] = V[n]["c"].mean(); row[f"{n}|rel"] = 100 * est
                row[f"{n}|lo"] = 100 * lo; row[f"{n}|hi"] = 100 * hi
                row[f"{n}|sort_ms"] = V[n]["s"].mean(); row[f"{n}|plan_ms"] = np.median(V[n]["ms"])
                row[f"{n}|moves"] = V[n]["mv"].mean()
            # v5 vs v4-rt, and vs the best SINGLE planner of the portfolio (per cell, by mean charged)
            est, lo, hi = _boot_rel(V["v5"]["c"], V["v4-rt"]["c"])
            row.update({"v5_vs_v4|rel": 100 * est, "v5_vs_v4|lo": 100 * lo, "v5_vs_v4|hi": 100 * hi})
            single = min(["T2+S2 core", "lr1", "tetris"], key=lambda n: V[n]["c"].mean())
            est, lo, hi = _boot_rel(V["v5"]["c"], V[single]["c"])
            row.update({"best_single": single, "v5_vs_single|rel": 100 * est, "v5_vs_single|lo": 100 * lo,
                        "v5_vs_single|hi": 100 * hi})
            grid_rows.append(row)
    with open(os.path.join(OUT, "heldout_grid.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(grid_rows[0])); w.writeheader(); w.writerows(grid_rows)

    def wtl(rows, key):
        c = Counter()
        for r in rows:
            c["win" if r[f"{key}|hi"] < 0 else ("loss" if r[f"{key}|lo"] > 0 else "tie")] += 1
        return c

    G = [r for r in grid_rows if not r["named"]]
    L = ["# M3 held-out results: T2 + S2 + S1 (NEW HELD-OUT, seeds 300000+, 200/cell, N = 46)", "",
         "Charged loss E_ch = E + n(1 − e^(−t_plan/τ)), τ = 30 s; t_plan from the idle-machine component timing. "
         "Δ = relative difference vs the best fast reference in that cell and profile (chosen by charged loss); "
         "negative = AtomSort loses fewer atoms. Paired bootstrap 95% CI.", "",
         "## Named hardware settings (Δ vs best reference, %, p = 0.5 / 0.55 / 0.6)", ""]
    for model in "UP":
        L += [f"### {model} model", "", "| setting | best ref | " + " | ".join(OURS) + " |",
              "|---|---|" + "---|" * len(OURS)]
        for nm in named:
            rs = [r for r in grid_rows if r["profile"] == nm and r["model"] == model]
            rs.sort(key=lambda r: r["p"])
            cells_txt = []
            for n in OURS:
                cells_txt.append(" / ".join(f"{r[f'{n}|rel']:+.1f}" for r in rs))
            L.append(f"| {nm} | {'/'.join(sorted({r['best_ref'] for r in rs}))} | " + " | ".join(cells_txt) + " |")
        L.append("")
    L += ["CI half-widths: max over the named rows = "
          f"{max((r[f'v5|hi'] - r[f'v5|lo']) / 2 for r in grid_rows if r['named']):.2f} points (v5).", "",
          "## Whole grid (192 profiles × 3 cells per model): win / tie / loss vs best fast reference", "",
          "| planner | U win/tie/loss | P win/tie/loss | U Δ range | P Δ range |", "|---|---|---|---|---|"]
    for n in OURS:
        cu, cp = wtl([r for r in G if r["model"] == "U"], n), wtl([r for r in G if r["model"] == "P"], n)
        ru = [r[f"{n}|rel"] for r in G if r["model"] == "U"]; rp = [r[f"{n}|rel"] for r in G if r["model"] == "P"]
        L.append(f"| {n} | {cu['win']}/{cu['tie']}/{cu['loss']} | {cp['win']}/{cp['tie']}/{cp['loss']} | "
                 f"{min(ru):+.1f}…{max(ru):+.1f}% | {min(rp):+.1f}…{max(rp):+.1f}% |")
    for model in "UP":
        rs = [r for r in G if r["model"] == model]
        c = wtl(rs, "v5_vs_v4")
        c2 = wtl(rs, "v5_vs_single")
        L += ["", f"**{model}: v5 vs frozen v4-rt** win/tie/loss {c['win']}/{c['tie']}/{c['loss']}, "
              f"Δ {min(r['v5_vs_v4|rel'] for r in rs):+.1f}…{max(r['v5_vs_v4|rel'] for r in rs):+.1f}%. "
              f"**v5 vs best single planner of its portfolio** (T2+S2 core / lr1 / tetris, chosen per cell in hindsight): "
              f"{c2['win']}/{c2['tie']}/{c2['loss']} (a 'loss' here can be a deterministic +0.001% from the 12 µs gate), "
              f"cells worse by >0.5% / >1% / >2%: {sum(r['v5_vs_single|rel'] > 0.5 for r in rs)} / "
              f"{sum(r['v5_vs_single|rel'] > 1 for r in rs)} / {sum(r['v5_vs_single|rel'] > 2 for r in rs)} of {len(rs)}, "
              f"worst Δ {max(r['v5_vs_single|rel'] for r in rs):+.2f}% "
              f"({max(rs, key=lambda r: r['v5_vs_single|rel'])['profile']}, p = {max(rs, key=lambda r: r['v5_vs_single|rel'])['p']}). "
              f"v5 worse than v4-rt by >0.5% / >1% / >2%: {sum(r['v5_vs_v4|rel'] > 0.5 for r in rs)} / "
              f"{sum(r['v5_vs_v4|rel'] > 1 for r in rs)} / {sum(r['v5_vs_v4|rel'] > 2 for r in rs)} cells."]
    L += ["", "## S1: how often each planner is chosen (share of instance × profile pairs)", "",
          "| model | profiles | gate: core / lr1 / tetris | run-all: core / lr1 / tetris |", "|---|---|---|---|"]
    for model in "UP":
        for nm_flag, lab in ((False, "grid (192)"), (True, "named (6)")):
            g = [picks[(model, nm_flag, x)] for x in ("core", "lr1", "tetris")]
            a = [picks_all[(model, nm_flag, x)] for x in ("core", "lr1", "tetris")]
            L.append(f"| {model} | {lab} | " + " / ".join(f"{100 * v / sum(g):.0f}%" for v in g) + " | "
                     + " / ".join(f"{100 * v / sum(a):.0f}%" for v in a) + " |")
    idle = load_idle()
    gate_us = np.median([v["gate"] for v in idle.values()]) * 1e3
    e2e = [v["v5_e2e_darmstadt"] for v in idle.values() if "v5_e2e_darmstadt" in v]
    L += ["", "## Cost of selection", "",
          f"- gate (features + rules): median {gate_us:.0f} µs per plan.",
          f"- run-all mode: plans core + lr1 + tetris and scores 3 plans ("
          + ("compiled scorer" if "fscore" in next(iter(idle.values())) else "Python scorer, ~63 ms each") + "); median planning time "
          f"{np.median([r['v5-all|plan_ms'] for r in grid_rows]):.1f} ms vs {np.median([r['v5|plan_ms'] for r in grid_rows]):.1f} ms (gate).",
          f"- regret of the gate vs an oracle choosing the best of the three in hindsight (atoms, mean): "
          + ", ".join(f"{m} {np.mean(regret[m]):.3f}" for m in "UP") + ".",
          f"- end-to-end plan_v5 (Darmstadt profile) spot check, median {np.median(e2e):.1f} ms over {len(e2e)} instances."]
    open(os.path.join(OUT, "M3_FIXES_HELDOUT.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
