"""
Q4 regime analysis: refill time of each scheduler for code distances beyond what we can decode (d = 5..25).

Why timing alone is enough: SEQ, PAR, BATCH2D and IDEAL-MOVES refill exactly the same sites in the same cycle; they
differ only in how long the refill takes. Their logical error then differs only through the extra idle time, which is
small (held-out runs, d <= 11: no significant error difference between BATCH2D and PAR). We therefore sample vacancy
patterns, call the SAME policy code (atomsort/qec/policies.py) on them, and report the cycle time.

Vacancy model [derived, first-order]: every site is empty after a cycle independently, with
  p_anc  = 4 p_gate + anc_loss_reset + idle_loss * T,      p_data = 4 p_gate + data_loss_round + idle_loss * T.
It is checked against the full co-simulator's refilled atoms per round at d = 5..11 (held-out runs).

  python -m experiments.q4.scaling   -> results/q4/scaling.md, results/q4/scaling.json, results/q4/fig_scaling.png
Seeds: dev set (500000+); nothing is tuned here.
"""
from __future__ import annotations
import glob, json, os
import numpy as np
import stim
from atomsort.qec.profiles import PROFILES
from atomsort.qec.policies import Seq, Par, Batch2D, IdealMoves, Aoyama, AoyamaST

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "q4")
SEED = json.load(open(os.path.join(os.path.dirname(__file__), "..", "seedsets_qec.json")))["dev"]["seed_offset"]


class Stub:
    """the attributes the policies read from a Simulator."""
    def __init__(self, d, prof):
        c = stim.Circuit.generated("surface_code:rotated_memory_z", distance=d, rounds=1).flattened()
        co = c.get_final_qubit_coordinates()
        anc, data = [], []
        for ins in c:
            if ins.name == "MR" and not anc:
                anc = [t.value for t in ins.targets_copy()]
            if ins.name == "M":
                data = [t.value for t in ins.targets_copy()]
        self.d, self.prof, self.data, self.anc = d, prof, data, anc
        self.di = {q: i for i, q in enumerate(data)}; self.ai = {a: i for i, a in enumerate(anc)}
        self.coords = {q: tuple(co[q]) for q in data + anc}


def rates(prof, d):
    T = prof.t_core(d)
    pa = 4 * prof.p_loss_gate + prof.anc_loss_reset + prof.idle_loss_rate * T
    pd = 4 * prof.p_loss_gate + prof.data_loss_round + prof.idle_loss_rate * T
    return pd, pa


def run(profile, d, cycles=400, seed=SEED, cal=1.0):
    prof = PROFILES[profile]
    sim = Stub(d, prof)
    rng = np.random.default_rng(seed + d)
    pd, pa = rates(prof, d)
    pd, pa = cal * pd, cal * pa
    pols = {"SEQ": Seq(), "PAR": Par(), "BATCH2D": Batch2D(), "IDEAL-MOVES": IdealMoves(), "AOYAMA": Aoyama(), "AOYAMA-ST": AoyamaST()}
    t = {k: [] for k in pols}; atoms = []; left_aoy = []; dist_aoy = []
    for _ in range(cycles):
        vd = list(np.flatnonzero(rng.random(len(sim.data)) < pd))
        va = list(np.flatnonzero(rng.random(len(sim.anc)) < pa))
        atoms.append(len(vd) + len(va))
        for k, p in pols.items():
            res = p.decide(sim, 0, 0, vd, va, rng)
            t[k].append(res[2])
            if k == "AOYAMA":
                left_aoy.append(len(vd) + len(va) - len(res[0]) - len(res[1]))
                dist_aoy.append(len(res[3]) if len(res) > 3 else 0)
    core = 1e3 * (prof.t_core(d) + (prof.sz_reload_time / prof.sz_reload_every if prof.sz_reload_every else 0.0))
    row = dict(profile=profile, d=d, atoms_per_round=float(np.mean(atoms)), T_core_ms=core,
               aoyama_left_per_round=float(np.mean(left_aoy)), aoyama_replaced_per_round=float(np.mean(dist_aoy)),
               cal=cal)
    for k in pols:
        row[f"T_{k}_ms"] = core + 1e3 * float(np.mean(t[k]))
    return row


def measured(set_="heldout"):
    """refilled atoms per round from the co-simulator runs (PAR rows) of one seed set."""
    m = {}
    for f in glob.glob(os.path.join(OUT, "..", "q3", f"{set_}_*_d*.json")):
        if "_abl" in f or "_sens" in f:
            continue
        for r in json.load(open(f)):
            if r["policy"] == "PAR":
                m[(r["profile"], r["d"])] = (r["atoms_per_round"], r["T_ms"])
    return m


def main():
    os.makedirs(OUT, exist_ok=True)
    meas = measured()
    dev = measured("dev")
    # calibrate the first-order vacancy rate to the co-simulator (one factor per profile, from DEV runs)
    cal = {}
    for p in ("slow", "fast", "fast_acloss"):
        ratios = [dev[(p, d)][0] / run(p, d, cycles=2000)["atoms_per_round"] for d in (5, 7, 9, 11) if (p, d) in dev]
        cal[p] = float(np.mean(ratios)) if ratios else 1.0
    rows = [run(p, d, cal=cal[p]) for p in ("slow", "fast", "fast_acloss") for d in (5, 7, 9, 11, 13, 15, 17, 19, 21, 25)]
    L = ["# Q4 regime analysis: refill time vs code distance (timing only)", "",
         "Same policy code as the co-simulator; vacancies sampled per site (first-order rates, see "
         "`experiments/q4/scaling.py`); 400 cycles per point, dev seeds. Error is not simulated here: SEQ, PAR, "
         "BATCH2D and IDEAL-MOVES refill the same sites and differ only in time. AOYAMA refills one block per cycle "
         "(with the authors' small operation-failure penalty it chooses a block covering nearly every vacancy) and RE-PLACES "
         "every occupied atom inside the block; their state transfer (CZ-H-CZ in the paper) is NOT charged in time here, "
         "which favours AOYAMA (column 'AOYAMA re-placed/round'). AOYAMA-ST charges it: one gate layer of the round "
         "whenever a data atom is transferred (time only here; its error is in the held-out co-simulation).", "",
         "Calibration factor on the first-order vacancy rate (co-sim / model, DEV runs; held-out column is an independent check): "
         + ", ".join(f"{k} {v:.3f}" for k, v in cal.items()), "",
         "| profile | d | atoms/round (model) | atoms/round (co-sim, held-out) | T_PAR model / co-sim (ms) | core | IDEAL-MOVES | SEQ | PAR | BATCH2D | AOYAMA | AOYAMA-ST | AOYAMA left / re-placed per round | move share of T (PAR) | BATCH2D vs PAR | closure of PAR→IDEAL gap |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        mm = meas.get((r["profile"], r["d"]))
        ms = f"{mm[0]:.2f}" if mm else ""
        mt = f"{r['T_PAR_ms']:.2f} / {mm[1]:.2f}" if mm else f"{r['T_PAR_ms']:.2f} / —"
        share = 100 * (r["T_PAR_ms"] - r["T_IDEAL-MOVES_ms"]) / r["T_PAR_ms"]
        gain = 100 * (r["T_BATCH2D_ms"] - r["T_PAR_ms"]) / r["T_PAR_ms"]
        gap = r["T_PAR_ms"] - r["T_IDEAL-MOVES_ms"]
        clo = 100 * (r["T_PAR_ms"] - r["T_BATCH2D_ms"]) / gap if gap > 0 else 0
        r.update(move_share_par=share, batch2d_vs_par=gain, closure_par_ideal=clo)
        L.append(f"| {r['profile']} | {r['d']} | {r['atoms_per_round']:.2f} | {ms} | {mt} | {r['T_core_ms']:.2f} | "
                 f"{r['T_IDEAL-MOVES_ms']:.2f} | {r['T_SEQ_ms']:.2f} | {r['T_PAR_ms']:.2f} | {r['T_BATCH2D_ms']:.2f} | "
                 f"{r['T_AOYAMA_ms']:.2f} | {r['T_AOYAMA-ST_ms']:.2f} | {r['aoyama_left_per_round']:.2f} / {r['aoyama_replaced_per_round']:.0f} | {share:.1f}% | {gain:+.1f}% | {clo:.0f}% |")
    open(os.path.join(OUT, "scaling.md"), "w").write("\n".join(L) + "\n")
    json.dump(rows, open(os.path.join(OUT, "scaling.json"), "w"), indent=1)
    print("\n".join(L))
    figure(rows)


def figure(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
    col = {"IDEAL-MOVES": "#555555", "SEQ": "#d6453d", "PAR": "#e8a33d", "AOYAMA": "#8a5cc2", "AOYAMA-ST": "#c9a8ec", "BATCH2D": "#007173"}
    for ax, p in zip(axes, ("slow", "fast", "fast_acloss")):
        rs = [r for r in rows if r["profile"] == p]
        ds = [r["d"] for r in rs]
        for k, c in col.items():
            ax.plot(ds, [100 * (r[f"T_{k}_ms"] - r["T_core_ms"]) / r[f"T_{k}_ms"] for r in rs], "o-", color=c, label=k, ms=4)
        ax.set_title({"slow": "SLOW (Atom Computing)", "fast": "FAST (Harvard/Sharma)", "fast_acloss": "FAST timing + AC loss (scenario)"}[p], fontsize=10)
        ax.set_xlabel("code distance d"); ax.set_ylabel("refill share of cycle time (%)"); ax.grid(alpha=.3)
    axes[0].legend(fontsize=8, frameon=False)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_scaling.png"), dpi=140)


if __name__ == "__main__":
    main()
