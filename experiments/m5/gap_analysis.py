"""
M5 Step 0: why does psca-multi beat v5 in its winning regimes? Charged-loss decomposition on the DEV sets
(former held-out / scaling / target sets: seeds 300000+, 310000+, 320000+). No planner code is changed here.

  python -m experiments.m5.gap_analysis      -> results/m5/GAP_ANALYSIS.md, results/m5/gap_components.csv

Decomposition of the charged loss E_ch of one plan (first-order terms; the exact total is also reported and the
difference is the overlap/residual, < 1 % here because every term is small):
  pickups   = n_handoffs x (1 - s_h^2)                  every pick-up has one pick and one drop
  transport = atom_distance x (1 - s_t)                 per site carried
  vacuum    = n x (1 - exp(-T_sort / tau))              split into ramps (n_moves x (t_pick + t_drop)) and motion
  planning  = n x (1 - exp(-t_plan / tau))              idle-machine planning time
"""
from __future__ import annotations
import csv, math, os, pickle
from collections import defaultdict, Counter
import numpy as np

from atomsort.config_v2 import V2Config
from experiments.m1.report_timemodel_check import profiles
from experiments.m4.psca_common import load_idle_heldout, load_idle_scaling, v5_key_ms, M3, M4

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m5")
CFG = V2Config()
PU, TR = 1 - CFG.s_handoff ** 2, 1 - CFG.s_transport_per_site


def comps(cd, prof, ms):
    n, tau = cd.n, prof.tau
    T = cd.sort_time(prof)
    Tr = cd.n_moves * (prof.t_pick + prof.t_drop)
    vac = n * (1 - math.exp(-T / tau))
    out = dict(pickups=cd.n_handoffs * PU, transport=cd.atom_distance * TR, vac_ramps=vac * Tr / T if T else 0.0,
               vac_motion=vac * (1 - Tr / T) if T else 0.0, planning=n * (1 - math.exp(-ms / 1e3 / tau)))
    out["exact"] = cd.evaluate(prof, ms / 1e3)["exp_losses_plan"]
    out["residual"] = out["exact"] - sum(out[k] for k in ("pickups", "transport", "vac_ramps", "vac_motion", "planning"))
    out.update(n_pickups=cd.n_handoffs, distance=cd.atom_distance, moves=cd.n_moves, sort_ms=T * 1e3, plan_ms=ms,
               filled=float(cd.filled))
    return out


KEYS = ["exact", "pickups", "transport", "vac_ramps", "vac_motion", "planning", "residual",
        "n_pickups", "distance", "moves", "sort_ms", "plan_ms", "filled"]


def mean_rows(rows):
    return {k: float(np.mean([r[k] for r in rows])) for k in KEYS}


def regime_heldout(named, idle):
    m3 = {(r["model"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M3, "cands_heldout.pkl"), "rb"))["results"]}
    ps = {(r["model"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M4, "psca_heldout.pkl"), "rb"))["results"]}
    out = []
    for model in "UP":
        for pn in ("spec", "darmstadt", "barredo"):
            prof = named[pn]
            for p in (0.5, 0.55, 0.6):
                V, choice = defaultdict(list), Counter()
                for key, a in m3.items():
                    if key[0] != model or key[1] != p:
                        continue
                    t = idle[key]
                    k, ms, ch = v5_key_ms(model, a["atoms"], a["holes"], a["target"], t, prof)
                    choice[ch] += 1
                    V["v5"].append(comps(a["cands"][k], prof, ms))
                    V["psca-multi"].append(comps(ps[key]["cands"]["psca-multi"], prof, t["psca-multi"]))
                    for n in ("tetris", "lr1"):
                        V[n].append(comps(a["cands"][n], prof, t[n]))
                    V["v5-core"].append(comps(a["cands"][k if k.startswith("core") else "core2w0"], prof,
                                              t["rt2"] if not k.startswith("core") else ms))
                out.append(dict(set="heldout N=46", model=model, timing=pn, p=p, atoms=np.mean([r["atoms"] for kk, r in m3.items() if kk[0] == model and kk[1] == p]),
                                choice=dict(choice), **{n: mean_rows(v) for n, v in V.items()}))
    return out


def regime_scaling(named, T):
    m3 = {(r["model"], r["N"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M3, "scaling_heldout.pkl"), "rb"))["results"]}
    ps = {(r["model"], r["N"], r["p"], r["seed"]): r for r in pickle.load(open(os.path.join(M4, "psca_scaling.pkl"), "rb"))["results"]}
    out = []
    for model in "UP":
        for pn in ("spec", "darmstadt", "barredo"):
            prof = named[pn]
            for N in (32, 46, 70, 100, 120):
                for p in (0.5, 0.55, 0.6):
                    V, choice = defaultdict(list), Counter()
                    for key, a in m3.items():
                        if key[:3] != (model, N, p):
                            continue
                        t = T[key]
                        k, ms, ch = v5_key_ms(model, a["atoms"], a["holes"], a["target"], t, prof, scaling=True)
                        choice[ch] += 1
                        V["v5"].append(comps(a["cands"][k], prof, ms))
                        V["psca-multi"].append(comps(ps[key]["cands"]["psca-multi"], prof, t["psca-multi"]))
                        V["tetris"].append(comps(a["cands"]["tetris"], prof, t["tetris"]))
                    if not V:
                        continue
                    out.append(dict(set="scaling", model=model, timing=pn, p=p, N=N,
                                    atoms=np.mean([r["atoms"] for kk, r in m3.items() if kk[:3] == (model, N, p)]),
                                    choice=dict(choice), **{n: mean_rows(v) for n, v in V.items()}))
    return out


def regime_targets(named):
    res = pickle.load(open(os.path.join(M4, "psca_targets.pkl"), "rb"))["results"]
    idle = {}
    for r in csv.DictReader(open(os.path.join(M4, "psca_idle_targets.csv"))):
        idle[(r["model"], r["shape"], int(r["seed"]))] = {k: float(v) for k, v in r.items()
                                                          if k not in ("model", "p", "seed", "shape") and v != ""}
    out = []
    for model in "UP":
        for pn in ("spec", "darmstadt", "barredo"):
            prof = named[pn]
            for sh in ("square28", "rect20x40", "zones2", "ring", "checker"):
                V = defaultdict(list)
                for r in res:
                    if r["model"] != model or r["shape"] != sh:
                        continue
                    t = idle[(model, sh, r["seed"])]
                    for n, key in (("v5", f"v5@{pn}"), ("v5-core", f"v5core@{pn}"), ("psca-multi", "psca-multi")):
                        V[n].append(comps(r["cands"][key], prof, t[key]))
                out.append(dict(set="targets", model=model, timing=pn, shape=sh, **{n: mean_rows(v) for n, v in V.items()}))
    return out


def fmt_row(lab, d):
    return (f"| {lab} | {d['exact']:.2f} | {d['pickups']:.2f} | {d['transport']:.2f} | {d['vac_ramps']:.2f} | "
            f"{d['vac_motion']:.2f} | {d['planning']:.2f} | {d['residual']:+.2f} | {d['n_pickups']:.0f} | "
            f"{d['moves']:.0f} | {d['sort_ms']:.1f} | {d['plan_ms']:.1f} | {d['filled']:.2f} |")


HDR = ["| planner | E_ch | pick-ups | transport | vacuum: ramps | vacuum: motion | planning | residual | #pick-ups | "
       "#moves | sort ms | plan ms | filled |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]


def delta_line(a, b):
    """component differences b - a (positive = b loses more)"""
    ks = ("pickups", "transport", "vac_ramps", "vac_motion", "planning")
    tot = b["exact"] - a["exact"]
    parts = ", ".join(f"{k} {b[k] - a[k]:+.2f}" for k in ks)
    return f"v5 − psca-multi = {tot:+.2f} atoms ({parts})"


def main():
    os.makedirs(OUT, exist_ok=True)
    _, named = profiles()
    H = regime_heldout(named, load_idle_heldout())
    S = regime_scaling(named, load_idle_scaling())
    G = regime_targets(named)
    rows = []
    for blk in (H, S, G):
        for r in blk:
            for n in ("v5", "psca-multi", "tetris", "lr1", "v5-core"):
                if n in r:
                    rows.append(dict({k: r.get(k) for k in ("set", "model", "timing", "p", "N", "shape")}, planner=n, **r[n]))
    with open(os.path.join(OUT, "gap_components.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    pickle.dump(dict(H=H, S=S, G=G), open(os.path.join(OUT, "gap_components.pkl"), "wb"))
    print("wrote", len(rows), "rows")


def report():
    D = pickle.load(open(os.path.join(OUT, "gap_components.pkl"), "rb"))
    ks = ("pickups", "transport", "vac_ramps", "vac_motion", "planning")
    L = ["# Gap analysis: why lean PSCA (psca-multi) beats AtomSort v5 where it does (DEV sets)", "",
         "Step 0 of the v6 work. Data: the former held-out sets, now the DEV sets (N = 46: seeds 300000+, 200 per cell; "
         "scaling: 310000+, 30 per cell; targets: 320000+, 30 per shape). Stored plans of v5 (exactly as published: S1 "
         "choice and idle planning time as in M3) and psca-multi (results/m4). Script: `python -m experiments.m5.gap_analysis`.", "",
         "Charged loss split into first-order components (atoms): pick-ups = #pick-ups × (1 − s_h²); transport = sites "
         "carried × (1 − s_t); vacuum during sorting, split into AOD ramp time and motion time; planning = vacuum loss "
         "while the planner runs. 'residual' = exact total − sum of components (overlap of small terms).", ""]

    def table(rows, planners):
        out = list(HDR)
        for n in planners:
            out.append(fmt_row(n, rows[n]))
        return out

    L += ["## 1. N = 46 (~1000–1300 atoms), P model, slow timings (gap regime 1) and a U-model control", ""]
    for r in D["H"]:
        if (r["model"] == "P" and r["timing"] in ("darmstadt", "barredo")) or (r["model"] == "U" and r["timing"] == "spec" and r["p"] == 0.55):
            L += [f"**{r['model']} model, {r['timing']}, p = {r['p']}** (v5's S1 choices: "
                  + ", ".join(f"{k} {v}" for k, v in r["choice"].items()) + ")", ""] + \
                 table(r, ("v5", "psca-multi", "lr1", "tetris", "v5-core")) + ["", delta_line(r["psca-multi"], r["v5"]), ""]
    L += ["## 2. Large arrays, P model (gap regime 2)", "",
          "| timing | N | p | atoms | E_ch v5 / psca-multi | v5 − psca-multi by component | v5 pick-ups / moves / plan ms | psca-multi pick-ups / moves / plan ms | v5 S1 choice |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in D["S"]:
        if r["model"] == "P" and r["N"] >= 70:
            a, b = r["v5"], r["psca-multi"]
            L.append(f"| {r['timing']} | {r['N']} | {r['p']} | {r['atoms']:.0f} | {a['exact']:.1f} / {b['exact']:.1f} | "
                     + ", ".join(f"{k} {a[k] - b[k]:+.1f}" for k in ks)
                     + f" | {a['n_pickups']:.0f} / {a['moves']:.0f} / {a['plan_ms']:.1f} | {b['n_pickups']:.0f} / {b['moves']:.0f} / {b['plan_ms']:.1f} | "
                     + ", ".join(f"{k} {v}" for k, v in r["choice"].items()) + " |")
    L += ["", "## 3. Odd-shaped targets, slow timings (gap regime 3)", "",
          "| model | timing | shape | E_ch v5 / v5-core / psca-multi | v5 − psca-multi by component | v5 pick-ups / moves | psca-multi pick-ups / moves |",
          "|---|---|---|---|---|---|---|"]
    for r in D["G"]:
        if r["timing"] in ("darmstadt", "barredo"):
            a, c, b = r["v5"], r["v5-core"], r["psca-multi"]
            L.append(f"| {r['model']} | {r['timing']} | {r['shape']} | {a['exact']:.1f} / {c['exact']:.1f} / {b['exact']:.1f} | "
                     + ", ".join(f"{k} {a[k] - b[k]:+.1f}" for k in ks)
                     + f" | {a['n_pickups']:.0f} / {a['moves']:.0f} | {b['n_pickups']:.0f} / {b['moves']:.0f} |")
    # findings (numbers computed above)
    h = {(r["model"], r["timing"], r["p"]): r for r in D["H"]}
    s = {(r["model"], r["timing"], r["N"], r["p"]): r for r in D["S"]}
    g = {(r["model"], r["timing"], r["shape"]): r for r in D["G"]}
    b5 = h[("P", "barredo", 0.5)]
    big = s[("P", "barredo", 120, 0.5)]
    zb = g[("P", "barredo", "zones2")]
    L += ["", "## Findings", "",
          f"1. **N ≈ 1000, P model, slow timing: v5 picks the wrong planner.** At p = 0.5 the S1 gate chooses lr1 in "
          f"{b5['choice'].get('lr1', 0)}/200 arrays. lr1 makes {b5['v5']['n_pickups']:.0f} pick-ups vs "
          f"{b5['psca-multi']['n_pickups']:.0f} for psca-multi (+{b5['v5']['pickups'] - b5['psca-multi']['pickups']:.1f} atoms) "
          f"and {b5['v5']['moves']:.0f} vs {b5['psca-multi']['moves']:.0f} AOD moves (vacuum +"
          f"{b5['v5']['vac_ramps'] + b5['v5']['vac_motion'] - b5['psca-multi']['vac_ramps'] - b5['psca-multi']['vac_motion']:.1f}). "
          f"v5's own core has the fewest pick-ups of all ({b5['v5-core']['n_pickups']:.0f}) but {b5['v5-core']['moves']:.0f} moves, "
          f"which costs {b5['v5-core']['vac_ramps'] + b5['v5-core']['vac_motion']:.1f} atoms of vacuum on Barredo-like timing.",
          f"2. **Large arrays, P model: mostly pick-ups, then moves.** At N = 120, p = 0.5 (Barredo-like) v5 again uses lr1: "
          f"{big['v5']['n_pickups']:.0f} vs {big['psca-multi']['n_pickups']:.0f} pick-ups "
          f"(+{big['v5']['pickups'] - big['psca-multi']['pickups']:.1f} atoms), {big['v5']['moves']:.0f} vs {big['psca-multi']['moves']:.0f} moves "
          f"(vacuum +{big['v5']['vac_ramps'] + big['v5']['vac_motion'] - big['psca-multi']['vac_ramps'] - big['psca-multi']['vac_motion']:.1f}). "
          f"Planning time is a smaller term ({big['v5']['planning'] - big['psca-multi']['planning']:+.1f} atoms). Where v5 uses "
          "its core at p = 0.6, it makes FEWER pick-ups than psca-multi and loses only through extra moves.",
          f"3. **Odd shapes, slow timing: far too many moves.** For non-rectangular targets v5's core switches to its relay "
          f"mode (one atom per move in the U model). Zones, P model, Barredo-like: {zb['v5']['moves']:.0f} moves vs "
          f"{zb['psca-multi']['moves']:.0f}, vacuum +{zb['v5']['vac_ramps'] + zb['v5']['vac_motion'] - zb['psca-multi']['vac_ramps'] - zb['psca-multi']['vac_motion']:.1f} "
          f"atoms, although v5 makes fewer pick-ups ({zb['v5']['n_pickups']:.0f} vs {zb['psca-multi']['n_pickups']:.0f}).",
          "4. **What psca-multi gets right:** one AOD move per line (P model), and a row phase that transfers only deficits. "
          "In both two-phase planners the column (compression) phase makes about two thirds of all pick-ups; v5's core "
          "needs fewer because its 2-D relays use shorter chains than 1-D compression.",
          "5. **Design target for v6:** core-level pick-ups with PSCA-level move counts, i.e. batch the core's relays and "
          "supply moves line by line in the P model; and pick the planner per regime with a cost model that prices moves "
          "(vacuum per move) against pick-ups instead of the current fixed gate.", "",
          "## Exploratory prototype (dev set only)", "",
          "A first minimal-transfer two-phase planner (`atomsort/v6/mt2.py`) was tried on 6 dev arrays per cell before "
          "this note was finished. It did not beat psca-multi: its row phase touched every row (46 row moves vs ~20) and "
          "could not supply every column at p = 0.5 (each atom may move once per phase), and its column phase made as many "
          "pick-ups as PSCA's. It is kept as a documented dead end and not used.", ""]
    open(os.path.join(OUT, "GAP_ANALYSIS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[-14:]))


if __name__ == "__main__":
    main()
    report()
