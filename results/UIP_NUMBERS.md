# UIP NUMBERS — the verified numbers you may quote (AtomSort v5.0)

Rules: quote a number **only with its condition**. All are from simulation (no hardware). "Charged loss" = expected
atoms lost while executing the plan + atoms lost to vacuum decay (τ = 30 s) while the planner computes (idle laptop
CPU, Intel i7-13620H). "Best reference" = the best of 17 reference planners per cell; it is always Tetris or Tetris +
repair. All comparisons are paired over identical random arrays; [ ] = 95% bootstrap CI.

## 1. Headline (hardware-dependent) — new held-out set, ~1000–1300 atoms

Condition: N = 46 grid (2116 sites), 28 × 28 target, loading p = 0.5 / 0.55 / 0.6, 200 arrays per cell, seeds
300000–300199 (never used for tuning). Source: `results/m3/M3_FIXES_HELDOUT.md`, `results/m3/heldout_grid.csv`.

| # | quotable statement | condition |
|---|---|---|
| H1 | "**11–17% lower charged loss** than the best of 17 reference planners on fast hardware" | spec timing (15 µs ramps, 6400 m/s²); U model −15.0 / −16.9 / −15.0%, P model −11.4 / −15.0 / −13.8% (every CI within ±0.9 points) |
| H2 | "**9–18% lower** in the shared-displacement (U) model on every experiment-derived timing" | U model, settings PSCA/ATLAS, Darmstadt, Darmstadt const-jerk, Caltech, Barredo: −9.1 … −18.3% (smallest −9.1% at Darmstadt const-jerk, p = 0.5) |
| H3 | "in the per-tone (P) model on slow hardware, **2–5% lower at loading 0.5–0.55 and 10–12% at 0.6** (analytic); in a closed-loop simulation on the slowest timing this becomes a **tie with Tetris**" | P model, Darmstadt / Darmstadt-cj / Caltech / Barredo (175–400 µs ramps): p ≤ 0.55 −2.0 … −5.1%; p = 0.6 −10.4 … −12.4%. Closed loop (C2 below): Barredo P = tie at every loading |
| H4 | "**lower charged loss than the best reference in all 1152 tested hardware-timing combinations**" | 192 timing profiles × 3 loading values × 2 move models, CI entirely below zero in every one; Δ range U −6.1 … −17.9%, P −1.1 … −16.1% |
| H5 | "the frozen v4 planner lost in 211 of 576 P-model combinations (up to +55%); v5 loses in none" | same grid, same held-out set |

**Do NOT say** "11–17% lower on real hardware" or "11–17%" without the timing condition. Do not merge U and P
ranges into one number.

## 2. Speed

| # | statement | condition / source |
|---|---|---|
| T1 | "plans in **1.3–7 ms** for ~1000 atoms on a laptop CPU (worst case ≈ 10 ms); the selector costs 12 µs" | core planner, median per cell, idle machine, `results/m1/idle_timing_summary.csv`, `results/m3/idle_timing_heldout.csv` |
| T2 | "planning is 1–13% of the plan+sort cycle" | 7–13% at spec timing, 2–3% Darmstadt, ≈1% Barredo (v4 core planner, M1) |

## 3. Larger arrays — new held-out size set

Condition: N = 32, 46, 70, 100, 120 (512–8630 atoms), target side 0.6 N, p = 0.5 / 0.55 / 0.6, 30 arrays per cell,
timings spec / PSCA / Darmstadt / Barredo. Reference = best of Tetris and Tetris + repair (the slower references are
not run at these sizes). Source: `results/m3/SCALING.md`.

| # | statement | condition |
|---|---|---|
| S1 | "up to ~8600 atoms, v5 never loses to Tetris: 113 wins, 7 ties, 0 losses in 120 comparisons" | as above |
| S2 | "the frozen v4 planner lost in 29 of these 120 comparisons" | as above |
| S3 | "in the P model at loading 0.5 and ≥2400 atoms the margin is small (0.3–1.9%)" | **say this whenever S1 is quoted for big P-model arrays** |

## 4. Closed-loop Monte Carlo check (imaging 0.1% error, ≤3 repair rounds)

Condition: first 20 held-out arrays per cell × 10 MC repetitions, spec / Darmstadt / Barredo timing.
Source: `results/m3/closedloop_check.md` (section C).

| # | statement | condition |
|---|---|---|
| C1 | "a Monte Carlo simulation reproduces the analytic loss (within 2.5 standard errors in all 90 groups)" | perfect imaging, first round |
| C2 | "in closed loop, AtomSort loses significantly fewer atoms in 15 of 18 settings (5–19%); on the slowest P-model timing it ties Tetris" | 0.1% read error; Barredo P: +0.7 / −0.3 / −3.4% (CIs include 0) |
| C3 | do **not** claim higher fill success | success differences are not significant except Barredo P p = 0.6, where v5 is **worse** (0.08 vs 0.18) |

## 5. Robustness (M2) and SLM model (M4)

| # | statement | condition / source |
|---|---|---|
| R1 | "in the shared-displacement model AtomSort wins in all 144 one-at-a-time physics settings; in the per-tone model in 122 of 144" | hand-off, transport, vacuum lifetime varied over literature ranges × 4 timings × loading 0.5–0.7; `results/m2/robustness_oat.md` |
| R2 | "the advantage needs hand-offs to cost more than transport: with 0.999 survival per moved atom it loses to Tetris in many settings" | `results/m2/robustness_grid2.md` (50 of 55 grid losses at 0.999) |
| R3 | "with 1–3% imaging error AtomSort still loses 6–18% fewer atoms, but no planner then reaches a defect-free array without a tracker" | `results/m2/imaging.md` |
| L1 | "in a simple model, holographic (SLM) assembly beats AOD planning, including AtomSort, at every size we tested" | `results/m4/SLM_COMPARISON.md`; **say this if asked about SLMs; never claim the opposite** |
| X1 | "the slower reference planners (atommovr, parallel Hungarian) never come close" | `results/m3/slow_refs_check.md`: 0 of 18 cells |

## 6. Claims in the pitch deck / abstract that must change

| old claim (v4) | problem | suggested new wording |
|---|---|---|
| "11–17% lower charged loss than the best of 17 planners" | true only for the spec's 15-µs ramps; with realistic ramps the frozen v4 **lost** by up to 42% in the P model | "11–17% lower charged loss on fast hardware; 9–18% (U model) and 2–13% (P model) with experiment-derived timings, ~1000 atoms, simulation" |
| "lower loss" without a timing condition | the result is hardware-dependent | always add "(simulation, fast-hardware timing)" or show the timing table |
| v4 headline numbers (14.2–17.2% U, 10.7–14.7% P) | old held-out set, planning measured under load | v5 numbers on the new held-out set: U 15.0–16.9%, P 11.4–15.0% (spec timing) |
| "scales poorly above 2500 atoms" (v4 limitation) | fixed in v5 | "never loses to Tetris up to 8600 atoms (margins small for large sparse arrays)" |
| any implication that AOD planning beats SLM assembly | contradicted by M4 model | "for AOD-based machines" |
| "fill success" improvements | not significant | do not claim |
| "~1000 atoms" | correct | keep; new held-out set has 995–1328 atoms |

## 7. Honest limits you must be able to state

- Simulation only, literature-based loss and time models; no heating build-up model.
- The selector is > 2% worse than the best of its three options (chosen in hindsight) in 7–8% of timing combinations
  (max 6.3%).
- Fill success is not significantly different from the best reference at 200 trials (old v4 result).
- U-model gains at 6000–8600 atoms partly reflect our Tetris implementation's planning time (92–702 ms).
