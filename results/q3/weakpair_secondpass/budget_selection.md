# BDB budget selection (DEV seeds only)

| config | B | ΔT vs BATCH2D | fails B / BATCH2D | one-sided McNemar p (B worse) |
|---|---|---|---|---|
| fast d=7 | 1 | +0.93% | 0 / 0 | 1.000 |
| fast_acloss d=7 | 1 | -1.00% | 48 / 29 | 0.015 |
| fast_acloss d=9 | 1 | -4.49% | 67 / 18 | 0.000 |
| fast_acloss d=11 | 1 | -8.07% | 184 / 11 | 0.000 |
| slow d=9 | 1 | -0.47% | 125 / 40 | 0.000 |
| fast d=7 | 2 | +0.04% | 0 / 0 | 1.000 |
| fast_acloss d=7 | 2 | -0.14% | 33 / 29 | 0.336 |
| fast_acloss d=9 | 2 | -1.33% | 23 / 18 | 0.266 |
| fast_acloss d=11 | 2 | -4.14% | 22 / 11 | 0.040 |
| slow d=9 | 2 | -0.13% | 49 / 40 | 0.190 |
| fast d=7 | 3 | -0.01% | 0 / 0 | 1.000 |
| fast_acloss d=7 | 3 | -0.03% | 27 / 29 | 0.664 |
| fast_acloss d=9 | 3 | -0.26% | 13 / 18 | 0.868 |
| fast_acloss d=11 | 3 | -1.33% | 6 / 11 | 0.941 |
| slow d=9 | 3 | -0.03% | 30 / 40 | 0.912 |

Passing budgets: B=3 (mean saving 0.33%)
**Chosen: B = 3**
