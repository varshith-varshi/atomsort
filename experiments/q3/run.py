"""
Q2/Q3 runner: evaluate replacement policies on one (profile, d) configuration.

  python -m experiments.q3.run --set dev|heldout --profile P --d D --policies NAME,... [--shots N] [--tag T]
         [--loss-scale x] [--a-max a] [--gap um] [--t-soft s]

Policy names: NONE, ANC-ONLY, ORACLE, IDEAL-MOVES, SEQ, PAR, AOYAMA, LAZY-2, BATCH2D, BDB-<priority>-B<k>.
Seeds: experiments/seedsets_qec.json (dev 500000+, held-out 600000+); common random numbers across policies.
Output: results/q3/<set>_<profile>_d<d><tag>.json
"""
from __future__ import annotations
import argparse, base64, dataclasses, json, math, os, time
import numpy as np

from atomsort.qec.profiles import PROFILES
from atomsort.qec.sim import Simulator
from atomsort.qec import policies as P

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "..", "..", "results", "q3")
SEEDS = json.load(open(os.path.join(HERE, "..", "seedsets_qec.json")))


def make(name):
    simple = {"NONE": P.NoRefill, "ANC-ONLY": P.AncOnly, "ORACLE": P.Oracle, "IDEAL-MOVES": P.IdealMoves,
              "SEQ": P.Seq, "PAR": P.Par, "AOYAMA": P.Aoyama, "AOYAMA-ST": P.AoyamaST, "BATCH2D": P.Batch2D}
    if name in simple:
        return simple[name]()
    if name.startswith("LAZY-"):
        return P.Lazy(int(name.split("-")[1]))
    if name.startswith("BDB-"):
        _, pr, b = name.split("-", 2) if name.count("-") == 2 else (None, None, None)
        parts = name.split("-")
        b = int(parts[-1][1:]); pr = "-".join(parts[1:-1])
        return P.BDB(b, pr)
    raise ValueError(name)


def eps_from_PL(PL, R):
    return (1 - (1 - 2 * min(PL, 0.4999)) ** (1.0 / R)) / 2


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "heldout"], required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--d", type=int, required=True)
    ap.add_argument("--policies", required=True)
    ap.add_argument("--shots", type=int, default=2000)
    ap.add_argument("--tag", default="")
    ap.add_argument("--loss-scale", type=float, default=1.0)
    ap.add_argument("--a-max", type=float, default=None)
    ap.add_argument("--gap", type=float, default=None)
    ap.add_argument("--t-soft", type=float, default=None)
    a = ap.parse_args(argv)
    prof = PROFILES[a.profile]
    ch = {}
    if a.loss_scale != 1.0:
        ls = a.loss_scale
        ch.update(p_loss_gate=prof.p_loss_gate * ls, data_loss_round=prof.data_loss_round * ls,
                  anc_loss_reset=prof.anc_loss_reset * ls, idle_loss_rate=prof.idle_loss_rate * ls)
    if a.a_max is not None: ch["a_max"] = a.a_max
    if a.gap is not None: ch["reservoir_gap_um"] = a.gap
    if a.t_soft is not None: ch["t_soft"] = a.t_soft
    if ch:
        prof = dataclasses.replace(prof, **ch)
    R = max(3 * a.d, 10)
    sim = Simulator(a.d, R, prof, detection="roleswap" if a.profile == "slow" else "immediate")
    base = SEEDS[a.set]["seed_offset"] + 1000 * a.d + {"slow": 0, "fast": 300, "fast_acloss": 600}[a.profile]
    rows = []
    for name in a.policies.split(","):
        pol = make(name)
        t0 = time.time()
        det, obs, log, T, atoms = sim.run(pol, a.shots, seed=base)
        f = sim.decode(det, obs, log, float(T.mean()))
        PL = float(f.mean()); se = math.sqrt(max(PL * (1 - PL), 1e-12) / a.shots)
        ev = float(log["refill_events"].mean())
        row = dict(set=a.set, policy=pol.name, profile=a.profile, d=a.d, rounds=R, shots=a.shots, tag=a.tag,
                   variant=ch, fails=int(f.sum()), PL=PL, eps=eps_from_PL(PL, R),
                   eps_lo=eps_from_PL(max(PL - 1.96 * se, 0), R), eps_hi=eps_from_PL(PL + 1.96 * se, R),
                   T_ms=float(T.mean() * 1e3), refill_ms=float(log["refill_time"].mean() * 1e3),
                   overhead_ms=ev * (0 if pol.free else prof.t_soft + prof.t_fixed) * 1e3,
                   atoms_per_round=float(atoms.mean()), events_per_round=ev,
                   fail_bits=base64.b64encode(np.packbits(f.astype(np.uint8)).tobytes()).decode())
        row["moves_ms"] = row["refill_ms"] - row["overhead_ms"]
        rows.append(row)
        print(f"{a.set} {a.profile}{a.tag} d={a.d} {pol.name:22s} eps={row['eps'] * 100:.4f}% "
              f"[{row['eps_lo'] * 100:.4f},{row['eps_hi'] * 100:.4f}] fails={row['fails']} T={row['T_ms']:.3f} ms "
              f"moves={row['moves_ms']:.3f} atoms={row['atoms_per_round']:.2f} ({time.time() - t0:.0f}s)", flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump(rows, open(os.path.join(OUT, f"{a.set}_{a.profile}_d{a.d}{a.tag}.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
