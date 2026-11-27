# Milestone 1 — time-model sensitivity: summary (2026-11-27)

**Bottom line:** the 11–17% gain holds in the U model on every timing setting tested. It is reduced at low fill on slow hardware (−4% to −11% at p = 0.5).
In the P model **it shrinks and then reverses**: v4-rt loses to Tetris by up to +42% at p = 0.5 once pick/drop ramps are ≥ 175 µs or
a_max ≲ 1600 m/s². This contradicts the headline for P-model hardware with realistic ramps (ground rule 6). v4 code is unchanged; this is v4-rt as frozen.

## Setup
- **Instances:** the 1200 old held-out instances (N = 46, 28×28 target, p ∈ {0.5, 0.55, 0.6}, U and P, 200 seeds per cell). Evaluation only; nothing was tuned.
- **Plans:** made once per (planner, planner config), then evaluated exactly under every profile (`atomsort/v5/timemodel.py`, IDEA T1).
  - Regression check: at spec, all 7200 (instance, planner) pairs shared with the v4 headline match its plain expected loss to 4×10⁻¹³ atoms, and all 11 280 slow-reference pairs match to 8×10⁻¹³.
- **Grid:** 192 profiles = ramp {15, 60, 175, 300} µs × a_max {80, 200, 500, 1600, 6400, 15000} m/s² × v_max {none, 1.0, 0.5, 0.13} m/s × shape {bang-bang, constant jerk}. Plus 6 named literature settings (`experiments/m1/config.json`).
- **What planners see:** t_pick = t_drop = ramp and a_max. v_max and the shape are evaluation-only.
  - **No planner's plan changed with ramp or a_max on any of the 1200 instances, including v4-rt.**
  - So v4-rt does not adapt to slow hardware. Its VOC/anytime logic only decides how long to plan.
- **Planning charge:** an idle-machine pass (single process, median of 3; load average 0.9–2.1, from the timing process itself plus desktop browsers, no benchmarks). Slow refs (10 atommovr variants, parhungarian): plain loss only. At spec and Darmstadt their plain loss alone is above the best fast reference's charged loss in every cell, so they can never be the best reference.
- **Comparison:** v4-rt vs the best of the 6 fast refs per cell (always tetris or tetris-repair, which plan identically here). Paired bootstrap 95% CI.

## Hardware-dependent headline (v4-rt vs best reference, charged loss; negative = AtomSort better)

| setting (source) | ramp | a_max | v_max | U: p = 0.5 / 0.55 / 0.6 | P: p = 0.5 / 0.55 / 0.6 |
|---|---|---|---|---|---|
| spec (problem spec) | 15 µs | 6400 | – | −14.9 / −17.3 / −15.4 | −11.3 / −15.3 / −14.3 |
| PSCA/ATLAS-like | 60 µs | 2750 | 0.13 | −10.2 / −14.5 / −15.6 | −1.4 / −9.5 / −13.0 |
| Darmstadt (Sturm 2026, bang-bang equiv.) | 175 µs | 891 | – | −10.7 / −14.9 / −17.0 | **+8.2** / −3.8 / −12.3 |
| Darmstadt, reported constant-jerk peak a, v | 175 µs | 5450 | 0.082 | −7.4 / −12.8 / −16.3 | **+11.3** / −2.0 / −11.7 |
| Caltech-like (Manetsch 2025) | 400 µs | 953 | – | −10.7 / −15.1 / −18.2 | **+21.7 / +4.0** / −11.4 |
| Barredo 2016 (slow extreme) | 300 µs | 80 | – | −4.1 / −10.6 / −17.2 | **+41.9 / +16.0** / −8.2 |

All CIs are ≤ ±1.5 points (full CIs in `timemodel_named.md`). Without the planning charge the numbers move by ≤ 0.8 points.

**Whole grid (192 profiles × 6 cells = 1152 comparisons):**
- **U model:** win 568, tie 8 (all at p = 0.5, a_max = 80), loss 0. Δ range −18.0% to +0.6%.
- **P model:** win 350, tie 15, loss 211. The losses are all at p = 0.5 (139) and p = 0.55 (72). **P at p = 0.6 wins in all 192 profiles.** Δ range −16.4% to +55.2%.
- **P model, where it reverses (p = 0.5, bang-bang, no cap):**
  - ramp 15 µs: needs a_max ≥ ~600 m/s²;
  - ramp 60 µs: a_max ≥ ~1000;
  - ramp 175 µs: a_max ≥ ~6400 (a tie at 6400);
  - ramp 300 µs: AtomSort loses at every a_max tested.
- **Velocity cap:** only v_max = 0.13 m/s has an effect. It costs AtomSort 4–6 points of gain at p = 0.5 (e.g. U −14.8 → −10.2%, P −11.3 → −5.6% at ramp 15 µs) and less at higher fill. At a_max = 6400 no move on this array reaches 0.5 m/s.
- **Constant jerk:** behaves like a ≈ 2× smaller a_max.

**Why (mechanism):** v4-rt needs fewer pick-ups (904 vs 1341 for Tetris at P, p = 0.5) but ≈4× more moves (254 vs 63) [corrected from 1323/255 by the M7 claims check: recomputed from digests_fast.pkl]. In the P model the relay repairs run one after another. Each move pays the fixed ramp time, so with ramps ≥ 175 µs v4-rt's extra sort time (e.g. 186 vs 44 ms at Darmstadt) costs more vacuum loss than its pick-up saving. In the U model Tetris also needs many moves (≈550), so v4's advantage survives.

## Idle timing (paper §V.C)
Planning latency, idle machine, median [p95] ms:

| | U: p = 0.5 / 0.55 / 0.6 | P: p = 0.5 / 0.55 / 0.6 |
|---|---|---|
| v4-rt | 7.1 [8.8] / 4.7 [5.8] / 3.0 [3.6] | 5.3 [6.7] / 2.8 [4.0] / 1.3 [1.9] |
| Tetris | 5.2 / 4.3 / 3.3 | 1.35 / 1.31 / 1.26 |
| Hungarian | 88 / 79 / 70 | 88 / 80 / 70 |

- The worst case for v4-rt is 10.4 ms.
- Share of (planning + sorting) that the hardware waits for the planner:
  - v4-rt: 7–13% at spec timing, 2–3% at Darmstadt, ≈1% at Barredo;
  - Tetris: 7–14% at spec timing.
- So under realistic timing **planning is a small part of the cycle; sort time dominates.**
- The control stacks in the literature (Dadpour 2025: 46 ms acquisition, 8.5 ms streaming) are slower than any of these planners.

**T3 sensitivity** (planning charged only beyond an overlap window of 1–20 ms) moves Δ by ≤ 0.8 points (max 0.78; an earlier version of this file said 0.7). Charging planning time is therefore not what decides the result; the time model is.

**Note:** with idle-machine planning times, the spec numbers differ from the paper's headline (measured under load) by ≤ 0.7 points:
- U −14.9 / −17.3 / −15.4 vs −14.2 / −17.2 / −15.6;
- P −11.3 / −15.3 / −14.3 vs −10.7 / −14.7 / −14.2.

## Secondary finding
Our own v1 planner lr1 beats v4-rt under slow timing in several cells (e.g. Barredo P p = 0.5: v4-rt is +45% vs lr1). Feed this to the S1 selector (M3): it may choose among v4-rt, lr1 and tetris.

## Draft text for the paper
**§V.B (time model):**
> The gain depends on the hardware's fixed per-move cost. With spec timing (15 µs ramps) v4-rt lowers the charged loss by 14.9–17.3% (U) and 11.3–15.3% (P). With measured ramp times of 60–400 µs, the U-model gain stays at 4–18%. The P-model gain persists at p = 0.6 (−8 to −13%) but reverses at p = 0.5 (up to +42% at Barredo-like timing), because v4-rt executes ≈4× more moves than Tetris.

**§V.C (idle timing):**
> On an idle CPU v4-rt plans in 1.3–7.1 ms median (≤ 10.4 ms worst case), which is 1–13% of the plan+sort cycle depending on the timing setting.

## Files
- **Results:** `results/m1/`: `timemodel_named.{md,csv}`, `timemodel_grid.csv`, `overlap_T3.csv`, `idle_timing{.csv,_meta.json,_summary.csv}`, `plan_independence.json`, `fig_m1_gain_vs_amax.png`, `fig_m1_gain_vs_vmax.png`, `digests_{fast,slow}.pkl`.
- **Reproduce:** `experiments/m1/run_m1_timemodel_check.sh` (≈1.5 h on 12 cores plus a 9 min idle pass). Report only: `python -m experiments.m1.report_timemodel_check`.
