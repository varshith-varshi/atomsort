"""
Reproduction check for red-rec and bird (atomsort/planners/waterloo.py) under the papers' own model
(Cimring et al. 2023, arXiv:2212.03885, Sec. III; Afiouni et al. 2025, arXiv:2504.06182, Sec. V):

  * grid Ntx x Nty, centre-compact target of Ntx x Ntx atoms, Na0 = eps * Nt atoms placed uniformly at random;
  * each atom is corrupted by p = p_alpha^N_alpha * p_nu^N_nu * exp(-t / tau), N_alpha = its transfer operations
    (extraction + implantation), N_nu = its unit displacement steps, t = duration of the cycle
    (unbatched: every transfer t_alpha = 15 us, every unit step t_nu = 67 us, executed one after another);
  * p_alpha = p_nu = 0.985, tau = 60 s, eps = 0.6; re-image and re-solve until the target is filled (success) or
    fewer atoms than target sites remain (failure).
Atoms that stay in their dynamic traps between legs of one extraction-displacement-implantation sequence (red-rec:
donor -> redistribution -> receiver; bird: horizontal -> vertical leg) are extracted and implanted once.

Headlines: paper III (Afiouni et al. 2025, Fig. 3, unbatched): 32 x 32 atoms in 32 x 64 traps, p = 0.30 (improved red-rec),
0.54 (bird); paper I (Cimring et al. 2023, Sec. VIII): 256 atoms in 512 traps p = 0.913(2), 1024 in 2048 p = 0.21(1)
(original red-rec).

  .venv/bin/python -m experiments.m7.waterloo_repro [--trials 300]   -> results/m7/WATERLOO_REPRODUCTION.md
"""
from __future__ import annotations
import argparse, json, math, os
from multiprocessing import Pool
import numpy as np

from atomsort.config_v2 import V2Config
from atomsort.planners.waterloo import plan_redrec, plan_redrec2, plan_bird

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m7")
P_A = P_N = 0.985
T_A, T_N, TAU = 15e-6, 67e-6, 60.0
HELD = {"redistribute"}                      # move after which the atoms stay in the dynamic traps


def counts(occ, moves):
    """Per-atom transfer and unit-step counts in the papers' convention; returns (ids grid -> counts, total ops)."""
    nr, nc = occ.shape
    ids = np.full(occ.shape, -1, int); ids[occ] = np.arange(int(occ.sum()))
    n = int(occ.sum())
    Na = np.zeros(n, int); Nn = np.zeros(n, int)
    held = np.zeros(n, bool)                 # atom is still in a dynamic trap from the previous leg
    t = 0.0                                  # cycle duration: per EDI one extraction batch, max-steps displacement
    for mv in moves:                         # batches and one implantation batch (unbatched across EDIs)
        R, C = np.array(mv.rows), np.array(mv.cols)
        dR, dC = np.array(mv.dr), np.array(mv.dc)
        sub = ids[np.ix_(R, C)]
        moved = []
        for i, r in enumerate(R):
            for j, c in enumerate(C):
                a = sub[i, j]
                if a < 0:
                    continue
                if not held[a]:
                    Na[a] += 2
                Nn[a] += abs(int(dR[i])) + abs(int(dC[j]))
                held[a] = (mv.tag in HELD) or (mv.tag == "bird-h")
                moved.append((a, r + dR[i], c + dC[j]))
        steps = max(abs(int(x)) for x in list(dR) + list(dC))
        n_tr = {"redistribute": 0, "bird-h": 1, "bird-v": 1}.get(mv.tag, 2)   # transfer batches of this leg
        t += T_N * steps + T_A * n_tr
        ids[np.ix_(R, C)] = -1
        for a, r, c in moved:
            ids[r, c] = a
    return ids, Na, Nn, t


def trial(args):
    alg, ntx, nty, seed = args
    rng = np.random.default_rng([seed, ntx, nty, 2504])
    cfg = V2Config(uniform_displacement=False)
    nt = ntx * nty
    na0 = int(round(0.6 * nt))
    occ = np.zeros(nt, bool); occ[rng.choice(nt, na0, replace=False)] = True
    occ = occ.reshape(nty, ntx)
    tgt = np.zeros_like(occ); r0 = (nty - ntx) // 2; tgt[r0:r0 + ntx, :] = True
    f = {"red-rec-2023": plan_redrec, "red-rec-2025": plan_redrec2, "bird": plan_bird}[alg]
    for cyc in range(60):
        if occ[tgt].all():
            return 1, cyc
        if occ.sum() < tgt.sum():
            return 0, cyc
        pl = f(occ, tgt, cfg)
        ids, Na, Nn, t = counts(occ, pl.moves)
        surv = P_A ** Na * P_N ** Nn * math.exp(-t / TAU)
        alive = rng.random(surv.size) < surv
        new = np.zeros_like(occ)
        live_ids = ids >= 0
        new[live_ids] = alive[ids[live_ids]]
        occ = new
    return 0, 60


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=300)
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args(argv)
    R = {}
    with Pool(a.procs) as pool:
        for alg in ("red-rec-2023", "red-rec-2025", "bird"):
            for ntx, nty in ((32, 64), (16, 32)):
                res = pool.map(trial, [(alg, ntx, nty, s) for s in range(a.trials)])
                ok = np.array([x[0] for x in res], float)
                R[f"{alg}|{ntx}x{nty}"] = dict(p=float(ok.mean()), se=float(ok.std(ddof=1) / math.sqrt(len(ok))),
                                               cycles=float(np.mean([x[1] for x in res])))
    json.dump(R, open(os.path.join(OUT, "waterloo_repro.json"), "w"), indent=1)
    paper = {"red-rec-2025|32x64": 0.30, "bird|32x64": 0.54, "red-rec-2023|16x32": 0.913, "red-rec-2023|32x64": 0.21}
    L = ["# red-rec and bird reproduction (re-implementation, papers' own loss model)", "",
         "Script `experiments/m7/waterloo_repro.py`; model in its docstring (Afiouni et al. 2025 Sec. V; Cimring et al. "
         "2023 Sec. III): p_α = p_ν = 0.985 per transfer / unit step, t_α = 15 µs, t_ν = 67 µs, τ = 60 s, ε = 0.6, "
         f"Na0 = εN_t atoms, repeated cycles; {a.trials} trials per point; unbatched.", "",
         "| algorithm | grid (atoms × traps) | mean success p̄ (± s.e.) | paper | deviation | mean cycles |", "|---|---|---|---|---|---|"]
    for k, r in R.items():
        pp = paper.get(k)
        dev = f"{100 * (r['p'] / pp - 1):+.0f} %" if pp else "—"
        alg, g = k.split("|")
        L.append(f"| {alg} | {g.split('x')[0]}² in {g} | {r['p']:.3f} ± {r['se']:.3f} | {pp if pp else '—'} | {dev} | {r['cycles']:.1f} |")
    open(os.path.join(OUT, "WATERLOO_REPRODUCTION.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
