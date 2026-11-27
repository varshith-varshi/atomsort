# POSITIONING — what is new in AtomSort, and what a referee could challenge (Milestone 0)

## What is genuinely new (as far as the literature in docs/LITERATURE.md shows)
1. **Planning time charged as atom loss.**
   - The metric is E_ch = E + n·(1 − e^(−t_plan/τ)).
   - Papers report planning time (Tetris, PSCA, HiPARS, Lin, Zhang) and vacuum loss (Lee 2017, atommovr), but none found folds the planner's own compute time into the loss used to rank planners.
   - This makes "plan longer for a better plan" a measurable trade-off, through the value-of-computation rule.
2. **Loss-aware parallel AOD batching.**
   - ATLAS plans on a lossless copy (#11). HiPARS optimises time (#12). Tetris and PSCA minimise steps.
   - AtomSort's objective counts pick-ups and transport in survival units while batching in parallel (rank-1 rows × columns, with per-tone displacements in the P model).
3. **Relay (domino) repair with A\*** inside a strict legality checker (no tone crossing, clearance, empty-tweezer rule). The repair is the HCA/Barredo obstacle idea, made parallel-safe.
4. **A large reproducible benchmark.**
   - 1200 held-out instances, 17 references including atommovr's own algorithms run from source.
   - Paired bootstrap CIs; every plan replayed through one checker.
   - No published planner paper found uses a comparable benchmark (atommovr is a framework, not a planner comparison at 1000+ atoms with timing).

## What is NOT new (say so explicitly)
- Two-phase row/column sorting (Tetris, PSCA, Darmstadt passes).
- Hungarian matching and the obstacle rule (Lee 2017, Barredo 2016).
- Closed-loop rounds; continuous reloading (Chiu, Gyger, Norcia, Pause); Bayes-style occupancy tracking in general.

## Claims a referee could challenge (ordered by severity)
1. **The time model favours AtomSort.**
   - The spec's t_pick = t_drop = 15 µs is 4–20× below every measured ramp (60–400 µs).
   - Existing runs (`results/timemodel_*`) already show the P-model gain turning into a **loss** at realistic ramps: +8.9% (Darmstadt) and +42.3% (Barredo) at p = 0.5. The U-model gain mostly survives (−3.9…−17.3%).
   - → Milestone 1 must report this up front. The headline must be stated with its time model.
2. **P-model sort time is 1.2–4.4× longer than Tetris.** In a real machine the sort time is visible to users (throughput). Any "lower loss" claim must state it.
3. **Planning-time charge.** A referee may argue that planning overlaps with image readout in real stacks (Dadpour: 0.2 ms planning vs 46 ms acquisition), so the charge is either irrelevant or unfair. Reply: we report it both ways (IDEA T3). The conservative version charges every planner, including the fast baselines.
4. **"17 references" includes weak and slow baselines.** atommovr's planning times (0.7–70 s) come from Python code. The headline effectively compares against Tetris / tetris-repair; say "the best of 17, which is always Tetris or tetris-repair".
5. **Scale.** The ≥11% gain is shown at ~1000–1300 atoms only. In the P model v4-rt loses above ~2500 atoms. Experiments are now at 1000–6100 atoms (Manetsch, Lim, Sturm, Chiu).
6. **SLM parallel assembly** (Lin 2025: 2024 atoms in <60 ms, constant in N; Engel 2026; Hoare 2026). For a new machine "why AOD at all?" is a fair question. The honest answer is regime-dependent (M4).
7. **Simulation only.** The loss model is independent per-event survival, with no heating accumulation, tone-count-dependent depth, or AOD intermodulation.
8. **The 11–17% range mixes U and P models** (U 14.2–17.2%, P 10.7–14.7%). Quote them separately.

## Update after Milestones 1–3 (v5, 2026-11-27)

**New in v5 (what we can claim):**
5. **Hardware-adaptive planning with an explicit overhead ratio κ** (vacuum cost of one AOD move over the array ÷ cost
   of one extra pick-up pair). A tuned, human-readable gate switches between a few-pick-up relay planner and a
   few-move line planner. Prior work states that the best algorithm depends on the error regime (atommovr #8) and uses
   time-normalised move scores (HiPARS #12); we know of no planner that selects its strategy per instance from the
   hardware's measured timing. We present this as engineering with a measured benefit, not as a theoretical result.
6. **Commutation-based batching of relay hops (S2)**: hops with disjoint footprints are reordered and merged into one
   AOD move whenever the merged move passes the full legality check (including empty-tweezer sweeps). Prior batching
   (aro #42) merges only consecutive, adjacent displacements; ATLAS #11 batches with six pairwise rules on a lossless
   copy. Our contribution is the combination with a strict spectator/clearance model, not the idea of batching.
7. **A hardware-dependent headline**: results are published as a table over 192 timing settings plus 6 literature
   settings, on a new held-out set, instead of one number.

**Claims a referee can still challenge (updated):**
- Claim 1 (time model) is now answered by the M1 sweep for v4 and the M3 table for v5. Remaining risk: the margin on
  slow P-model hardware at low loading is small (≈2–5%) and comes from switching to lr1.
- Claim 2 (P-model sort time): reduced by S2 and by the gate; still state sort time next to loss.
- Claim 5 (scale): see `results/m3/SCALING.md`.
- Claim 6 (SLM): in our simplified model SLM assembly has fewer expected defects in all 300 settings
  (`results/m4/SLM_COMPARISON.md`). We claim nothing beyond AOD-based rearrangement.
- New: hand-off survival 0.999 (10× better than the spec) removes the advantage in many settings (M2).
- New: **selector tuned on the same instance distribution** (N = 46, 28 × 28 target). Size generalisation was checked on
  separate scaling sets; other target shapes and loss parameters are covered only by the M2 robustness sweep.
