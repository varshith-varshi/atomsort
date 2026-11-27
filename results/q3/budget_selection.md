# BDB budget selection (DEV seeds only)

| config | B | ΔT vs BATCH2D | fails B / BATCH2D | one-sided McNemar p (B worse) |
|---|---|---|---|---|
| fast d=7 | 1 | +0.94% | 0 / 0 | 1.000 |
| fast_acloss d=7 | 1 | -0.97% | 44 / 32 | 0.008 |
| fast_acloss d=9 | 1 | -4.46% | 79 / 12 | 0.000 |
| fast_acloss d=11 | 1 | -8.06% | 186 / 13 | 0.000 |
| slow d=9 | 1 | -0.46% | 143 / 38 | 0.000 |
| fast d=7 | 2 | +0.07% | 0 / 0 | 1.000 |
| fast_acloss d=7 | 2 | -0.12% | 33 / 32 | 0.500 |
| fast_acloss d=9 | 2 | -1.31% | 14 / 12 | 0.344 |
| fast_acloss d=11 | 2 | -4.13% | 20 / 13 | 0.033 |
| slow d=9 | 2 | -0.13% | 46 / 38 | 0.019 |
| fast d=7 | 3 | +0.01% | 0 / 0 | 1.000 |
| fast_acloss d=7 | 3 | -0.01% | 32 / 32 | 1.000 |
| fast_acloss d=9 | 3 | -0.25% | 12 / 12 | 1.000 |
| fast_acloss d=11 | 3 | -1.34% | 12 / 13 | 1.000 |
| slow d=9 | 3 | -0.02% | 39 / 38 | 0.500 |

Passing budgets: B=3 (mean saving 0.32%)
**Chosen: B = 3**
