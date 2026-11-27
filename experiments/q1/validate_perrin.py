"""
Q1 validation: reproduce the loss threshold of Perrin, Jandura & Pupillo (Quantum 9, 1884 (2025)): about 2.6% loss
probability per atom per CZ gate at zero depolarizing noise (standard LDU, loss-aware MWPM, d rounds).

Our setting mirrors theirs: no Pauli noise; each atom is lost with probability p_l at every two-qubit gate; data atoms
get two further exposures per round for the standard LDU (two CNOTs) and their loss is detected every round
('immediate'); lost atoms are replaced at once (ORACLE policy). Differences (stated in the report): our circuit is
Stim's CX schedule rather than their CZ circuit, the LDU is modelled only through its two loss exposures, and the
loss at the second LDU gate is always detected (theirs: 50%).

  python -m experiments.q1.validate_perrin [--shots 3000]      -> results/q1/validate_perrin.csv/.md
"""
from __future__ import annotations
import argparse, csv, dataclasses, json, os, time
import numpy as np

from atomsort.qec.profiles import SLOW
from atomsort.qec.sim import Simulator
from atomsort.qec.policies import Oracle

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "q1")
SEEDS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "seedsets_qec.json")))


def perrin_profile(p_l):
    return dataclasses.replace(SLOW, name=f"perrin p_l={p_l}", cx_pauli={}, p1=0.0, p_meas=0.0, data_px_round=0.0,
                               data_pz_round=0.0, idle_z_rate=0.0, p_loss_gate=p_l, data_loss_round=0.0,
                               anc_loss_reset=0.0, idle_loss_rate=0.0, refill_fail=0.0, sz_reload_every=0,
                               sz_reload_dephase=0.0)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", type=int, default=3000)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    rows = []
    seed = SEEDS["validation"]["seed_offset"]
    for d in (3, 5, 7):
        for p_l in (0.010, 0.015, 0.020, 0.025, 0.030, 0.035, 0.040):
            t0 = time.time()
            sim = Simulator(d, d, perrin_profile(p_l), detection="immediate", ldu_exposures=2)
            det, obs, log, T, _ = sim.run(Oracle(), a.shots, seed=seed + 1000 * d + int(p_l * 1e4))
            f = sim.decode(det, obs, log, 0.0)
            PL = f.mean(); se = np.sqrt(PL * (1 - PL) / a.shots)
            rows.append(dict(d=d, p_l=p_l, shots=a.shots, PL=PL, se=se))
            print(f"d={d} p_l={p_l:.3f} PL={PL:.4f}±{se:.4f} ({time.time() - t0:.0f}s)", flush=True)
    with open(os.path.join(OUT, "validate_perrin.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    # threshold estimate: crossing of d=3/5 and d=5/7 curves (linear interpolation in p_l)
    def crossing(d1, d2):
        P = sorted({r["p_l"] for r in rows})
        y = [next(r["PL"] for r in rows if r["d"] == d2 and r["p_l"] == p) - next(r["PL"] for r in rows if r["d"] == d1 and r["p_l"] == p) for p in P]
        for i in range(len(P) - 1):
            if y[i] < 0 <= y[i + 1]:
                return P[i] + (P[i + 1] - P[i]) * (-y[i]) / (y[i + 1] - y[i])
        return None
    c35, c57 = crossing(3, 5), crossing(5, 7)
    L = ["# Q1 validation: atom-loss threshold (Perrin, Jandura & Pupillo, Quantum 9, 1884)", "",
         "Zero Pauli noise; loss p_l per atom per two-qubit gate (+2 LDU exposures for data); d rounds; loss-aware MWPM.",
         "", "| d | " + " | ".join(f"p_l={r['p_l']:.3f}" for r in rows if r["d"] == 3) + " |",
         "|---|" + "---|" * 7]
    for d in (3, 5, 7):
        L.append(f"| {d} | " + " | ".join(f"{r['PL']:.3f}±{r['se']:.3f}" for r in rows if r["d"] == d) + " |")
    L += ["", f"Crossing d=3/5: {c35}; d=5/7: {c57}. Published: ≈ 0.026 (both LDU schemes)."]
    open(os.path.join(OUT, "validate_perrin.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
