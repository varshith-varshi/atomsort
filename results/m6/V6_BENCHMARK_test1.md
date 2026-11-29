# AtomSort v6 — TEST SET 1 (round-1 selector; the run that revealed the selector issue)

Scope: arrays of ~1,000 to ~20,000 atoms, the frontier of current experiments; design choices were optimised for 10k–20k. All numbers below come from the TEST seeds (`experiments/seedsets.json` → `v6_test`, registered before the run and not looked at during development). v6 was developed and tuned only on the DEV sets (the former held-out sets and a 10k–20k frontier dev set); v5 is the frozen baseline (git tag `v5-baseline-psca`).

Metric: charged loss E_ch = expected atoms lost while sorting + atoms lost to vacuum while planning (τ = 30 s), with idle-machine planning times. Δ = v6 relative to the planner named (negative: v6 loses fewer atoms), paired bootstrap 95% CI. W/T/L = CI below 0 / spanning 0 / above 0. Where v6 picks the same plan as v5, the two differ only by v6's selector overhead (microseconds; |Δ| < 0.01 %), which the paired CI still resolves as a 'loss'; the summary therefore also gives counts with |Δ| < 0.1 % treated as a tie. Simulation only.

What v6 is: v5 plus a new line planner (LP: row phase that sends atoms preferentially to rows with target holes, collapsed to one order-preserving move per line; minimal-movers column map; compiled executor that merges nested lines; optional orientation choice) and a retuned selector that picks among OUR planners only (v5 core, lr1, LP2, LP3, LP4). Tetris and psca-multi are never chosen by v6.

## Summary

- **U model, 1k atoms, timing sweep (192 settings × 3 loadings):** v6 vs v5 W/T/L 250/13/313 (counting |Δ| < 0.1 % as a tie: 250/161/165); vs psca-multi 572/4/0; vs the best reference in each cell (incl. psca-multi) 572/4/0.
- **P model, 1k atoms, timing sweep (192 settings × 3 loadings):** v6 vs v5 W/T/L 470/20/86 (counting |Δ| < 0.1 % as a tie: 470/23/83); vs psca-multi 575/0/1; vs the best reference in each cell (incl. psca-multi) 575/0/1.
- **1k–20k scaling set: not evaluated for test set 1** (its idle timing was stopped because it overlapped the test-set-2 planning jobs, so the timings were not idle; the headline scaling results are from test set 2).

## 1. ~1,000 atoms (N = 46), named hardware timings

| timing | model | p | E_ch v6 | v5 | psca-multi | best of the 17 (which) | Δ vs v5 | Δ vs psca-multi | Δ vs best of the 17 |
|---|---|---|---|---|---|---|---|---|---|
| barredo | P | 0.5 | 18.41 | 21.71 | 19.50 | 22.21 (tetris-repair) | -15.2 [-15.4, -14.9] | -5.6 [-5.9, -5.2] | -17.1 [-17.4, -16.8] |
| barredo | P | 0.55 | 16.78 | 19.79 | 17.62 | 20.07 (tetris-repair) | -15.2 [-15.7, -14.7] | -4.8 [-5.2, -4.4] | -16.4 [-16.7, -16.0] |
| barredo | P | 0.6 | 15.29 | 15.78 | 15.80 | 17.64 (tetris) | -3.1 [-3.9, -2.2] | -3.2 [-3.6, -2.8] | -13.3 [-13.8, -12.8] |
| barredo | U | 0.5 | 37.89 | 41.20 | 44.18 | 47.03 (tetris-repair) | -8.0 [-8.6, -7.5] | -14.2 [-14.7, -13.8] | -19.4 [-19.9, -19.0] |
| barredo | U | 0.55 | 35.75 | 36.69 | 41.18 | 41.91 (tetris-repair) | -2.5 [-3.2, -1.9] | -13.2 [-13.6, -12.8] | -14.7 [-15.3, -14.1] |
| barredo | U | 0.6 | 33.22 | 30.23 | 37.47 | 36.62 (tetris-repair) | +9.9 [+9.2, +10.6] | -11.3 [-11.7, -10.9] | -9.3 [-10.0, -8.5] |
| darmstadt | P | 0.5 | 16.52 | 19.35 | 17.58 | 19.89 (tetris-repair) | -14.6 [-14.9, -14.4] | -6.0 [-6.4, -5.6] | -16.9 [-17.2, -16.6] |
| darmstadt | P | 0.55 | 14.96 | 17.01 | 15.73 | 17.81 (tetris-repair) | -12.0 [-12.6, -11.4] | -4.9 [-5.3, -4.5] | -16.0 [-16.4, -15.6] |
| darmstadt | P | 0.6 | 13.52 | 13.44 | 13.98 | 15.45 (tetris) | +0.5 [-0.0, +1.1] | -3.3 [-3.8, -2.9] | -12.5 [-13.1, -11.9] |
| darmstadt | U | 0.5 | 24.83 | 27.55 | 27.89 | 30.40 (tetris-repair) | -9.9 [-10.3, -9.5] | -11.0 [-11.4, -10.6] | -18.3 [-18.7, -18.0] |
| darmstadt | U | 0.55 | 23.13 | 23.28 | 25.62 | 27.06 (tetris-repair) | -0.6 [-1.3, +0.0] | -9.7 [-10.1, -9.4] | -14.5 [-15.1, -14.0] |
| darmstadt | U | 0.6 | 21.25 | 19.39 | 23.11 | 23.45 (tetris-repair) | +9.6 [+9.0, +10.1] | -8.0 [-8.4, -7.7] | -9.4 [-10.1, -8.6] |
| spec | P | 0.5 | 15.61 | 16.71 | 16.65 | 18.72 (tetris-repair) | -6.6 [-7.0, -6.2] | -6.3 [-6.6, -5.9] | -16.6 [-16.9, -16.3] |
| spec | P | 0.55 | 14.07 | 14.20 | 14.81 | 16.63 (tetris-repair) | -0.9 [-1.3, -0.5] | -5.0 [-5.4, -4.6] | -15.4 [-15.8, -15.0] |
| spec | P | 0.6 | 12.64 | 12.15 | 13.08 | 14.25 (tetris) | +4.0 [+3.6, +4.4] | -3.4 [-3.8, -3.0] | -11.3 [-11.9, -10.7] |
| spec | U | 0.5 | 17.96 | 17.96 | 18.86 | 21.03 (tetris-repair) | +0.0 [+0.0, +0.0] | -4.8 [-5.1, -4.4] | -14.6 [-15.0, -14.2] |
| spec | U | 0.55 | 15.55 | 15.55 | 16.91 | 18.67 (tetris-repair) | +0.0 [+0.0, +0.0] | -8.0 [-8.3, -7.7] | -16.7 [-17.2, -16.2] |
| spec | U | 0.6 | 13.47 | 13.47 | 15.00 | 16.01 (tetris-repair) | +0.0 [+0.0, +0.0] | -10.2 [-10.6, -9.9] | -15.9 [-16.4, -15.3] |

v6's choices on these arrays (share of array × named timing): U spec: core 600; U darmstadt: lp2 600; U barredo: lp2 600; P spec: lp4 600; P darmstadt: lp4 600; P barredo: lp4 600.

## 2. 1k–20k atoms (N = 46 … 200), four named timings

| timing | model | N | atoms | E_ch v6 | v5 | psca-multi | Δ vs v5 | Δ vs psca-multi | Δ vs best ref | v6 picks |
|---|---|---|---|---|---|---|---|---|---|---|

Rows: loading 0.55; all three loadings are in `results/m6/v6_scaling_grid.csv`.

## 3. Planning speed, time to first move, sorting

End-to-end planning time of plan_v5 and plan_v6 on the same arrays (idle machine, 1 process, median of 3 per array, then median over arrays), spec timing; speedup = median of per-array ratios with a bootstrap 95% CI. `LP3 flat` = v6's line planner returning flat move buffers (the AOD schedule) without Python Move objects. Time to first move = the global row assignment (after it, the first line's moves are known; v5 has no pipelining, its first move is known only when its plan is done).

| model | N | atoms | v5 ms | v6 ms | speedup [95% CI] | LP3 flat ms | v6 time to first move (ms) | moves v5 / v6 / psca | pick-ups v5 / v6 / psca | sort ms v5 / v6 / psca |
|---|---|---|---|---|---|---|---|---|---|---|

Scaling fits over 1k–20k atoms (spec timing, p = 0.5; log-log vs atoms):

| model | v5 planning | v6 planning | v6 sort time | v6 moves | psca-multi sort time |
|---|---|---|---|---|---|

## 4. Non-rectangular targets (N = 46, p = 0.55, 30 test arrays per shape)

| timing | model | shape | E_ch v6 | v5 | psca-multi | Δ vs v5 | Δ vs psca-multi |
|---|---|---|---|---|---|---|---|
| spec | U | square28 | 15.5 | 15.5 | 16.8 | -0.0 [-0.0, -0.0] | -7.8 [-8.6, -7.0] |
| spec | U | rect20x40 | 11.9 | 11.9 | 12.8 | -0.0 [-0.0, +0.0] | -7.1 [-7.8, -6.3] |
| spec | U | zones2 | 13.1 | 13.1 | 14.4 | -0.0 [-0.0, -0.0] | -8.7 [-10.1, -7.4] |
| spec | U | ring | 10.1 | 10.1 | 17.7 | -0.0 [-0.1, -0.0] | -43.2 [-43.8, -42.5] |
| spec | U | checker | 4.9 | 4.9 | 5.2 | +0.0 [-0.0, +0.0] | -5.6 [-7.0, -4.4] |
| spec | P | square28 | 14.0 | 14.2 | 14.7 | -1.2 [-2.2, -0.1] | -4.8 [-5.8, -3.7] |
| spec | P | rect20x40 | 10.8 | 10.7 | 11.2 | +0.3 [-0.1, +0.7] | -3.7 [-4.5, -3.0] |
| spec | P | zones2 | 13.1 | 13.1 | 12.7 | +0.0 [-0.0, +0.0] | +3.7 [+2.2, +5.3] |
| spec | P | ring | 10.1 | 10.1 | 15.7 | +0.0 [+0.0, +0.0] | -35.9 [-36.6, -35.2] |
| spec | P | checker | 4.9 | 4.9 | 4.6 | -0.0 [-0.0, +0.0] | +6.9 [+5.5, +8.2] |
| darmstadt | U | square28 | 22.9 | 23.2 | 25.4 | -1.4 [-3.0, +0.4] | -9.9 [-10.9, -8.9] |
| darmstadt | U | rect20x40 | 17.5 | 20.6 | 19.9 | -14.8 [-22.9, -5.3] | -11.9 [-13.0, -11.0] |
| darmstadt | U | zones2 | 19.6 | 25.8 | 22.2 | -23.9 [-25.0, -22.7] | -11.6 [-12.6, -10.6] |
| darmstadt | U | ring | 24.5 | 19.8 | 26.9 | +24.0 [+22.4, +25.6] | -8.8 [-10.1, -7.6] |
| darmstadt | U | checker | 8.4 | 10.2 | 8.6 | -17.1 [-18.6, -15.6] | -1.5 [-2.3, -0.7] |
| darmstadt | P | square28 | 14.9 | 16.9 | 15.6 | -11.7 [-13.1, -10.3] | -4.7 [-5.7, -3.6] |
| darmstadt | P | rect20x40 | 11.7 | 17.0 | 12.1 | -31.4 [-36.3, -25.2] | -3.3 [-4.0, -2.7] |
| darmstadt | P | zones2 | 13.2 | 22.0 | 13.6 | -40.2 [-41.2, -39.3] | -3.4 [-4.3, -2.4] |
| darmstadt | P | ring | 16.6 | 16.6 | 16.8 | +0.1 [-1.0, +1.3] | -1.2 [-2.2, -0.3] |
| darmstadt | P | checker | 5.1 | 6.7 | 5.2 | -23.1 [-24.1, -22.1] | -2.4 [-3.2, -1.7] |
| barredo | U | square28 | 35.4 | 36.7 | 40.9 | -3.5 [-5.3, -1.8] | -13.4 [-14.6, -12.3] |
| barredo | U | rect20x40 | 27.7 | 40.2 | 32.7 | -31.2 [-36.4, -25.1] | -15.3 [-16.6, -14.1] |
| barredo | U | zones2 | 30.1 | 47.7 | 35.5 | -36.9 [-37.9, -35.9] | -15.3 [-16.4, -14.1] |
| barredo | U | ring | 36.7 | 36.7 | 42.4 | +0.1 [-1.3, +1.5] | -13.4 [-14.8, -12.1] |
| barredo | U | checker | 13.6 | 17.8 | 13.8 | -23.6 [-25.3, -21.9] | -1.3 [-2.3, -0.2] |
| barredo | P | square28 | 16.7 | 20.1 | 17.5 | -16.7 [-17.9, -15.4] | -4.5 [-5.5, -3.4] |
| barredo | P | rect20x40 | 13.6 | 19.6 | 13.9 | -30.5 [-35.4, -24.4] | -2.4 [-3.0, -1.9] |
| barredo | P | zones2 | 15.0 | 35.7 | 15.5 | -57.9 [-58.7, -57.2] | -3.0 [-3.9, -2.0] |
| barredo | P | ring | 18.9 | 27.0 | 19.1 | -30.1 [-30.9, -29.2] | -1.0 [-2.0, -0.2] |
| barredo | P | checker | 6.2 | 9.8 | 6.3 | -36.9 [-38.0, -35.7] | -1.6 [-2.3, -1.0] |

## 5. Ablation (test set): what each change of the line planner contributes

Mean charged loss (atoms) of each line-planner variant alone (no selector). psca-multi = lean PSCA; lp-pscaexec = + row order by target holes + minimal-movers column map (PSCA's own execution); lp2-rm0 / lp2-w0 = lp2 without the row order / without the column map; lp2 = + rows collapsed to one move per line + shared engine; lp3-exact / lp3 = compiled fast executor without / with nested-line merging; lp4 = lp3 + orientation choice.

| set | timing | model | atoms | psca-multi | lp-pscaexec | lp2-rm0 | lp2-w0 | lp2 | lp3-exact | lp3 | lp4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| heldout | spec | U | 1163 | 16.92 | 16.31 | 16.49 | 15.98 | 16.06 | 16.14 | 16.03 | 15.81 |
| heldout | spec | P | 1163 | 14.85 | 14.30 | 14.81 | 14.34 | 14.32 | 14.30 | 14.30 | 14.10 |
| heldout | barredo | U | 1163 | 40.94 | 39.58 | 36.41 | 35.44 | 35.62 | 37.70 | 36.42 | 35.83 |
| heldout | barredo | P | 1163 | 17.64 | 17.07 | 17.60 | 17.10 | 17.08 | 17.07 | 17.07 | 16.83 |

## 7. Closed loop with imaging errors (test set, ~1,000 atoms)

First 20 test arrays per cell × 10 Monte Carlo repetitions, common random numbers; imaging errors 0.1 %; up to 3 rearrangement rounds; charged = all atoms lost over the rounds + first-round planning charge (idle end-to-end time). Fill success = fraction of runs ending defect-free; CIs over (array, repetition) pairs.

| model | p | timing | Δ lost v6 vs v5 | Δ vs psca-multi | Δ vs best Tetris | fill success v6 / v5 / psca-multi / Tetris best | success v6 − psca-multi [CI] | success v6 − v5 [CI] |
|---|---|---|---|---|---|---|---|---|
| P | 0.5 | barredo | -17.0 [-19.9, -13.9] | -10.2 [-13.3, -6.9] | -20.1 [-23.0, -16.8] | 0.16 / 0.10 / 0.08 / 0.09 | +0.08 [+0.03, +0.14] | +0.06 [-0.01, +0.12] |
| P | 0.5 | darmstadt | -10.7 [-14.2, -7.0] | -11.4 [-14.9, -7.7] | -14.1 [-17.7, -10.2] | 0.19 / 0.12 / 0.05 / 0.16 | +0.14 [+0.08, +0.21] | +0.07 [+0.00, +0.14] |
| P | 0.5 | spec | +0.4 [-3.8, +4.8] | -8.0 [-11.6, -4.3] | -17.5 [-20.6, -14.2] | 0.20 / 0.19 / 0.14 / 0.09 | +0.07 [-0.01, +0.14] | +0.01 [-0.06, +0.09] |
| P | 0.55 | barredo | -15.7 [-19.4, -12.2] | -10.0 [-13.3, -6.6] | -16.8 [-20.3, -13.3] | 0.16 / 0.10 / 0.06 / 0.14 | +0.10 [+0.05, +0.17] | +0.06 [-0.01, +0.12] |
| P | 0.55 | darmstadt | -10.2 [-14.4, -5.9] | -11.2 [-14.5, -7.7] | -16.4 [-20.4, -12.5] | 0.23 / 0.15 / 0.07 / 0.17 | +0.15 [+0.09, +0.21] | +0.07 [-0.01, +0.14] |
| P | 0.55 | spec | +3.7 [-1.0, +8.4] | -8.8 [-12.7, -4.8] | -12.5 [-16.5, -8.4] | 0.28 / 0.28 / 0.10 / 0.16 | +0.18 [+0.11, +0.26] | -0.01 [-0.09, +0.09] |
| P | 0.6 | barredo | -8.9 [-12.9, -5.0] | -12.1 [-15.4, -8.6] | -13.9 [-17.4, -10.3] | 0.23 / 0.12 / 0.08 / 0.12 | +0.15 [+0.09, +0.21] | +0.12 [+0.04, +0.18] |
| P | 0.6 | darmstadt | -5.1 [-9.6, -0.4] | -9.2 [-13.1, -4.8] | -14.0 [-17.8, -10.0] | 0.26 / 0.17 / 0.17 / 0.22 | +0.09 [+0.01, +0.17] | +0.08 [+0.00, +0.17] |
| P | 0.6 | spec | +2.3 [-2.9, +7.5] | -13.8 [-17.6, -9.9] | -11.0 [-15.8, -6.0] | 0.29 / 0.29 / 0.17 / 0.22 | +0.12 [+0.04, +0.21] | -0.01 [-0.09, +0.09] |
| U | 0.5 | barredo | -10.2 [-12.9, -7.4] | -15.6 [-18.0, -13.2] | -19.8 [-22.0, -17.3] | 0.04 / 0.05 / 0.01 / 0.01 | +0.03 [+0.00, +0.06] | -0.01 [-0.06, +0.03] |
| U | 0.5 | darmstadt | -5.1 [-7.9, -2.1] | -12.9 [-15.8, -9.6] | -16.4 [-19.1, -13.6] | 0.07 / 0.10 / 0.05 / 0.06 | +0.02 [-0.03, +0.07] | -0.04 [-0.09, +0.02] |
| U | 0.5 | spec | -0.0 [-0.0, -0.0] | -12.7 [-16.5, -9.2] | -15.6 [-18.5, -12.4] | 0.19 / 0.19 / 0.09 / 0.13 | +0.10 [+0.04, +0.17] | +0.00 [+0.00, +0.00] |
| U | 0.55 | barredo | -1.5 [-4.1, +1.3] | -13.9 [-16.1, -11.7] | -14.1 [-16.3, -11.7] | 0.05 / 0.07 / 0.03 / 0.04 | +0.03 [-0.01, +0.06] | -0.02 [-0.07, +0.03] |
| U | 0.55 | darmstadt | +3.7 [+0.2, +7.5] | -11.1 [-14.3, -7.9] | -13.7 [-17.0, -10.5] | 0.12 / 0.18 / 0.07 / 0.15 | +0.04 [-0.01, +0.10] | -0.07 [-0.14, +0.00] |
| U | 0.55 | spec | -0.0 [-0.0, +0.0] | -16.2 [-19.9, -12.2] | -17.2 [-20.5, -13.6] | 0.23 / 0.23 / 0.13 / 0.15 | +0.10 [+0.03, +0.18] | +0.00 [+0.00, +0.00] |
| U | 0.6 | barredo | +5.7 [+2.6, +8.8] | -16.3 [-18.5, -14.1] | -7.8 [-10.6, -4.8] | 0.07 / 0.09 / 0.03 / 0.09 | +0.04 [+0.00, +0.09] | -0.02 [-0.07, +0.04] |
| U | 0.6 | darmstadt | +6.9 [+3.2, +10.3] | -10.9 [-14.0, -7.7] | -5.6 [-8.7, -2.2] | 0.14 / 0.15 / 0.09 / 0.17 | +0.06 [+0.00, +0.12] | -0.01 [-0.07, +0.06] |
| U | 0.6 | spec | -0.0 [-0.0, +0.0] | -17.9 [-21.7, -14.2] | -16.7 [-20.3, -13.0] | 0.24 / 0.24 / 0.11 / 0.23 | +0.14 [+0.06, +0.21] | +0.00 [+0.00, +0.00] |


## 6. Where v6 still loses

v6 loses to the best reference (with CI above 0) in 1 cells: P r15_a15000_v0.13_bangbang N=46: 1.
Non-rectangular targets where psca-multi is better: P spec zones2 (+3.7 %); P spec checker (+6.9 %).
