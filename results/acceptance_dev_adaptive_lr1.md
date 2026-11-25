# Acceptance report for `lr1` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1061 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 10.2 | tetris | 10.04 | +1.5% [+1.2%, +2.0%] | 7e-07 | – |  |
| exp_losses | 17.99 | tetris | 18.56 | -3.1% [-3.6%, -2.5%] | 8.9e-08 | – |  |
| success_fb | 0.5667 | parhungarian | 0.5667 | +0.000 [-0.267, +0.267] | 1 | – |  |
| plan_time_ms | 2.661 | tetris | 2.593 | +2.6% [-5.0%, +10.4%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1164 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 8.94 | tetris | 8.859 | +0.9% [+0.2%, +1.5%] | 0.09 | – |  |
| exp_losses | 15.87 | tetris | 16.4 | -3.3% [-3.8%, -2.7%] | 8.9e-08 | – |  |
| success_fb | 0.5333 | tetris | 0.6 | -0.067 [-0.300, +0.167] | 1 | – |  |
| plan_time_ms | 2.671 | tetris | 2.49 | +7.3% [-4.3%, +25.1%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 7.32 | tetris | 7.802 | -6.2% [-7.8%, -4.6%] | 5.2e-07 | – |  |
| exp_losses | 13.76 | tetris | 14.04 | -2.0% [-2.4%, -1.6%] | 8.9e-08 | – |  |
| success_fb | 0.5 | hungarian | 0.7667 | -0.267 [-0.467, -0.067] | 0.77 | – |  |
| plan_time_ms | 2.72 | tetris | 2.971 | -8.4% [-27.2%, +10.2%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=50, p=0.5, target 0.6·N  (~1243 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 11.26 | tetris | 11.04 | +1.9% [+1.7%, +2.2%] | 8.9e-08 | – |  |
| exp_losses | 21.29 | tetris | 21.99 | -3.2% [-3.6%, -2.8%] | 8.9e-08 | – |  |
| success_fb | 0.5667 | parhungarian | 0.6 | -0.033 [-0.300, +0.233] | 1 | – |  |
| plan_time_ms | 3.106 | tetris | 3.351 | -7.3% [-20.0%, +5.6%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=50, p=0.55, target 0.6·N  (~1369 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.704 | tetris | 9.618 | +0.9% [+0.2%, +1.5%] | 0.18 | – |  |
| exp_losses | 18.83 | tetris | 19.42 | -3.1% [-3.5%, -2.6%] | 8.9e-08 | – |  |
| success_fb | 0.6667 | tetris | 0.6 | +0.067 [-0.167, +0.300] | 1 | – |  |
| plan_time_ms | 2.998 | tetris | 2.838 | +5.6% [-4.2%, +16.2%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=50, p=0.6, target 0.6·N  (~1498 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 7.925 | tetris | 8.488 | -6.6% [-8.1%, -5.2%] | 1.1e-07 | – |  |
| exp_losses | 16.19 | tetris | 16.5 | -1.9% [-2.4%, -1.4%] | 8.9e-08 | – |  |
| success_fb | 0.7 | tetris | 0.5333 | +0.167 [+0.000, +0.333] | 1 | – |  |
| plan_time_ms | 2.769 | tetris | 2.627 | +5.4% [-4.8%, +17.3%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1061 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 58.85 | tetris | 72.14 | -18.4% [-19.1%, -17.8%] | 8.9e-08 | – |  |
| exp_losses | 19.68 | tetris | 20.71 | -5.0% [-5.4%, -4.6%] | 8.9e-08 | – |  |
| success_fb | 0.5 | parhungarian | 0.5667 | -0.067 [-0.333, +0.200] | 1 | – |  |
| plan_time_ms | 8.541 | tetris | 9.538 | -10.5% [-15.6%, -4.8%] | 0.025 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.55, target 0.6·N  (~1164 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 46.42 | tetris | 57.78 | -19.7% [-20.7%, -18.8%] | 8.9e-08 | – |  |
| exp_losses | 17.3 | tetris | 18.27 | -5.3% [-5.8%, -4.8%] | 8.9e-08 | – |  |
| success_fb | 0.4333 | parhungarian | 0.6 | -0.167 [-0.433, +0.100] | 1 | – |  |
| plan_time_ms | 6.973 | tetris | 7.545 | -7.6% [-15.3%, +1.2%] | 0.095 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.6, target 0.6·N  (~1269 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 37.19 | tetris | 46.81 | -20.6% [-21.6%, -19.5%] | 8.9e-08 | – |  |
| exp_losses | 15.01 | tetris | 15.67 | -4.2% [-4.6%, -3.8%] | 8.9e-08 | – |  |
| success_fb | 0.5333 | hungarian | 0.7667 | -0.233 [-0.500, +0.033] | 1 | – |  |
| plan_time_ms | 5.883 | tetris | 5.933 | -0.8% [-7.3%, +5.9%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=50, p=0.5, target 0.6·N  (~1243 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 69.56 | tetris | 84.63 | -17.8% [-18.5%, -17.1%] | 8.9e-08 | – |  |
| exp_losses | 23.66 | tetris | 24.98 | -5.3% [-5.7%, -4.9%] | 8.9e-08 | – |  |
| success_fb | 0.6 | parhungarian | 0.6 | +0.000 [-0.233, +0.233] | 1 | – |  |
| plan_time_ms | 8.848 | tetris | 91.59 | -90.3% [-93.0%, -85.5%] | 2.6e-05 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=50, p=0.55, target 0.6·N  (~1369 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 55.3 | tetris | 67.86 | -18.5% [-19.3%, -17.7%] | 8.9e-08 | – |  |
| exp_losses | 20.88 | tetris | 22.04 | -5.3% [-5.6%, -4.9%] | 8.9e-08 | – |  |
| success_fb | 0.4 | tetris | 0.5333 | -0.133 [-0.367, +0.100] | 1 | – |  |
| plan_time_ms | 8.051 | tetris | 9.455 | -14.9% [-19.8%, -9.0%] | 0.0016 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **False**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=50, p=0.6, target 0.6·N  (~1498 atoms, 30 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 44.94 | tetris | 55.29 | -18.7% [-19.7%, -17.8%] | 8.9e-08 | – |  |
| exp_losses | 18.01 | tetris | 18.8 | -4.2% [-4.7%, -3.9%] | 8.9e-08 | – |  |
| success_fb | 0.5333 | tetris | 0.5333 | +0.000 [-0.267, +0.300] | 1 | – |  |
| plan_time_ms | 7.294 | tetris | 7.797 | -6.5% [-12.7%, -0.2%] | 1 | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**
