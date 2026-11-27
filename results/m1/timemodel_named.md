# M1 — time-model sensitivity (held-out, N = 46, 200 seeds per cell, tau = 30 s)

Charged loss E_ch = E + n(1 - e^(-t_plan/tau)), with t_plan from the IDLE-machine pass (median of 3).
Δ = v4-rt vs the best of the 6 fast references (tetris, tetris-repair, tetris-rr3, endres, shuttle, hungarian), chosen per cell by charged loss. Paired bootstrap 95% CI.
Planners see t_pick = t_drop = ramp and a_max; v_max and the profile shape are evaluation-only.

## Hardware-dependent headline (named literature settings)

| setting | ramp µs | a_max | v_max | shape | model | p = 0.5 | p = 0.55 | p = 0.6 | best ref | sort v4 / ref [ms] (p = .5/.55/.6) |
|---|---|---|---|---|---|---|---|---|---|---|
| spec | 15 | 6400 | – | bangbang | U | -14.9% [-15.3, -14.5] | -17.3% [-17.7, -16.8] | -15.4% [-15.9, -14.9] | tetris/tetris-repair | 78/72 / 57/59 / 39/47 |
| spec | 15 | 6400 | – | bangbang | P | -11.3% [-11.8, -10.9] | -15.3% [-15.7, -14.8] | -14.3% [-14.8, -13.7] | tetris-repair | 44/10 / 24/9 / 9/8 |
| darmstadt | 175 | 891 | – | bangbang | U | -10.7% [-11.2, -10.2] | -14.9% [-15.4, -14.3] | -17.0% [-17.5, -16.4] | tetris/tetris-repair | 344/341 / 257/280 / 180/224 |
| darmstadt | 175 | 891 | – | bangbang | P | +8.2% [+7.5, +9.0] | -3.8% [-4.6, -3.0] | -12.3% [-12.9, -11.6] | tetris-repair | 186/44 / 105/40 / 41/36 |
| darmstadt_cj | 175 | 5450 | 0.0818 | cjerk | U | -7.4% [-7.9, -6.8] | -12.8% [-13.5, -12.2] | -16.3% [-16.9, -15.7] | tetris/tetris-repair | 364/331 / 263/270 / 177/216 |
| darmstadt_cj | 175 | 5450 | 0.0818 | cjerk | P | +11.3% [+10.5, +12.1] | -2.0% [-2.9, -1.1] | -11.7% [-12.3, -11.0] | tetris-repair | 206/46 / 114/41 / 44/37 |
| psca_atlas | 60 | 2750 | 0.13 | bangbang | U | -10.2% [-10.7, -9.8] | -14.5% [-15.0, -14.0] | -15.6% [-16.1, -15.0] | tetris/tetris-repair | 193/168 / 138/137 / 91/110 |
| psca_atlas | 60 | 2750 | 0.13 | bangbang | P | -1.4% [-2.0, -0.8] | -9.5% [-10.1, -8.8] | -13.0% [-13.6, -12.4] | tetris-repair | 111/24 / 61/21 / 23/19 |
| caltech | 400 | 953 | – | bangbang | U | -10.7% [-11.2, -10.1] | -15.1% [-15.7, -14.5] | -18.2% [-18.8, -17.6] | tetris/tetris-repair | 561/585 / 425/480 / 304/386 |
| caltech | 400 | 953 | – | bangbang | P | +21.7% [+20.7, +22.6] | +4.0% [+2.9, +5.0] | -11.4% [-12.1, -10.6] | tetris-repair | 297/71 / 169/66 / 67/62 |
| barredo | 300 | 80 | – | bangbang | U | -4.1% [-4.7, -3.5] | -10.6% [-11.4, -9.9] | -17.2% [-17.9, -16.5] | tetris/tetris-repair | 866/826 / 639/674 / 440/541 |
| barredo | 300 | 80 | – | bangbang | P | +41.9% [+40.6, +43.2] | +16.0% [+14.6, +17.5] | -8.2% [-9.2, -7.2] | tetris-repair | 476/111 / 267/99 / 104/89 |

Plain loss (no planning charge), v4-rt vs best fast ref by plain loss:

| setting | model | p = 0.5 | p = 0.55 | p = 0.6 |
|---|---|---|---|---|
| spec | U | -15.3% [-15.7, -15.0] | -17.5% [-18.0, -17.1] | -15.5% [-16.0, -15.0] |
| spec | P | -12.1% [-12.5, -11.7] | -15.7% [-16.1, -15.2] | -14.3% [-14.9, -13.8] |
| darmstadt | U | -11.0% [-11.5, -10.5] | -15.0% [-15.6, -14.5] | -17.0% [-17.6, -16.4] |
| darmstadt | P | +7.6% [+6.8, +8.3] | -4.1% [-4.9, -3.3] | -12.3% [-13.0, -11.7] |
| darmstadt_cj | U | -7.6% [-8.2, -7.1] | -13.0% [-13.6, -12.4] | -16.3% [-16.9, -15.7] |
| darmstadt_cj | P | +10.6% [+9.8, +11.4] | -2.3% [-3.2, -1.5] | -11.7% [-12.4, -11.1] |
| psca_atlas | U | -10.6% [-11.1, -10.1] | -14.7% [-15.2, -14.2] | -15.6% [-16.2, -15.1] |
| psca_atlas | P | -2.2% [-2.8, -1.6] | -9.8% [-10.5, -9.2] | -13.1% [-13.7, -12.5] |
| caltech | U | -10.9% [-11.5, -10.4] | -15.2% [-15.8, -14.6] | -18.3% [-18.9, -17.6] |
| caltech | P | +21.1% [+20.1, +22.0] | +3.6% [+2.6, +4.7] | -11.4% [-12.2, -10.7] |
| barredo | U | -4.3% [-4.9, -3.6] | -10.7% [-11.4, -10.0] | -17.3% [-17.9, -16.6] |
| barredo | P | +41.4% [+40.1, +42.7] | +15.7% [+14.3, +17.2] | -8.3% [-9.3, -7.2] |

Slow references (atommovr ×10, parhungarian), plain loss, spec and darmstadt only:

- spec U p = 0.5: best slow ref parhungarian 25.5 atoms (plain) vs best fast ref 21.0 (charged) → can be best reference: False
- spec U p = 0.55: best slow ref parhungarian 23.2 atoms (plain) vs best fast ref 18.7 (charged) → can be best reference: False
- spec U p = 0.6: best slow ref parhungarian 20.7 atoms (plain) vs best fast ref 15.8 (charged) → can be best reference: False
- spec P p = 0.5: best slow ref parhungarian 25.5 atoms (plain) vs best fast ref 18.7 (charged) → can be best reference: False
- spec P p = 0.55: best slow ref parhungarian 23.2 atoms (plain) vs best fast ref 16.7 (charged) → can be best reference: False
- spec P p = 0.6: best slow ref parhungarian 20.7 atoms (plain) vs best fast ref 14.1 (charged) → can be best reference: False
- darmstadt U p = 0.5: best slow ref parhungarian 42.3 atoms (plain) vs best fast ref 30.2 (charged) → can be best reference: False
- darmstadt U p = 0.55: best slow ref parhungarian 39.2 atoms (plain) vs best fast ref 27.1 (charged) → can be best reference: False
- darmstadt U p = 0.6: best slow ref parhungarian 35.6 atoms (plain) vs best fast ref 23.2 (charged) → can be best reference: False
- darmstadt P p = 0.5: best slow ref parhungarian 42.3 atoms (plain) vs best fast ref 19.8 (charged) → can be best reference: False
- darmstadt P p = 0.55: best slow ref parhungarian 39.2 atoms (plain) vs best fast ref 17.9 (charged) → can be best reference: False
- darmstadt P p = 0.6: best slow ref parhungarian 35.6 atoms (plain) vs best fast ref 15.3 (charged) → can be best reference: False

## T3 sensitivity: planning charged only beyond an overlap window w (not the headline)

| setting | model | p | w = 0 | 1 ms | 5 ms | 20 ms |
|---|---|---|---|---|---|---|
| spec | U | 0.5 | -14.9% | -14.9% | -15.0% | -15.3% |
| spec | U | 0.55 | -17.3% | -17.3% | -17.5% | -17.5% |
| spec | U | 0.6 | -15.4% | -15.5% | -15.5% | -15.5% |
| spec | P | 0.5 | -11.3% | -11.3% | -12.0% | -12.1% |
| spec | P | 0.55 | -15.3% | -15.3% | -15.7% | -15.7% |
| spec | P | 0.6 | -14.3% | -14.3% | -14.3% | -14.3% |
| darmstadt | U | 0.5 | -10.7% | -10.7% | -10.8% | -11.0% |
| darmstadt | U | 0.55 | -14.9% | -14.9% | -15.0% | -15.0% |
| darmstadt | U | 0.6 | -17.0% | -17.0% | -17.0% | -17.0% |
| darmstadt | P | 0.5 | +8.2% | +8.2% | +7.6% | +7.6% |
| darmstadt | P | 0.55 | -3.8% | -3.8% | -4.1% | -4.1% |
| darmstadt | P | 0.6 | -12.3% | -12.3% | -12.3% | -12.3% |
| darmstadt_cj | U | 0.5 | -7.4% | -7.4% | -7.4% | -7.6% |
| darmstadt_cj | U | 0.55 | -12.8% | -12.9% | -13.0% | -13.0% |
| darmstadt_cj | U | 0.6 | -16.3% | -16.3% | -16.3% | -16.3% |
| darmstadt_cj | P | 0.5 | +11.3% | +11.3% | +10.7% | +10.6% |
| darmstadt_cj | P | 0.55 | -2.0% | -2.0% | -2.3% | -2.3% |
| darmstadt_cj | P | 0.6 | -11.7% | -11.7% | -11.7% | -11.7% |
| psca_atlas | U | 0.5 | -10.2% | -10.2% | -10.3% | -10.6% |
| psca_atlas | U | 0.55 | -14.5% | -14.5% | -14.7% | -14.7% |
| psca_atlas | U | 0.6 | -15.6% | -15.6% | -15.6% | -15.6% |
| psca_atlas | P | 0.5 | -1.4% | -1.4% | -2.1% | -2.2% |
| psca_atlas | P | 0.55 | -9.5% | -9.5% | -9.8% | -9.8% |
| psca_atlas | P | 0.6 | -13.0% | -13.1% | -13.1% | -13.1% |
| caltech | U | 0.5 | -10.7% | -10.7% | -10.7% | -10.9% |
| caltech | U | 0.55 | -15.1% | -15.1% | -15.2% | -15.2% |
| caltech | U | 0.6 | -18.2% | -18.3% | -18.3% | -18.3% |
| caltech | P | 0.5 | +21.7% | +21.7% | +21.2% | +21.1% |
| caltech | P | 0.55 | +4.0% | +4.0% | +3.6% | +3.6% |
| caltech | P | 0.6 | -11.4% | -11.4% | -11.4% | -11.4% |
| barredo | U | 0.5 | -4.1% | -4.1% | -4.1% | -4.3% |
| barredo | U | 0.55 | -10.6% | -10.6% | -10.7% | -10.7% |
| barredo | U | 0.6 | -17.2% | -17.2% | -17.3% | -17.3% |
| barredo | P | 0.5 | +41.9% | +42.0% | +41.5% | +41.4% |
| barredo | P | 0.55 | +16.0% | +16.0% | +15.7% | +15.7% |
| barredo | P | 0.6 | -8.2% | -8.2% | -8.3% | -8.3% |

## Idle timing (idle machine; time the hardware waits for the planner)

| model | p | planner | median ms | p95 ms | max ms | waiting share of (plan + sort), spec | darmstadt | barredo |
|---|---|---|---|---|---|---|---|---|
| U | 0.5 | v4-rt | 7.14 | 8.78 | 10.44 | 8% | 2% | 1% |
| U | 0.5 | v4-any10 | 7.84 | 9.55 | 11.37 | 9% | 2% | 1% |
| U | 0.5 | lr1 | 4.65 | 5.10 | 8.51 | 7% | 2% | 1% |
| U | 0.5 | tetris | 5.18 | 5.98 | 6.72 | 7% | 1% | 1% |
| U | 0.5 | tetris-repair | 5.18 | 6.03 | 7.35 | 7% | 1% | 1% |
| U | 0.5 | hungarian | 88.23 | 97.49 | 100.19 | 34% | 8% | 4% |
| U | 0.55 | v4-rt | 4.71 | 5.83 | 6.79 | 8% | 2% | 1% |
| U | 0.55 | v4-any10 | 5.22 | 6.46 | 7.46 | 8% | 2% | 1% |
| U | 0.55 | lr1 | 3.97 | 4.44 | 5.63 | 8% | 2% | 1% |
| U | 0.55 | tetris | 4.28 | 5.06 | 5.48 | 7% | 2% | 1% |
| U | 0.55 | tetris-repair | 4.25 | 5.08 | 6.72 | 7% | 2% | 1% |
| U | 0.55 | hungarian | 79.43 | 86.40 | 91.56 | 34% | 8% | 4% |
| U | 0.6 | v4-rt | 3.04 | 3.64 | 3.98 | 7% | 2% | 1% |
| U | 0.6 | v4-any10 | 3.46 | 4.07 | 4.55 | 8% | 2% | 1% |
| U | 0.6 | lr1 | 3.34 | 3.75 | 3.92 | 8% | 2% | 1% |
| U | 0.6 | tetris | 3.34 | 4.07 | 4.47 | 7% | 1% | 1% |
| U | 0.6 | tetris-repair | 3.34 | 4.05 | 4.51 | 7% | 1% | 1% |
| U | 0.6 | hungarian | 69.94 | 77.01 | 88.63 | 34% | 8% | 4% |
| P | 0.5 | v4-rt | 5.27 | 6.70 | 8.77 | 11% | 3% | 1% |
| P | 0.5 | v4-any10 | 5.81 | 7.31 | 9.40 | 12% | 3% | 1% |
| P | 0.5 | lr1 | 1.63 | 1.68 | 4.30 | 14% | 4% | 1% |
| P | 0.5 | tetris | 1.35 | 1.39 | 1.44 | 12% | 3% | 1% |
| P | 0.5 | tetris-repair | 1.35 | 1.38 | 1.53 | 12% | 3% | 1% |
| P | 0.5 | hungarian | 88.30 | 96.76 | 100.61 | 34% | 8% | 4% |
| P | 0.55 | v4-rt | 2.81 | 4.01 | 4.96 | 11% | 3% | 1% |
| P | 0.55 | v4-any10 | 3.17 | 4.38 | 5.51 | 12% | 3% | 1% |
| P | 0.55 | lr1 | 1.56 | 1.63 | 2.99 | 15% | 4% | 2% |
| P | 0.55 | tetris | 1.31 | 1.36 | 3.99 | 13% | 3% | 1% |
| P | 0.55 | tetris-repair | 1.30 | 1.35 | 1.96 | 13% | 3% | 1% |
| P | 0.55 | hungarian | 79.79 | 87.60 | 93.53 | 34% | 8% | 4% |
| P | 0.6 | v4-rt | 1.33 | 1.86 | 3.09 | 13% | 3% | 1% |
| P | 0.6 | v4-any10 | 1.61 | 2.17 | 3.53 | 15% | 4% | 2% |
| P | 0.6 | lr1 | 1.48 | 1.54 | 1.84 | 17% | 4% | 2% |
| P | 0.6 | tetris | 1.26 | 1.32 | 1.61 | 14% | 3% | 1% |
| P | 0.6 | tetris-repair | 1.25 | 1.30 | 1.56 | 14% | 3% | 1% |
| P | 0.6 | hungarian | 69.95 | 77.23 | 86.70 | 34% | 8% | 4% |

## Checks

- Plans changed with the planner-side timing config: v4-rt 0/1200, v4-any10 0/1200, v3b 0/1200, lr1 0/1200, tetris 0/1200, tetris-repair 0/1200, tetris-rr3 0/1200, endres 0/1200, shuttle 0/1200, hungarian 0/1200
- Planning-time ratio vs spec config (median): v4-rt@(300.0, 80.0) 0.99, v4-rt@(175.0, 891.0) 0.99, v4-any10@(300.0, 80.0) 1.00, v4-any10@(175.0, 891.0) 1.00, v3b@(300.0, 80.0) 1.00, v3b@(175.0, 891.0) 1.00, lr1@(300.0, 80.0) 0.99, lr1@(175.0, 891.0) 0.99
