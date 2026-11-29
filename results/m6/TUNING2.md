# v6 selector tuning, round 2 (DEV sets only)

Why: on test set 1 the round-1 rule (κ and array size only) lost to v5 at loading 0.6 in the U model (results/m6/V6_BENCHMARK.md, test set 1). Round 2 adds the loading fraction f = atoms / sites (from the image) and a per-cell guard: in every dev cell v6's mean charged loss must be ≤ (1 + 1 %) × v5's. Rule and grid: `experiments/m6/tune_selector2.py`.

Margin 1 %: about twice the 95 % CI half-width of a 200-array dev cell (±0.5 %); smaller margins would be driven by noise in the 200-array cells, larger ones would allow systematic regressions against v5.

## 2-fold cross-validation over dev seeds

| model | fit half | params | objective (fit) | objective (held back) | worst cell vs v5 (held back) |
|---|---|---|---|---|---|
| U | even | {'k_shape': 4, 'n_eng': 1500, 'f_split': 0.525, 'k_lp_lo': 0.25, 'k_lp_hi': inf, 'n_big_lo': 1500, 'n_big_hi': inf} | 4.84 % | 4.72 % | +0.52 % |
| U | odd | {'k_shape': 2, 'n_eng': 3000, 'f_split': 0.525, 'k_lp_lo': 0.25, 'k_lp_hi': inf, 'n_big_lo': 1500, 'n_big_hi': inf} | 4.21 % | 4.23 % | +1.12 % |
| P | even | {'k_shape': 0.5, 'n_eng': 0, 'f_split': 0.575, 'k_lp_lo': 0.5, 'k_lp_hi': 4, 'n_big_lo': 1500, 'n_big_hi': 4000} | 0.78 % | 0.80 % | +0.30 % |
| P | odd | {'k_shape': 0.5, 'n_eng': 0, 'f_split': 0.575, 'k_lp_lo': 0.25, 'k_lp_hi': 4, 'n_big_lo': 1500, 'n_big_hi': 4000} | 0.65 % | 0.63 % | +1.07 % |

## Final parameters (all dev seeds)

| model | params | objective | worst dev cell vs v5 | cells within 0.1 % of the guard | round-1 rule: objective / worst cell |
|---|---|---|---|---|---|
| U | {'k_shape': 2, 'n_eng': 1500, 'f_split': 0.525, 'k_lp_lo': 0.25, 'k_lp_hi': inf, 'n_big_lo': 1500, 'n_big_hi': inf} | 4.22 % | +0.26 % | 0 of 705 | 3.09 % / +22.63 % |
| P | {'k_shape': 0.5, 'n_eng': 0, 'f_split': 0.575, 'k_lp_lo': 0.25, 'k_lp_hi': 4, 'n_big_lo': 1500, 'n_big_hi': 4000} | 0.64 % | +0.57 % | 0 of 705 | 0.75 % / +4.42 % |

## Choice shares on dev (final parameters)

| model | set | core | lr1 | lp2 | lp3 | lp4 |
|---|---|---|---|---|---|---|
| U | heldout | 59 % | 8 % | 33 % | 0 % | 0 % |
| U | scaling | 53 % | 15 % | 12 % | 0 % | 20 % |
| U | targets | 40 % | 39 % | 21 % | 0 % | 0 % |
| U | frontier | 34 % | 32 % | 0 % | 0 % | 33 % |
| P | heldout | 31 % | 0 % | 0 % | 0 % | 69 % |
| P | scaling | 18 % | 0 % | 0 % | 0 % | 82 % |
| P | targets | 20 % | 0 % | 0 % | 0 % | 80 % |
| P | frontier | 0 % | 0 % | 0 % | 0 % | 100 % |
