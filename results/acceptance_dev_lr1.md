# Acceptance report for `lr1` (groups with ≥1000 atoms)

Relative differences are paired over identical seeds; brackets = bootstrap 95% CI. Negative = ours lower.

## P model, N=46, p=0.5, target 0.6·N  (~1061 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 11.35 | tetris | 10.12 | +12.2% [+8.0%, +16.1%] | amv-BCv2 | 19.58 |
| exp_losses | 18.38 | tetris | 18.61 | -1.2% [-4.0%, +1.3%] | amv-ParallelHungarian | 40.32 |
| success_fb | 0.75 | parhungarian | 0.625 | +20.0% [-33.3%, +167.5%] | amv-Hungarian | 0.375 |
| plan_time_ms | 10 | endres | 1.75 | +471.5% [+402.7%, +525.0%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=46, p=0.55, target 0.6·N  (~1160 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 9.359 | tetris | 9.017 | +3.8% [+1.2%, +6.6%] | amv-BCv2 | 17.68 |
| exp_losses | 15.82 | tetris | 16.72 | -5.4% [-6.3%, -4.5%] | amv-ParallelHungarian | 34.26 |
| success_fb | 0.375 | amv-ParallelHungarian | 0.625 | -40.0% [-85.7%, +66.7%] | amv-ParallelHungarian | 0.625 |
| plan_time_ms | 7.239 | endres | 1.733 | +317.8% [+239.4%, +392.3%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.6, target 0.6·N  (~1267 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 7.268 | tetris | 7.88 | -7.8% [-11.2%, -4.3%] | amv-BCv2 | 15.23 |
| exp_losses | 13.08 | tetris | 14.18 | -7.8% [-9.6%, -5.5%] | amv-ParallelHungarian | 29.44 |
| success_fb | 0.375 | hungarian | 1 | -62.5% [-87.5%, -25.0%] | amv-ParallelHungarian | 0.75 |
| plan_time_ms | 7.652 | endres | 1.783 | +329.2% [+264.4%, +410.7%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=50, p=0.5, target 0.6·N  (~1246 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 12.34 | tetris | 11.01 | +12.0% [+8.0%, +15.6%] | amv-BCv2 | 22.06 |
| exp_losses | 21.35 | tetris | 21.95 | -2.7% [-3.7%, -1.6%] | amv-Hungarian | 54.21 |
| success_fb | 0.5 | tetris | 0.625 | -20.0% [-75.0%, +75.0%] | amv-Hungarian | 0.25 |
| plan_time_ms | 9.612 | endres | 1.927 | +398.8% [+343.6%, +447.0%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=50, p=0.55, target 0.6·N  (~1373 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 9.763 | tetris | 9.47 | +3.1% [+0.5%, +5.6%] | amv-BCv2 | 18.71 |
| exp_losses | 17.67 | tetris | 19.06 | -7.3% [-8.9%, -5.6%] | amv-Hungarian | 46.71 |
| success_fb | 0.375 | tetris | 0.625 | -40.0% [-87.5%, +100.0%] | amv-Hungarian | 0.125 |
| plan_time_ms | 7.515 | endres | 1.911 | +293.2% [+232.0%, +350.8%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## P model, N=50, p=0.6, target 0.6·N  (~1508 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 7.761 | tetris | 8.416 | -7.8% [-10.4%, -5.1%] | amv-BCv2 | 16.5 |
| exp_losses | 15.11 | tetris | 16.09 | -6.1% [-7.6%, -4.7%] | amv-Hungarian | 39.77 |
| success_fb | 0.5 | tetris | 0.625 | -20.0% [-85.7%, +200.0%] | amv-Hungarian | 0.5 |
| plan_time_ms | 7.416 | endres | 1.887 | +292.9% [+206.0%, +365.1%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1061 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 60.33 | shuttle | 11.7 | +415.6% [+402.0%, +431.4%] | amv-BCv2 | 25.39 |
| exp_losses | 19.71 | tetris | 20.79 | -5.2% [-7.0%, -3.4%] | amv-ParallelHungarian | 40.57 |
| success_fb | 0.75 | parhungarian | 0.625 | +20.0% [-50.0%, +250.0%] | amv-ParallelHungarian | 0.625 |
| plan_time_ms | 23.3 | endres | 8.761 | +166.0% [+135.3%, +212.9%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.55, target 0.6·N  (~1160 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 49.89 | shuttle | 11.39 | +338.0% [+321.4%, +354.1%] | amv-BCv2 | 22.31 |
| exp_losses | 17.33 | tetris | 18.59 | -6.8% [-7.6%, -6.0%] | amv-ParallelHungarian | 34.55 |
| success_fb | 0.625 | tetris | 0.875 | -28.6% [-75.0%, +33.3%] | amv-ParallelHungarian | 0.5 |
| plan_time_ms | 16.99 | endres | 7.113 | +138.9% [+84.0%, +204.8%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.6, target 0.6·N  (~1267 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 38.26 | shuttle | 10.82 | +253.6% [+234.1%, +268.3%] | amv-BCv2 | 16.96 |
| exp_losses | 14.38 | tetris | 15.82 | -9.1% [-10.9%, -7.0%] | amv-ParallelHungarian | 29.75 |
| success_fb | 0.625 | hungarian | 1 | -37.5% [-75.0%, -12.5%] | amv-Hungarian | 0.625 |
| plan_time_ms | 18.16 | endres | 7.787 | +133.2% [+118.2%, +149.5%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=50, p=0.5, target 0.6·N  (~1246 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 73.68 | shuttle | 12.88 | +472.1% [+451.6%, +488.5%] | amv-BCv2 | 28.16 |
| exp_losses | 23.78 | tetris | 24.92 | -4.6% [-5.4%, -3.6%] | amv-Hungarian | 54.21 |
| success_fb | 0.375 | tetris | 0.75 | -50.0% [-87.8%, -12.5%] | amv-Hungarian | 0.25 |
| plan_time_ms | 28.37 | tetris | 10.98 | +158.5% [+130.6%, +196.2%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=50, p=0.55, target 0.6·N  (~1373 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 59.26 | shuttle | 12.36 | +379.5% [+354.9%, +402.6%] | amv-BCv2 | 22.64 |
| exp_losses | 19.9 | tetris | 21.65 | -8.1% [-9.4%, -6.7%] | amv-Hungarian | 46.71 |
| success_fb | 0.5 | tetris | 0.5 | +0.0% [-80.0%, +400.0%] | amv-Hungarian | 0.125 |
| plan_time_ms | 27.09 | tetris | 8.369 | +223.7% [+164.9%, +290.5%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=50, p=0.6, target 0.6·N  (~1508 atoms, 8 seeds)

| metric | ours | best reference | value | rel. diff [95% CI] | best atommovr | value |
|---|---|---|---|---|---|---|
| sort_time_ms | 45.23 | shuttle | 11.79 | +283.6% [+262.5%, +303.9%] | amv-BCv2 | 17.37 |
| exp_losses | 17.03 | tetris | 18.31 | -7.0% [-8.5%, -5.6%] | amv-Hungarian | 39.77 |
| success_fb | 0.5 | parhungarian | 0.625 | -20.0% [-80.0%, +133.3%] | amv-Hungarian | 0.5 |
| plan_time_ms | 21.77 | endres | 8.527 | +155.3% [+109.4%, +230.3%] | – |  |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference: **False**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**
