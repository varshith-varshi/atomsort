# v4 acceptance report (charged)

**exp_losses below = planning-charged expected loss** (primary v4 metric).

Planners marked * are ours (v4-*, v3*, v2*, lr1*); every other planner is a reference. Planning times were measured under heavy machine load (see RESULTS.md, idle pass).

## Means per configuration

| model | p | planner | n | sort time [ms] | exp. atoms lost | pick-ups | fill ≤3 rounds | plan [ms] |
|---|---|---|---|---|---|---|---|---|
| P | 0.5 | lr1 * | 200 | 10.2 | 18.23 | 1277 | 0.185 | 5.1 |
| P | 0.5 | v3b * | 200 | 45.2 | 17.21 | 944 | 0.525 | 17.1 |
| P | 0.5 | v4-any10 * | 200 | 43.8 | 16.79 | 904 | 0.550 | 11.7 |
| P | 0.5 | v4-rt * | 200 | 43.8 | 16.74 | 904 | 0.510 | 10.2 |
| P | 0.5 | tetris | 200 | 10.0 | 18.79 | 1341 | 0.410 | 4.4 |
| P | 0.5 | tetris-rr3 | 200 | 10.0 | 18.87 | 1341 | 0.515 | 6.7 |
| P | 0.55 | lr1 * | 200 | 9.0 | 16.28 | 1151 | 0.275 | 4.7 |
| P | 0.55 | v3b * | 200 | 25.3 | 14.57 | 858 | 0.585 | 9.8 |
| P | 0.55 | v4-any10 * | 200 | 24.5 | 14.30 | 837 | 0.605 | 6.3 |
| P | 0.55 | v4-rt * | 200 | 24.5 | 14.27 | 837 | 0.625 | 5.5 |
| P | 0.55 | tetris | 200 | 8.9 | 16.83 | 1214 | 0.440 | 4.2 |
| P | 0.55 | tetris-rr3 | 200 | 8.9 | 16.91 | 1214 | 0.565 | 6.4 |
| P | 0.6 | lr1 * | 200 | 7.3 | 13.95 | 985 | 0.230 | 4.8 |
| P | 0.6 | v3b * | 200 | 9.7 | 12.26 | 788 | 0.545 | 4.1 |
| P | 0.6 | v4-any10 * | 200 | 9.5 | 12.20 | 784 | 0.580 | 3.6 |
| P | 0.6 | v4-rt * | 200 | 9.5 | 12.17 | 784 | 0.590 | 2.8 |
| P | 0.6 | tetris | 200 | 7.8 | 14.26 | 1017 | 0.495 | 4.6 |
| P | 0.6 | tetris-rr3 | 200 | 7.8 | 14.35 | 1017 | 0.635 | 6.7 |
| U | 0.5 | lr1 * | 200 | 58.7 | 20.18 | 1277 | 0.170 | 12.6 |
| U | 0.5 | v3b * | 200 | 79.8 | 18.62 | 944 | 0.555 | 23.1 |
| U | 0.5 | v4-any10 * | 200 | 78.5 | 18.17 | 904 | 0.590 | 16.6 |
| U | 0.5 | v4-rt * | 200 | 78.5 | 18.11 | 904 | 0.605 | 14.8 |
| U | 0.5 | tetris | 200 | 71.8 | 21.26 | 1341 | 0.425 | 14.0 |
| U | 0.5 | tetris-rr3 | 200 | 71.8 | 21.93 | 1341 | 0.485 | 33.1 |
| U | 0.55 | lr1 * | 200 | 47.3 | 17.97 | 1151 | 0.165 | 10.6 |
| U | 0.55 | v3b * | 200 | 58.0 | 16.01 | 858 | 0.670 | 14.5 |
| U | 0.55 | v4-any10 * | 200 | 57.2 | 15.73 | 837 | 0.625 | 10.9 |
| U | 0.55 | v4-rt * | 200 | 57.2 | 15.66 | 837 | 0.640 | 9.1 |
| U | 0.55 | tetris | 200 | 58.5 | 18.98 | 1214 | 0.445 | 10.9 |
| U | 0.55 | tetris-rr3 | 200 | 58.5 | 19.56 | 1214 | 0.505 | 25.9 |
| U | 0.6 | lr1 * | 200 | 37.6 | 15.40 | 985 | 0.235 | 9.2 |
| U | 0.6 | v3b * | 200 | 38.9 | 13.64 | 788 | 0.565 | 7.7 |
| U | 0.6 | v4-any10 * | 200 | 38.7 | 13.58 | 784 | 0.585 | 7.3 |
| U | 0.6 | v4-rt * | 200 | 38.7 | 13.53 | 784 | 0.580 | 6.0 |
| U | 0.6 | tetris | 200 | 46.9 | 16.08 | 1017 | 0.510 | 8.9 |
| U | 0.6 | tetris-rr3 | 200 | 46.9 | 16.60 | 1017 | 0.590 | 21.2 |

## Acceptance report for `v4-rt` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 43.85 | tetris | 10.04 | +336.5% [+329.6%, +343.3%] | 3.4e-33 | – |  |
| exp_losses | 16.74 | tetris | 18.79 | -10.9% [-11.4%, -10.5%] | 3.4e-33 | – |  |
| success_fb | 0.51 | tetris-rr3 | 0.515 | -0.005 [-0.105, +0.095] | 1 | – |  |
| plan_time_ms | 10.16 | tetris | 4.393 | +131.3% [+118.4%, +144.8%] | 5.8e-33 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 24.47 | tetris | 8.87 | +175.9% [+168.1%, +183.8%] | 3.4e-33 | – |  |
| exp_losses | 14.27 | tetris | 16.83 | -15.2% [-15.7%, -14.7%] | 3.4e-33 | – |  |
| success_fb | 0.625 | tetris-rr3 | 0.565 | +0.060 [-0.035, +0.160] | 1 | – |  |
| plan_time_ms | 5.541 | tetris | 4.241 | +30.7% [+22.3%, +40.2%] | 7.1e-15 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.469 | tetris | 7.781 | +21.7% [+17.0%, +26.3%] | 1.7e-12 | – |  |
| exp_losses | 12.17 | tetris | 14.26 | -14.7% [-15.2%, -14.1%] | 3.4e-33 | – |  |
| success_fb | 0.59 | tetris-rr3 | 0.635 | -0.045 [-0.140, +0.050] | 1 | – |  |
| plan_time_ms | 2.827 | tetris | 4.581 | -38.3% [-43.6%, -32.2%] | 6e-19 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.48 | tetris | 71.84 | +9.3% [+8.3%, +10.2%] | 2.4e-30 | – |  |
| exp_losses | 18.11 | tetris | 21.26 | -14.9% [-15.3%, -14.4%] | 3.4e-33 | – |  |
| success_fb | 0.605 | tetris-rr3 | 0.485 | +0.120 [+0.025, +0.215] | 0.086 | – |  |
| plan_time_ms | 14.79 | tetris | 13.98 | +5.9% [+0.5%, +11.8%] | 0.0043 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 57.22 | tetris | 58.52 | -2.2% [-3.3%, -1.1%] | 0.0011 | – |  |
| exp_losses | 15.66 | tetris | 18.98 | -17.5% [-17.9%, -17.0%] | 3.4e-33 | – |  |
| success_fb | 0.64 | tetris-rr3 | 0.505 | +0.135 [+0.035, +0.230] | 0.052 | – |  |
| plan_time_ms | 9.084 | tetris | 10.86 | -16.4% [-21.0%, -11.2%] | 8.2e-15 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.67 | tetris | 46.93 | -17.6% [-18.6%, -16.6%] | 3.4e-33 | – |  |
| exp_losses | 13.53 | tetris | 16.08 | -15.9% [-16.4%, -15.3%] | 3.4e-33 | – |  |
| success_fb | 0.58 | tetris-rr3 | 0.59 | -0.010 [-0.105, +0.085] | 1 | – |  |
| plan_time_ms | 6.001 | tetris | 8.947 | -32.9% [-36.6%, -28.7%] | 9.2e-24 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## Acceptance report for `v4-any10` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 43.85 | tetris | 10.04 | +336.5% [+329.6%, +343.3%] | 3.4e-33 | – |  |
| exp_losses | 16.79 | tetris | 18.79 | -10.6% [-11.1%, -10.2%] | 3.4e-33 | – |  |
| success_fb | 0.55 | tetris-rr3 | 0.515 | +0.035 [-0.060, +0.135] | 1 | – |  |
| plan_time_ms | 11.65 | tetris | 4.393 | +165.2% [+148.1%, +182.9%] | 3.4e-33 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 24.47 | tetris | 8.87 | +175.9% [+168.1%, +183.8%] | 3.4e-33 | – |  |
| exp_losses | 14.3 | tetris | 16.83 | -15.0% [-15.5%, -14.5%] | 3.4e-33 | – |  |
| success_fb | 0.605 | tetris-rr3 | 0.565 | +0.040 [-0.055, +0.140] | 1 | – |  |
| plan_time_ms | 6.323 | tetris | 4.241 | +49.1% [+39.9%, +59.2%] | 7.2e-24 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.469 | tetris | 7.781 | +21.7% [+17.0%, +26.3%] | 1.7e-12 | – |  |
| exp_losses | 12.2 | tetris | 14.26 | -14.5% [-15.0%, -13.9%] | 3.4e-33 | – |  |
| success_fb | 0.58 | tetris-rr3 | 0.635 | -0.055 [-0.150, +0.040] | 1 | – |  |
| plan_time_ms | 3.557 | tetris | 4.581 | -22.4% [-28.0%, -16.1%] | 4.6e-14 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.48 | tetris | 71.84 | +9.3% [+8.3%, +10.2%] | 2.4e-30 | – |  |
| exp_losses | 18.17 | tetris | 21.26 | -14.6% [-15.0%, -14.1%] | 3.4e-33 | – |  |
| success_fb | 0.59 | tetris-rr3 | 0.485 | +0.105 [+0.005, +0.200] | 0.23 | – |  |
| plan_time_ms | 16.56 | tetris | 13.98 | +18.5% [+12.6%, +24.4%] | 9.6e-15 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 57.22 | tetris | 58.52 | -2.2% [-3.3%, -1.1%] | 0.0011 | – |  |
| exp_losses | 15.73 | tetris | 18.98 | -17.1% [-17.6%, -16.6%] | 3.4e-33 | – |  |
| success_fb | 0.625 | tetris-rr3 | 0.505 | +0.120 [+0.020, +0.215] | 0.13 | – |  |
| plan_time_ms | 10.88 | tetris | 10.86 | +0.2% [-5.7%, +6.7%] | 0.0084 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.67 | tetris | 46.93 | -17.6% [-18.6%, -16.6%] | 3.4e-33 | – |  |
| exp_losses | 13.58 | tetris | 16.08 | -15.5% [-16.1%, -15.0%] | 3.4e-33 | – |  |
| success_fb | 0.585 | tetris-rr3 | 0.59 | -0.005 [-0.095, +0.090] | 1 | – |  |
| plan_time_ms | 7.321 | tetris | 8.947 | -18.2% [-23.0%, -13.2%] | 1.7e-15 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**
