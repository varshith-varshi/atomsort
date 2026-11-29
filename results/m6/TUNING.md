# v6 selector tuning (DEV sets only)

Rule and grid: see `experiments/m6/tune_selector.py`. Regret = mean over items of E_ch(choice) / E_ch(best of core, lr1, LP2, LP3 on that item) − 1, equal weight per set (held-out N = 46 × 198 timing profiles; scaling × 4 named timings; targets × 3 named timings; frontier (10k-20k atoms) × 4 named timings).

## 2-fold cross-validation over dev seeds (overfitting check)

| model | fold | params fitted on the other half | regret on fit half | regret on held-back half |
|---|---|---|---|---|
| U | fit on even seeds | {'k_shape': 0.5, 'n_big': 1500, 'k_lp': 1, 'n_eng': 1500, 'n_orient': inf} | 3.23 % | 2.94 % |
| U | fit on odd seeds | {'k_shape': 0.5, 'n_big': 1500, 'k_lp': 1, 'n_eng': 1500, 'n_orient': inf} | 2.94 % | 3.23 % |
| P | fit on even seeds | {'k_shape': 0.5, 'n_big': 1500, 'k_lp': 0.25, 'n_eng': 0, 'n_orient': inf} | 0.73 % | 0.77 % |
| P | fit on odd seeds | {'k_shape': 0.5, 'n_big': 1500, 'k_lp': 0.25, 'n_eng': 0, 'n_orient': inf} | 0.77 % | 0.73 % |

## Final parameters (fitted on all dev seeds)

| model | params | v6 regret | v5's regret on the same items | psca-multi's regret |
|---|---|---|---|---|
| U | {'k_shape': 0.5, 'n_big': 1500, 'k_lp': 1, 'n_eng': 1500, 'n_orient': inf} | 3.09 % | 8.87 % | 16.07 % |
| P | {'k_shape': 0.5, 'n_big': 1500, 'k_lp': 0.25, 'n_eng': 0, 'n_orient': inf} | 0.75 % | 17.79 % | 5.42 % |

## How often each planner is chosen on dev (final parameters)

| model | set | core | lr1 | lp2 | lp3 | lp4 |
|---|---|---|---|---|---|---|
| U | heldout | 26 % | 0 % | 74 % | 0 % | 0 % |
| U | scaling | 25 % | 0 % | 15 % | 0 % | 60 % |
| U | targets | 20 % | 13 % | 67 % | 0 % | 0 % |
| U | frontier | 0 % | 0 % | 0 % | 0 % | 100 % |
| P | heldout | 1 % | 0 % | 0 % | 0 % | 99 % |
| P | scaling | 5 % | 0 % | 0 % | 0 % | 95 % |
| P | targets | 20 % | 0 % | 0 % | 0 % | 80 % |
| P | frontier | 0 % | 0 % | 0 % | 0 % | 100 % |
