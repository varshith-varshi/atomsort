# Loss-aware rank-1 batching for atom rearrangement with crossed AODs

*Technical write-up draft (arXiv style, ~3 pages). All numbers are produced by
`./run_all.sh` on held-out seeds; see RESULTS.md for full tables.*

## Abstract

Defect-free arrays of neutral atoms are assembled by moving stochastically loaded
atoms with a pair of crossed acousto-optic deflectors (AODs). One AOD operation picks
up every atom at the intersections of a chosen row set and column set: a rank-1
Boolean pattern. Existing planners optimise either the number of parallel moves and
the sorting time (Tetris, PSCA, unit-step lattice shuttling) or the moved distance
(Hungarian matching), and most ignore the per-pick-up loss that dominates success at
the 1000-atom scale. We formalise the problem with an explicit legality checker
(tone order, collision-free clearance for loaded *and* empty tweezers, spectator
atoms), a bounded-acceleration time model and an independent per-atom loss model.
We then propose **lr1**, a planner with four parts:

* a loss-aware balanced two-phase assignment;
* a displacement-labelled rank-1 rectangle cover that moves many rows per AOD
  operation;
* a batched Hungarian repair stage;
* an adaptive choice between plans by exact analytic success probability.

We benchmark lr1 against re-implementations of Endres-, Tetris/PSCA-, Hungarian- and
lattice-shuttle-style planners, against all six algorithms of the atommovr library
(run from its source), and against lower bounds. lr1 plans in a few milliseconds at
~1000 atoms and scales to 5000 atoms. Results are mixed and are reported as such:
lr1 has the lowest expected loss among practical planners and is faster than Tetris
in the uniform-displacement model. It does not reach our pre-registered target of a
15% improvement over the best reference on time or loss, and the unit-step shuttle
remains several times faster in sorting time (at 10–30× more atom losses).

## 1. Problem

Sites (r, c) of an N×N lattice (pitch 4 µm) are occupied i.i.d. with probability
p ∈ [0.5, 0.6]; the target is a centred L×L block. A move is μ = (R, C, δR, δC). Rows R
and columns C carry AOD tones and every atom at R×C travels by (δR_i, δC_j). In the
**U** model (problem default) all displacements are equal. In the **P** model (as in
Endres 2016, Tetris, PSCA) tones move independently but keep order and a minimum gap,
so no two tweezers ever collide. A move is legal iff every tweezer path, empty ones
included, stays ≥0.5 sites from every stationary atom, endpoint included (no
fly-over, no landing on atoms, no accidental pick-up). Move time:
t = 15 µs + 2√(d·a/a_max) + 15 µs (1-site transport 50 µs). Loss: survival 0.995 per
pick-up and per drop, 0.999 per site transported, and exp(−t/30 s) for every atom.
Legality is monotone under atom removal, so the success probability of a plan is
exactly the product of the survival probabilities of the atoms that end in the
target.

## 2. Method (lr1)

**Two-phase skeleton (from Tetris/PSCA).** A row phase moves atoms horizontally so
that every target column holds ≥ L atoms; a column phase compresses each target column
into the target rows. Within a line, atoms are mapped order-preservingly to slots,
which guarantees that every line can be executed without deadlock (proof in
LEARNING_GUIDE §4.1).

**Loss-aware assignment.** Rows are processed nearest-first. Each row sends a window
of its atoms to the currently least-supplied target columns (water filling),
preferring columns where it already has an atom. The window cost is |shift| + 2·[atom
moves]. Rows are left untouched once all columns are saturated.

**Displacement-labelled rank-1 cover.** The pending shifts of a phase form a matrix of
labels. A legal AOD move is a rectangle whose cells are either atoms with the move's
label or empty sites whose tweezer path is clear (a "don't care"). The rectangle must
contain no other atom (spectator) and must include whole same-label chains. Minimum
covers are NP-hard (AOD-Cover, Decataldo et al. 2026), so we greedily take, for the
most frequent ready label, the row with most ready atoms as seed. We add every
compatible row (a vectorised validity test per row), then try one column extension.
Same-label rectangles from one readiness snapshot provably never block each other,
so a whole snapshot is covered per round.

**Repair and adaptive choice.** Remaining holes are filled by Hungarian assignment
with Barredo's domino rule, list-scheduled and packed into rank-1 rectangles. When
≤120 holes remain (feedback rounds), lr1 evaluates both the two-phase plan and the
batched-Hungarian plan with the exact analytic success probability and keeps the
better. That number already converts sorting time into vacuum loss.

**Implementation.** numpy reference implementation plus a numba twin of the hot loops
(identical plans, tested).

## 3. Experiments

Identical instances, time and loss models for every method; development seeds
< 1000, held-out seeds ≥ 100000 for every reported number; 200 seeds per
configuration; up to 3 rounds of plan → execute (Monte Carlo) → image. Every plan of
every method was replayed through the legality checker. An independent audit
verified the checker against a brute-force continuous-time geometric checker (≈22k
random moves, 0 mismatches).

RESULTS_PLACEHOLDER

## 4. Discussion and limitations

* **Where lr1 wins.** Fewest losses among practical methods (Hungarian-type plans
  explode in pick-ups at scale because of domino chains). Fastest of the low-loss
  methods in the U model, thanks to multi-row rectangles. Real-time planning.
* **Where it does not.** The unit-step lattice shuttle (Aoyama et al. 2026) and
  atommovr's BCv2 sort faster in the U model but lose 3–15× more atoms. In the P model
  lr1 and Tetris are nearly tied in time. The 15% targets were not met; four
  structurally different loss ideas and three time ideas were tried and are
  documented (DECISION_LOG I-6 … I-14).
* **Gap to bounds.** Pick-ups are ≈2.9× the trivial bound (one per hole). Exhaustive
  search on 5×5 grids shows the optimum is close to that bound. With straight-line
  moves and no fly-over, interior holes need chains of pushes, which our two-phase
  structure pays roughly twice. Multi-segment or half-pitch trajectories are the
  most promising next step.

## References (all read during this project; see LITERATURE.md)

Endres et al., Science 354, 1024 (2016) · Barredo et al., Science 354, 1021 (2016) ·
Lee, Kim, Ahn, PRA 95, 053424 (2017) · Schymik et al., arXiv:2011.06827 ·
Wang et al. (Tetris), PR Applied 19, 054032 (2023) · Tian et al. (PSCA), PR Applied
19, 034048 (2023) · Zhu et al. (PCA), arXiv:2212.03047 · Harle et al. (atommovr),
arXiv:2508.02670 · Manetsch et al., arXiv:2403.12021 · Pichard et al.,
arXiv:2405.19503 · Winklmann & Schulz (HiPARS), arXiv:2509.12083 · Aoyama et al.,
arXiv:2604.05317 · Decataldo et al., CEUR Vol-4269 (2026) · Tan, Ping, Cong,
arXiv:2401.13807 · Bluvstein et al., Nature 626, 58 (2024) · Miettinen & Neumann,
arXiv:2012.03127 · Peyré & Cuturi, arXiv:1803.00567.
