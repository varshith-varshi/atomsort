# Gap analysis: why lean PSCA (psca-multi) beats AtomSort v5 where it does (DEV sets)

Step 0 of the v6 work. Data: the former held-out sets, now the DEV sets (N = 46: seeds 300000+, 200 per cell; scaling: 310000+, 30 per cell; targets: 320000+, 30 per shape). Stored plans of v5 (exactly as published: S1 choice and idle planning time as in M3) and psca-multi (results/m4). Script: `python -m experiments.m5.gap_analysis`.

Charged loss split into first-order components (atoms): pick-ups = #pick-ups × (1 − s_h²); transport = sites carried × (1 − s_t); vacuum during sorting, split into AOD ramp time and motion time; planning = vacuum loss while the planner runs. 'residual' = exact total − sum of components (overlap of small terms).

## 1. N = 46 (~1000–1300 atoms), P model, slow timings (gap regime 1) and a U-model control

**U model, spec, p = 0.55** (v5's S1 choices: core 200)

| planner | E_ch | pick-ups | transport | vacuum: ramps | vacuum: motion | planning | residual | #pick-ups | #moves | sort ms | plan ms | filled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v5 | 15.52 | 8.37 | 4.86 | 0.45 | 1.77 | 0.19 | -0.11 | 839 | 384 | 57.3 | 4.9 | 1.00 |
| psca-multi | 16.90 | 10.01 | 4.59 | 0.54 | 1.84 | 0.05 | -0.13 | 1003 | 466 | 61.5 | 1.3 | 1.00 |
| lr1 | 17.67 | 11.45 | 4.37 | 0.41 | 1.41 | 0.16 | -0.14 | 1148 | 357 | 47.1 | 4.2 | 1.00 |
| tetris | 18.69 | 12.08 | 4.34 | 0.53 | 1.73 | 0.17 | -0.16 | 1211 | 453 | 58.3 | 4.3 | 1.00 |
| v5-core | 15.52 | 8.37 | 4.86 | 0.45 | 1.77 | 0.19 | -0.11 | 839 | 384 | 57.3 | 4.9 | 1.00 |

v5 − psca-multi = -1.38 atoms (pickups -1.64, transport +0.27, vac_ramps -0.10, vac_motion -0.07, planning +0.14)

**P model, darmstadt, p = 0.5** (v5's S1 choices: lr1 199, core 1)

| planner | E_ch | pick-ups | transport | vacuum: ramps | vacuum: motion | planning | residual | #pick-ups | #moves | sort ms | plan ms | filled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v5 | 19.30 | 12.73 | 5.11 | 0.78 | 0.79 | 0.06 | -0.18 | 1276 | 63 | 44.5 | 1.8 | 1.00 |
| psca-multi | 17.53 | 11.13 | 5.30 | 0.59 | 0.65 | 0.01 | -0.16 | 1116 | 48 | 35.2 | 0.3 | 1.00 |
| lr1 | 19.30 | 12.75 | 5.11 | 0.77 | 0.79 | 0.06 | -0.18 | 1278 | 63 | 44.2 | 1.7 | 1.00 |
| tetris | 19.85 | 13.38 | 5.07 | 0.77 | 0.77 | 0.05 | -0.19 | 1341 | 63 | 43.8 | 1.4 | 1.00 |
| v5-core | 21.44 | 9.02 | 5.96 | 3.11 | 3.38 | 0.19 | -0.22 | 904 | 253 | 184.7 | 5.4 | 1.00 |

v5 − psca-multi = +1.77 atoms (pickups +1.60, transport -0.19, vac_ramps +0.19, vac_motion +0.14, planning +0.05)

**P model, darmstadt, p = 0.55** (v5's S1 choices: core 61, lr1 139)

| planner | E_ch | pick-ups | transport | vacuum: ramps | vacuum: motion | planning | residual | #pick-ups | #moves | sort ms | plan ms | filled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v5 | 16.96 | 10.59 | 4.49 | 0.96 | 0.94 | 0.11 | -0.13 | 1062 | 70 | 48.9 | 2.9 | 1.00 |
| psca-multi | 15.71 | 10.01 | 4.59 | 0.59 | 0.64 | 0.01 | -0.12 | 1003 | 43 | 31.5 | 0.3 | 1.00 |
| lr1 | 17.30 | 11.45 | 4.37 | 0.80 | 0.75 | 0.06 | -0.14 | 1148 | 59 | 40.0 | 1.6 | 1.00 |
| tetris | 17.87 | 12.08 | 4.34 | 0.81 | 0.73 | 0.05 | -0.15 | 1211 | 60 | 39.8 | 1.4 | 1.00 |
| v5-core | 17.08 | 8.37 | 4.86 | 1.86 | 1.98 | 0.15 | -0.13 | 839 | 138 | 99.5 | 3.9 | 1.00 |

v5 − psca-multi = +1.25 atoms (pickups +0.58, transport -0.10, vac_ramps +0.37, vac_motion +0.31, planning +0.10)

**P model, darmstadt, p = 0.6** (v5's S1 choices: core 200)

| planner | E_ch | pick-ups | transport | vacuum: ramps | vacuum: motion | planning | residual | #pick-ups | #moves | sort ms | plan ms | filled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v5 | 13.31 | 7.80 | 3.88 | 0.79 | 0.79 | 0.13 | -0.07 | 782 | 54 | 37.4 | 3.0 | 1.00 |
| psca-multi | 13.94 | 8.98 | 3.85 | 0.58 | 0.61 | 0.01 | -0.08 | 900 | 39 | 27.9 | 0.3 | 1.00 |
| lr1 | 14.79 | 9.75 | 3.68 | 0.75 | 0.65 | 0.07 | -0.10 | 977 | 51 | 33.1 | 1.5 | 1.00 |
| tetris | 15.19 | 10.03 | 3.66 | 0.85 | 0.68 | 0.06 | -0.10 | 1005 | 58 | 36.3 | 1.3 | 1.00 |
| v5-core | 13.31 | 7.80 | 3.88 | 0.79 | 0.79 | 0.13 | -0.07 | 782 | 54 | 37.4 | 3.0 | 1.00 |

v5 − psca-multi = -0.63 atoms (pickups -1.18, transport +0.03, vac_ramps +0.22, vac_motion +0.18, planning +0.11)

**P model, barredo, p = 0.5** (v5's S1 choices: lr1 199, core 1)

| planner | E_ch | pick-ups | transport | vacuum: ramps | vacuum: motion | planning | residual | #pick-ups | #moves | sort ms | plan ms | filled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v5 | 21.66 | 12.73 | 5.11 | 1.33 | 2.64 | 0.06 | -0.22 | 1277 | 63 | 112.7 | 1.8 | 1.00 |
| psca-multi | 19.45 | 11.13 | 5.30 | 1.01 | 2.18 | 0.01 | -0.19 | 1116 | 48 | 90.4 | 0.3 | 1.00 |
| lr1 | 21.65 | 12.75 | 5.11 | 1.32 | 2.62 | 0.06 | -0.22 | 1278 | 63 | 112.0 | 1.7 | 1.00 |
| tetris | 22.17 | 13.38 | 5.07 | 1.33 | 2.57 | 0.05 | -0.23 | 1341 | 63 | 110.6 | 1.4 | 1.00 |
| v5-core | 31.34 | 9.02 | 5.96 | 5.30 | 11.23 | 0.19 | -0.36 | 905 | 253 | 472.7 | 5.4 | 1.00 |

v5 − psca-multi = +2.21 atoms (pickups +1.60, transport -0.19, vac_ramps +0.32, vac_motion +0.46, planning +0.05)

**P model, barredo, p = 0.55** (v5's S1 choices: core 61, lr1 139)

| planner | E_ch | pick-ups | transport | vacuum: ramps | vacuum: motion | planning | residual | #pick-ups | #moves | sort ms | plan ms | filled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v5 | 19.72 | 10.94 | 4.51 | 1.50 | 2.85 | 0.10 | -0.17 | 1097 | 64 | 112.2 | 2.5 | 1.00 |
| psca-multi | 17.59 | 10.01 | 4.59 | 1.00 | 2.12 | 0.01 | -0.14 | 1003 | 43 | 80.7 | 0.3 | 1.00 |
| lr1 | 19.58 | 11.45 | 4.37 | 1.38 | 2.49 | 0.06 | -0.17 | 1148 | 59 | 99.9 | 1.6 | 1.00 |
| tetris | 20.12 | 12.08 | 4.34 | 1.39 | 2.44 | 0.05 | -0.18 | 1211 | 60 | 98.9 | 1.4 | 1.00 |
| v5-core | 22.86 | 8.72 | 4.88 | 3.05 | 6.28 | 0.14 | -0.20 | 875 | 132 | 242.4 | 3.5 | 1.00 |

v5 − psca-multi = +2.13 atoms (pickups +0.93, transport -0.08, vac_ramps +0.50, vac_motion +0.73, planning +0.09)

**P model, barredo, p = 0.6** (v5's S1 choices: core 200)

| planner | E_ch | pick-ups | transport | vacuum: ramps | vacuum: motion | planning | residual | #pick-ups | #moves | sort ms | plan ms | filled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v5 | 15.56 | 8.28 | 3.91 | 1.16 | 2.21 | 0.10 | -0.10 | 830 | 46 | 79.6 | 2.4 | 1.00 |
| psca-multi | 15.75 | 8.98 | 3.85 | 0.99 | 2.02 | 0.01 | -0.10 | 900 | 39 | 71.1 | 0.3 | 1.00 |
| lr1 | 16.83 | 9.75 | 3.68 | 1.29 | 2.17 | 0.07 | -0.12 | 977 | 51 | 81.6 | 1.5 | 1.00 |
| tetris | 17.37 | 10.03 | 3.66 | 1.46 | 2.28 | 0.06 | -0.12 | 1005 | 58 | 88.5 | 1.3 | 1.00 |
| v5-core | 15.56 | 8.28 | 3.91 | 1.16 | 2.21 | 0.10 | -0.10 | 830 | 46 | 79.6 | 2.4 | 1.00 |

v5 − psca-multi = -0.19 atoms (pickups -0.70, transport +0.06, vac_ramps +0.17, vac_motion +0.18, planning +0.09)

## 2. Large arrays, P model (gap regime 2)

| timing | N | p | atoms | E_ch v5 / psca-multi | v5 − psca-multi by component | v5 pick-ups / moves / plan ms | psca-multi pick-ups / moves / plan ms | v5 S1 choice |
|---|---|---|---|---|---|---|---|---|
| spec | 70 | 0.5 | 2445 | 48.8 / 43.7 | pickups -4.9, transport +1.9, vac_ramps +0.7, vac_motion +4.4, planning +3.1 | 2016 / 376 / 38.5 | 2510 / 69 / 0.6 | core 30 |
| spec | 70 | 0.55 | 2696 | 39.2 / 38.3 | pickups -3.7, transport +0.7, vac_ramps +0.4, vac_motion +2.1, planning +1.5 | 1867 / 202 / 17.1 | 2243 / 62 / 0.5 | core 30 |
| spec | 70 | 0.6 | 2939 | 32.2 / 34.1 | pickups -2.8, transport -0.0, vac_ramps +0.1, vac_motion +0.2, planning +0.5 | 1768 / 77 / 5.4 | 2045 / 56 / 0.4 | core 30 |
| spec | 100 | 0.5 | 5018 | 117.0 / 105.0 | pickups +12.8, transport -2.2, vac_ramps +0.2, vac_motion +0.7, planning +0.7 | 6434 / 132 / 5.0 | 5147 / 97 / 0.9 | lr1 30 |
| spec | 100 | 0.55 | 5497 | 105.6 / 92.9 | pickups +10.9, transport -1.2, vac_ramps +0.3, vac_motion +1.5, planning +1.4 | 5710 / 149 / 8.8 | 4617 / 87 / 0.9 | lr1 27, core 3 |
| spec | 100 | 0.6 | 6002 | 79.6 / 82.2 | pickups -5.8, transport -0.1, vac_ramps +0.2, vac_motion +0.9, planning +2.0 | 3630 / 114 / 10.8 | 4209 / 80 / 0.9 | core 30 |
| spec | 120 | 0.5 | 7207 | 185.4 / 166.4 | pickups +20.2, transport -3.9, vac_ramps +0.3, vac_motion +1.3, planning +1.4 | 9428 / 159 / 7.2 | 7408 / 116 / 1.4 | lr1 30 |
| spec | 120 | 0.55 | 7915 | 167.7 / 148.5 | pickups +18.4, transport -3.3, vac_ramps +0.5, vac_motion +1.8, planning +2.1 | 8546 / 164 / 9.3 | 6705 / 105 / 1.3 | lr1 29, core 1 |
| spec | 120 | 0.6 | 8630 | 129.2 / 130.2 | pickups -8.3, transport -0.2, vac_ramps +0.4, vac_motion +2.3, planning +4.7 | 5242 / 146 / 17.3 | 6069 / 94 / 1.1 | core 30 |
| darmstadt | 70 | 0.5 | 2445 | 52.9 / 47.1 | pickups +5.2, transport -0.8, vac_ramps +0.7, vac_motion +0.6, planning +0.2 | 3036 / 93 / 2.9 | 2510 / 69 / 0.6 | lr1 30 |
| darmstadt | 70 | 0.55 | 2696 | 47.6 / 41.7 | pickups +3.5, transport -0.3, vac_ramps +1.2, vac_motion +1.1, planning +0.4 | 2595 / 101 / 5.0 | 2243 / 62 / 0.5 | lr1 23, core 7 |
| darmstadt | 70 | 0.6 | 2939 | 36.4 / 37.4 | pickups -2.0, transport +0.0, vac_ramps +0.3, vac_motion +0.2, planning +0.4 | 1847 / 66 / 4.2 | 2045 / 56 / 0.4 | core 30 |
| darmstadt | 100 | 0.5 | 5018 | 130.7 / 115.8 | pickups +12.8, transport -2.2, vac_ramps +2.1, vac_motion +1.8, planning +0.7 | 6434 / 132 / 5.0 | 5147 / 97 / 0.9 | lr1 30 |
| darmstadt | 100 | 0.55 | 5497 | 122.1 / 103.4 | pickups +11.3, transport -1.2, vac_ramps +3.8, vac_motion +3.7, planning +1.6 | 5753 / 146 / 9.4 | 4617 / 87 / 0.9 | lr1 27, core 3 |
| darmstadt | 100 | 0.6 | 6002 | 92.5 / 92.5 | pickups -4.2, transport +0.1, vac_ramps +1.4, vac_motion +1.1, planning +1.6 | 3789 / 99 / 8.7 | 4209 / 80 / 0.9 | core 30 |
| darmstadt | 120 | 0.5 | 7207 | 210.1 / 185.8 | pickups +20.2, transport -3.9, vac_ramps +3.6, vac_motion +3.5, planning +1.4 | 9428 / 159 / 7.2 | 7408 / 116 / 1.4 | lr1 30 |
| darmstadt | 120 | 0.55 | 7915 | 194.4 / 167.6 | pickups +18.6, transport -3.3, vac_ramps +5.2, vac_motion +4.6, planning +2.2 | 8565 / 162 / 9.7 | 6705 / 105 / 1.3 | lr1 29, core 1 |
| darmstadt | 120 | 0.6 | 8630 | 152.4 / 148.6 | pickups -5.9, transport +0.0, vac_ramps +3.0, vac_motion +2.9, planning +3.7 | 5481 / 124 / 14.1 | 6069 / 94 / 1.1 | core 30 |
| barredo | 70 | 0.5 | 2445 | 62.2 / 54.7 | pickups +5.2, transport -0.8, vac_ramps +1.2, vac_motion +1.9, planning +0.2 | 3036 / 93 / 2.9 | 2510 / 69 / 0.6 | lr1 30 |
| barredo | 70 | 0.55 | 2696 | 58.2 / 49.1 | pickups +3.5, transport -0.3, vac_ramps +2.1, vac_motion +3.6, planning +0.4 | 2595 / 101 / 5.0 | 2243 / 62 / 0.5 | lr1 23, core 7 |
| barredo | 70 | 0.6 | 2939 | 44.2 / 44.6 | pickups -2.0, transport +0.0, vac_ramps +0.6, vac_motion +0.5, planning +0.4 | 1847 / 66 / 4.2 | 2045 / 56 / 0.4 | core 30 |
| barredo | 100 | 0.5 | 5018 | 161.5 / 141.1 | pickups +12.8, transport -2.2, vac_ramps +3.5, vac_motion +6.1, planning +0.7 | 6434 / 132 / 5.0 | 5147 / 97 / 0.9 | lr1 30 |
| barredo | 100 | 0.55 | 5497 | 157.4 / 127.8 | pickups +11.3, transport -1.2, vac_ramps +6.4, vac_motion +12.1, planning +1.6 | 5753 / 146 / 9.4 | 4617 / 87 / 0.9 | lr1 27, core 3 |
| barredo | 100 | 0.6 | 6002 | 119.6 / 116.2 | pickups -4.2, transport +0.1, vac_ramps +2.3, vac_motion +3.6, planning +1.6 | 3789 / 99 / 8.7 | 4209 / 80 / 0.9 | core 30 |
| barredo | 120 | 0.5 | 7207 | 267.0 / 232.5 | pickups +20.2, transport -3.9, vac_ramps +6.2, vac_motion +11.5, planning +1.4 | 9428 / 159 / 7.2 | 7408 / 116 / 1.4 | lr1 30 |
| barredo | 120 | 0.55 | 7915 | 253.6 / 213.0 | pickups +18.6, transport -3.3, vac_ramps +8.9, vac_motion +15.1, planning +2.2 | 8565 / 162 / 9.7 | 6705 / 105 / 1.3 | lr1 29, core 1 |
| barredo | 120 | 0.6 | 8630 | 204.4 / 191.8 | pickups -5.9, transport +0.0, vac_ramps +5.0, vac_motion +9.7, planning +3.7 | 5481 / 124 / 14.1 | 6069 / 94 / 1.1 | core 30 |

## 3. Odd-shaped targets, slow timings (gap regime 3)

| model | timing | shape | E_ch v5 / v5-core / psca-multi | v5 − psca-multi by component | v5 pick-ups / moves | psca-multi pick-ups / moves |
|---|---|---|---|---|---|---|
| U | darmstadt | square28 | 23.7 / 23.3 / 25.5 | pickups -0.5, transport +0.1, vac_ramps -1.2, vac_motion -0.5, planning +0.2 | 954 / 377 | 1006 / 464 |
| U | darmstadt | rect20x40 | 21.0 / 17.3 / 20.2 | pickups +1.2, transport +0.3, vac_ramps -0.4, vac_motion -0.4, planning +0.1 | 876 / 347 | 756 / 377 |
| U | darmstadt | zones2 | 25.7 / 25.7 / 22.3 | pickups -2.5, transport -0.3, vac_ramps +3.4, vac_motion +2.7, planning +0.2 | 691 / 691 | 938 / 440 |
| U | darmstadt | ring | 20.1 / 20.1 / 26.6 | pickups -6.3, transport -1.5, vac_ramps +0.3, vac_motion +0.7, planning +0.1 | 540 / 540 | 1167 / 519 |
| U | darmstadt | checker | 10.4 / 10.4 / 9.0 | pickups -0.5, transport -0.2, vac_ramps +1.7, vac_motion +0.4, planning +0.1 | 336 / 336 | 389 / 214 |
| U | barredo | square28 | 37.1 / 37.9 / 41.0 | pickups +0.6, transport -0.0, vac_ramps -2.1, vac_motion -2.6, planning +0.2 | 1062 / 371 | 1006 / 464 |
| U | barredo | rect20x40 | 42.6 / 26.9 / 33.2 | pickups +4.4, transport +0.8, vac_ramps +2.4, vac_motion +1.9, planning +0.2 | 1196 / 486 | 756 / 377 |
| U | barredo | zones2 | 47.6 / 47.6 / 35.8 | pickups -2.5, transport -0.3, vac_ramps +5.7, vac_motion +8.8, planning +0.2 | 691 / 691 | 938 / 440 |
| U | barredo | ring | 37.3 / 37.3 / 41.9 | pickups -6.3, transport -1.5, vac_ramps +0.5, vac_motion +2.2, planning +0.1 | 540 / 540 | 1167 / 519 |
| U | barredo | checker | 18.1 / 18.1 / 14.6 | pickups -0.5, transport -0.2, vac_ramps +2.8, vac_motion +1.4, planning +0.1 | 336 / 336 | 389 / 214 |
| P | darmstadt | square28 | 17.2 / 16.7 / 15.7 | pickups +0.6, transport -0.0, vac_ramps +0.4, vac_motion +0.4, planning +0.1 | 1062 / 74 | 1006 / 43 |
| P | darmstadt | rect20x40 | 18.0 / 11.8 / 12.3 | pickups +4.4, transport +0.8, vac_ramps +0.3, vac_motion +0.2, planning +0.1 | 1196 / 65 | 756 / 42 |
| P | darmstadt | zones2 | 22.1 / 22.1 / 13.6 | pickups -2.5, transport -0.3, vac_ramps +6.0, vac_motion +4.4, planning +0.9 | 691 / 493 | 938 / 46 |
| P | darmstadt | ring | 17.1 / 17.1 / 16.7 | pickups -6.3, transport -1.5, vac_ramps +4.3, vac_motion +3.2, planning +0.7 | 540 / 377 | 1167 / 59 |
| P | darmstadt | checker | 6.9 / 6.9 / 5.4 | pickups -0.5, transport -0.2, vac_ramps +1.4, vac_motion +0.6, planning +0.3 | 336 / 137 | 389 / 37 |
| P | barredo | square28 | 20.1 / 21.3 / 17.6 | pickups +1.0, transport -0.0, vac_ramps +0.5, vac_motion +0.9, planning +0.1 | 1102 / 67 | 1006 / 43 |
| P | barredo | rect20x40 | 20.6 / 13.7 / 14.2 | pickups +4.4, transport +0.8, vac_ramps +0.5, vac_motion +0.8, planning +0.1 | 1196 / 65 | 756 / 42 |
| P | barredo | zones2 | 35.8 / 35.8 / 15.5 | pickups -2.5, transport -0.3, vac_ramps +9.0, vac_motion +13.2, planning +1.0 | 691 / 440 | 938 / 46 |
| P | barredo | ring | 28.0 / 28.0 / 18.9 | pickups -6.3, transport -1.5, vac_ramps +6.5, vac_motion +9.5, planning +0.8 | 540 / 344 | 1167 / 59 |
| P | barredo | checker | 10.2 / 10.2 / 6.5 | pickups -0.5, transport -0.2, vac_ramps +2.2, vac_motion +1.9, planning +0.3 | 336 / 131 | 389 / 37 |

## Findings

1. **N ≈ 1000, P model, slow timing: v5 picks the wrong planner.** At p = 0.5 the S1 gate chooses lr1 in 199/200 arrays. lr1 makes 1277 pick-ups vs 1116 for psca-multi (+1.6 atoms) and 63 vs 48 AOD moves (vacuum +0.8). v5's own core has the fewest pick-ups of all (905) but 253 moves, which costs 16.5 atoms of vacuum on Barredo-like timing.
2. **Large arrays, P model: mostly pick-ups, then moves.** At N = 120, p = 0.5 (Barredo-like) v5 again uses lr1: 9428 vs 7408 pick-ups (+20.2 atoms), 159 vs 116 moves (vacuum +17.7). Planning time is a smaller term (+1.4 atoms). Where v5 uses its core at p = 0.6, it makes FEWER pick-ups than psca-multi and loses only through extra moves.
3. **Odd shapes, slow timing: far too many moves.** For non-rectangular targets v5's core switches to its relay mode (one atom per move in the U model). Zones, P model, Barredo-like: 440 moves vs 46, vacuum +22.3 atoms, although v5 makes fewer pick-ups (691 vs 938).
4. **What psca-multi gets right:** one AOD move per line (P model), and a row phase that transfers only deficits. In both two-phase planners the column (compression) phase makes about two thirds of all pick-ups; v5's core needs fewer because its 2-D relays use shorter chains than 1-D compression.
5. **Design target for v6:** core-level pick-ups with PSCA-level move counts, i.e. batch the core's relays and supply moves line by line in the P model; and pick the planner per regime with a cost model that prices moves (vacuum per move) against pick-ups instead of the current fixed gate.

## Exploratory prototype (dev set only)

A first minimal-transfer two-phase planner (`atomsort/v6/mt2.py`) was tried on 6 dev arrays per cell before this note was finished. It did not beat psca-multi: its row phase touched every row (46 row moves vs ~20) and could not supply every column at p = 0.5 (each atom may move once per phase), and its column phase made as many pick-ups as PSCA's. It is kept as a documented dead end and not used.

