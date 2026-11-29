"""
ATLAS reproduction check (re-implementation, atomsort/planners/atlas.py) under the paper's own assumptions:
square W x W array, centred L x L target sized by the paper's rule (p_loss = 0: L = floor(sqrt(0.95 I))), per-tone
(P-model) batches = the paper's "moves" (one batch per row/column/corner group; repair moves one per segment).

Paper (arXiv:2511.16303): (i) number of moves scales as M^0.55 with M = W^2 sites for p_occ = 0.5 and 0.7 (W = 10-100);
(ii) on a 20 x 20 array at p_occ = 0.75 the mean target holds 267 atoms (r = 0.89); (iii) fill rate 1 at p_loss = 0.

  .venv/bin/python -m experiments.m7.atlas_repro   -> results/m7/atlas_repro.json, ATLAS_REPRODUCTION.md
"""
from __future__ import annotations
import json, os
import numpy as np
from atomsort.config_v2 import V2Config
from atomsort.planners.atlas import plan_atlas, atlas_target_size
from atomsort.model.v2_eval import v2_validate

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "results", "m7")


def inst(W, p, seed):
    rng = np.random.default_rng([seed, W, int(p * 100), 2511])
    occ = rng.random((W, W)) < p
    L = atlas_target_size(int(occ.sum()), W, 0.0)
    L = max(1, min(L, W))
    d = (W - L) // 2
    tgt = np.zeros((W, W), bool); tgt[d:d + L, d:d + L] = True
    return occ, tgt, L


def main():
    cfg = V2Config(uniform_displacement=False)
    R = {}
    for p in (0.5, 0.7):
        rows = []
        for W in (10, 20, 50, 75, 100):
            mv, ok, fill = [], 0, []
            for s in range(30 if W <= 50 else 10):
                occ, tgt, L = inst(W, p, s)
                pl = plan_atlas(occ, tgt, cfg)
                v = v2_validate(occ, pl.moves, cfg, tgt)
                ok += v["legal"]; fill.append(v["final"][tgt].mean()); mv.append(len(pl.moves))
            rows.append(dict(W=W, M=W * W, moves=float(np.mean(mv)), legal=ok, fill=float(np.mean(fill))))
        x = np.log([r["M"] for r in rows]); y = np.log([r["moves"] for r in rows])
        R[f"p{p}"] = dict(rows=rows, exponent=float(np.polyfit(x, y, 1)[0]),
                          exponent_M_ge_2500=float(np.polyfit(x[2:], y[2:], 1)[0]))
    Ls = [inst(20, 0.75, s)[2] ** 2 for s in range(1000)]
    R["retention_20x20_p075"] = dict(mean_target=float(np.mean(Ls)), r=float(np.mean(Ls) / (400 * 0.75)))
    json.dump(R, open(os.path.join(OUT, "atlas_repro.json"), "w"), indent=1)
    L = ["# ATLAS reproduction (re-implementation)", "",
         "Savola & Paler, arXiv:2511.16303. No public code (link removed for review); implementation "
         "`atomsort/planners/atlas.py`, script `experiments/m7/atlas_repro.py`. Paper's assumptions: W × W array, "
         "centred L × L target from the paper's sizing rule (p_loss = 0), one batch per row/column (per-tone moves).", "",
         "| p_occ | W | sites M | moves (mean) | legal | fill |", "|---|---|---|---|---|---|"]
    for p in (0.5, 0.7):
        for r in R[f"p{p}"]["rows"]:
            L.append(f"| {p} | {r['W']} | {r['M']} | {r['moves']:.1f} | {r['legal']} | {r['fill']:.4f} |")
    e5, e7 = R["p0.5"]["exponent"], R["p0.7"]["exponent"]
    L += ["", f"**Move scaling:** paper M^0.55 (p_occ = 0.5 and 0.7; 0.51 for M ≥ 2500); ours M^{e5:.2f} (0.5) and "
          f"M^{e7:.2f} (0.7); for M ≥ 2500: M^{R['p0.5']['exponent_M_ge_2500']:.2f} and M^{R['p0.7']['exponent_M_ge_2500']:.2f}.",
          f"**Retention / target size:** paper 267 atoms (r ≈ 0.89) on 20 × 20 at p_occ = 0.75; ours "
          f"{R['retention_20x20_p075']['mean_target']:.1f} atoms (r = {R['retention_20x20_p075']['r']:.3f}).",
          "**Fill without loss:** paper 1.0; ours in the table."]
    open(os.path.join(OUT, "ATLAS_REPRODUCTION.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
