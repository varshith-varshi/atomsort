"""
HiPARS vs AtomSort v6 on test set 2 (P model; HiPARS is not applicable in the U model). Same arrays, same idle-machine
timing protocol (one process, one thread, median of 3), same metric (charged loss, tau = 30 s), paired bootstrap 95 % CIs.
v6's per-array charged loss is recomputed exactly as in experiments/m6/report_test.py (its own choices and timings).

  python -m experiments.m7.hipars_report   (after hipars_bench gen + time)
"""
from __future__ import annotations
import csv, json, os, pickle
from collections import Counter, defaultdict
import numpy as np

import experiments.m6.report_test as RT
from atomsort.eval.report import _boot_rel
from experiments.m1.report_timemodel_check import profiles
from experiments.m7.hipars_bench import LABEL

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m7")
NAMES = {"spec": "fast (spec)", "darmstadt": "Darmstadt-like", "barredo": "Barredo-like", "psca_atlas": "PSCA/ATLAS-like"}


def wtl(lo, hi):
    return "win" if hi < 0 else ("loss" if lo > 0 else "tie")


def _times():
    T = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(OUT, "idle_test2_hipars.csv"))):
        k = (r["set"], int(r["N"]), float(r["p"]), int(r["seed"]), r["shape"] or None)
        T[k][int(r["threads"])] = float(r["ms"])
    return T


def _hip(what):
    return {(r["N"], r["p"], r["seed"], r["shape"]): r for r in pickle.load(open(os.path.join(OUT, f"test2_hipars_{what}.pkl"), "rb"))["results"]}


def main():
    RT.SET = "test2"
    pol5, pol6 = RT.load_v5(), RT.load_v6()
    grid, named = profiles()
    HT = _times()
    L = [f"# AtomSort v6 vs HiPARS on test set 2", "",
         f"Reference: **{LABEL}**. Authors' code (github.com/jonaswinklmann/resorting, commit 6322030), unchanged; "
         "reproduction in `HIPARS_REPRODUCTION.md`. HiPARS moves traps half a site into the gaps between rows and "
         "columns, which our move model does not allow: its plans are evaluated with our loss and time models (one "
         "pick-up and drop per carried atom per composite move, transport per site of the atom's own path, each sub-step "
         "timed by its largest displacement, vacuum decay of all atoms over sorting + planning time) but are checked by "
         "its own code, not by our legality checker. It needs per-tone displacements, so it is compared in the P model "
         "only. Planning time: idle machine, one thread (as for every other planner); HiPARS's default multi-threaded "
         "time is given as a sensitivity. Δ = v6 relative to HiPARS (negative: v6 loses fewer atoms), paired bootstrap "
         "95 % CI; W/T/L = CI below / spanning / above 0. Test seeds `v6_test2`; nothing tuned on them.", ""]
    NUM = {}
    # ------------------------------------------------------------------ ~1k atoms
    res, T = RT.load("heldout")
    H = _hip("heldout")
    rows = []
    for prof in list(grid.values()) + list(named.values()):
        for p in (0.5, 0.55, 0.6):
            v6, hp, hp16, mv6, mvh, pk6, pkh, st6, sth = [], [], [], [], [], [], [], [], []
            for r in res:
                if r["model"] != "P" or r["p"] != p:
                    continue
                h = H[(46, p, r["seed"], None)]
                if h["cd"] is None or not h["check"]["filled"]:
                    continue
                t = T[RT.key_of(r)]
                k6, ms6, _ = RT.v6_pick(r, t, prof, pol6, pol5)
                e6 = RT.ev(r["cands"][k6], prof, ms6)
                ht = HT[("heldout", 46, p, r["seed"], None)]
                eh = h["cd"].evaluate(prof, ht[1] / 1e3); eh16 = h["cd"].evaluate(prof, ht[16] / 1e3)
                v6.append(e6[0]); hp.append(eh["exp_losses_plan"]); hp16.append(eh16["exp_losses_plan"])
                mv6.append(e6[2]); mvh.append(h["cd"].n_moves); pk6.append(e6[3]); pkh.append(h["cd"].n_handoffs)
                st6.append(e6[1]); sth.append(eh["sort_time_ms"])
            v6, hp, hp16 = map(np.array, (v6, hp, hp16))
            est, lo, hi = _boot_rel(v6, hp)
            e16, l16, h16 = _boot_rel(v6, hp16)
            rows.append(dict(profile=prof.name, named=prof.name in named, p=p, n=len(v6), E_v6=v6.mean(), E_hip=hp.mean(),
                             rel=100 * est, lo=100 * lo, hi=100 * hi, wtl=wtl(lo, hi), rel16=100 * e16, wtl16=wtl(l16, h16),
                             moves_v6=np.mean(mv6), moves_hip=np.mean(mvh), pick_v6=np.mean(pk6), pick_hip=np.mean(pkh),
                             sort_v6=np.mean(st6), sort_hip=np.mean(sth)))
    G = [r for r in rows if not r["named"]]
    c = Counter(r["wtl"] for r in G); c16 = Counter(r["wtl16"] for r in G)
    NUM["sweep"] = [c["win"], c["tie"], c["loss"]]; NUM["sweep16"] = [c16["win"], c16["tie"], c16["loss"]]
    rel = [r["rel"] for r in G]
    NUM["sweep_range"] = [round(min(rel), 1), round(max(rel), 1)]
    hpms = [HT[("heldout", 46, p, s, None)][1] for (N, p, s, sh) in H]
    L += ["## 1. About 1,000 atoms (N = 46), P model", "",
          f"- **192 timing settings × 3 loadings = 576 cells:** v6 vs HiPARS W/T/L **{c['win']}/{c['tie']}/{c['loss']}**, "
          f"Δ {min(rel):+.1f} … {max(rel):+.1f} %. With HiPARS's multi-threaded planning time: "
          f"{c16['win']}/{c16['tie']}/{c16['loss']}.",
          f"- HiPARS planning time (median, one thread): {np.median(hpms):.1f} ms; v6's: see V6_BENCHMARK.md.", "",
          "| timing | p | E_ch v6 | E_ch HiPARS | Δ v6 vs HiPARS [95 % CI] | moves v6 / HiPARS | pick-ups v6 / HiPARS | sort ms v6 / HiPARS |",
          "|---|---|---|---|---|---|---|---|"]
    for r in sorted([r for r in rows if r["named"] and r["profile"] in NAMES], key=lambda r: (r["profile"], r["p"])):
        L.append(f"| {NAMES[r['profile']]} | {r['p']} | {r['E_v6']:.2f} | {r['E_hip']:.2f} | {r['rel']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}] | "
                 f"{r['moves_v6']:.0f} / {r['moves_hip']:.0f} | {r['pick_v6']:.0f} / {r['pick_hip']:.0f} | {r['sort_v6']:.1f} / {r['sort_hip']:.1f} |")
        NUM[f"named|{r['profile']}|{r['p']}"] = [round(r["rel"], 1), round(r["lo"], 1), round(r["hi"], 1)]
    # where does HiPARS win at 1k?
    lossc = [r for r in G if r["wtl"] == "loss"]
    # ------------------------------------------------------------------ scaling
    res, T = RT.load("scaling")
    H = _hip("scaling")
    cells = defaultdict(list)
    for r in res:
        if r["model"] == "P":
            cells[(r["N"], r["p"])].append(r)
    srows = []
    for pn in ("spec", "psca_atlas", "darmstadt", "barredo"):
        prof = named[pn]
        for (N, p), rs in sorted(cells.items()):
            v6, hp, hp16, ms1, ms16 = [], [], [], [], []
            for r in rs:
                h = H[(N, p, r["seed"], None)]
                if h["cd"] is None or not h["check"]["filled"]:
                    continue
                t = T[RT.key_of(r)]
                k6, m6, _ = RT.v6_pick(r, t, prof, pol6, pol5)
                ht = HT[("scaling", N, p, r["seed"], None)]
                v6.append(RT.ev(r["cands"][k6], prof, m6)[0])
                hp.append(h["cd"].evaluate(prof, ht[1] / 1e3)["exp_losses_plan"])
                hp16.append(h["cd"].evaluate(prof, ht[16] / 1e3)["exp_losses_plan"])
                ms1.append(ht[1]); ms16.append(ht[16])
            v6, hp, hp16 = map(np.array, (v6, hp, hp16))
            est, lo, hi = _boot_rel(v6, hp); e16, l16, h16 = _boot_rel(v6, hp16)
            srows.append(dict(timing=pn, N=N, p=p, atoms=np.mean([r["atoms"] for r in rs]), n=len(v6), E_v6=v6.mean(),
                              E_hip=hp.mean(), rel=100 * est, lo=100 * lo, hi=100 * hi, wtl=wtl(lo, hi), rel16=100 * e16,
                              wtl16=wtl(l16, h16), hip_ms=np.median(ms1), hip_ms16=np.median(ms16)))
    big = [r for r in srows if r["N"] >= 141]; small = [r for r in srows if r["N"] < 141]
    cb, cs = Counter(r["wtl"] for r in big), Counter(r["wtl"] for r in small)
    NUM["scal_big"] = [cb["win"], cb["tie"], cb["loss"]]; NUM["scal_small"] = [cs["win"], cs["tie"], cs["loss"]]
    NUM["scal_big_range"] = [round(min(r["rel"] for r in big), 1), round(max(r["rel"] for r in big), 1)]
    L += ["", "## 2. 1,000–24,000 atoms (N = 46 … 200), P model, four named timings", "",
          f"- **1k–5.5k atoms (72 cells):** v6 vs HiPARS {cs['win']}/{cs['tie']}/{cs['loss']}, Δ "
          f"{min(r['rel'] for r in small):+.1f} … {max(r['rel'] for r in small):+.1f} %.",
          f"- **10k–24k atoms (36 cells):** v6 vs HiPARS {cb['win']}/{cb['tie']}/{cb['loss']}, Δ "
          f"{NUM['scal_big_range'][0]:+.1f} … {NUM['scal_big_range'][1]:+.1f} %.", "",
          "| timing | N | atoms | p | E_ch v6 | E_ch HiPARS | Δ [95 % CI] | HiPARS plan ms (1 thread / all) |", "|---|---|---|---|---|---|---|---|"]
    for r in srows:
        if r["p"] != 0.55:
            continue
        L.append(f"| {NAMES[r['timing']]} | {r['N']} | {r['atoms']:.0f} | {r['p']} | {r['E_v6']:.1f} | {r['E_hip']:.1f} | "
                 f"{r['rel']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}] | {r['hip_ms']:.0f} / {r['hip_ms16']:.0f} |")
    # ------------------------------------------------------------------ targets
    res, T = RT.load("targets")
    H = _hip("targets")
    from experiments.m4.psca_gen import target_shapes
    from atomsort.v6.planner import is_rect
    shapes = target_shapes(46)
    trows, failed = [], Counter()
    for pn in ("spec", "darmstadt", "barredo"):
        prof = named[pn]
        for sh in shapes:
            v6, hp = [], []
            for r in res:
                if r["model"] != "P" or r["shape"] != sh:
                    continue
                h = H[(46, 0.55, r["seed"], sh)]
                if h["cd"] is None or not (h["check"]["filled"] and h["check"]["ok"] and h["check"]["conserved"]):
                    if pn == "spec":
                        failed[sh] += 1
                    continue
                t = T[RT.key_of(r)]
                f = RT.feat(r, prof)
                ch, _ = RT.decide(f, is_rect(shapes[sh]), pol6, pol5)
                if ch == "core":
                    cd, ms = r["cands"][f"v5core@{pn}"], t[f"e2e_v6@{pn}"]
                elif ch == "lr1":
                    cd, ms = r["cands"][f"v5@{pn}"], t[f"e2e_v6@{pn}"]
                else:
                    cd, ms = r["cands"][ch], t[ch] + t["gate6"]
                v6.append(RT.ev(cd, prof, ms)[0])
                ht = HT[("targets", 46, 0.55, r["seed"], sh)]
                hp.append(h["cd"].evaluate(prof, ht[1] / 1e3)["exp_losses_plan"])
            if len(v6) < 3:
                trows.append(dict(timing=pn, shape=sh, n=len(v6)))
                continue
            est, lo, hi = _boot_rel(np.array(v6), np.array(hp))
            trows.append(dict(timing=pn, shape=sh, n=len(v6), E_v6=np.mean(v6), E_hip=np.mean(hp), rel=100 * est,
                              lo=100 * lo, hi=100 * hi, wtl=wtl(lo, hi)))
    L += ["", "## 3. Non-rectangular targets (N = 46, p = 0.55, 30 arrays per shape), P model", "",
          "HiPARS does not return a valid filled plan on every shape: " +
          ", ".join(f"{sh} {failed[sh]} of 30" for sh in shapes if failed[sh]) + " arrays fail (no plan, or a plan that "
          "ends with fractional positions or does not fill the target); those arrays are left out of the comparison.", "",
          "| timing | shape | arrays | E_ch v6 | E_ch HiPARS | Δ [95 % CI] |", "|---|---|---|---|---|---|"]
    for r in trows:
        if "rel" not in r:
            L.append(f"| {NAMES[r['timing']]} | {r['shape']} | {r['n']} | — | — | not comparable |")
        else:
            L.append(f"| {NAMES[r['timing']]} | {r['shape']} | {r['n']} | {r['E_v6']:.1f} | {r['E_hip']:.1f} | "
                     f"{r['rel']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}] |")
    ct = Counter(r.get("wtl", "n/a") for r in trows)
    NUM["targets"] = [ct["win"], ct["tie"], ct["loss"], ct["n/a"]]
    L += ["", "## 4. Summary", "",
          f"- ~1k atoms, 576 P-model timing cells: v6 {c['win']} wins, {c['tie']} ties, {c['loss']} losses against HiPARS.",
          f"- 1k–24k atoms, 144 P-model cells: v6 {cs['win'] + cb['win']} wins, {cs['tie'] + cb['tie']} ties, {cs['loss'] + cb['loss']} losses.",
          f"- Odd shapes: {ct['win']} wins, {ct['tie']} ties, {ct['loss']} losses, {ct['n/a']} not comparable.",
          "- U model: HiPARS not applicable (needs per-tone displacements).",
          "- Caveats: different hardware model (gap transport; checked by HiPARS's own code); our runs of the authors' "
          "code produce sequences 29 % slower than the paper reports for n_t = 400, f = 0.75 (HIPARS_REPRODUCTION.md)."]
    if lossc:
        L.append("- Cells where HiPARS is better at ~1k atoms: " + "; ".join(f"{r['profile']} p={r['p']} ({r['rel']:+.1f} %)" for r in lossc[:12]) +
                 (" …" if len(lossc) > 12 else ""))
    open(os.path.join(OUT, "HIPARS_BENCHMARK.md"), "w").write("\n".join(L) + "\n")
    with open(os.path.join(OUT, "hipars_grid.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(os.path.join(OUT, "hipars_scaling.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(srows[0])); w.writeheader(); w.writerows(srows)
    json.dump(NUM, open(os.path.join(OUT, "hipars_numbers.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
