# AtomSort v5 vs PSCA (Tian et al., PRApplied 19, 034048 (2023)) — reference planner #18

PSCA implementation: `atomsort/planners/psca.py` (compiled twin `psca_nb.py`, identical plans). Fidelity check: `results/m4/PSCA_REPRODUCTION.md`. Differences from the paper: `DEVIATIONS.md` § PSCA. Pipeline: `experiments/m4/run_psca.sh` (gen → idle timing → closed loop → this report).

**Setup.** Same instances, seeds and metric as the v5 headline (M3): 1200 new held-out arrays (N = 46, ≈ 1000–1300 atoms, p = 0.5 / 0.55 / 0.6, 200 per cell, U and P models), charged loss with idle-machine planning time, τ = 30 s, paired bootstrap 95% CIs. v5 is frozen and evaluated exactly as in M3 (this script re-derives the published v5 and Tetris numbers from the stored plans: max difference 4.5e-13 atoms). PSCA is planned once per instance (it never reads the timing) and evaluated under every timing profile. Every PSCA plan passed the strict legality checker.

**PSCA variants.** `psca` = the paper-calibrated reading (reproduces the paper's move counts within 13 %); `psca-multi` = a looser reading that moves fewer atoms (every transfer a row allows; 31 % fewer moves than the paper at DOP 2). Each at DOP 2, 4, 7, 10, 15, 20 and unlimited, each with and without our batched repair (as for Tetris): 28 variants. "PSCA best" is picked in hindsight on the evaluation data, which favours PSCA.

**What our models cannot reward.** Our loss model has no tone-count-dependent loss and no intermodulation, which are the effects that made DOP 7 optimal in the paper's experiment (Fig. 4). Under our models a larger DOP only removes moves, so unlimited DOP is always at least as good as DOP 7 (table below). The DOP-7 rows are the paper-faithful configuration; the best-DOP rows are what PSCA can do under our assumptions.

## Summary

- **Paper-faithful PSCA** (calibrated reading, DOP 7): v5 loses fewer atoms in every one of the 1152 sweep cells (U -41.0 to -27.8 %, P -49.1 to -28.0 %), in all scaling cells and in every closed-loop cell. Even at its best DOP the calibrated reading never beats v5.
- **Best PSCA under our models** (the looser `psca-multi` reading, DOP ∞ or 20, chosen per cell in hindsight): U model v5 wins 560, ties 4, loses 12 of 576 sweep cells; **P model v5 wins only 226, ties 20 and loses 330** (Δ -7.8 to +13.2 %). In the P model at loading ≤ 0.55 with ramps ≥ 175 µs, PSCA-multi wins 192 of 192 cells.
- **PSCA-multi is a stronger reference than Tetris.** It needs 10–17 % fewer pick-ups than our Tetris re-implementation (it transfers only what a column lacks) and, in the P model, 24–32 % fewer AOD moves. So v5's earlier claim "lower charged loss than the best reference in 576/576 P-model cells" does not hold once reference #18 is included.
- **Scaling:** PSCA-multi beats v5 in 22 of the 32 P-model scaling cells with more than 2500 atoms, by up to +23.2 %. In the U model v5 keeps its lead at most sizes.
- **Closed loop** (imaging errors, ≤ 3 rounds): v5 vs best PSCA win/tie/loss spec 6/0/0, Darmstadt 4/2/0, Barredo 3/1/2; v5's fill success is equal or higher in most cells.
- **Non-rectangular targets:** PSCA plans every shape (0 errors) and so does v5 (0 errors in 900 (array, timing) cases). Before the S1 fix in `atomsort/v5/planner.py` (after commit 0f0d53d), v5 raised an error whenever its selector picked the lr1 or Tetris for such a target (our implementations of both handle only rectangles), i.e. on slow timings.

## 1. Named hardware presets (held-out, N = 46)

Δ = v5 relative to the planner in that row (negative: v5 loses fewer atoms). "Target filled" = fraction of noiseless plans that fill the target (the charged loss does not penalise unfilled sites; M3 convention). Fill success (defect-free arrays) is reported from the closed loop (section 5): the analytic one-cycle probability is ≈ 0 for every planner at ~1000 atoms (≈ 15–40 expected losses), so it does not discriminate. Planning time: idle machine, median of 3, 1 process; the 1-min load average was 3.0–3.5 during the PSCA timing (M3's rule is < 3), which can only inflate PSCA's times; at ≤ 3 ms the charge is ≤ 0.1 atoms.

### Fast (problem spec: 15 µs ramps, 6400 m/s²)

**U model** (p = 0.5 / 0.55 / 0.6)

| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |
|---|---|---|---|---|---|---|
| AtomSort v5 | 17.83 / 15.52 / 13.35 | — / — / — | 1.00 / 1.00 / 1.00 | 496 / 384 / 279 | 78.4 / 57.3 / 38.2 | 7.31 / 4.78 / 3.14 |
| PSCA best (= psca-multi-dop20-repair) | 18.82 / 16.90 / 14.95 | -5.3 [-5.5, -5.0] / -8.2 [-8.5, -7.8] / -10.7 [-11.0, -10.4] | 1.00 / 1.00 / 1.00 | 527 / 466 / 398 | 71.0 / 61.5 / 51.1 | 1.50 / 1.29 / 1.13 |
| PSCA DOP 7 | 27.27 / 22.51 / 18.65 | -34.6 [-34.9, -34.3] / -31.1 [-31.4, -30.7] / -28.4 [-28.9, -27.9] | 1.00 / 1.00 / 1.00 | 1015 / 759 / 550 | 113.8 / 87.2 / 67.2 | 3.14 / 2.28 / 1.61 |
| PSCA best + batched repair (= psca-multi-dop20-repair) | 18.82 / 16.90 / 14.95 | -5.3 [-5.5, -5.0] / -8.2 [-8.5, -7.8] / -10.7 [-11.0, -10.4] | 1.00 / 1.00 / 1.00 | 527 / 466 / 398 | 71.0 / 61.5 / 51.1 | 1.50 / 1.29 / 1.13 |
| PSCA DOP 7 + batched repair | 27.27 / 22.51 / 18.64 | -34.6 [-34.9, -34.3] / -31.1 [-31.4, -30.7] / -28.4 [-28.9, -27.9] | 1.00 / 1.00 / 1.00 | 1015 / 759 / 550 | 113.8 / 87.2 / 67.2 | 3.16 / 2.25 / 1.58 |
| Tetris | 20.97 / 18.69 / 15.71 | -15.0 [-15.4, -14.6] / -16.9 [-17.4, -16.5] / -15.0 [-15.5, -14.5] | 1.00 / 1.00 / 1.00 | 554 / 453 / 364 | 72.1 / 58.3 / 46.7 | 5.18 / 4.32 / 3.40 |
| Tetris + batched repair | 20.97 / 18.68 / 15.71 | -15.0 [-15.4, -14.6] / -16.9 [-17.4, -16.5] / -15.0 [-15.5, -14.5] | 1.00 / 1.00 / 1.00 | 554 / 453 / 364 | 72.1 / 58.3 / 46.7 | 5.21 / 4.31 / 3.40 |

**P model** (p = 0.5 / 0.55 / 0.6)

| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |
|---|---|---|---|---|---|---|
| AtomSort v5 | 16.55 / 14.18 / 12.06 | — / — / — | 1.00 / 1.00 / 1.00 | 253 / 145 / 58 | 43.5 / 24.4 / 9.2 | 5.43 / 2.84 / 1.36 |
| PSCA best (= psca-multi) | 16.60 / 14.79 / 13.04 | -0.3 [-0.6, +0.0] / -4.1 [-4.4, -3.8] / -7.5 [-7.8, -7.2] | 1.00 / 1.00 / 1.00 | 48 / 43 / 39 | 8.3 / 7.4 / 6.5 | 0.28 / 0.29 / 0.25 |
| PSCA DOP 7 | 24.79 / 20.43 / 16.91 | -33.2 [-33.5, -33.0] / -30.6 [-30.9, -30.3] / -28.7 [-29.1, -28.2] | 1.00 / 1.00 / 1.00 | 324 / 248 / 186 | 43.8 / 34.0 / 26.7 | 1.12 / 0.89 / 0.61 |
| PSCA best + batched repair (= psca-multi-repair) | 16.60 / 14.79 / 13.04 | -0.3 [-0.6, +0.0] / -4.1 [-4.4, -3.8] / -7.5 [-7.8, -7.2] | 1.00 / 1.00 / 1.00 | 48 / 43 / 39 | 8.3 / 7.4 / 6.5 | 0.28 / 0.29 / 0.25 |
| PSCA DOP 7 + batched repair | 24.79 / 20.43 / 16.91 | -33.2 [-33.5, -33.0] / -30.6 [-30.9, -30.3] / -28.7 [-29.1, -28.2] | 1.00 / 1.00 / 1.00 | 324 / 248 / 186 | 43.8 / 34.0 / 26.7 | 1.14 / 0.90 / 0.61 |
| Tetris | 18.68 / 16.68 / 13.99 | -11.4 [-11.8, -11.0] / -15.0 [-15.5, -14.5] / -13.8 [-14.3, -13.2] | 1.00 / 1.00 / 1.00 | 63 / 60 / 58 | 10.0 / 8.8 / 7.8 | 1.42 / 1.36 / 1.31 |
| Tetris + batched repair | 18.68 / 16.68 / 13.99 | -11.4 [-11.8, -11.0] / -15.0 [-15.5, -14.5] / -13.8 [-14.3, -13.2] | 1.00 / 1.00 / 1.00 | 63 / 60 / 58 | 10.0 / 8.8 / 7.8 | 1.40 / 1.34 / 1.29 |

### Darmstadt-like (175 µs, 891 m/s²)

**U model** (p = 0.5 / 0.55 / 0.6)

| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |
|---|---|---|---|---|---|---|
| AtomSort v5 | 27.40 / 23.37 / 19.18 | — / — / — | 1.00 / 1.00 / 1.00 | 444 / 376 / 279 | 279.0 / 247.0 / 177.6 | 4.96 / 4.55 / 3.14 |
| PSCA best (= psca-multi-dop20-repair) | 27.85 / 25.61 / 23.01 | -1.6 [-2.1, -1.1] / -8.7 [-9.4, -8.1] / -16.6 [-17.0, -16.2] | 1.00 / 1.00 / 1.00 | 527 / 466 / 398 | 332.5 / 290.4 / 244.2 | 1.50 / 1.29 / 1.13 |
| PSCA DOP 7 | 43.13 / 35.78 / 29.51 | -36.5 [-36.9, -36.0] / -34.7 [-35.1, -34.3] / -35.0 [-35.5, -34.5] | 1.00 / 1.00 / 1.00 | 1015 / 759 / 550 | 578.6 / 438.3 / 328.5 | 3.14 / 2.28 / 1.61 |
| PSCA best + batched repair (= psca-multi-dop20-repair) | 27.85 / 25.61 / 23.01 | -1.6 [-2.1, -1.1] / -8.7 [-9.4, -8.1] / -16.6 [-17.0, -16.2] | 1.00 / 1.00 / 1.00 | 527 / 466 / 398 | 332.5 / 290.4 / 244.2 | 1.50 / 1.29 / 1.13 |
| PSCA DOP 7 + batched repair | 43.13 / 35.78 / 29.51 | -36.5 [-36.9, -36.0] / -34.7 [-35.1, -34.3] / -35.0 [-35.5, -34.5] | 1.00 / 1.00 / 1.00 | 1015 / 759 / 550 | 578.6 / 438.3 / 328.5 | 3.16 / 2.25 / 1.58 |
| Tetris | 30.29 / 27.04 / 23.08 | -9.6 [-9.8, -9.4] / -13.6 [-14.1, -13.0] / -16.9 [-17.4, -16.3] | 1.00 / 1.00 / 1.00 | 554 / 453 / 364 | 342.7 / 278.2 / 223.2 | 5.18 / 4.32 / 3.40 |
| Tetris + batched repair | 30.29 / 27.04 / 23.08 | -9.6 [-9.8, -9.4] / -13.6 [-14.1, -13.0] / -16.9 [-17.4, -16.3] | 1.00 / 1.00 / 1.00 | 554 / 453 / 364 | 342.7 / 278.2 / 223.2 | 5.21 / 4.31 / 3.40 |

**P model** (p = 0.5 / 0.55 / 0.6)

| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |
|---|---|---|---|---|---|---|
| AtomSort v5 | 19.30 / 16.96 / 13.31 | — / — / — | 1.00 / 1.00 / 1.00 | 63 / 70 / 54 | 44.5 / 48.9 / 37.4 | 1.72 / 1.67 / 2.85 |
| PSCA best (= psca-multi) | 17.53 / 15.71 / 13.94 | +10.1 [+9.6, +10.5] / +7.9 [+7.2, +8.7] / -4.5 [-4.9, -4.1] | 1.00 / 1.00 / 1.00 | 48 / 43 / 39 | 35.2 / 31.5 / 27.9 | 0.28 / 0.29 / 0.25 |
| PSCA DOP 7 | 30.32 / 25.15 / 20.87 | -36.3 [-36.7, -36.0] / -32.6 [-33.0, -32.1] / -36.2 [-36.7, -35.8] | 1.00 / 1.00 / 1.00 | 324 / 248 / 186 | 204.6 / 158.1 / 121.5 | 1.12 / 0.89 / 0.61 |
| PSCA best + batched repair (= psca-multi-repair) | 17.53 / 15.71 / 13.94 | +10.1 [+9.6, +10.5] / +7.9 [+7.2, +8.7] / -4.5 [-4.9, -4.1] | 1.00 / 1.00 / 1.00 | 48 / 43 / 39 | 35.2 / 31.5 / 27.9 | 0.28 / 0.29 / 0.25 |
| PSCA DOP 7 + batched repair | 30.32 / 25.15 / 20.87 | -36.3 [-36.7, -36.0] / -32.6 [-33.0, -32.1] / -36.2 [-36.7, -35.8] | 1.00 / 1.00 / 1.00 | 324 / 248 / 186 | 204.6 / 158.1 / 121.5 | 1.14 / 0.90 / 0.61 |
| Tetris | 19.85 / 17.87 / 15.19 | -2.8 [-3.0, -2.6] / -5.1 [-5.7, -4.6] / -12.4 [-12.9, -11.8] | 1.00 / 1.00 / 1.00 | 63 / 60 / 58 | 43.8 / 39.8 / 36.3 | 1.42 / 1.36 / 1.31 |
| Tetris + batched repair | 19.85 / 17.87 / 15.18 | -2.8 [-3.0, -2.6] / -5.1 [-5.7, -4.6] / -12.4 [-12.9, -11.7] | 1.00 / 1.00 / 1.00 | 63 / 60 / 58 | 43.8 / 39.8 / 36.3 | 1.40 / 1.34 / 1.29 |

### Barredo 2016-like (300 µs, 80 m/s²)

**U model** (p = 0.5 / 0.55 / 0.6)

| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |
|---|---|---|---|---|---|---|
| AtomSort v5 | 40.98 / 36.42 / 29.83 | — / — / — | 1.00 / 1.00 / 1.00 | 442 / 362 / 279 | 673.6 / 561.2 / 433.9 | 4.93 / 4.31 / 3.14 |
| PSCA best (= psca-multi-dop20-repair) | 44.14 / 41.21 / 37.28 | -7.1 [-7.6, -6.7] / -11.6 [-12.2, -11.1] / -20.0 [-20.5, -19.4] | 1.00 / 1.00 / 1.00 | 527 / 466 / 398 | 810.1 / 704.6 / 589.0 | 1.50 / 1.29 / 1.13 |
| PSCA DOP 7 | 69.05 / 57.85 / 48.21 | -40.6 [-41.1, -40.2] / -37.0 [-37.6, -36.5] / -38.1 [-38.6, -37.6] | 1.00 / 1.00 / 1.00 | 1015 / 759 / 550 | 1354.3 / 1031.8 / 783.7 | 3.14 / 2.28 / 1.61 |
| PSCA best + batched repair (= psca-multi-dop20-repair) | 44.14 / 41.21 / 37.28 | -7.1 [-7.6, -6.7] / -11.6 [-12.2, -11.1] / -20.0 [-20.5, -19.4] | 1.00 / 1.00 / 1.00 | 527 / 466 / 398 | 810.1 / 704.6 / 589.0 | 1.50 / 1.29 / 1.13 |
| PSCA DOP 7 + batched repair | 69.05 / 57.85 / 48.21 | -40.6 [-41.1, -40.2] / -37.0 [-37.6, -36.5] / -38.1 [-38.6, -37.6] | 1.00 / 1.00 / 1.00 | 1015 / 759 / 550 | 1354.3 / 1031.8 / 783.7 | 3.16 / 2.25 / 1.58 |
| Tetris | 46.83 / 41.83 / 36.12 | -12.5 [-12.7, -12.3] / -12.9 [-13.3, -12.5] / -17.4 [-18.0, -16.7] | 1.00 / 1.00 / 1.00 | 554 / 453 / 364 | 828.9 / 671.2 / 538.3 | 5.18 / 4.32 / 3.40 |
| Tetris + batched repair | 46.83 / 41.83 / 36.12 | -12.5 [-12.7, -12.3] / -12.9 [-13.3, -12.5] / -17.4 [-18.0, -16.7] | 1.00 / 1.00 / 1.00 | 554 / 453 / 364 | 828.9 / 671.2 / 538.3 | 5.21 / 4.31 / 3.40 |

**P model** (p = 0.5 / 0.55 / 0.6)

| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |
|---|---|---|---|---|---|---|
| AtomSort v5 | 21.66 / 19.72 / 15.56 | — / — / — | 1.00 / 1.00 / 1.00 | 63 / 64 / 46 | 112.7 / 112.2 / 79.6 | 1.72 / 1.67 / 2.21 |
| PSCA best (= psca-multi) | 19.45 / 17.59 / 15.75 | +11.4 [+10.9, +11.8] / +12.1 [+11.5, +12.8] / -1.2 [-1.9, -0.5] | 1.00 / 1.00 / 1.00 | 48 / 43 / 39 | 90.4 / 80.7 / 71.1 | 0.28 / 0.29 / 0.25 |
| PSCA DOP 7 | 40.35 / 33.78 / 28.29 | -46.3 [-46.7, -46.0] / -41.6 [-42.0, -41.2] / -45.0 [-45.5, -44.6] | 1.00 / 1.00 / 1.00 | 324 / 248 / 186 | 498.8 / 386.6 / 300.1 | 1.12 / 0.89 / 0.61 |
| PSCA best + batched repair (= psca-multi-repair) | 19.45 / 17.59 / 15.75 | +11.4 [+10.9, +11.8] / +12.1 [+11.5, +12.8] / -1.2 [-1.9, -0.5] | 1.00 / 1.00 / 1.00 | 48 / 43 / 39 | 90.4 / 80.7 / 71.1 | 0.28 / 0.29 / 0.25 |
| PSCA DOP 7 + batched repair | 40.35 / 33.78 / 28.29 | -46.3 [-46.7, -46.0] / -41.6 [-42.0, -41.2] / -45.0 [-45.5, -44.6] | 1.00 / 1.00 / 1.00 | 324 / 248 / 186 | 498.8 / 386.6 / 300.1 | 1.14 / 0.90 / 0.61 |
| Tetris | 22.17 / 20.12 / 17.37 | -2.3 [-2.4, -2.1] / -2.0 [-2.5, -1.5] / -10.4 [-11.2, -9.6] | 1.00 / 1.00 / 1.00 | 63 / 60 / 58 | 110.6 / 98.9 / 88.5 | 1.42 / 1.36 / 1.31 |
| Tetris + batched repair | 22.17 / 20.12 / 17.37 | -2.3 [-2.4, -2.1] / -2.0 [-2.5, -1.5] / -10.4 [-11.2, -9.6] | 1.00 / 1.00 / 1.00 | 63 / 60 / 58 | 110.6 / 98.9 / 88.5 | 1.40 / 1.34 / 1.29 |

### PSCA paper hardware (extra preset: 60 µs ramps, 130 µm/ms constant speed, 4.49 µm, τ = 33 s)

**U model** (p = 0.5 / 0.55 / 0.6)

| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |
|---|---|---|---|---|---|---|
| AtomSort v5 | 20.85 / 17.80 / 14.86 | — / — / — | 1.00 / 1.00 / 1.00 | 496 / 384 / 279 | 183.0 / 129.2 / 81.8 | 7.31 / 4.78 / 3.14 |
| PSCA best (= psca-multi-dop20-repair) | 21.10 / 19.04 / 16.86 | -1.2 [-1.5, -0.8] / -6.5 [-6.9, -6.1] / -11.9 [-12.2, -11.5] | 1.00 / 1.00 / 1.00 | 527 / 466 / 398 | 150.8 / 129.6 / 106.5 | 1.50 / 1.29 / 1.13 |
| PSCA DOP 7 | 30.51 / 25.31 / 21.11 | -31.6 [-31.9, -31.4] / -29.7 [-30.0, -29.4] / -29.6 [-30.1, -29.1] | 1.00 / 1.00 / 1.00 | 1015 / 759 / 550 | 229.3 / 177.3 / 139.1 | 3.14 / 2.28 / 1.61 |
| PSCA best + batched repair (= psca-multi-dop20-repair) | 21.10 / 19.04 / 16.86 | -1.2 [-1.5, -0.8] / -6.5 [-6.9, -6.1] / -11.9 [-12.2, -11.5] | 1.00 / 1.00 / 1.00 | 527 / 466 / 398 | 150.8 / 129.6 / 106.5 | 1.50 / 1.29 / 1.13 |
| PSCA DOP 7 + batched repair | 30.51 / 25.31 / 21.11 | -31.6 [-31.9, -31.4] / -29.7 [-30.0, -29.4] / -29.6 [-30.1, -29.1] | 1.00 / 1.00 / 1.00 | 1015 / 759 / 550 | 229.3 / 177.3 / 139.1 | 3.16 / 2.25 / 1.58 |
| Tetris | 23.25 / 20.71 / 17.47 | -10.3 [-10.8, -9.8] / -14.1 [-14.6, -13.5] / -15.0 [-15.5, -14.4] | 1.00 / 1.00 / 1.00 | 554 / 453 / 364 | 152.4 / 122.8 / 98.1 | 5.18 / 4.32 / 3.40 |
| Tetris + batched repair | 23.25 / 20.70 / 17.47 | -10.3 [-10.8, -9.8] / -14.0 [-14.6, -13.5] / -15.0 [-15.5, -14.4] | 1.00 / 1.00 / 1.00 | 554 / 453 / 364 | 152.4 / 122.8 / 98.1 | 5.21 / 4.31 / 3.40 |

**P model** (p = 0.5 / 0.55 / 0.6)

| planner | charged loss (atoms) | Δ v5 vs this planner, % [95% CI] | target filled (noiseless) | moves | sort time (ms) | planning (ms, idle) |
|---|---|---|---|---|---|---|
| AtomSort v5 | 17.75 / 14.98 / 12.49 | — / — / — | 1.00 / 1.00 / 1.00 | 181 / 112 / 54 | 79.5 / 46.2 / 19.9 | 12.40 / 6.68 / 2.85 |
| PSCA best (= psca-multi) | 16.93 / 15.11 / 13.34 | +4.9 [+4.5, +5.2] / -0.8 [-1.2, -0.4] / -6.4 [-6.7, -6.0] | 1.00 / 1.00 / 1.00 | 48 / 43 / 39 | 19.8 / 17.4 / 15.0 | 0.28 / 0.29 / 0.25 |
| PSCA DOP 7 | 26.16 / 21.64 / 17.99 | -32.1 [-32.4, -31.9] / -30.8 [-31.1, -30.4] / -30.6 [-31.0, -30.1] | 1.00 / 1.00 / 1.00 | 324 / 248 / 186 | 92.0 / 72.2 / 57.9 | 1.12 / 0.89 / 0.61 |
| PSCA best + batched repair (= psca-multi-repair) | 16.93 / 15.11 / 13.34 | +4.9 [+4.5, +5.2] / -0.8 [-1.2, -0.4] / -6.4 [-6.7, -6.0] | 1.00 / 1.00 / 1.00 | 48 / 43 / 39 | 19.8 / 17.4 / 15.0 | 0.28 / 0.29 / 0.25 |
| PSCA DOP 7 + batched repair | 26.16 / 21.63 / 17.99 | -32.1 [-32.4, -31.9] / -30.8 [-31.1, -30.4] / -30.6 [-31.0, -30.1] | 1.00 / 1.00 / 1.00 | 324 / 248 / 186 | 92.0 / 72.2 / 57.9 | 1.14 / 0.90 / 0.61 |
| Tetris | 19.05 / 17.03 / 14.31 | -6.8 [-7.3, -6.3] / -12.0 [-12.6, -11.5] / -12.7 [-13.3, -12.2] | 1.00 / 1.00 / 1.00 | 63 / 60 / 58 | 23.0 / 19.8 / 17.2 | 1.42 / 1.36 / 1.31 |
| Tetris + batched repair | 19.05 / 17.03 / 14.31 | -6.8 [-7.3, -6.3] / -12.0 [-12.6, -11.5] / -12.7 [-13.3, -12.2] | 1.00 / 1.00 / 1.00 | 63 / 60 / 58 | 23.0 / 19.8 / 17.2 | 1.40 / 1.34 / 1.29 |

## 2. DOP sweep (mean charged loss in atoms, averaged over the three loadings; bold = best DOP)

| model | preset | reading | DOP 2 | DOP 4 | DOP 7 | DOP 10 | DOP 15 | DOP 20 | DOP ∞ |
|---|---|---|---|---|---|---|---|---|---|
| U | spec | calibrated | 23.87 | 23.03 | 22.81 | 22.78 | 22.77 | **22.77** | 22.77 |
| U | spec | multi | 17.87 | 17.12 | 16.92 | 16.89 | **16.89** | 16.89 | 16.89 |
| U | darmstadt | calibrated | 41.19 | 37.18 | 36.14 | 35.99 | 35.96 | **35.96** | 35.96 |
| U | darmstadt | multi | 30.03 | 26.56 | 25.66 | 25.52 | 25.49 | **25.49** | 25.49 |
| U | barredo | calibrated | 70.08 | 60.80 | 58.37 | 58.02 | 57.96 | **57.96** | 57.96 |
| U | barredo | multi | 51.66 | 43.42 | 41.27 | 40.94 | 40.88 | **40.87** | 40.88 |
| P | spec | calibrated | 22.94 | 21.41 | 20.71 | 20.45 | 20.22 | 20.19 | **20.00** |
| P | spec | multi | 17.24 | 16.01 | 15.46 | 15.26 | 15.05 | 15.02 | **14.81** |
| P | darmstadt | calibrated | 36.35 | 28.81 | 25.44 | 24.19 | 23.14 | 22.99 | **22.20** |
| P | darmstadt | multi | 26.94 | 21.18 | 18.62 | 17.69 | 16.77 | 16.65 | **15.73** |
| P | barredo | calibrated | 59.46 | 42.07 | 34.14 | 31.18 | 28.63 | 28.29 | **26.27** |
| P | barredo | multi | 44.61 | 30.92 | 24.76 | 22.51 | 20.24 | 19.93 | **17.59** |

## 3. Full timing sweep (192 profiles × 3 loadings per model)

Win = v5's charged loss is lower with the 95% CI entirely below 0.

| comparison (v5 vs …) | U win / tie / loss | P win / tie / loss | U Δ range | P Δ range |
|---|---|---|---|---|
| PSCA best (oracle per cell) | 560/4/12 | 226/20/330 | -20.5…+1.2% | -7.8…+13.2% |
| PSCA DOP 7 | 576/0/0 | 576/0/0 | -41.0…-27.8% | -49.1…-28.0% |
| PSCA DOP 7 + repair | 576/0/0 | 576/0/0 | -41.0…-27.8% | -49.1…-28.0% |
| PSCA DOP ∞ (calibrated) | 576/0/0 | 576/0/0 | -40.7…-27.7% | -34.4…-21.8% |
| PSCA-multi DOP ∞ | 560/4/12 | 226/20/330 | -20.5…+1.2% | -7.8…+13.2% |
| best of PSCA variants, Tetris, Tetris + repair (oracle per cell) | 560/4/12 | 226/20/330 | -17.9…+1.2% | -7.8…+13.2% |

Which PSCA variant is the oracle 'best' across the 576 sweep cells per model: U: psca-multi-dop20-repair 477, psca-multi-dop15 96, psca-multi-dop15-repair 3; P: psca-multi 576.

**Where PSCA is not beaten.** v5 loses to the oracle-best PSCA variant in 342 of 1152 sweep cells and ties in 24.

Losses by (model, loading, ramp, motion shape), count of the 24 (a_max × v_max) settings each: P p=0.5 ramp 15 µs bangbang: 18; P p=0.5 ramp 15 µs cjerk: 21; P p=0.5 ramp 60 µs bangbang: 21; P p=0.5 ramp 60 µs cjerk: 24; P p=0.5 ramp 175 µs bangbang: 24; P p=0.5 ramp 175 µs cjerk: 24; P p=0.5 ramp 300 µs bangbang: 24; P p=0.5 ramp 300 µs cjerk: 24; P p=0.55 ramp 15 µs bangbang: 12; P p=0.55 ramp 15 µs cjerk: 13; P p=0.55 ramp 60 µs bangbang: 13; P p=0.55 ramp 60 µs cjerk: 16; P p=0.55 ramp 175 µs bangbang: 24; P p=0.55 ramp 175 µs cjerk: 24; P p=0.55 ramp 300 µs bangbang: 24; P p=0.55 ramp 300 µs cjerk: 24; U p=0.5 ramp 15 µs bangbang: 4; U p=0.5 ramp 15 µs cjerk: 4; U p=0.5 ramp 60 µs bangbang: 4.
Largest PSCA advantage: v5 +13.2% [+12.4, +13.9] vs psca-multi (P, p = 0.55, r300_a80_vinf_cjerk).

Ties: P p=0.5 ramp 15 µs bangbang: 3; P p=0.5 ramp 60 µs bangbang: 3; P p=0.55 ramp 15 µs cjerk: 4; P p=0.55 ramp 60 µs bangbang: 4; P p=0.55 ramp 60 µs cjerk: 2; P p=0.6 ramp 300 µs cjerk: 4; U p=0.5 ramp 60 µs cjerk: 4.

![sweep heatmap](fig_psca_sweep_heatmap.png)

## 4. Scaling to ≈ 8600 atoms (M3 held-out scaling set, 30 arrays per cell)

Rows: p = 0.55 at every size plus all loadings at N = 46 and 120; the full grid is in `psca_scaling_grid.csv`.

| timing | model | p | N (atoms) | Δ v5 vs PSCA best [CI] (variant) | Δ v5 vs PSCA DOP 7 | Δ v5 vs best Tetris | PSCA filled (noiseless) |
|---|---|---|---|---|---|---|---|
| spec | P | 0.55 | 32 (562) | -8.8 [-9.9, -7.7] (psca-multi-dop20-repair) | -28.7 | -15.8 | 1.00 |
| spec | P | 0.5 | 46 (1060) | -0.6 [-1.5, +0.2] (psca-multi) | -33.9 | -10.9 | 1.00 |
| spec | P | 0.55 | 46 (1161) | -2.7 [-3.7, -1.7] (psca-multi) | -31.2 | -15.6 | 1.00 |
| spec | P | 0.6 | 46 (1268) | -7.8 [-8.9, -6.7] (psca-multi-repair) | -28.9 | -13.8 | 1.00 |
| spec | P | 0.55 | 70 (2696) | +2.3 [+1.5, +3.1] (psca-multi-repair) | -33.9 | -11.0 | 1.00 |
| spec | P | 0.55 | 100 (5497) | +13.7 [+12.8, +14.5] (psca-multi) | -37.1 | -1.8 | 1.00 |
| spec | P | 0.5 | 120 (7207) | +11.4 [+10.8, +12.0] (psca-multi) | -52.1 | -0.7 | 1.00 |
| spec | P | 0.55 | 120 (7915) | +12.9 [+11.9, +14.1] (psca-multi-repair) | -43.9 | -1.2 | 1.00 |
| spec | P | 0.6 | 120 (8630) | -0.7 [-1.6, +0.2] (psca-multi) | -42.1 | -8.8 | 1.00 |
| spec | U | 0.55 | 32 (562) | -10.2 [-11.2, -9.2] (psca-multi-dop20) | -28.5 | -16.1 | 1.00 |
| spec | U | 0.5 | 46 (1060) | -5.5 [-6.4, -4.7] (psca-multi-dop20) | -35.2 | -14.3 | 1.00 |
| spec | U | 0.55 | 46 (1161) | -6.9 [-7.8, -6.0] (psca-multi-dop20) | -31.7 | -17.6 | 1.00 |
| spec | U | 0.6 | 46 (1268) | -11.1 [-12.1, -10.2] (psca-multi-dop20-repair) | -28.7 | -15.2 | 1.00 |
| spec | U | 0.55 | 70 (2696) | -5.9 [-6.6, -5.3] (psca-multi-dop20-repair) | -33.5 | -16.3 | 1.00 |
| spec | U | 0.55 | 100 (5497) | -1.2 [-1.8, -0.6] (psca-multi-dop20-repair) | -34.6 | -22.0 | 1.00 |
| spec | U | 0.5 | 120 (7207) | +7.0 [+6.3, +7.6] (psca-multi-dop20-repair) | -43.6 | -33.1 | 1.00 |
| spec | U | 0.55 | 120 (7915) | +1.5 [+0.8, +2.3] (psca-multi-dop20) | -35.7 | -33.8 | 1.00 |
| spec | U | 0.6 | 120 (8630) | -12.2 [-12.8, -11.5] (psca-multi) | -32.6 | -31.7 | 1.00 |
| psca_atlas | P | 0.55 | 32 (562) | -6.8 [-7.9, -5.7] (psca-multi-dop20-repair) | -28.9 | -14.1 | 1.00 |
| psca_atlas | P | 0.5 | 46 (1060) | +6.2 [+5.2, +7.3] (psca-multi) | -32.9 | -4.9 | 1.00 |
| psca_atlas | P | 0.55 | 46 (1161) | +1.7 [+0.4, +2.9] (psca-multi) | -31.8 | -11.8 | 1.00 |
| psca_atlas | P | 0.6 | 46 (1268) | -6.1 [-7.3, -4.8] (psca-multi-repair) | -31.5 | -12.5 | 1.00 |
| psca_atlas | P | 0.55 | 70 (2696) | +11.5 [+10.3, +12.7] (psca-multi-repair) | -36.1 | -2.9 | 1.00 |
| psca_atlas | P | 0.55 | 100 (5497) | +15.8 [+13.2, +18.9] (psca-multi) | -48.6 | +0.5 | 1.00 |
| psca_atlas | P | 0.5 | 120 (7207) | +11.3 [+10.8, +11.9] (psca-multi) | -62.8 | -0.5 | 1.00 |
| psca_atlas | P | 0.55 | 120 (7915) | +13.6 [+11.5, +17.1] (psca-multi-repair) | -57.2 | +0.0 | 1.00 |
| psca_atlas | P | 0.6 | 120 (8630) | +1.4 [-0.2, +3.3] (psca-multi) | -56.8 | -6.7 | 1.00 |
| psca_atlas | U | 0.55 | 32 (562) | -11.0 [-12.0, -10.1] (psca-multi-dop20) | -29.5 | -16.0 | 1.00 |
| psca_atlas | U | 0.5 | 46 (1060) | -1.7 [-2.7, -0.7] (psca-multi-dop20) | -33.4 | -9.6 | 1.00 |
| psca_atlas | U | 0.55 | 46 (1161) | -5.7 [-6.9, -4.5] (psca-multi-dop20) | -31.5 | -14.7 | 1.00 |
| psca_atlas | U | 0.6 | 46 (1268) | -13.1 [-14.1, -12.0] (psca-multi-dop20-repair) | -30.9 | -15.5 | 1.00 |
| psca_atlas | U | 0.55 | 70 (2696) | -4.2 [-5.1, -3.3] (psca-multi-dop20-repair) | -32.5 | -10.8 | 1.00 |
| psca_atlas | U | 0.55 | 100 (5497) | -5.5 [-6.7, -4.3] (psca-multi-dop20-repair) | -36.3 | -17.1 | 1.00 |
| psca_atlas | U | 0.5 | 120 (7207) | -3.0 [-3.7, -2.3] (psca-multi-dop20-repair) | -45.6 | -26.7 | 1.00 |
| psca_atlas | U | 0.55 | 120 (7915) | -6.8 [-7.9, -5.6] (psca-multi-dop20) | -38.4 | -26.3 | 1.00 |
| psca_atlas | U | 0.6 | 120 (8630) | -14.9 [-15.8, -14.0] (psca-multi) | -34.6 | -24.0 | 1.00 |
| darmstadt | P | 0.55 | 32 (562) | -2.9 [-4.8, -0.9] (psca-multi-dop20-repair) | -29.4 | -11.0 | 1.00 |
| darmstadt | P | 0.5 | 46 (1060) | +9.3 [+8.3, +10.3] (psca-multi) | -37.2 | -2.6 | 1.00 |
| darmstadt | P | 0.55 | 46 (1161) | +10.5 [+8.9, +12.2] (psca-multi) | -32.4 | -4.7 | 1.00 |
| darmstadt | P | 0.6 | 46 (1268) | -4.5 [-5.9, -2.9] (psca-multi-repair) | -36.1 | -12.1 | 1.00 |
| darmstadt | P | 0.55 | 70 (2696) | +14.0 [+12.8, +15.3] (psca-multi-repair) | -44.7 | -1.9 | 1.00 |
| darmstadt | P | 0.55 | 100 (5497) | +18.1 [+15.2, +21.8] (psca-multi) | -58.7 | +0.8 | 1.00 |
| darmstadt | P | 0.5 | 120 (7207) | +13.1 [+12.5, +13.6] (psca-multi) | -72.0 | -0.6 | 1.00 |
| darmstadt | P | 0.55 | 120 (7915) | +16.0 [+13.8, +19.7] (psca-multi-repair) | -66.8 | +0.1 | 1.00 |
| darmstadt | P | 0.6 | 120 (8630) | +2.6 [+0.8, +4.6] (psca-multi) | -64.8 | -8.1 | 1.00 |
| darmstadt | U | 0.55 | 32 (562) | -12.9 [-13.8, -11.9] (psca-multi-dop20) | -32.0 | -16.3 | 1.00 |
| darmstadt | U | 0.5 | 46 (1060) | -2.5 [-3.7, -1.5] (psca-multi-dop20) | -37.4 | -9.3 | 1.00 |
| darmstadt | U | 0.55 | 46 (1161) | -7.9 [-9.4, -6.2] (psca-multi-dop20) | -35.7 | -14.6 | 1.00 |
| darmstadt | U | 0.6 | 46 (1268) | -17.0 [-18.1, -15.8] (psca-multi-dop20-repair) | -35.2 | -17.1 | 1.00 |
| darmstadt | U | 0.55 | 70 (2696) | -9.0 [-10.5, -7.4] (psca-multi-dop20-repair) | -40.5 | -12.6 | 1.00 |
| darmstadt | U | 0.55 | 100 (5497) | -10.2 [-11.3, -9.3] (psca-multi-dop20-repair) | -46.8 | -17.5 | 1.00 |
| darmstadt | U | 0.5 | 120 (7207) | -4.1 [-4.8, -3.4] (psca-multi-dop20-repair) | -56.6 | -24.5 | 1.00 |
| darmstadt | U | 0.55 | 120 (7915) | -10.6 [-11.7, -9.7] (psca-multi-dop20) | -49.9 | -24.3 | 1.00 |
| darmstadt | U | 0.6 | 120 (8630) | -20.6 [-21.4, -19.8] (psca-multi) | -42.5 | -23.6 | 1.00 |
| barredo | P | 0.55 | 32 (562) | +4.0 [+2.2, +5.8] (psca-multi-dop20-repair) | -31.8 | -5.2 | 1.00 |
| barredo | P | 0.5 | 46 (1060) | +10.6 [+9.6, +11.5] (psca-multi) | -47.0 | -2.2 | 1.00 |
| barredo | P | 0.55 | 46 (1161) | +13.9 [+12.4, +15.6] (psca-multi) | -41.9 | -2.3 | 1.00 |
| barredo | P | 0.6 | 46 (1268) | -0.0 [-2.3, +2.3] (psca-multi-repair) | -44.3 | -9.1 | 1.00 |
| barredo | P | 0.55 | 70 (2696) | +18.6 [+15.9, +21.7] (psca-multi-repair) | -57.2 | +1.6 | 1.00 |
| barredo | P | 0.55 | 100 (5497) | +23.2 [+16.5, +31.2] (psca-multi) | -70.7 | +4.6 | 1.00 |
| barredo | P | 0.5 | 120 (7207) | +14.8 [+14.3, +15.4] (psca-multi) | -80.8 | -0.3 | 1.00 |
| barredo | P | 0.55 | 120 (7915) | +19.1 [+15.2, +26.3] (psca-multi-repair) | -77.3 | +2.2 | 1.00 |
| barredo | P | 0.6 | 120 (8630) | +6.6 [+3.5, +10.1] (psca-multi) | -76.1 | -5.4 | 1.00 |
| barredo | U | 0.55 | 32 (562) | -13.1 [-14.7, -11.4] (psca-multi-dop20) | -32.7 | -13.9 | 1.00 |
| barredo | U | 0.5 | 46 (1060) | -8.3 [-9.6, -7.2] (psca-multi-dop20) | -41.6 | -12.4 | 1.00 |
| barredo | U | 0.55 | 46 (1161) | -9.0 [-10.3, -7.7] (psca-multi-dop20) | -36.8 | -12.2 | 1.00 |
| barredo | U | 0.6 | 46 (1268) | -20.1 [-21.5, -18.7] (psca-multi-dop20-repair) | -38.1 | -17.5 | 1.00 |
| barredo | U | 0.55 | 70 (2696) | -13.6 [-15.4, -11.9] (psca-multi-dop20-repair) | -42.5 | -13.2 | 1.00 |
| barredo | U | 0.55 | 100 (5497) | -14.4 [-15.7, -13.0] (psca-multi-dop20-repair) | -46.4 | -15.6 | 1.00 |
| barredo | U | 0.5 | 120 (7207) | -8.2 [-8.9, -7.4] (psca-multi-dop20-repair) | -52.8 | -19.1 | 1.00 |
| barredo | U | 0.55 | 120 (7915) | -14.4 [-15.5, -13.2] (psca-multi-dop20) | -47.8 | -19.0 | 1.00 |
| barredo | U | 0.6 | 120 (8630) | -21.1 [-21.9, -20.3] (psca-multi) | -40.9 | -18.4 | 1.00 |

Over all 120 scaling cells (4 timings × 2 models × 5 sizes × 3 loadings): v5 vs oracle-best PSCA win/tie/loss U 55/1/4, P 17/8/35. At N = 120 (≈ 7917 atoms) Δ ranges -21.1…+19.1%.

Cells where PSCA wins: spec P N=70 p=0.5 (+11.6%, psca-multi-repair); spec P N=70 p=0.55 (+2.3%, psca-multi-repair); spec P N=100 p=0.5 (+11.4%, psca-multi); spec P N=100 p=0.55 (+13.7%, psca-multi); spec P N=120 p=0.5 (+11.4%, psca-multi); spec P N=120 p=0.55 (+12.9%, psca-multi-repair); spec U N=70 p=0.5 (+0.9%, psca-multi-dop20); spec U N=100 p=0.5 (+10.1%, psca-multi-dop20); spec U N=120 p=0.5 (+7.0%, psca-multi-dop20-repair); spec U N=120 p=0.55 (+1.5%, psca-multi-dop20); psca_atlas P N=46 p=0.5 (+6.2%, psca-multi); psca_atlas P N=46 p=0.55 (+1.7%, psca-multi); psca_atlas P N=70 p=0.5 (+11.3%, psca-multi-repair); psca_atlas P N=70 p=0.55 (+11.5%, psca-multi-repair); psca_atlas P N=100 p=0.5 (+11.4%, psca-multi); psca_atlas P N=100 p=0.55 (+15.8%, psca-multi); psca_atlas P N=120 p=0.5 (+11.3%, psca-multi); psca_atlas P N=120 p=0.55 (+13.6%, psca-multi-repair); darmstadt P N=32 p=0.5 (+2.5%, psca-multi-dop20); darmstadt P N=46 p=0.5 (+9.3%, psca-multi); darmstadt P N=46 p=0.55 (+10.5%, psca-multi); darmstadt P N=70 p=0.5 (+12.3%, psca-multi-repair); darmstadt P N=70 p=0.55 (+14.0%, psca-multi-repair); darmstadt P N=100 p=0.5 (+12.9%, psca-multi); darmstadt P N=100 p=0.55 (+18.1%, psca-multi); darmstadt P N=120 p=0.5 (+13.1%, psca-multi); darmstadt P N=120 p=0.55 (+16.0%, psca-multi-repair); darmstadt P N=120 p=0.6 (+2.6%, psca-multi); barredo P N=32 p=0.5 (+8.4%, psca-multi-dop20); barredo P N=32 p=0.55 (+4.0%, psca-multi-dop20-repair); barredo P N=46 p=0.5 (+10.6%, psca-multi); barredo P N=46 p=0.55 (+13.9%, psca-multi); barredo P N=70 p=0.5 (+13.8%, psca-multi-repair); barredo P N=70 p=0.55 (+18.6%, psca-multi-repair); barredo P N=100 p=0.5 (+14.5%, psca-multi); barredo P N=100 p=0.55 (+23.2%, psca-multi); barredo P N=120 p=0.5 (+14.8%, psca-multi); barredo P N=120 p=0.55 (+19.1%, psca-multi-repair); barredo P N=120 p=0.6 (+6.6%, psca-multi).

![scaling](fig_psca_scaling.png)

## 5. Closed loop (imaging errors 0.1 %, up to 3 rounds; first 20 held-out arrays per cell × 10 MC repetitions)

PSCA's multi-cycle correction = this loop (re-image, re-plan on the remaining defects). Common random numbers: the v5 and Tetris rows are bit-identical to `results/m3/closedloop_check.csv`. Fill success = fraction of runs ending defect-free. CIs over (array, repetition) pairs.

| model | p | timing | v5 vs PSCA best: Δ total charged loss [CI] (variant) | v5 vs PSCA DOP 7 | fill success v5 / PSCA best / PSCA DOP 7 / best Tetris | success diff v5 − PSCA best [CI] |
|---|---|---|---|---|---|---|
| P | 0.5 | barredo | +8.9 [+4.6, +13.0] (psca-multi) | -42.7 [-44.7, -40.9] | 0.09 / 0.09 / 0.01 / 0.10 | +0.00 [-0.06, +0.05] |
| P | 0.5 | darmstadt | -0.2 [-4.2, +3.9] (psca-multi) | -35.9 [-38.4, -33.5] | 0.15 / 0.07 / 0.06 / 0.12 | +0.07 [+0.02, +0.14] |
| P | 0.5 | spec | -10.7 [-14.7, -6.4] (psca-multi) | -33.4 [-36.2, -30.6] | 0.17 / 0.05 / 0.09 / 0.12 | +0.12 [+0.06, +0.17] |
| P | 0.55 | barredo | +7.4 [+3.0, +12.0] (psca-multi) | -38.5 [-40.9, -35.9] | 0.09 / 0.09 / 0.03 / 0.12 | +0.01 [-0.05, +0.06] |
| P | 0.55 | darmstadt | -2.8 [-6.5, +1.5] (psca-multi) | -32.1 [-34.6, -29.4] | 0.18 / 0.07 / 0.08 / 0.19 | +0.12 [+0.05, +0.18] |
| P | 0.55 | spec | -14.3 [-17.9, -10.4] (psca-multi) | -30.5 [-33.4, -27.5] | 0.17 / 0.10 / 0.10 / 0.17 | +0.07 [+0.01, +0.14] |
| P | 0.6 | barredo | -2.5 [-6.6, +1.7] (psca-multi) | -42.2 [-44.4, -40.1] | 0.08 / 0.10 / 0.03 / 0.18 | -0.02 [-0.07, +0.04] |
| P | 0.6 | darmstadt | -9.5 [-13.2, -5.6] (psca-multi) | -38.4 [-40.9, -35.9] | 0.18 / 0.17 / 0.09 / 0.17 | +0.01 [-0.06, +0.08] |
| P | 0.6 | spec | -12.2 [-16.5, -7.8] (psca-multi) | -28.8 [-32.2, -25.3] | 0.26 / 0.12 / 0.10 / 0.18 | +0.14 [+0.06, +0.21] |
| U | 0.5 | barredo | -5.4 [-8.1, -2.7] (psca-multi-repair) | -41.3 [-42.8, -39.7] | 0.03 / 0.04 / 0.00 / 0.02 | -0.01 [-0.04, +0.03] |
| U | 0.5 | darmstadt | -7.1 [-10.3, -3.8] (psca-multi-repair) | -38.1 [-39.9, -36.2] | 0.12 / 0.04 / 0.04 / 0.07 | +0.09 [+0.03, +0.14] |
| U | 0.5 | spec | -10.6 [-13.8, -7.2] (psca-multi-repair) | -35.6 [-38.3, -33.0] | 0.26 / 0.09 / 0.07 / 0.18 | +0.17 [+0.10, +0.24] |
| U | 0.55 | barredo | -10.8 [-13.7, -8.1] (psca-multi) | -36.9 [-38.6, -35.2] | 0.05 / 0.01 / 0.01 / 0.04 | +0.04 [+0.00, +0.07] |
| U | 0.55 | darmstadt | -10.4 [-13.5, -7.2] (psca-multi) | -34.9 [-37.0, -32.8] | 0.14 / 0.08 / 0.04 / 0.10 | +0.07 [+0.01, +0.12] |
| U | 0.55 | spec | -16.2 [-19.9, -12.4] (psca-multi) | -30.1 [-32.9, -27.4] | 0.23 / 0.12 / 0.10 / 0.16 | +0.11 [+0.04, +0.18] |
| U | 0.6 | barredo | -19.0 [-21.4, -16.6] (psca-multi-repair) | -41.1 [-42.9, -39.4] | 0.07 / 0.04 / 0.01 / 0.07 | +0.03 [-0.02, +0.07] |
| U | 0.6 | darmstadt | -22.3 [-25.2, -19.5] (psca-multi-repair) | -37.1 [-39.2, -35.1] | 0.18 / 0.10 / 0.04 / 0.17 | +0.09 [+0.03, +0.16] |
| U | 0.6 | spec | -13.0 [-16.8, -8.8] (psca-multi-repair) | -30.9 [-33.4, -28.1] | 0.23 / 0.18 / 0.07 / 0.23 | +0.04 [-0.04, +0.12] |

Win / tie / loss of v5 vs the best PSCA variant per timing (6 cells each): spec 6/0/0; darmstadt 4/2/0; barredo 3/1/2.

## 6. Non-rectangular targets (N = 46, p = 0.55, 30 new arrays per shape, seeds 320000+)

Mean charged loss (atoms). "err" = the planner raised an error on that many arrays; "not implemented" = our implementations of Tetris (and lr1) handle only rectangular targets. This is a limitation of our two-phase code, not of the Tetris algorithm, which is not restricted to rectangles, so no Tetris result exists for these shapes; "unfilled" = noiseless plan leaves holes. `v5core` = v5 without its S1 selector (T2 + S2 core only).

| timing | model | target | v5 | v5core | psca | psca-dop7 | psca-multi | psca-repair | psca-multi-repair | tetris | tetris-repair | hungarian |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| spec | U | square28 | 15.7 | 15.6 | 22.8 | 22.9 | 16.9 | 22.8 | 16.9 | 18.9 | 18.9 | 29.5 |
| spec | U | rect20x40 | 12.1 | 12.1 | 24.9 | 24.9 | 13.1 | 24.9 | 13.1 | 21.7 | 21.7 | 27.6 |
| spec | U | zones2 | 13.2 | 13.2 | 20.6 | 20.7 | 14.5 | 20.6 | 14.5 | not implemented | not implemented | 21.8 |
| spec | U | ring | 10.3 | 10.3 | 32.3 | 32.4 | 17.5 | 32.3 | 17.5 | not implemented | not implemented | 16.6 |
| spec | U | checker | 5.0 | 5.0 | 22.9 | 22.9 | 5.4 | 22.9 | 5.4 | not implemented | not implemented | 5.0 |
| spec | P | square28 | 14.3 | 14.3 | 20.1 | 20.8 | 14.8 | 20.1 | 14.8 | 16.9 | 16.9 | 29.5 |
| spec | P | rect20x40 | 10.9 | 10.9 | 21.2 | 22.0 | 11.4 | 21.2 | 11.4 | 18.8 | 18.8 | 27.7 |
| spec | P | zones2 | 13.2 | 13.2 | 17.8 | 18.6 | 12.7 | 17.8 | 12.7 | not implemented | not implemented | 21.8 |
| spec | P | ring | 10.3 | 10.3 | 28.3 | 29.3 | 15.5 | 28.3 | 15.5 | not implemented | not implemented | 16.5 |
| spec | P | checker | 5.0 | 5.0 | 19.2 | 20.0 | 4.8 | 19.2 | 4.8 | not implemented | not implemented | 5.0 |
| darmstadt | U | square28 | 23.7 | 23.3 | 36.1 | 36.3 | 25.5 | 36.1 | 25.5 | 27.3 | 27.3 | 56.5 |
| darmstadt | U | rect20x40 | 21.0 | 17.3 | 40.6 | 40.6 | 20.2 | 40.6 | 20.2 | 34.1 | 34.1 | 52.9 |
| darmstadt | U | zones2 | 25.7 | 25.7 | 32.9 | 33.0 | 22.3 | 32.9 | 22.3 | not implemented | not implemented | 42.0 |
| darmstadt | U | ring | 20.1 | 20.1 | 51.0 | 51.4 | 26.6 | 51.0 | 26.6 | not implemented | not implemented | 31.9 |
| darmstadt | U | checker | 10.4 | 10.4 | 39.0 | 39.0 | 9.0 | 39.0 | 9.0 | not implemented | not implemented | 9.9 |
| darmstadt | P | square28 | 17.2 | 16.7 | 22.3 | 25.6 | 15.7 | 22.3 | 15.7 | 18.1 | 18.1 | 56.4 |
| darmstadt | P | rect20x40 | 18.0 | 11.8 | 23.0 | 26.8 | 12.3 | 23.0 | 12.3 | 20.2 | 20.2 | 53.0 |
| darmstadt | P | zones2 | 22.1 | 22.1 | 19.3 | 22.9 | 13.6 | 19.3 | 13.6 | not implemented | not implemented | 42.0 |
| darmstadt | P | ring | 17.1 | 17.1 | 31.6 | 36.3 | 16.7 | 31.6 | 16.7 | not implemented | not implemented | 31.8 |
| darmstadt | P | checker | 6.9 | 6.9 | 20.9 | 24.6 | 5.4 | 20.9 | 5.4 | not implemented | not implemented | 9.9 |
| barredo | U | square28 | 37.1 | 37.9 | 58.1 | 58.5 | 41.0 | 58.1 | 41.0 | 42.2 | 42.2 | 95.8 |
| barredo | U | rect20x40 | 42.6 | 26.9 | 68.0 | 68.1 | 33.2 | 68.0 | 33.2 | 55.1 | 55.1 | 90.0 |
| barredo | U | zones2 | 47.6 | 47.6 | 53.9 | 54.1 | 35.8 | 53.9 | 35.8 | not implemented | not implemented | 71.6 |
| barredo | U | ring | 37.3 | 37.3 | 82.3 | 83.3 | 41.9 | 82.3 | 41.9 | not implemented | not implemented | 54.5 |
| barredo | U | checker | 18.1 | 18.1 | 65.9 | 66.0 | 14.6 | 65.9 | 14.6 | not implemented | not implemented | 16.8 |
| barredo | P | square28 | 20.1 | 21.3 | 26.4 | 34.3 | 17.6 | 26.4 | 17.6 | 20.3 | 20.3 | 95.7 |
| barredo | P | rect20x40 | 20.6 | 13.7 | 26.6 | 36.1 | 14.2 | 26.6 | 14.2 | 23.1 | 23.1 | 90.1 |
| barredo | P | zones2 | 35.8 | 35.8 | 22.1 | 31.0 | 15.5 | 22.1 | 15.5 | not implemented | not implemented | 71.5 |
| barredo | P | ring | 28.0 | 28.0 | 37.5 | 49.0 | 18.9 | 37.5 | 18.9 | not implemented | not implemented | 54.4 |
| barredo | P | checker | 10.2 | 10.2 | 24.1 | 33.0 | 6.5 | 24.1 | 6.5 | not implemented | not implemented | 16.8 |

Errors: PSCA 0, v5 0 of 900 (array, timing) cases. v5's selector now uses its core planner whenever the target is not a full rectangle (our lr1 and Tetris implementations handle only rectangles); before that fix (commit 0f0d53d) v5 raised an error in those cases. `v5core` = v5 without the selector, for comparison.

