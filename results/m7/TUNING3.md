# v7 U-model selector fix (DEV sets only)

Three loading bands (f < 0.525, 0.525 ≤ f < 0.575, f ≥ 0.575); per band the line-planner thresholds n_big and k_LP; guard: every dev cell ≤ (1 + 1 %) × v6 (round-2 rule). Script `experiments/m7/tune_selector3.py`.

| band | n_big | k_LP | k_max (size rule) | objective (band) | v6 objective (band) | worst cell vs v6 |
|---|---|---|---|---|---|---|
| 0 | 1500 | 0.25 | 0.0 | 0.190 % | 0.190 % | +0.00 % |
| 1 | 1500 | inf | 4 | 3.700 % | 3.958 % | +0.00 % |
| 2 | 1500 | inf | 0.0 | 0.069 % | 0.069 % | +0.00 % |
