# v2 acceptance report

Planners marked * are ours (v1 lr1* and all v2*); every other planner is a reference.

## Means per configuration

| model | p | planner | n | sort time [ms] | exp. atoms lost | pick-ups | fill ≤3 rounds | plan [ms] |
|---|---|---|---|---|---|---|---|---|
| P | 0.5 | lr1 * | 200 | 10.2 | 18.06 | 1277 | 0.115 | 12.4 |
| P | 0.5 | v3b * | 200 | 45.2 | 16.61 | 944 | 0.505 | 29.1 |
| P | 0.5 | v3b-x * | 200 | 43.8 | 16.45 | 932 | 0.505 | 93.6 |
| P | 0.5 | tetris | 200 | 10.0 | 18.63 | 1341 | 0.395 | 6.0 |
| P | 0.5 | tetris-rr3 | 200 | 10.0 | 18.63 | 1341 | 0.470 | 11.0 |
| P | 0.55 | lr1 * | 200 | 9.0 | 16.09 | 1151 | 0.165 | 8.2 |
| P | 0.55 | v3b * | 200 | 25.3 | 14.19 | 858 | 0.530 | 21.3 |
| P | 0.55 | v3b-x * | 200 | 23.3 | 13.89 | 834 | 0.620 | 63.1 |
| P | 0.55 | tetris | 200 | 8.9 | 16.67 | 1214 | 0.420 | 9.1 |
| P | 0.55 | tetris-rr3 | 200 | 8.9 | 16.67 | 1214 | 0.570 | 19.3 |
| P | 0.6 | lr1 * | 200 | 7.3 | 13.75 | 985 | 0.140 | 7.4 |
| P | 0.6 | v3b * | 200 | 9.7 | 12.09 | 788 | 0.550 | 6.6 |
| P | 0.6 | v3b-x * | 200 | 9.3 | 12.03 | 783 | 0.535 | 21.7 |
| P | 0.6 | tetris | 200 | 7.8 | 14.07 | 1017 | 0.485 | 6.8 |
| P | 0.6 | tetris-rr3 | 200 | 7.8 | 14.07 | 1017 | 0.640 | 10.4 |
| U | 0.5 | lr1 * | 200 | 58.7 | 19.73 | 1277 | 0.085 | 23.0 |
| U | 0.5 | v3b * | 200 | 79.8 | 17.81 | 944 | 0.530 | 49.5 |
| U | 0.5 | v3b-x * | 200 | 78.5 | 17.65 | 932 | 0.540 | 105.9 |
| U | 0.5 | tetris | 200 | 71.8 | 20.77 | 1341 | 0.415 | 20.4 |
| U | 0.5 | tetris-rr3 | 200 | 71.8 | 20.77 | 1341 | 0.470 | 52.0 |
| U | 0.55 | lr1 * | 200 | 47.3 | 17.56 | 1151 | 0.130 | 17.9 |
| U | 0.55 | v3b * | 200 | 58.0 | 15.44 | 858 | 0.630 | 29.4 |
| U | 0.55 | v3b-x * | 200 | 56.0 | 15.14 | 834 | 0.585 | 63.6 |
| U | 0.55 | tetris | 200 | 58.5 | 18.56 | 1214 | 0.430 | 17.9 |
| U | 0.55 | tetris-rr3 | 200 | 58.5 | 18.56 | 1214 | 0.525 | 42.1 |
| U | 0.6 | lr1 * | 200 | 37.6 | 15.02 | 985 | 0.130 | 16.5 |
| U | 0.6 | v3b * | 200 | 38.9 | 13.32 | 788 | 0.545 | 20.3 |
| U | 0.6 | v3b-x * | 200 | 38.5 | 13.25 | 783 | 0.595 | 23.7 |
| U | 0.6 | tetris | 200 | 46.9 | 15.70 | 1017 | 0.500 | 12.9 |
| U | 0.6 | tetris-rr3 | 200 | 46.9 | 15.70 | 1017 | 0.505 | 31.5 |

## Acceptance report for `v3b-x` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 43.82 | tetris-rr3 | 10.04 | +336.3% [+326.8%, +345.6%] | 3.4e-33 | – |  |
| exp_losses | 16.45 | tetris-rr3 | 18.63 | -11.7% [-12.3%, -11.1%] | 3.5e-33 | – |  |
| success_fb | 0.505 | tetris-rr3 | 0.47 | +0.035 [-0.070, +0.135] | 0.77 | – |  |
| plan_time_ms | 93.59 | tetris | 5.975 | +1466.4% [+1151.5%, +1859.6%] | 3.4e-33 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 23.3 | tetris-rr3 | 8.87 | +162.6% [+155.4%, +170.0%] | 3.4e-33 | – |  |
| exp_losses | 13.89 | tetris-rr3 | 16.67 | -16.7% [-17.1%, -16.2%] | 3.4e-33 | – |  |
| success_fb | 0.62 | tetris-rr3 | 0.57 | +0.050 [-0.045, +0.140] | 0.77 | – |  |
| plan_time_ms | 63.12 | tetris | 9.141 | +590.5% [+280.1%, +1163.1%] | 9.3e-30 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.313 | tetris-rr3 | 7.781 | +19.7% [+15.3%, +23.9%] | 5.7e-12 | – |  |
| exp_losses | 12.03 | tetris-rr3 | 14.07 | -14.5% [-15.0%, -13.9%] | 3.4e-33 | – |  |
| success_fb | 0.535 | tetris-rr3 | 0.64 | -0.105 [-0.200, -0.005] | 0.24 | – |  |
| plan_time_ms | 21.75 | tetris | 6.796 | +220.0% [+69.2%, +521.1%] | 6.9e-20 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.46 | tetris-rr3 | 71.84 | +9.2% [+8.0%, +10.4%] | 3e-26 | – |  |
| exp_losses | 17.65 | tetris-rr3 | 20.77 | -15.0% [-15.6%, -14.5%] | 3.4e-33 | – |  |
| success_fb | 0.54 | tetris-rr3 | 0.47 | +0.070 [-0.030, +0.170] | 0.77 | – |  |
| plan_time_ms | 105.9 | tetris | 20.36 | +420.0% [+299.0%, +585.1%] | 1.7e-32 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 56.05 | tetris-rr3 | 58.52 | -4.2% [-5.3%, -3.1%] | 2.4e-11 | – |  |
| exp_losses | 15.14 | tetris-rr3 | 18.56 | -18.4% [-18.9%, -18.0%] | 3.4e-33 | – |  |
| success_fb | 0.585 | tetris-rr3 | 0.525 | +0.060 [-0.035, +0.150] | 0.77 | – |  |
| plan_time_ms | 63.57 | tetris | 17.95 | +254.2% [+148.3%, +408.0%] | 1.2e-28 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.51 | tetris-rr3 | 46.93 | -17.9% [-18.9%, -17.0%] | 3.4e-33 | – |  |
| exp_losses | 13.25 | tetris-rr3 | 15.7 | -15.6% [-16.1%, -15.1%] | 3.4e-33 | – |  |
| success_fb | 0.595 | tetris-rr3 | 0.505 | +0.090 [-0.005, +0.185] | 0.43 | – |  |
| plan_time_ms | 23.7 | tetris | 12.93 | +83.3% [+40.0%, +153.2%] | 6.3e-11 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## Acceptance report for `v3b` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 45.15 | tetris-rr3 | 10.04 | +349.6% [+342.9%, +356.5%] | 3.4e-33 | – |  |
| exp_losses | 16.61 | tetris-rr3 | 18.63 | -10.9% [-11.3%, -10.4%] | 3.4e-33 | – |  |
| success_fb | 0.505 | tetris-rr3 | 0.47 | +0.035 [-0.055, +0.125] | 1 | – |  |
| plan_time_ms | 29.08 | tetris | 5.975 | +386.7% [+288.0%, +525.0%] | 6.1e-31 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 25.27 | tetris-rr3 | 8.87 | +184.8% [+176.9%, +192.9%] | 3.4e-33 | – |  |
| exp_losses | 14.19 | tetris-rr3 | 16.67 | -14.8% [-15.3%, -14.4%] | 3.4e-33 | – |  |
| success_fb | 0.53 | tetris-rr3 | 0.57 | -0.040 [-0.130, +0.055] | 1 | – |  |
| plan_time_ms | 21.3 | tetris | 9.141 | +133.0% [+26.4%, +321.5%] | 2.3e-24 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.715 | tetris-rr3 | 7.781 | +24.9% [+20.0%, +29.6%] | 9.1e-15 | – |  |
| exp_losses | 12.09 | tetris-rr3 | 14.07 | -14.0% [-14.6%, -13.5%] | 3.4e-33 | – |  |
| success_fb | 0.55 | tetris-rr3 | 0.64 | -0.090 [-0.180, +0.005] | 0.49 | – |  |
| plan_time_ms | 6.577 | tetris | 6.796 | -3.2% [-39.3%, +53.4%] | 0.21 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 79.79 | tetris-rr3 | 71.84 | +11.1% [+10.1%, +12.0%] | 3.3e-32 | – |  |
| exp_losses | 17.81 | tetris-rr3 | 20.77 | -14.3% [-14.7%, -13.9%] | 3.4e-33 | – |  |
| success_fb | 0.53 | tetris-rr3 | 0.47 | +0.060 [-0.045, +0.160] | 1 | – |  |
| plan_time_ms | 49.49 | tetris | 20.36 | +143.1% [+69.0%, +242.5%] | 1.4e-20 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 58.02 | tetris-rr3 | 58.52 | -0.9% [-2.0%, +0.3%] | 0.63 | – |  |
| exp_losses | 15.44 | tetris-rr3 | 18.56 | -16.8% [-17.2%, -16.3%] | 3.4e-33 | – |  |
| success_fb | 0.63 | tetris-rr3 | 0.525 | +0.105 [+0.010, +0.200] | 0.32 | – |  |
| plan_time_ms | 29.4 | tetris | 17.95 | +63.8% [+10.3%, +142.2%] | 3e-10 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.91 | tetris-rr3 | 46.93 | -17.1% [-18.1%, -16.1%] | 3.4e-33 | – |  |
| exp_losses | 13.32 | tetris-rr3 | 15.7 | -15.2% [-15.7%, -14.7%] | 3.4e-33 | – |  |
| success_fb | 0.545 | tetris-rr3 | 0.505 | +0.040 [-0.050, +0.140] | 1 | – |  |
| plan_time_ms | 20.29 | tetris | 12.93 | +56.9% [+9.8%, +120.6%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**
