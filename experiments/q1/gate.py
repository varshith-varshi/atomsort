"""
Q1 go/no-go gate: is there headroom for smarter atom-replacement scheduling?

  python -m experiments.q1.gate --profile slow|fast --d 3 [--shots 3000] [--decoder realistic|exact]

Rotated surface-code memory (Z basis), rounds = max(3d, 10), profiles from atomsort/qec/profiles.py (all values cited),
policies ORACLE / SEQ / PAR / AOYAMA / LAZY-2/3/5 (atomsort/qec/policies.py). Detection model: 'roleswap' for SLOW
(Atom Computing: each atom measured within two cycles), 'immediate' for FAST (loss-detecting SE every round).
Decoder 'realistic' = loss-aware MWPM with loss locations spread over the candidate gates (as in practice);
'exact' = loss locations known exactly (decoder upper bound; used because our realistic decoder reproduces only
~1.5% of Perrin et al.'s ~2.6% loss threshold, see results/q1/validate_perrin.md).
Seeds: experiments/seedsets_qec.json["gate"]. Output: results/q1/gate_<profile>_d<d>_<decoder>.json
"""
from __future__ import annotations
import argparse, json, math, os, time
import numpy as np

from atomsort.qec.profiles import PROFILES
from atomsort.qec.sim import Simulator
from atomsort.qec.policies import gate_policies

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "q1")
SEEDS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "seedsets_qec.json")))


def eps_from_PL(PL, R):
    PL = min(PL, 0.4999)
    return (1 - (1 - 2 * PL) ** (1.0 / R)) / 2


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", required=True)
    ap.add_argument("--d", type=int, required=True)
    ap.add_argument("--shots", type=int, default=3000)
    ap.add_argument("--decoder", default="realistic")
    a = ap.parse_args(argv)
    prof = PROFILES[a.profile]
    R = max(3 * a.d, 10)
    det_model = "roleswap" if a.profile == "slow" else "immediate"
    sim = Simulator(a.d, R, prof, detection=det_model)
    sim.exact_slot = a.decoder == "exact"
    seed = SEEDS["gate"]["seed_offset"] + 10000 * a.d + (0 if a.profile == "slow" else 5000)
    rows = []
    for pol in gate_policies():
        t0 = time.time()
        det, obs, log, T, atoms = sim.run(pol, a.shots, seed=seed)     # same seed: common random numbers
        fails = sim.decode(det, obs, log, float(T.mean()))
        PL = fails.mean(); se = math.sqrt(max(PL * (1 - PL), 1e-12) / a.shots)
        e, lo, hi = eps_from_PL(PL, R), eps_from_PL(max(PL - 1.96 * se, 0), R), eps_from_PL(PL + 1.96 * se, R)
        ev = float(log["refill_events"].mean())
        row = dict(policy=pol.name, profile=a.profile, d=a.d, rounds=R, shots=a.shots, decoder=a.decoder,
                   PL=PL, eps=e, eps_lo=lo, eps_hi=hi, T_ms=float(T.mean() * 1e3), T_core_ms=prof.t_core(a.d) * 1e3,
                   refill_ms=float(log["refill_time"].mean() * 1e3),
                   soft_ms=ev * (0 if pol.free else prof.t_soft) * 1e3,
                   fixed_ms=ev * (0 if pol.free else prof.t_fixed) * 1e3,
                   atoms_per_round=float(atoms.mean()), refill_events_per_round=ev,
                   sz_reload_ms=(prof.sz_reload_time / prof.sz_reload_every * 1e3) if prof.sz_reload_every else 0.0)
        row["moves_ms"] = row["refill_ms"] - row["soft_ms"] - row["fixed_ms"]
        rows.append(row)
        print(f"{a.profile} d={a.d} {a.decoder} {pol.name:8s} eps={e * 100:.3f}% [{lo * 100:.3f},{hi * 100:.3f}] "
              f"T={row['T_ms']:.2f} ms (refill {row['refill_ms']:.2f}: soft {row['soft_ms']:.2f}, fixed "
              f"{row['fixed_ms']:.2f}, moves {row['moves_ms']:.2f}) atoms/rd={row['atoms_per_round']:.2f} "
              f"({time.time() - t0:.0f}s)", flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump(rows, open(os.path.join(OUT, f"gate_{a.profile}_d{a.d}_{a.decoder}.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
