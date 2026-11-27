# RESULTS EXPLAINED — what every headline number means

For you to understand and defend. Every number here is traced to a file in `results/`. If a number in a slide or
abstract does not appear here (or in `results/UIP_NUMBERS.md`), do not quote it.

## 1. The metric: "charged loss"

**What it is.** The expected number of atoms lost during one rearrangement, *including* the atoms that decay while
the computer is planning:

  E_ch = E + n_atoms · (1 − e^(−t_plan / τ)),   τ = 30 s.

- E (expected loss of executing the plan) is computed exactly from the plan: every hand-off survives with 0.995, every
  site travelled with 0.999, and every atom decays with e^(−t/τ) during the sort time.
- t_plan is the planner's measured run time on an idle laptop CPU (median of 3 runs).
- "Δ = −15%" means AtomSort loses 15% fewer atoms than the best competing planner on the *same* arrays.

**How it was measured.** Paired comparison: every planner gets the identical 1200 random arrays; the 95% confidence
interval comes from a paired bootstrap (resampling arrays). "Win/tie/loss" = the confidence interval is entirely below
zero / includes zero / entirely above zero.

**What could make it wrong.**
- It is an *expected* value from a model, not a measured lab count. The loss parameters (0.995, 0.999, τ) come from
  the problem specification; real machines differ (see `PARAMETERS.md`; the M2 robustness sweep varies them).
- Charging planning time is our choice (conservative for slow planners). With overlap of planning and camera readout
  (idea T3), results change by ≤ 0.8 points (M1).

## 2. The three generations of numbers (do not mix them)

| version | data set | what it says |
|---|---|---|
| **v4 paper headline** (old) | old held-out (seeds 100000+), spec timing, planning measured *under load* | U −14.2 / −17.2 / −15.6 %, P −10.7 / −14.7 / −14.2 % (p = 0.5 / 0.55 / 0.6) |
| **M1: frozen v4, idle timing** | same old held-out, 192 timing profiles + 6 literature settings | spec: U −14.9 / −17.3 / −15.4, P −11.3 / −15.3 / −14.3. **P model reverses on slow hardware** (Darmstadt-like +8.2% at p = 0.5, Barredo-like +41.9%). |
| **v5 (this release)** | **new** held-out (seeds 300000+, never used for tuning), same 198 timing profiles | v5 beats the best fast reference in **all 576 + 576 grid cells**; P-model margins at slow timing are small (≈ −2 to −5% at p ≤ 0.55) |

Why the spec numbers moved between the first two rows: the paper measured planning time while other benchmarks ran
(pessimistic); M1 used an idle machine. Difference ≤ 0.7 points.

## 3. v5 headline (new held-out set, N = 46, about 1000–1300 atoms)

Source: `results/m3/M3_FIXES_HELDOUT.md`, `results/m3/heldout_grid.csv`. Δ = v5 vs best fast reference (Tetris or
Tetris + repair in every cell), p = 0.5 / 0.55 / 0.6, charged loss.

| hardware timing | U model | P model |
|---|---|---|
| spec (15 µs ramps, a = 6400 m/s²) | −15.0 / −16.9 / −15.0 % | −11.4 / −15.0 / −13.8 % |
| PSCA/ATLAS-like (60 µs, v ≤ 0.13 m/s) | −10.4 / −14.1 / −15.3 | −5.2 / −11.2 / −12.7 |
| Darmstadt-like (175 µs, a = 891) | −9.6 / −13.6 / −16.9 | −2.8 / −5.1 / −12.4 |
| Caltech-like (400 µs, a = 953) | −11.7 / −13.4 / −18.3 | −2.6 / −3.5 / −11.4 |
| Barredo 2016-like (300 µs, a = 80) | −12.5 / −12.9 / −17.4 | −2.3 / −2.0 / −10.4 |

All confidence intervals are within ±0.9 points.

**Plain-English reading.**
- On fast hardware AtomSort loses 11–17% fewer atoms than the best of the competing planners.
- On slow hardware (realistic ramp times of 175–400 µs) the advantage stays large in the U model (9–18%) and at high
  loading in the P model (10–12%), but **shrinks to about 2–5% in the P model at loading 0.5–0.55**.
- In those slow-P cells the selector picks our older planner **lr1** (few moves), not the relay-based core. So the
  honest statement is "AtomSort's portfolio still wins, by a small margin, because it can switch strategy".

**What changed from v4 to v5 and why it matters.** Frozen v4-rt *lost* to Tetris in 211 of 576 P-model grid cells
(by up to +55%). v5 loses in none. The three fixes (`docs/CHANGELOG_v4_to_v5.md`):
1. **S2 batching** merges independent relay hops into shared AOD moves: fewer moves, same hand-offs.
2. **T2** adapts two planner settings to the hardware's per-move overhead κ.
3. **S1 gate** switches to lr1 when moves are expensive and the array has many holes.

**Ablation (whole grid, P model, win/tie/loss vs best reference):** v4-rt 346/19/211 · T2 only 346/19/211 ·
S2 only 399/19/158 · T2+S2 core 409/24/143 · v5 (with gate) 576/0/0. The gate is what removes the last losses; S2 is the
largest single gain inside the core planner.

## 4. Planning time (paper §V.C)

Source: `results/m1/idle_timing_summary.csv`, `results/m3/idle_timing_heldout.csv`.
- Core planner (v4-rt): 1.3–7.1 ms median at N = 46 (worst case 10.4 ms). S2 batching itself takes a median
  ≈ 3.5 ms (P) and ≈ 8 ms (U) at window 16; the tuned policy therefore uses S2 in the U model only when moves are
  cheap and the batching pays for itself. The S1 gate costs ≈ 12 µs.
- The hardware waits for the planner 7–13% of the plan+sort cycle at spec timing, 2–3% at Darmstadt-like timing.
- Real control stacks spend tens of ms on camera readout (Dadpour 2025: 46 ms acquisition), so in practice planning
  can overlap with readout. We still charge it in full (conservative).

## 5. What could make these numbers wrong (be ready to say this)

1. **Simulation only.** No experiment has run an AtomSort plan.
2. **The loss model** is independent per event; heating that builds up over many moves and tone-count-dependent trap
   depth are not modelled. Planners with many moves (our relays) could look better here than in a lab.
3. **The time model** is a literature-derived approximation per setting (M1 sweeps it; the answer depends on it).
4. **Best-of-references** is chosen after the fact per cell, which is *harder* for us (a conservative choice).
5. **Tuning.** The gate and T2 settings were tuned on the new dev set; the reported numbers are on the separate new
   held-out set, used once. The old held-out set was never used for tuning.
6. **Scale.** The headline is for ~1000–1300 atoms. Larger arrays: section 6.

## 6. Larger arrays (M3) — `results/m3/SCALING.md`

New held-out size set: N = 32–120 (512–8630 atoms), 30 arrays per cell, four timings, best of Tetris / Tetris + repair.
- v5: **113 wins, 7 ties, 0 losses** of 120 comparisons. Frozen v4-rt: 29 losses (up to +293% at 7207 atoms, slow P).
- Small print: in the P model at loading 0.5 and ≥ 2400 atoms the margin is only 0.3–1.9% (the selector uses lr1, which
  is close to Tetris there); at loading 0.55 and ≥ 5500 atoms on slower timings it is a tie.
- U model at 7000–8600 atoms: −18 to −34%, but much of that is our Tetris implementation's slow planning in the U
  model (92–702 ms). Do not sell the big-array U numbers as an algorithmic win.

## 7. Closed-loop Monte Carlo check (user item 3) — `results/m3/closedloop_check.md`

- **Does the simulation agree with the formula?** Yes: with perfect imaging the simulated loss matches the analytic
  value in all 90 groups (within 2.5 standard errors).
- **With imaging errors (0.1%) and up to 3 repair rounds:** v5 loses significantly fewer atoms in 15 of 18 settings
  (5–19%). On the slowest per-tone timing (Barredo) it **ties** Tetris at every loading, and at loading 0.6 its fill
  success is lower (0.08 vs 0.18). That is why the headline for slow P-model hardware says "parity", not "win".

## 8. Robustness to the physics parameters (M2) — `results/m2/`

- One parameter at a time (288 combinations): U model wins all 144; P model 122 wins / 10 ties / 12 losses.
- What matters most: hand-off survival (moves the margin by up to 18.6 points), then vacuum lifetime (16.5), timing
  (13.3), loading (10.3), transport survival (8.0).
- **Where AtomSort stops winning:** when transfers are ~10× better than assumed (0.999 per moved atom) — then saving
  pick-ups is worth little and its many short moves cost more. Also a few slow P-model cells with τ ≤ 30 s at p = 0.55.
- Imaging errors 0.1 / 1 / 3%: v5 still loses 6–18% fewer atoms, but at ≥ 1% no planner reaches a defect-free array
  without the occupancy tracker — the imaging pipeline, not the planner, is the bottleneck there.
- Loading 0.7 (outside the tuning range): margin 4–13%.

## 9. SLM comparison (M4) — `results/m4/SLM_COMPARISON.md`

- A simple model of holographic parallel assembly (Lin et al. 2025 timing; 0.996 or 0.9931 survival per atom) has
  **fewer expected defects than AtomSort in all 300 combinations** we tried (512–8630 atoms).
- SLM would lose only if its per-atom survival fell below ≈ 0.96–0.99 (at 500–1300 atoms).
- The model favours SLM in some ways (no AOD↔SLM transfer, loss independent of distance) and AOD in none we know of.
- Meaning: **AtomSort's claims are about AOD-based rearrangement.** It matters for machines without a fast SLM, for
  repairing holes after an SLM pass, and for zoned machines that shuttle atoms with AODs. Never claim it beats SLMs.
