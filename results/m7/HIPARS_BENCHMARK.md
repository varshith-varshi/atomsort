# AtomSort v6 vs HiPARS on test set 2

Reference: **HiPARS (reproduction 29% slower than the paper's reported time; different hardware model: gap transport)**. Authors' code (github.com/jonaswinklmann/resorting, commit 6322030), unchanged; reproduction in `HIPARS_REPRODUCTION.md`. HiPARS moves traps half a site into the gaps between rows and columns, which our move model does not allow: its plans are evaluated with our loss and time models (one pick-up and drop per carried atom per composite move, transport per site of the atom's own path, each sub-step timed by its largest displacement, vacuum decay of all atoms over sorting + planning time) but are checked by its own code, not by our legality checker. It needs per-tone displacements, so it is compared in the P model only. Planning time: idle machine, one thread (as for every other planner); HiPARS's default multi-threaded time is given as a sensitivity. Δ = v6 relative to HiPARS (negative: v6 loses fewer atoms), paired bootstrap 95 % CI; W/T/L = CI below / spanning / above 0. Test seeds `v6_test2`; nothing tuned on them.

## 1. About 1,000 atoms (N = 46), P model

- **192 timing settings × 3 loadings = 576 cells:** v6 vs HiPARS W/T/L **0/0/576**, Δ +33.6 … +92.0 %. With HiPARS's multi-threaded planning time: 0/0/576.
- HiPARS planning time (median, one thread): 5.0 ms; v6's: see V6_BENCHMARK.md.

| timing | p | E_ch v6 | E_ch HiPARS | Δ v6 vs HiPARS [95 % CI] | moves v6 / HiPARS | pick-ups v6 / HiPARS | sort ms v6 / HiPARS |
|---|---|---|---|---|---|---|---|
| Barredo-like | 0.5 | 18.40 | 12.39 | +48.5 [+48.1, +49.0] | 47 / 32 | 1060 / 398 | 89.6 / 108.9 |
| Barredo-like | 0.55 | 16.79 | 11.45 | +46.6 [+46.1, +47.1] | 42 / 31 | 961 / 356 | 78.0 / 102.6 |
| Barredo-like | 0.6 | 15.25 | 10.65 | +43.3 [+42.7, +43.9] | 38 / 30 | 865 / 316 | 69.9 / 97.2 |
| Darmstadt-like | 0.5 | 16.51 | 9.91 | +66.5 [+65.9, +67.0] | 47 / 32 | 1060 / 398 | 34.8 / 38.0 |
| Darmstadt-like | 0.55 | 14.98 | 8.89 | +68.5 [+67.8, +69.1] | 42 / 31 | 959 / 356 | 30.9 / 35.9 |
| Darmstadt-like | 0.6 | 13.44 | 8.00 | +68.1 [+67.3, +69.0] | 55 / 30 | 789 / 316 | 38.2 / 34.2 |
| PSCA/ATLAS-like | 0.5 | 16.00 | 9.43 | +69.8 [+69.2, +70.4] | 47 / 32 | 1060 / 398 | 20.4 / 24.0 |
| PSCA/ATLAS-like | 0.55 | 14.47 | 8.36 | +73.0 [+72.3, +73.7] | 42 / 31 | 959 / 356 | 17.8 / 22.3 |
| PSCA/ATLAS-like | 0.6 | 12.73 | 7.43 | +71.2 [+70.5, +71.9] | 55 / 30 | 786 / 316 | 21.6 / 20.8 |
| fast (spec) | 0.5 | 15.58 | 8.97 | +73.7 [+73.1, +74.3] | 47 / 32 | 1060 / 398 | 8.3 / 11.0 |
| fast (spec) | 0.55 | 14.07 | 7.90 | +78.0 [+77.3, +78.8] | 43 / 31 | 959 / 356 | 7.3 / 10.3 |
| fast (spec) | 0.6 | 12.15 | 6.97 | +74.3 [+73.7, +75.1] | 60 / 30 | 786 / 316 | 9.6 / 9.8 |

## 2. 1,000–24,000 atoms (N = 46 … 200), P model, four named timings

- **1k–5.5k atoms (72 cells):** v6 vs HiPARS 4/2/30, Δ -21.4 … +77.7 %.
- **10k–24k atoms (36 cells):** v6 vs HiPARS 36/0/0, Δ -77.0 … -35.5 %.

| timing | N | atoms | p | E_ch v6 | E_ch HiPARS | Δ [95 % CI] | HiPARS plan ms (1 thread / all) |
|---|---|---|---|---|---|---|---|
| fast (spec) | 46 | 1164 | 0.55 | 13.9 | 7.8 | +77.7 [+76.0, +79.5] | 5 / 6 |
| fast (spec) | 71 | 2783 | 0.55 | 39.2 | 26.0 | +50.9 [+50.0, +51.8] | 32 / 34 |
| fast (spec) | 100 | 5506 | 0.55 | 89.6 | 82.2 | +9.1 [+8.3, +9.8] | 127 / 136 |
| fast (spec) | 141 | 10929 | 0.55 | 218.3 | 356.0 | -38.7 [-39.4, -37.9] | 534 / 574 |
| fast (spec) | 173 | 16442 | 0.55 | 372.4 | 991.2 | -62.4 [-62.9, -62.0] | 1290 / 1287 |
| fast (spec) | 200 | 21965 | 0.55 | 544.0 | 2094.7 | -74.0 [-74.3, -73.8] | 2299 / 2313 |
| PSCA/ATLAS-like | 46 | 1164 | 0.55 | 14.4 | 8.3 | +72.9 [+71.2, +74.6] | 5 / 6 |
| PSCA/ATLAS-like | 71 | 2783 | 0.55 | 41.2 | 28.7 | +43.5 [+42.7, +44.3] | 32 / 34 |
| PSCA/ATLAS-like | 100 | 5506 | 0.55 | 97.0 | 94.8 | +2.3 [+1.7, +3.0] | 127 / 136 |
| PSCA/ATLAS-like | 141 | 10929 | 0.55 | 246.9 | 419.4 | -41.1 [-41.7, -40.5] | 534 / 574 |
| PSCA/ATLAS-like | 173 | 16442 | 0.55 | 436.7 | 1154.0 | -62.2 [-62.6, -61.8] | 1290 / 1287 |
| PSCA/ATLAS-like | 200 | 21965 | 0.55 | 657.3 | 2417.6 | -72.8 [-73.1, -72.6] | 2299 / 2313 |
| Darmstadt-like | 46 | 1164 | 0.55 | 14.9 | 8.8 | +68.5 [+66.8, +70.3] | 5 / 6 |
| Darmstadt-like | 71 | 2783 | 0.55 | 42.8 | 30.8 | +39.0 [+38.2, +39.8] | 32 / 34 |
| Darmstadt-like | 100 | 5506 | 0.55 | 100.1 | 100.6 | -0.5 [-1.1, +0.1] | 127 / 136 |
| Darmstadt-like | 141 | 10929 | 0.55 | 250.0 | 430.8 | -42.0 [-42.6, -41.4] | 534 / 574 |
| Darmstadt-like | 173 | 16442 | 0.55 | 434.0 | 1161.4 | -62.6 [-63.1, -62.3] | 1290 / 1287 |
| Darmstadt-like | 200 | 21965 | 0.55 | 641.8 | 2402.1 | -73.3 [-73.6, -73.1] | 2299 / 2313 |
| Barredo-like | 46 | 1164 | 0.55 | 16.7 | 11.4 | +46.0 [+44.6, +47.3] | 5 / 6 |
| Barredo-like | 71 | 2783 | 0.55 | 50.5 | 43.5 | +16.0 [+15.3, +16.8] | 32 / 34 |
| Barredo-like | 100 | 5506 | 0.55 | 124.1 | 151.3 | -18.0 [-18.4, -17.5] | 127 / 136 |
| Barredo-like | 141 | 10929 | 0.55 | 327.0 | 641.4 | -49.0 [-49.4, -48.6] | 534 / 574 |
| Barredo-like | 173 | 16442 | 0.55 | 588.2 | 1643.5 | -64.2 [-64.5, -63.9] | 1290 / 1287 |
| Barredo-like | 200 | 21965 | 0.55 | 891.1 | 3275.6 | -72.8 [-73.0, -72.6] | 2299 / 2313 |

## 3. Non-rectangular targets (N = 46, p = 0.55, 30 arrays per shape), P model

HiPARS does not return a valid filled plan on every shape: zones2 3 of 30, ring 9 of 30, checker 30 of 30 arrays fail (no plan, or a plan that ends with fractional positions or does not fill the target); those arrays are left out of the comparison.

| timing | shape | arrays | E_ch v6 | E_ch HiPARS | Δ [95 % CI] |
|---|---|---|---|---|---|
| fast (spec) | square28 | 30 | 14.0 | 7.9 | +78.3 [+76.0, +80.6] |
| fast (spec) | rect20x40 | 30 | 10.8 | 7.8 | +39.0 [+37.6, +40.6] |
| fast (spec) | zones2 | 27 | 12.9 | 8.1 | +59.4 [+57.6, +61.3] |
| fast (spec) | ring | 21 | 10.2 | 7.8 | +31.3 [+29.7, +33.1] |
| fast (spec) | checker | 0 | — | — | not comparable |
| Darmstadt-like | square28 | 30 | 14.9 | 8.9 | +68.8 [+66.7, +70.8] |
| Darmstadt-like | rect20x40 | 30 | 11.7 | 8.5 | +37.4 [+35.9, +39.0] |
| Darmstadt-like | zones2 | 27 | 13.1 | 9.1 | +44.8 [+42.5, +47.1] |
| Darmstadt-like | ring | 21 | 16.7 | 8.8 | +90.1 [+88.3, +91.9] |
| Darmstadt-like | checker | 0 | — | — | not comparable |
| Barredo-like | square28 | 30 | 16.8 | 11.4 | +46.7 [+44.9, +48.3] |
| Barredo-like | rect20x40 | 30 | 13.7 | 10.5 | +30.0 [+28.6, +31.6] |
| Barredo-like | zones2 | 27 | 15.1 | 11.6 | +30.2 [+28.0, +32.4] |
| Barredo-like | ring | 21 | 19.0 | 11.4 | +66.7 [+65.2, +68.2] |
| Barredo-like | checker | 0 | — | — | not comparable |

## 4. Summary

- ~1k atoms, 576 P-model timing cells: v6 0 wins, 0 ties, 576 losses against HiPARS.
- 1k–24k atoms, 144 P-model cells: v6 40 wins, 2 ties, 30 losses.
- Odd shapes: 0 wins, 0 ties, 12 losses, 3 not comparable.
- U model: HiPARS not applicable (needs per-tone displacements).
- Caveats: different hardware model (gap transport; checked by HiPARS's own code); our runs of the authors' code produce sequences 29 % slower than the paper reports for n_t = 400, f = 0.75 (HIPARS_REPRODUCTION.md).
- Cells where HiPARS is better at ~1k atoms: r15_a80_vinf_bangbang p=0.5 (+48.6 %); r15_a80_vinf_bangbang p=0.55 (+47.4 %); r15_a80_vinf_bangbang p=0.6 (+46.7 %); r15_a80_vinf_cjerk p=0.5 (+40.5 %); r15_a80_vinf_cjerk p=0.55 (+38.1 %); r15_a80_vinf_cjerk p=0.6 (+37.6 %); r15_a80_v1.0_bangbang p=0.5 (+48.6 %); r15_a80_v1.0_bangbang p=0.55 (+47.4 %); r15_a80_v1.0_bangbang p=0.6 (+46.7 %); r15_a80_v1.0_cjerk p=0.5 (+40.5 %); r15_a80_v1.0_cjerk p=0.55 (+38.1 %); r15_a80_v1.0_cjerk p=0.6 (+37.6 %) …
