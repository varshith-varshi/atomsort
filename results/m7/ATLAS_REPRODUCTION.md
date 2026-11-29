# ATLAS reproduction (re-implementation)

Savola & Paler, arXiv:2511.16303. No public code (link removed for review); implementation `atomsort/planners/atlas.py`, script `experiments/m7/atlas_repro.py`. Paper's assumptions: W × W array, centred L × L target from the paper's sizing rule (p_loss = 0), one batch per row/column (per-tone moves).

| p_occ | W | sites M | moves (mean) | legal | fill |
|---|---|---|---|---|---|
| 0.5 | 10 | 100 | 20.1 | 30 | 1.0000 |
| 0.5 | 20 | 400 | 51.8 | 30 | 1.0000 |
| 0.5 | 50 | 2500 | 138.0 | 30 | 1.0000 |
| 0.5 | 75 | 5625 | 211.2 | 10 | 1.0000 |
| 0.5 | 100 | 10000 | 274.3 | 10 | 1.0000 |
| 0.7 | 10 | 100 | 19.8 | 30 | 1.0000 |
| 0.7 | 20 | 400 | 45.1 | 30 | 1.0000 |
| 0.7 | 50 | 2500 | 113.0 | 30 | 1.0000 |
| 0.7 | 75 | 5625 | 176.2 | 10 | 1.0000 |
| 0.7 | 100 | 10000 | 237.9 | 10 | 1.0000 |

**Move scaling:** paper M^0.55 (p_occ = 0.5 and 0.7; 0.51 for M ≥ 2500); ours M^0.56 (0.5) and M^0.53 (0.7); for M ≥ 2500: M^0.50 and M^0.54.
**Retention / target size:** paper 267 atoms (r ≈ 0.89) on 20 × 20 at p_occ = 0.75; ours 266.7 atoms (r = 0.889).
**Fill without loss:** paper 1.0; ours in the table.
