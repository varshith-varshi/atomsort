# v2 acceptance report

Planners marked * are ours (v1 lr1* and all v2*); every other planner is a reference.

## Means per configuration

| model | p | planner | n | sort time [ms] | exp. atoms lost | pick-ups | fill ≤3 rounds | plan [ms] |
|---|---|---|---|---|---|---|---|---|
| P | 0.5 | lr1 * | 20 | 10.2 | 18.07 | 1274 | 0.550 | 6.5 |
| P | 0.5 | v2o-lr1r * | 20 | 10.2 | 18.07 | 1274 | 0.600 | 6.6 |
| P | 0.5 | v2o-port * | 20 | 89.2 | 17.72 | 1035 | 0.600 | 3478.4 |
| P | 0.5 | v2o-relay-b * | 20 | 116.7 | 17.87 | 975 | 0.500 | 3044.3 |
| P | 0.5 | v2x-port * | 20 | 32.8 | 18.04 | 1186 | 0.550 | 733.8 |
| P | 0.5 | v2x-relay * | 20 | 164.6 | 19.05 | 779 | 0.600 | 660.2 |
| P | 0.5 | tetris | 20 | 10.1 | 18.66 | 1340 | 0.300 | 5.8 |
| P | 0.5 | tetris-repair | 20 | 10.1 | 18.66 | 1340 | 0.300 | 5.7 |
| P | 0.55 | lr1 * | 20 | 9.0 | 15.82 | 1130 | 0.500 | 4.9 |
| P | 0.55 | v2o-lr1r * | 20 | 9.0 | 15.82 | 1130 | 0.850 | 4.1 |
| P | 0.55 | v2o-port * | 20 | 46.3 | 15.72 | 1009 | 0.700 | 2530.2 |
| P | 0.55 | v2o-relay-b * | 20 | 102.3 | 16.12 | 874 | 0.650 | 2402.1 |
| P | 0.55 | v2x-port * | 20 | 15.2 | 15.80 | 1101 | 0.600 | 530.4 |
| P | 0.55 | v2x-relay * | 20 | 142.9 | 16.85 | 661 | 0.600 | 447.5 |
| P | 0.55 | tetris | 20 | 8.9 | 16.32 | 1185 | 0.600 | 4.9 |
| P | 0.55 | tetris-repair | 20 | 8.9 | 16.32 | 1185 | 0.600 | 4.3 |
| P | 0.6 | lr1 * | 20 | 7.3 | 13.74 | 987 | 0.500 | 4.8 |
| P | 0.6 | v2o-lr1r * | 20 | 7.3 | 13.74 | 987 | 0.800 | 4.6 |
| P | 0.6 | v2o-port * | 20 | 7.3 | 13.74 | 987 | 0.800 | 2422.0 |
| P | 0.6 | v2o-relay-b * | 20 | 92.5 | 15.06 | 826 | 0.750 | 2328.9 |
| P | 0.6 | v2x-port * | 20 | 7.3 | 13.74 | 987 | 0.700 | 456.2 |
| P | 0.6 | v2x-relay * | 20 | 128.6 | 15.85 | 639 | 0.800 | 433.4 |
| P | 0.6 | tetris | 20 | 7.8 | 14.02 | 1014 | 0.700 | 5.1 |
| P | 0.6 | tetris-repair | 20 | 7.8 | 14.02 | 1014 | 0.700 | 4.6 |
| U | 0.5 | lr1 * | 20 | 59.1 | 19.76 | 1274 | 0.550 | 14.4 |
| U | 0.5 | v2o-lr1r * | 20 | 59.1 | 19.76 | 1274 | 0.600 | 15.5 |
| U | 0.5 | v2o-port * | 20 | 116.7 | 17.87 | 975 | 0.500 | 3206.0 |
| U | 0.5 | v2o-relay-b * | 20 | 116.7 | 17.87 | 975 | 0.500 | 2994.2 |
| U | 0.5 | v2x-port * | 20 | 137.9 | 18.92 | 872 | 0.450 | 719.3 |
| U | 0.5 | v2x-relay * | 20 | 164.6 | 19.05 | 779 | 0.600 | 653.1 |
| U | 0.5 | tetris | 20 | 72.6 | 20.83 | 1340 | 0.400 | 164.7 |
| U | 0.5 | tetris-repair | 20 | 72.6 | 20.83 | 1340 | 0.400 | 16.0 |
| U | 0.55 | lr1 * | 20 | 46.2 | 17.24 | 1130 | 0.350 | 15.0 |
| U | 0.55 | v2o-lr1r * | 20 | 46.2 | 17.24 | 1130 | 0.550 | 14.8 |
| U | 0.55 | v2o-port * | 20 | 99.1 | 16.06 | 879 | 0.650 | 3105.5 |
| U | 0.55 | v2o-relay-b * | 20 | 102.3 | 16.12 | 874 | 0.650 | 2738.1 |
| U | 0.55 | v2x-port * | 20 | 107.7 | 16.66 | 802 | 0.550 | 589.1 |
| U | 0.55 | v2x-relay * | 20 | 142.9 | 16.85 | 661 | 0.600 | 597.6 |
| U | 0.55 | tetris | 20 | 57.8 | 18.19 | 1185 | 0.650 | 13.4 |
| U | 0.55 | tetris-repair | 20 | 57.8 | 18.19 | 1185 | 0.650 | 14.4 |
| U | 0.6 | lr1 * | 20 | 37.1 | 14.99 | 987 | 0.500 | 12.9 |
| U | 0.6 | v2o-lr1r * | 20 | 37.1 | 14.99 | 987 | 0.650 | 11.8 |
| U | 0.6 | v2o-port * | 20 | 61.5 | 14.78 | 895 | 0.550 | 2640.3 |
| U | 0.6 | v2o-relay-b * | 20 | 92.5 | 15.06 | 826 | 0.750 | 2289.1 |
| U | 0.6 | v2x-port * | 20 | 54.0 | 14.88 | 897 | 0.650 | 513.0 |
| U | 0.6 | v2x-relay * | 20 | 128.6 | 15.85 | 639 | 0.800 | 512.7 |
| U | 0.6 | tetris | 20 | 46.7 | 15.64 | 1014 | 0.550 | 11.5 |
| U | 0.6 | tetris-repair | 20 | 46.7 | 15.64 | 1014 | 0.550 | 13.0 |

## Acceptance report for `v2o-relay-b` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 116.7 | tetris | 10.06 | +1059.7% [+1046.9%, +1073.1%] | 4.6e-05 | – |  |
| exp_losses | 17.87 | tetris | 18.66 | -4.3% [-5.6%, -2.8%] | 0.0015 | – |  |
| success_fb | 0.5 | tetris | 0.3 | +0.200 [-0.100, +0.500] | 1 | – |  |
| plan_time_ms | 3044 | tetris-repair | 5.725 | +53072.1% [+44077.7%, +66336.8%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 102.3 | tetris | 8.895 | +1050.3% [+1034.8%, +1069.0%] | 4.6e-05 | – |  |
| exp_losses | 16.12 | tetris | 16.32 | -1.3% [-3.2%, +1.0%] | 1 | – |  |
| success_fb | 0.65 | tetris | 0.6 | +0.050 [-0.251, +0.400] | 1 | – |  |
| plan_time_ms | 2402 | tetris-repair | 4.309 | +55648.7% [+49735.0%, +62814.4%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 92.54 | tetris | 7.806 | +1085.5% [+1063.6%, +1107.8%] | 4.6e-05 | – |  |
| exp_losses | 15.06 | tetris | 14.02 | +7.4% [+5.1%, +9.6%] | 0.00019 | – |  |
| success_fb | 0.75 | tetris | 0.7 | +0.050 [-0.250, +0.350] | 1 | – |  |
| plan_time_ms | 2329 | tetris-repair | 4.603 | +50500.1% [+44578.3%, +58054.2%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 116.7 | tetris | 72.56 | +60.8% [+58.9%, +63.0%] | 4.6e-05 | – |  |
| exp_losses | 17.87 | tetris | 20.83 | -14.2% [-15.4%, -13.0%] | 4.6e-05 | – |  |
| success_fb | 0.5 | tetris | 0.4 | +0.100 [-0.150, +0.400] | 1 | – |  |
| plan_time_ms | 2994 | tetris-repair | 16.05 | +18560.9% [+15368.3%, +22485.8%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 102.3 | tetris | 57.82 | +77.0% [+72.5%, +82.6%] | 4.6e-05 | – |  |
| exp_losses | 16.12 | tetris | 18.19 | -11.4% [-13.1%, -9.4%] | 4.6e-05 | – |  |
| success_fb | 0.65 | tetris | 0.65 | +0.000 [-0.300, +0.300] | 1 | – |  |
| plan_time_ms | 2738 | tetris | 13.4 | +20333.5% [+17534.5%, +23849.1%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 92.54 | tetris | 46.7 | +98.1% [+93.5%, +102.4%] | 4.6e-05 | – |  |
| exp_losses | 15.06 | tetris | 15.64 | -3.7% [-5.7%, -1.8%] | 0.039 | – |  |
| success_fb | 0.75 | tetris | 0.55 | +0.200 [-0.050, +0.451] | 1 | – |  |
| plan_time_ms | 2289 | tetris | 11.52 | +19777.5% [+16792.1%, +23565.7%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## Acceptance report for `v2o-port` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 89.16 | tetris | 10.06 | +786.2% [+578.8%, +959.7%] | 5.7e-05 | – |  |
| exp_losses | 17.72 | tetris | 18.66 | -5.1% [-6.0%, -4.1%] | 4.6e-05 | – |  |
| success_fb | 0.6 | tetris | 0.3 | +0.300 [+0.000, +0.550] | 0.77 | – |  |
| plan_time_ms | 3478 | tetris-repair | 5.725 | +60654.5% [+50069.4%, +74480.6%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 46.3 | tetris | 8.895 | +420.6% [+207.9%, +634.0%] | 0.0077 | – |  |
| exp_losses | 15.72 | tetris | 16.32 | -3.7% [-4.6%, -2.8%] | 4.6e-05 | – |  |
| success_fb | 0.7 | tetris | 0.6 | +0.100 [-0.250, +0.450] | 1 | – |  |
| plan_time_ms | 2530 | tetris-repair | 4.309 | +58620.3% [+49013.5%, +70227.7%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 7.313 | tetris | 7.806 | -6.3% [-8.6%, -4.1%] | 0.00012 | – |  |
| exp_losses | 13.74 | tetris | 14.02 | -2.0% [-2.6%, -1.5%] | 4.6e-05 | – |  |
| success_fb | 0.8 | tetris | 0.7 | +0.100 [-0.200, +0.400] | 1 | – |  |
| plan_time_ms | 2422 | tetris-repair | 4.603 | +52523.5% [+44422.5%, +62477.2%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 116.7 | tetris | 72.56 | +60.8% [+58.9%, +63.0%] | 4.6e-05 | – |  |
| exp_losses | 17.87 | tetris | 20.83 | -14.2% [-15.4%, -13.0%] | 4.6e-05 | – |  |
| success_fb | 0.5 | tetris | 0.4 | +0.100 [-0.200, +0.350] | 1 | – |  |
| plan_time_ms | 3206 | tetris-repair | 16.05 | +19880.3% [+16868.8%, +23540.9%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 99.06 | tetris | 57.82 | +71.3% [+61.8%, +77.2%] | 4.6e-05 | – |  |
| exp_losses | 16.06 | tetris | 18.19 | -11.7% [-13.1%, -10.2%] | 4.6e-05 | – |  |
| success_fb | 0.65 | tetris | 0.65 | +0.000 [-0.350, +0.300] | 1 | – |  |
| plan_time_ms | 3105 | tetris | 13.4 | +23075.1% [+19049.1%, +28278.3%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 61.47 | tetris | 46.7 | +31.6% [+7.7%, +57.9%] | 0.92 | – |  |
| exp_losses | 14.78 | tetris | 15.64 | -5.5% [-6.9%, -4.4%] | 4.6e-05 | – |  |
| success_fb | 0.55 | tetris | 0.55 | +0.000 [-0.350, +0.350] | 1 | – |  |
| plan_time_ms | 2640 | tetris | 11.52 | +22827.7% [+18847.8%, +27630.8%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## Acceptance report for `v2x-relay` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 164.6 | tetris | 10.06 | +1536.0% [+1506.6%, +1565.3%] | 4.6e-05 | – |  |
| exp_losses | 19.05 | tetris | 18.66 | +2.1% [+0.1%, +4.1%] | 0.78 | – |  |
| success_fb | 0.6 | tetris | 0.3 | +0.300 [-0.050, +0.600] | 1 | – |  |
| plan_time_ms | 660.2 | tetris-repair | 5.725 | +11431.2% [+8861.9%, +15082.2%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 142.9 | tetris | 8.895 | +1506.2% [+1475.7%, +1537.5%] | 4.6e-05 | – |  |
| exp_losses | 16.85 | tetris | 16.32 | +3.2% [+1.1%, +5.7%] | 0.14 | – |  |
| success_fb | 0.6 | tetris | 0.6 | +0.000 [-0.300, +0.300] | 1 | – |  |
| plan_time_ms | 447.5 | tetris-repair | 4.309 | +10285.8% [+7997.2%, +13111.6%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 128.6 | tetris | 7.806 | +1547.4% [+1509.2%, +1585.4%] | 4.6e-05 | – |  |
| exp_losses | 15.85 | tetris | 14.02 | +13.1% [+9.5%, +16.7%] | 6.9e-05 | – |  |
| success_fb | 0.8 | tetris | 0.7 | +0.100 [-0.150, +0.350] | 1 | – |  |
| plan_time_ms | 433.4 | tetris-repair | 4.603 | +9316.9% [+7770.8%, +11284.7%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 164.6 | tetris | 72.56 | +126.8% [+123.1%, +130.7%] | 4.6e-05 | – |  |
| exp_losses | 19.05 | tetris | 20.83 | -8.5% [-10.3%, -6.7%] | 0.0001 | – |  |
| success_fb | 0.6 | tetris | 0.4 | +0.200 [-0.100, +0.500] | 1 | – |  |
| plan_time_ms | 653.1 | tetris-repair | 16.05 | +3970.5% [+3010.3%, +5045.7%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 142.9 | tetris | 57.82 | +147.1% [+139.4%, +155.1%] | 4.6e-05 | – |  |
| exp_losses | 16.85 | tetris | 18.19 | -7.4% [-9.3%, -5.2%] | 0.00036 | – |  |
| success_fb | 0.6 | tetris | 0.65 | -0.050 [-0.400, +0.300] | 1 | – |  |
| plan_time_ms | 597.6 | tetris | 13.4 | +4359.8% [+3403.2%, +5424.0%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 128.6 | tetris | 46.7 | +175.3% [+167.9%, +182.7%] | 4.6e-05 | – |  |
| exp_losses | 15.85 | tetris | 15.64 | +1.4% [-1.8%, +4.4%] | 1 | – |  |
| success_fb | 0.8 | tetris | 0.55 | +0.250 [+0.000, +0.500] | 1 | – |  |
| plan_time_ms | 512.7 | tetris | 11.52 | +4352.5% [+3388.9%, +5545.4%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## Acceptance report for `v2x-port` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 32.8 | tetris | 10.06 | +226.0% [+1.8%, +457.8%] | 0.00011 | – |  |
| exp_losses | 18.04 | tetris | 18.66 | -3.3% [-4.1%, -2.6%] | 4.6e-05 | – |  |
| success_fb | 0.55 | tetris | 0.3 | +0.250 [-0.050, +0.550] | 1 | – |  |
| plan_time_ms | 733.8 | tetris-repair | 5.725 | +12717.1% [+9390.5%, +17027.2%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 15.19 | tetris | 8.895 | +70.8% [+0.0%, +213.0%] | 0.26 | – |  |
| exp_losses | 15.8 | tetris | 16.32 | -3.2% [-4.1%, -2.4%] | 4.6e-05 | – |  |
| success_fb | 0.6 | tetris | 0.6 | +0.000 [-0.300, +0.300] | 1 | – |  |
| plan_time_ms | 530.4 | tetris-repair | 4.309 | +12209.6% [+9232.4%, +16018.8%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 7.313 | tetris | 7.806 | -6.3% [-8.6%, -4.1%] | 0.00015 | – |  |
| exp_losses | 13.74 | tetris | 14.02 | -2.0% [-2.6%, -1.5%] | 4.6e-05 | – |  |
| success_fb | 0.7 | tetris | 0.7 | +0.000 [-0.350, +0.350] | 1 | – |  |
| plan_time_ms | 456.2 | tetris-repair | 4.603 | +9812.3% [+8479.6%, +11459.1%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 137.9 | tetris | 72.56 | +90.1% [+61.3%, +114.9%] | 0.0026 | – |  |
| exp_losses | 18.92 | tetris | 20.83 | -9.1% [-10.5%, -7.8%] | 4.6e-05 | – |  |
| success_fb | 0.45 | tetris | 0.4 | +0.050 [-0.300, +0.350] | 1 | – |  |
| plan_time_ms | 719.3 | tetris-repair | 16.05 | +4382.7% [+3519.3%, +5347.2%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 107.7 | tetris | 57.82 | +86.3% [+53.0%, +116.8%] | 0.024 | – |  |
| exp_losses | 16.66 | tetris | 18.19 | -8.4% [-9.8%, -7.0%] | 4.6e-05 | – |  |
| success_fb | 0.55 | tetris | 0.65 | -0.100 [-0.400, +0.200] | 1 | – |  |
| plan_time_ms | 589.1 | tetris | 13.4 | +4296.4% [+3467.7%, +5283.1%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 53.99 | tetris | 46.7 | +15.6% [-12.3%, +51.7%] | 1 | – |  |
| exp_losses | 14.88 | tetris | 15.64 | -4.8% [-6.0%, -4.0%] | 4.6e-05 | – |  |
| success_fb | 0.65 | tetris | 0.55 | +0.100 [-0.200, +0.450] | 1 | – |  |
| plan_time_ms | 513 | tetris | 11.52 | +4354.7% [+3472.8%, +5423.3%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## Acceptance report for `v2o-lr1r` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 10.23 | tetris | 10.06 | +1.7% [+1.2%, +2.3%] | 0.00014 | – |  |
| exp_losses | 18.07 | tetris | 18.66 | -3.2% [-3.9%, -2.5%] | 4.6e-05 | – |  |
| success_fb | 0.6 | tetris | 0.3 | +0.300 [+0.050, +0.550] | 0.84 | – |  |
| plan_time_ms | 6.617 | tetris-repair | 5.725 | +15.6% [-15.5%, +53.8%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 8.954 | tetris | 8.895 | +0.7% [-0.2%, +1.4%] | 0.52 | – |  |
| exp_losses | 15.82 | tetris | 16.32 | -3.1% [-3.8%, -2.4%] | 4.6e-05 | – |  |
| success_fb | 0.85 | tetris | 0.6 | +0.250 [-0.050, +0.550] | 1 | – |  |
| plan_time_ms | 4.117 | tetris-repair | 4.309 | -4.5% [-20.6%, +15.4%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 7.313 | tetris | 7.806 | -6.3% [-8.6%, -4.1%] | 0.00019 | – |  |
| exp_losses | 13.74 | tetris | 14.02 | -2.0% [-2.6%, -1.5%] | 4.6e-05 | – |  |
| success_fb | 0.8 | tetris | 0.7 | +0.100 [-0.200, +0.400] | 1 | – |  |
| plan_time_ms | 4.622 | tetris-repair | 4.603 | +0.4% [-23.8%, +33.4%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 59.09 | tetris | 72.56 | -18.6% [-19.4%, -17.7%] | 4.6e-05 | – |  |
| exp_losses | 19.76 | tetris | 20.83 | -5.1% [-5.7%, -4.5%] | 4.6e-05 | – |  |
| success_fb | 0.6 | tetris | 0.4 | +0.200 [-0.150, +0.500] | 1 | – |  |
| plan_time_ms | 15.47 | tetris-repair | 16.05 | -3.6% [-22.8%, +20.8%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 46.24 | tetris | 57.82 | -20.0% [-21.3%, -18.9%] | 4.6e-05 | – |  |
| exp_losses | 17.24 | tetris | 18.19 | -5.2% [-5.8%, -4.6%] | 4.6e-05 | – |  |
| success_fb | 0.55 | tetris | 0.65 | -0.100 [-0.400, +0.200] | 1 | – |  |
| plan_time_ms | 14.84 | tetris | 13.4 | +10.7% [-9.2%, +34.8%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 37.15 | tetris | 46.7 | -20.5% [-21.7%, -19.2%] | 4.6e-05 | – |  |
| exp_losses | 14.99 | tetris | 15.64 | -4.2% [-4.8%, -3.7%] | 4.6e-05 | – |  |
| success_fb | 0.65 | tetris | 0.55 | +0.100 [-0.200, +0.400] | 1 | – |  |
| plan_time_ms | 11.78 | tetris | 11.52 | +2.3% [-16.6%, +27.7%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**
