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
