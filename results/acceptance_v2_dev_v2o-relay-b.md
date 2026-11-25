# Acceptance report for `v2o-relay-b` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 116.7 | tetris | 10.06 | +1059.7% [+1046.9%, +1073.1%] | 4.6e-05 | – |  |
| exp_losses | 17.87 | v2o-port | 17.72 | +0.9% [+0.2%, +1.6%] | 0.39 | – |  |
| success_fb | 0.5 | v2o-port | 0.6 | -0.100 [-0.300, +0.100] | 1 | – |  |
| plan_time_ms | 3044 | tetris-repair | 5.725 | +53072.1% [+44077.7%, +66336.8%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 102.3 | tetris | 8.895 | +1050.3% [+1034.8%, +1069.0%] | 4.6e-05 | – |  |
| exp_losses | 16.12 | v2o-port | 15.72 | +2.5% [+1.1%, +4.4%] | 0.024 | – |  |
| success_fb | 0.65 | v2o-lr1r | 0.85 | -0.200 [-0.450, +0.050] | 1 | – |  |
| plan_time_ms | 2402 | v2o-lr1r | 4.117 | +58245.7% [+52219.0%, +65248.2%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 92.54 | v2o-port | 7.313 | +1165.4% [+1133.2%, +1194.4%] | 4.6e-05 | – |  |
| exp_losses | 15.06 | v2o-port | 13.74 | +9.6% [+7.7%, +11.5%] | 4.6e-05 | – |  |
| success_fb | 0.75 | v2o-port | 0.8 | -0.050 [-0.300, +0.200] | 1 | – |  |
| plan_time_ms | 2329 | tetris-repair | 4.603 | +50500.1% [+44578.3%, +58054.2%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 116.7 | v2o-lr1r | 59.09 | +97.5% [+94.2%, +101.6%] | 4.6e-05 | – |  |
| exp_losses | 17.87 | v2o-relay-b | 17.87 | +0.0% [+0.0%, +0.0%] | 1 | – |  |
| success_fb | 0.5 | v2o-lr1r | 0.6 | -0.100 [-0.450, +0.250] | 1 | – |  |
| plan_time_ms | 2994 | v2o-lr1r | 15.47 | +19257.1% [+15663.5%, +23993.2%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1165 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 102.3 | v2o-lr1r | 46.24 | +121.3% [+114.6%, +129.4%] | 4.6e-05 | – |  |
| exp_losses | 16.12 | v2o-port | 16.06 | +0.4% [+0.0%, +1.2%] | 1 | – |  |
| success_fb | 0.65 | tetris | 0.65 | +0.000 [-0.300, +0.300] | 1 | – |  |
| plan_time_ms | 2738 | tetris | 13.4 | +20333.5% [+17534.5%, +23849.1%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 20 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 92.54 | v2o-lr1r | 37.15 | +149.1% [+142.0%, +155.2%] | 4.6e-05 | – |  |
| exp_losses | 15.06 | v2o-port | 14.78 | +1.9% [+1.0%, +2.9%] | 0.033 | – |  |
| success_fb | 0.75 | v2x-relay | 0.8 | -0.050 [-0.300, +0.200] | 1 | – |  |
| plan_time_ms | 2289 | tetris | 11.52 | +19777.5% [+16792.1%, +23565.7%] | 4.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **True**
