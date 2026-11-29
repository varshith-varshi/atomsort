"""
AtomSort v7 on TEST SET 3 (evaluated once; v7 frozen at commit 66a4489).

Part A — hardware WITHOUT gap transport (U and P models): v7 (v6 planners + the v7 U-model rule) vs v6 (round-2 rule),
psca-multi and the best of the 17 earlier references; ~1k atoms under all 198 timings, 1k-24k atoms under four named
timings, odd shapes.  Same composition of idle-machine component timings as the v6 report.
Part B — hardware WITH gap transport (P model; empty tweezers may come down on stored atoms, as in HiPARS's default):
v7's gap rule (GT3-S / GT3-L / v6) vs HiPARS (authors' code; reproduction 29 % slower than its paper reports),
v6, psca-multi and Tetris, under the four named timings the GT3 plans were made for.

  python -m experiments.m7.report_v7     -> results/m7/V7_BENCHMARK.md, v7_numbers.json, v7_*.csv
"""
from __future__ import annotations
import csv, json, math, os, pickle
from collections import Counter, defaultdict
import numpy as np

import experiments.m6.report_test as RT
from atomsort.eval.report import _boot_rel
from atomsort.v5.planner import overhead_ratio
from atomsort.v7.planner import gap_choice, load_policy as load_v7
from experiments.m1.report_timemodel_check import profiles
from experiments.m6.avoidable import charged_lower_bound

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = os.path.join(ROOT, "results", "m7")
NAMES = {"spec": "fast (spec)", "darmstadt": "Darmstadt-like", "barredo": "Barredo-like", "psca_atlas": "PSCA/ATLAS-like"}
NUM = {}


def wtl(lo, hi):
    return "win" if hi < 0 else ("loss" if lo > 0 else "tie")


def rel(a, b):
    e, lo, hi = _boot_rel(np.asarray(a, float), np.asarray(b, float))
    return 100 * e, 100 * lo, 100 * hi


def fmt(t):
    return f"{t[0]:+.1f} [{t[1]:+.1f}, {t[2]:+.1f}]"


def pol(path):
    return json.load(open(os.path.join(ROOT, path)))


# ----------------------------------------------------------------------------------------------------- Part A
def part_a(L):
    RT.SET = "test3"
    pol5 = RT.load_v5()
    p6 = pol("atomsort/v6/policy_v2.json"); p7 = pol("atomsort/v7/policy_v6rule.json")
    grid, named = profiles()
    res, T = RT.load("heldout")
    cells = defaultdict(list)
    for r in res:
        cells[(r["model"], r["p"])].append(r)
    rows = []
    for prof in list(grid.values()) + list(named.values()):
        for (m, p), rs in sorted(cells.items()):
            V = defaultdict(list)
            for r in rs:
                t = T[RT.key_of(r)]
                k6, ms6, _ = RT.v6_pick(r, t, prof, p6, pol5)
                k7, ms7, _ = RT.v6_pick(r, t, prof, p7, pol5)
                V["v6"].append(RT.ev(r["cands"][k6], prof, ms6)[0]); V["v7"].append(RT.ev(r["cands"][k7], prof, ms7)[0])
                for n in RT.REFS_H:
                    V[n].append(RT.ev(r["cands"][n], prof, t[n])[0])
            best17 = min([n for n in RT.REFS_H if n != "psca-multi"], key=lambda n: np.mean(V[n]))
            row = dict(profile=prof.name, named=prof.name in named, model=m, p=p)
            for lab, n in (("v6", "v6"), ("psca", "psca-multi"), ("best17", best17)):
                t3 = rel(V["v7"], V[n]); row[f"{lab}|rel"], row[f"{lab}|lo"], row[f"{lab}|hi"] = t3; row[f"{lab}|wtl"] = wtl(t3[1], t3[2])
            row["E|v7"] = np.mean(V["v7"]); row["E|v6"] = np.mean(V["v6"]); row["E|psca"] = np.mean(V["psca-multi"])
            rows.append(row)
    G = [r for r in rows if not r["named"]]
    L += ["## A. Hardware without gap transport (U and P models)", "",
          "v7 here = v6's planners with the v7 selector (third loading band in the U model). ~1k atoms (N = 46), 192 timing "
          "settings × 3 loadings per model, test set 3:", ""]
    for m in "UP":
        for lab, nm in (("v6", "v6"), ("psca", "psca-multi"), ("best17", "best of the 17 earlier references")):
            c = Counter(r[f"{lab}|wtl"] for r in G if r["model"] == m)
            pe = Counter(("tie" if abs(r[f"{lab}|rel"]) < 0.1 else r[f"{lab}|wtl"]) for r in G if r["model"] == m)
            NUM[f"A|sweep|{m}|{lab}"] = [c["win"], c["tie"], c["loss"]]
            NUM[f"A|sweep|{m}|{lab}|pe"] = [pe["win"], pe["tie"], pe["loss"]]
            L.append(f"- {m} model, v7 vs {nm}: W/T/L {c['win']}/{c['tie']}/{c['loss']} (|Δ| < 0.1 % as tie: "
                     f"{pe['win']}/{pe['tie']}/{pe['loss']}), Δ {min(r[f'{lab}|rel'] for r in G if r['model'] == m):+.1f} … "
                     f"{max(r[f'{lab}|rel'] for r in G if r['model'] == m):+.1f} %.")
    # scaling
    res, T = RT.load("scaling")
    cells = defaultdict(list)
    for r in res:
        cells[(r["model"], r["N"], r["p"])].append(r)
    srows = []
    for pn in ("spec", "psca_atlas", "darmstadt", "barredo"):
        prof = named[pn]
        for (m, N, p), rs in sorted(cells.items()):
            V = defaultdict(list)
            for r in rs:
                t = T[RT.key_of(r)]
                k6, ms6, _ = RT.v6_pick(r, t, prof, p6, pol5); k7, ms7, _ = RT.v6_pick(r, t, prof, p7, pol5)
                V["v6"].append(RT.ev(r["cands"][k6], prof, ms6)[0]); V["v7"].append(RT.ev(r["cands"][k7], prof, ms7)[0])
                for n in RT.REFS_S:
                    V[n].append(RT.ev(r["cands"][n], prof, t[n])[0])
            best = min(RT.REFS_S, key=lambda n: np.mean(V[n]))
            row = dict(timing=pn, model=m, N=N, p=p, atoms=np.mean([r["atoms"] for r in rs]))
            for lab, n in (("v6", "v6"), ("psca", "psca-multi"), ("bestref", best)):
                t3 = rel(V["v7"], V[n]); row[f"{lab}|rel"], row[f"{lab}|lo"], row[f"{lab}|hi"] = t3; row[f"{lab}|wtl"] = wtl(t3[1], t3[2])
            row["E|v7"] = np.mean(V["v7"]); row["E|v6"] = np.mean(V["v6"]); row["E|psca"] = np.mean(V["psca-multi"])
            srows.append(row)
    L += ["", "1k–24k atoms, four named timings, 3 loadings (test set 3):", ""]
    for m in "UP":
        for big in (False, True):
            rs = [r for r in srows if r["model"] == m and (r["N"] >= 141) == big]
            for lab, nm in (("v6", "v6"), ("psca", "psca-multi"), ("bestref", "best reference")):
                c = Counter(r[f"{lab}|wtl"] for r in rs)
                pe = Counter(("tie" if abs(r[f"{lab}|rel"]) < 0.1 else r[f"{lab}|wtl"]) for r in rs)
                NUM[f"A|scal|{m}|{'big' if big else 'small'}|{lab}"] = [c["win"], c["tie"], c["loss"]]
                NUM[f"A|scal|{m}|{'big' if big else 'small'}|{lab}|range"] = [round(min(r[f'{lab}|rel'] for r in rs), 1), round(max(r[f'{lab}|rel'] for r in rs), 1)]
                L.append(f"- {m}, {'10k–24k' if big else '1k–5.5k'} atoms ({len(rs)} cells), v7 vs {nm}: {c['win']}/{c['tie']}/{c['loss']} "
                         f"(|Δ| < 0.1 % as tie: {pe['win']}/{pe['tie']}/{pe['loss']}), Δ {min(r[f'{lab}|rel'] for r in rs):+.1f} … {max(r[f'{lab}|rel'] for r in rs):+.1f} %.")
    L += ["", "| timing | model | N | atoms | p | E_ch v7 | v6 | psca-multi | Δ v7 vs v6 | Δ v7 vs psca-multi |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in srows:
        if r["model"] == "U" and r["p"] == 0.55:
            L.append(f"| {NAMES[r['timing']]} | U | {r['N']} | {r['atoms']:.0f} | 0.55 | {r['E|v7']:.1f} | {r['E|v6']:.1f} | {r['E|psca']:.1f} | "
                     f"{fmt((r['v6|rel'], r['v6|lo'], r['v6|hi']))} | {fmt((r['psca|rel'], r['psca|lo'], r['psca|hi']))} |")
    for fn, rr in (("v7_A_grid.csv", rows), ("v7_A_scaling.csv", srows)):
        with open(os.path.join(OUT, fn), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
    return rows, srows


# ----------------------------------------------------------------------------------------------------- Part B
def _idle_csv(path):
    T = {}
    for r in csv.DictReader(open(path)):
        k = (r.get("set", ""), int(r["N"]), float(r["p"]), int(r["seed"]), r["shape"] or None)
        T.setdefault(k, {})
        if "threads" in r:
            T[k][int(r["threads"])] = float(r["ms"])
        else:
            T[k] = {kk: float(v) for kk, v in r.items() if kk not in ("model", "N", "p", "seed", "shape") and v not in ("", "nan")}
    return T


def part_b(L):
    RT.SET = "test3"
    pol5 = RT.load_v5(); p6 = pol("atomsort/v6/policy_v2.json"); p7 = load_v7()
    named = profiles()[1]
    HT = _idle_csv(os.path.join(OUT, "idle_test3_hipars.csv"))
    out_rows = []
    L += ["", "## B. Hardware with gap transport (P model)", "",
          "v7 = GT3-S / GT3-L / v6 by the v7 gap rule (tuned on dev). HiPARS: authors' code (reproduction 29 % slower than the "
          "paper's reported time). v6, psca-multi and Tetris use ordinary moves, which remain legal on this hardware. Planning "
          "times: idle machine, one thread, median of 3. Δ = v7 relative to the reference (negative: v7 loses fewer atoms).", ""]
    for what, Ns in (("heldout", (46,)), ("scaling", (46, 71, 100, 141, 173, 200)), ("targets", (46,))):
        res, T = RT.load(what)
        resA = {RT.key_of(r): r for r in res if r["model"] == "P"}
        G = {(r["N"], r["p"], r["seed"], r["shape"]): r for r in pickle.load(open(os.path.join(OUT, f"test3_gap_{what}.pkl"), "rb"))["results"]}
        cells = defaultdict(list)
        for k, g in G.items():
            cells[(g["N"], g["p"], g["shape"])].append(k)
        for pn in (("spec", "darmstadt", "barredo") if what == "targets" else ("spec", "darmstadt", "barredo", "psca_atlas")):
            prof = named[pn]
            for (N, p, sh), ks in sorted(cells.items(), key=lambda x: (x[0][0], x[0][1], str(x[0][2]))):
                V = defaultdict(list); ch = Counter(); hfail = 0; ms7 = []; msh = []; LB = []
                for k in ks:
                    g = G[k]; a = resA[("P", k[0], k[1], k[2], k[3])]
                    t = T[RT.key_of(a)]
                    hk = (what, k[0], k[1], k[2], k[3])
                    if g["cands"]["hipars"] is None or not g["cands"]["hipars"].filled:
                        hfail += 1
                        continue
                    from atomsort.config_v2 import V2Config
                    cfg = V2Config(uniform_displacement=False, **prof.planner_overrides())
                    kap = overhead_ratio(g["atoms"], cfg, prof)
                    c = gap_choice(g["atoms"], kap, p7)
                    if c == "v6" or g["cands"].get(f"{'gt3s' if c == 'gt3-s' else 'gt3l'}@{pn}") is None:
                        if what == "targets":
                            f = RT.feat(a, prof)
                            from atomsort.v6.planner import decide, is_rect
                            from experiments.m4.psca_gen import target_shapes
                            cc, _ = decide(f, is_rect(target_shapes(46)[sh]), p6, pol5)
                            if cc in ("core", "lr1"):
                                cd = a["cands"][f"v5core@{pn}"] if cc == "core" else a["cands"][f"v5@{pn}"]; m6 = t[f"e2e_v6@{pn}"]
                            else:
                                cd = a["cands"][cc]; m6 = t[cc] + t["gate6"]
                        else:
                            k6, m6, _ = RT.v6_pick(a, t, prof, p6, pol5); cd = a["cands"][k6]
                        e7 = cd.evaluate(prof, m6 / 1e3)["exp_losses_plan"]; ms7.append(m6); ch["v6"] += 1
                    else:
                        key = "gt3s" if c == "gt3-s" else "gt3l"
                        cd = g["cands"][f"{key}@{pn}"]
                        m = t[f"{key}@{pn}"]
                        e7 = cd.evaluate(prof, m / 1e3)["exp_losses_plan"]; ms7.append(m); ch[c] += 1
                    V["v7"].append(e7)
                    # v6 (its own rule) on the same hardware
                    if what == "targets":
                        from atomsort.v6.planner import decide, is_rect
                        from experiments.m4.psca_gen import target_shapes
                        f6 = RT.feat(a, prof)
                        c6, _ = decide(f6, is_rect(target_shapes(46)[sh]), p6, pol5)
                        if c6 in ("core", "lr1"):
                            cd6 = a["cands"][f"v5core@{pn}"] if c6 == "core" else a["cands"][f"v5@{pn}"]; m6_ = t[f"e2e_v6@{pn}"]
                        else:
                            cd6 = a["cands"][c6]; m6_ = t[c6] + t["gate6"]
                        V["v6"].append(cd6.evaluate(prof, m6_ / 1e3)["exp_losses_plan"])
                    else:
                        k6, m6, _ = RT.v6_pick(a, t, prof, p6, pol5)
                        V["v6"].append(a["cands"][k6].evaluate(prof, m6 / 1e3)["exp_losses_plan"])
                    hm = HT[hk][1]
                    V["hipars"].append(g["cands"]["hipars"].evaluate(prof, hm / 1e3)["exp_losses_plan"]); msh.append(hm)
                    V["psca-multi"].append(RT.ev(a["cands"]["psca-multi"], prof, t["psca-multi"])[0])
                    if what != "targets" or sh in ("square28", "rect20x40"):
                        bt = min(("tetris", "tetris-repair"), key=lambda n: RT.ev(a["cands"][n], prof, t[n])[0])
                        V["tetris"].append(RT.ev(a["cands"][bt], prof, t[bt])[0])
                    if "lb" in a:
                        LB.append(charged_lower_bound(a["atoms"], a["lb"][0], a["lb"][3], prof))
                if len(V["v7"]) < 3:
                    continue
                row = dict(set=what, timing=pn, N=N, p=p, shape=sh or "", n=len(V["v7"]), hipars_fail=hfail,
                           atoms=float(np.mean([G[k]["atoms"] for k in ks])), choice=dict(ch),
                           v7_ms=float(np.median(ms7)), hipars_ms=float(np.median(msh)))
                for n in ("v6", "hipars", "psca-multi", "tetris"):
                    if len(V[n]) == len(V["v7"]):
                        t3 = rel(V["v7"], V[n]); row[f"{n}|rel"], row[f"{n}|lo"], row[f"{n}|hi"] = t3; row[f"{n}|wtl"] = wtl(t3[1], t3[2])
                    row[f"E|{n}"] = float(np.mean(V[n])) if V[n] else float("nan")
                row["E|v7"] = float(np.mean(V["v7"]))
                if LB:
                    row["LB"] = float(np.mean(LB)); row["A|v7"] = row["E|v7"] - row["LB"]; row["A|hipars"] = row["E|hipars"] - row["LB"]
                out_rows.append(row)
    # summaries
    for what in ("heldout", "scaling", "targets"):
        rs = [r for r in out_rows if r["set"] == what]
        groups = [("all", rs)] if what != "scaling" else [("1k–5.5k atoms", [r for r in rs if r["N"] < 141]),
                                                          ("10k–24k atoms", [r for r in rs if r["N"] >= 141])]
        for gname, grp in groups:
            for n, nm in (("hipars", "HiPARS"), ("v6", "v6"), ("psca-multi", "psca-multi"), ("tetris", "Tetris (best variant)")):
                g2 = [r for r in grp if f"{n}|wtl" in r]
                if not g2:
                    continue
                c = Counter(r[f"{n}|wtl"] for r in g2)
                NUM[f"B|{what}|{gname}|{n}"] = [c["win"], c["tie"], c["loss"]]
                NUM[f"B|{what}|{gname}|{n}|range"] = [round(min(r[f'{n}|rel'] for r in g2), 1), round(max(r[f'{n}|rel'] for r in g2), 1)]
                L.append(f"- {what} ({gname}, {len(g2)} cells): v7 vs {nm} W/T/L {c['win']}/{c['tie']}/{c['loss']}, Δ "
                         f"{min(r[f'{n}|rel'] for r in g2):+.1f} … {max(r[f'{n}|rel'] for r in g2):+.1f} %.")
    L += ["", "| set | timing | N | atoms | p / shape | E_ch v7 | HiPARS | v6 | Δ v7 vs HiPARS [95 % CI] | Δ v7 vs v6 | v7 choice | plan ms v7 / HiPARS | avoidable v7 / HiPARS |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in out_rows:
        if r["set"] == "heldout" or (r["set"] == "scaling" and r["p"] == 0.55) or r["set"] == "targets":
            av = f"{r['A|v7']:.1f} / {r['A|hipars']:.1f}" if "A|v7" in r else "—"
            L.append(f"| {r['set']} | {NAMES[r['timing']]} | {r['N']} | {r['atoms']:.0f} | {r['shape'] or r['p']} | {r['E|v7']:.2f} | "
                     f"{r['E|hipars']:.2f} | {r['E|v6']:.2f} | {fmt((r['hipars|rel'], r['hipars|lo'], r['hipars|hi']))} | "
                     f"{fmt((r['v6|rel'], r['v6|lo'], r['v6|hi']))} | {', '.join(f'{k} {v}' for k, v in r['choice'].items())} | "
                     f"{r['v7_ms']:.1f} / {r['hipars_ms']:.1f} | {av} |")
    fails = [r for r in out_rows if r["hipars_fail"]]
    if fails:
        L.append("")
        L.append("HiPARS gave no valid filled plan on: " + "; ".join(f"{r['set']} {r['shape'] or r['N']} ({r['hipars_fail']} arrays)"
                                                             for r in fails if r["timing"] == "spec") + " (left out of those comparisons).")
    with open(os.path.join(OUT, "v7_B.csv"), "w", newline="") as fh:
        keys = list(dict.fromkeys(k for r in out_rows for k in r))
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(out_rows)
    return out_rows


def main():
    L = ["# AtomSort v7 — test set 3 (evaluated once)", "",
         "Seeds `v7_test3` (registered before the v7 policy was evaluated on them); v7 frozen at commit 66a4489, tuned on dev "
         "only. Metric: charged loss (expected atoms lost while sorting + vacuum loss during planning, τ = 30 s), idle-machine "
         "planning times (performance power profile, one process). Paired bootstrap 95 % CIs; W/T/L = CI below / spanning / "
         "above 0. Simulation only.", ""]
    part_a(L)
    part_b(L)
    cl = os.path.join(ROOT, "results", "m6", "v6_closedloop_test3.md")
    if os.path.exists(cl):
        L += ["", open(cl).read()]
    open(os.path.join(OUT, "V7_BENCHMARK.md"), "w").write("\n".join(L) + "\n")
    json.dump(NUM, open(os.path.join(OUT, "v7_numbers.json"), "w"), indent=1)
    print("\n".join(L[:80]))


if __name__ == "__main__":
    main()
