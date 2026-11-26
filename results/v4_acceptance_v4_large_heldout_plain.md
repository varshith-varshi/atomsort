# v4 acceptance report (plain)

exp_losses = v1 definition (planning time NOT charged).

Planners marked * are ours (v4-*, v3*, v2*, lr1*); every other planner is a reference. Planning times were measured under heavy machine load (see RESULTS.md, idle pass).

## Means per configuration

| model | p | planner | n | sort time [ms] | exp. atoms lost | pick-ups | fill ≤3 rounds | plan [ms] |
|---|---|---|---|---|---|---|---|---|
| P | 0.5 | lr1 * | 200 | 10.2 | 18.06 | 1277 | 0.195 | 5.1 |
| P | 0.5 | v3b * | 200 | 45.2 | 16.61 | 944 | 0.525 | 18.3 |
| P | 0.5 | v4-any10 * | 200 | 43.8 | 16.38 | 904 | 0.530 | 13.5 |
| P | 0.5 | v4-rt * | 200 | 43.8 | 16.38 | 904 | 0.535 | 11.5 |
| P | 0.5 | tetris | 200 | 10.0 | 18.63 | 1341 | 0.400 | 4.5 |
| P | 0.5 | tetris-rr3 | 200 | 10.0 | 18.63 | 1341 | 0.520 | 6.6 |
| P | 0.55 | lr1 * | 200 | 9.0 | 16.09 | 1151 | 0.225 | 5.2 |
| P | 0.55 | v3b * | 200 | 25.3 | 14.19 | 858 | 0.560 | 10.6 |
| P | 0.55 | v4-any10 * | 200 | 24.5 | 14.06 | 837 | 0.595 | 8.2 |
| P | 0.55 | v4-rt * | 200 | 24.5 | 14.06 | 837 | 0.605 | 7.0 |
| P | 0.55 | tetris | 200 | 8.9 | 16.67 | 1214 | 0.430 | 4.7 |
| P | 0.55 | tetris-rr3 | 200 | 8.9 | 16.67 | 1214 | 0.545 | 7.0 |
| P | 0.6 | lr1 * | 200 | 7.3 | 13.75 | 985 | 0.255 | 4.5 |
| P | 0.6 | v3b * | 200 | 9.7 | 12.09 | 788 | 0.550 | 4.0 |
| P | 0.6 | v4-any10 * | 200 | 9.5 | 12.05 | 784 | 0.580 | 4.1 |
| P | 0.6 | v4-rt * | 200 | 9.5 | 12.05 | 784 | 0.590 | 3.3 |
| P | 0.6 | tetris | 200 | 7.8 | 14.07 | 1017 | 0.510 | 4.1 |
| P | 0.6 | tetris-rr3 | 200 | 7.8 | 14.07 | 1017 | 0.660 | 5.9 |
| U | 0.5 | lr1 * | 200 | 58.7 | 19.73 | 1277 | 0.165 | 13.7 |
| U | 0.5 | v3b * | 200 | 79.8 | 17.81 | 944 | 0.570 | 24.2 |
| U | 0.5 | v4-any10 * | 200 | 78.5 | 17.58 | 904 | 0.585 | 18.1 |
| U | 0.5 | v4-rt * | 200 | 78.5 | 17.58 | 904 | 0.580 | 16.7 |
| U | 0.5 | tetris | 200 | 71.8 | 20.77 | 1341 | 0.430 | 15.1 |
| U | 0.5 | tetris-rr3 | 200 | 71.8 | 20.77 | 1341 | 0.480 | 33.5 |
| U | 0.55 | lr1 * | 200 | 47.3 | 17.56 | 1151 | 0.200 | 11.0 |
| U | 0.55 | v3b * | 200 | 58.0 | 15.44 | 858 | 0.660 | 15.1 |
| U | 0.55 | v4-any10 * | 200 | 57.2 | 15.31 | 837 | 0.630 | 12.4 |
| U | 0.55 | v4-rt * | 200 | 57.2 | 15.31 | 837 | 0.620 | 11.1 |
| U | 0.55 | tetris | 200 | 58.5 | 18.56 | 1214 | 0.440 | 11.6 |
| U | 0.55 | tetris-rr3 | 200 | 58.5 | 18.56 | 1214 | 0.530 | 26.2 |
| U | 0.6 | lr1 * | 200 | 37.6 | 15.02 | 985 | 0.200 | 9.6 |
| U | 0.6 | v3b * | 200 | 38.9 | 13.32 | 788 | 0.580 | 8.6 |
| U | 0.6 | v4-any10 * | 200 | 38.7 | 13.27 | 784 | 0.595 | 8.5 |
| U | 0.6 | v4-rt * | 200 | 38.7 | 13.27 | 784 | 0.580 | 7.7 |
| U | 0.6 | tetris | 200 | 46.9 | 15.70 | 1017 | 0.480 | 9.6 |
| U | 0.6 | tetris-rr3 | 200 | 46.9 | 15.70 | 1017 | 0.590 | 22.2 |

## Acceptance report for `v4-rt` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 43.85 | tetris | 10.04 | +336.5% [+329.6%, +343.3%] | 3.4e-33 | – |  |
| exp_losses | 16.38 | tetris | 18.63 | -12.1% [-12.5%, -11.7%] | 3.4e-33 | – |  |
| success_fb | 0.535 | tetris-rr3 | 0.52 | +0.015 [-0.080, +0.110] | 1 | – |  |
| plan_time_ms | 11.46 | tetris | 4.53 | +152.9% [+139.1%, +167.2%] | 3.4e-33 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 24.47 | tetris | 8.87 | +175.9% [+168.1%, +183.8%] | 3.4e-33 | – |  |
| exp_losses | 14.06 | tetris | 16.67 | -15.7% [-16.1%, -15.2%] | 3.4e-33 | – |  |
| success_fb | 0.605 | tetris-rr3 | 0.545 | +0.060 [-0.035, +0.160] | 0.86 | – |  |
| plan_time_ms | 7.014 | tetris | 4.674 | +50.1% [+39.7%, +60.8%] | 2.9e-22 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.469 | tetris | 7.781 | +21.7% [+17.0%, +26.3%] | 1.8e-12 | – |  |
| exp_losses | 12.05 | tetris | 14.07 | -14.3% [-14.9%, -13.8%] | 3.4e-33 | – |  |
| success_fb | 0.59 | tetris-rr3 | 0.66 | -0.070 [-0.160, +0.025] | 0.68 | – |  |
| plan_time_ms | 3.347 | tetris | 4.07 | -17.8% [-22.6%, -12.4%] | 7.5e-13 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.48 | tetris | 71.84 | +9.3% [+8.3%, +10.2%] | 2.4e-30 | – |  |
| exp_losses | 17.58 | tetris | 20.77 | -15.3% [-15.7%, -15.0%] | 3.4e-33 | – |  |
| success_fb | 0.58 | tetris-rr3 | 0.48 | +0.100 [+0.005, +0.190] | 0.3 | – |  |
| plan_time_ms | 16.72 | tetris | 15.06 | +11.1% [+2.6%, +20.1%] | 2.2e-07 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 57.22 | tetris | 58.52 | -2.2% [-3.3%, -1.1%] | 0.0011 | – |  |
| exp_losses | 15.31 | tetris | 18.56 | -17.5% [-18.0%, -17.1%] | 3.4e-33 | – |  |
| success_fb | 0.62 | tetris-rr3 | 0.53 | +0.090 [-0.010, +0.185] | 0.41 | – |  |
| plan_time_ms | 11.09 | tetris | 11.58 | -4.2% [-9.6%, +1.2%] | 0.0029 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.67 | tetris | 46.93 | -17.6% [-18.6%, -16.6%] | 3.4e-33 | – |  |
| exp_losses | 13.27 | tetris | 15.7 | -15.5% [-16.0%, -15.0%] | 3.4e-33 | – |  |
| success_fb | 0.58 | tetris-rr3 | 0.59 | -0.010 [-0.100, +0.090] | 1 | – |  |
| plan_time_ms | 7.744 | tetris | 9.589 | -19.2% [-24.5%, -13.4%] | 7.4e-15 | – |  |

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
| exp_losses | 16.38 | tetris | 18.63 | -12.1% [-12.5%, -11.7%] | 3.4e-33 | – |  |
| success_fb | 0.53 | tetris-rr3 | 0.52 | +0.010 [-0.090, +0.110] | 1 | – |  |
| plan_time_ms | 13.5 | tetris | 4.53 | +197.9% [+180.1%, +216.6%] | 3.4e-33 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 24.47 | tetris | 8.87 | +175.9% [+168.1%, +183.8%] | 3.4e-33 | – |  |
| exp_losses | 14.06 | tetris | 16.67 | -15.7% [-16.1%, -15.2%] | 3.4e-33 | – |  |
| success_fb | 0.595 | tetris-rr3 | 0.545 | +0.050 [-0.045, +0.150] | 1 | – |  |
| plan_time_ms | 8.161 | tetris | 4.674 | +74.6% [+62.4%, +87.7%] | 2e-26 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.469 | tetris | 7.781 | +21.7% [+17.0%, +26.3%] | 2.2e-12 | – |  |
| exp_losses | 12.05 | tetris | 14.07 | -14.3% [-14.9%, -13.8%] | 3.4e-33 | – |  |
| success_fb | 0.58 | tetris-rr3 | 0.66 | -0.080 [-0.170, +0.010] | 0.57 | – |  |
| plan_time_ms | 4.066 | tetris | 4.07 | -0.1% [-5.3%, +5.6%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.48 | tetris | 71.84 | +9.3% [+8.3%, +10.2%] | 2.4e-30 | – |  |
| exp_losses | 17.58 | tetris | 20.77 | -15.3% [-15.7%, -15.0%] | 3.4e-33 | – |  |
| success_fb | 0.585 | tetris-rr3 | 0.48 | +0.105 [+0.005, +0.195] | 0.28 | – |  |
| plan_time_ms | 18.08 | tetris | 15.06 | +20.1% [+12.8%, +27.6%] | 2.3e-11 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 57.22 | tetris | 58.52 | -2.2% [-3.3%, -1.1%] | 0.0011 | – |  |
| exp_losses | 15.31 | tetris | 18.56 | -17.5% [-18.0%, -17.1%] | 3.4e-33 | – |  |
| success_fb | 0.63 | tetris-rr3 | 0.53 | +0.100 [+0.000, +0.190] | 0.28 | – |  |
| plan_time_ms | 12.42 | tetris | 11.58 | +7.2% [+1.8%, +13.1%] | 2.6e-06 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.67 | tetris | 46.93 | -17.6% [-18.6%, -16.6%] | 3.4e-33 | – |  |
| exp_losses | 13.27 | tetris | 15.7 | -15.5% [-16.0%, -15.0%] | 3.4e-33 | – |  |
| success_fb | 0.595 | tetris-rr3 | 0.59 | +0.005 [-0.085, +0.100] | 1 | – |  |
| plan_time_ms | 8.475 | tetris | 9.589 | -11.6% [-16.3%, -6.8%] | 1e-11 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**
