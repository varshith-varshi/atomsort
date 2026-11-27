# AtomSort — one-page project summary (Unisys Innovation Program 2027)

**Author:** Sai Varshith, [COLLEGE NAME] · **Code:** github.com/[AUTHOR-TO-FILL]/atomsort (MIT) · **Status:** simulation-validated, v5.0

## Problem
Neutral-atom quantum computers store qubits in single atoms held by laser tweezers. Loading is random (≈ 50–60% of
traps filled), so before every run the machine must **rearrange** atoms into a gap-free block using steerable laser
beams. Every pick-up, every millisecond of motion, and every millisecond of *computer planning time* loses atoms.
At thousands of atoms, these losses limit how large and how fast these machines can run.

## Approach
- **A strict, tested model of the hardware rules** (AOD tones never cross, no tweezer sweeps over an atom, every atom at
  a row/column intersection moves) and a loss model taken from published experiments.
- **A metric that charges planning time as atom loss**, so a planner is judged by what actually reaches the atoms.
- **AtomSort planner:** supply missing atoms from a reservoir, compress columns in parallel, then fill the last holes
  with short relay chains found by A* search; **v5** adds (1) batching of independent relay hops into shared laser
  moves and (2) a 12-µs selector that adapts the strategy to the hardware's per-move time.
- **Honest evaluation:** 17 reference planners (including Bernien Lab's atommovr algorithms), separate tuning and
  held-out data, 198 hardware timing settings, paired confidence intervals, everything reproducible with one script.

## Results (simulation; ~1000–1300 atoms unless stated)
- **11–17% lower charged loss** than the best of 17 planners on fast hardware (15 µs ramps).
- With experiment-derived timings: **9–18% lower** in the shared-displacement (U) model; in the per-tone (P) model
  **10–12% lower at 60% loading, but only 2–5% at 50–55% loading**.
- **Never worse than the best reference across 1152 timing combinations** (analytic); the frozen previous version lost in 211.
- A closed-loop Monte Carlo (imaging errors, repair rounds) confirms the advantage in 15 of 18 settings; on the slowest
  per-tone hardware AtomSort **ties** Tetris.
- **Up to ~8600 atoms:** 113 wins, 7 ties, 0 losses against Tetris (small margins of 0.3–1.9% for large sparse P arrays).
- Plans in **1.3–7 ms** on a laptop CPU.
- Interactive demo (`demo/index.html`) and an 80-second video (`demo/atomsort_demo.mp4`).

## Limits (stated up front)
- **Simulation only**; heating build-up and tone-dependent trap depth are not modelled.
- The advantage depends on the hardware's move timing; we publish a table, not one number.
- Holographic (SLM) parallel assembly: in our simplified model it beats AOD planning in every setting tried
  (`results/m4/SLM_COMPARISON.md`); our claims are about AOD-based machines.
- The advantage needs costly hand-offs: with 10× better transfers (0.999) AtomSort loses to Tetris in many settings.
- The selector is sometimes up to 6% worse than the best of its options chosen in hindsight.

## Next steps
1. Hardware test with a neutral-atom lab (the code already exports AOD frequency schedules).
2. Heating-aware loss model; compiled (C++/FPGA) relay repair for ≥10⁴ atoms.
3. Loss-aware target sizing and a re-imaging policy; a hybrid AOD + SLM planner.
