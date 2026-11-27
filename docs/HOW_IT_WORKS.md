# HOW IT WORKS — from random loading to a defect-free array

Plain-English explanation of the whole pipeline, with the physics behind every rule. Numbers in brackets are the
defaults in `atomsort/config.py`; their literature sources are in `PARAMETERS.md`.

## 1. The physical setup (what a "tweezer array" is)

- A **neutral-atom quantum computer** stores one qubit in one atom (e.g. rubidium). Each atom is held by a tightly
  focused laser beam, an **optical tweezer**. Hundreds to thousands of tweezers form a grid with ~4 µm spacing.
- **Loading is random.** Atoms come from a cold cloud. Because of *collisional blockade* (when two atoms enter one tiny
  trap, light-assisted collisions kick both out) each trap ends up with either 0 or 1 atom, with probability about
  **p ≈ 0.5–0.6**. So a fresh array is a random half-filled grid.
- A quantum computer needs a **defect-free** region (every site of the target filled). So we take a camera image,
  plan moves, and carry atoms from where they are into the holes. This is **rearrangement**.

## 2. How atoms are moved: crossed AODs

- An **acousto-optic deflector (AOD)** steers a laser beam by a radio-frequency (RF) tone: frequency ↔ position.
  Two crossed AODs (one for rows, one for columns), each driven by several tones at once, create a moving tweezer at
  **every intersection** of the row tones and column tones.
- To move, the moving tweezers are turned on under the atoms (**pick-up**: the atom transfers from the static trap
  to the moving one), the tones' frequencies are ramped (the tweezers travel), and the atoms are released
  (**drop**). One such operation is one **AOD move** `Move(rows, cols, dr, dc)` in the code.
- **Rule: every atom at an intersection moves.** You cannot pick "this atom but not that one" if both sit at
  intersections of chosen tones. These unwanted passengers are called *spectators*. This is what makes planning
  combinatorial.
- **Rule: tones never cross** (legality rule L2). If two tones' frequencies crossed, the two tweezers would pass
  through each other (and, physically, the RF tones beat and the traps distort). Because all tones ramp linearly and
  simultaneously, it is enough to keep them in order and ≥1 site apart at the start and at the end.
- **Rule: no tweezer passes over a stored atom** (L5, clearance 0.5 sites). A moving tweezer, *even an empty one*,
  that sweeps across a trapped atom can drag or heat it. So paths must stay clear.
- **Two move models.** In the **U model** (the problem specification) all tweezers in one move travel the same
  displacement. In the **P model** (what real multi-tone AOD systems do) each tone has its own displacement, so one
  move can, e.g., compress a whole column with each atom moving a different distance.

## 3. What costs atoms (the loss model)

| loss | value (default) | why |
|---|---|---|
| hand-off (each pick-up and each drop) | survival 0.995 (0.99 per moved atom) | transfer between static and moving traps heats or drops the atom |
| transport | 0.999 per site travelled | heating during motion |
| vacuum | e^(−t/τ), τ = 30 s, for **every** atom | collisions with background gas; applies while atoms wait, whatever is happening |
| planning time | the same e^(−t_plan/τ) | the atoms sit in their traps while the computer plans: planning time is waiting time |

So the expected number of atoms lost is

  E = Σ over atoms (1 − s_handoff^(2·moves of that atom) · s_site^(distance) · e^(−T_sort/τ))

and the **headline metric** adds the planning time: **E_ch = E + n_atoms (1 − e^(−t_plan/τ))**.

Why the trade-off exists: moving more atoms costs hand-offs, but taking more time costs *every* atom a little.
With ~1000 atoms, 1 ms of extra time costs 1000 × 0.001/30 ≈ 0.033 atoms, while one extra moved atom costs ≈ 0.01.

**Time of a move:** t = t_pick + t_drop + motion time. The motion time for d sites at peak acceleration a_max is
2·√(d·4 µm / a_max) (bang-bang: accelerate half way, decelerate half way). The ramp times t_pick, t_drop are
15 µs in the problem spec, but **60–400 µs in every published experiment** (Milestone 1). That one fact drives most
of the v5 work.

## 4. The AtomSort pipeline (v5)

```
camera image ──► features (atoms, holes, κ) ──► S1 gate ──► core planner (v4-rt + T2 settings) ──► S2 batching ──► moves
                                                     └──────► lr1 or Tetris (when the gate says they are better)
```

1. **Reservoir supply** (row moves). The target is the centre square; the sites outside are the *reservoir*. For a
   column that has fewer atoms than target rows, atoms are pushed in sideways from the reservoir along rows. Chains are
   short (mc = 2 atoms by default) to keep hand-offs low.
2. **Column compression** (column moves). Each column slides its atoms into the target rows. In the P model one move
   per column.
3. **Relay repair** (single-atom hops). Holes that remain are filled by *relays*: an A* search from the hole finds
   the cheapest chain hole ← atom ← atom ← … ← spare atom; each atom moves one hop toward the hole (like dominoes),
   so each atom moves only a short distance and the spare comes from the reservoir.
4. **S2 batching (new in v5).** Relay hops are single-atom moves, executed one by one in v4. S2 merges hops that are
   independent (do not touch the same sites) and can legally share one AOD move (no spectators, empty tweezers sweep
   clear), so the fixed ramp time is paid once instead of k times.
5. **T2 overhead-aware settings (new in v5).** The planner computes κ = (vacuum cost of one extra AOD move over the
   whole array) / (cost of one extra pick-up pair). With spec timing κ ≈ 0.3; with 175–300 µs ramps κ ≈ 1.7–3.7. A
   table tuned on the dev set picks the supply chain length and the batching window from κ.
6. **S1 gate (new in v5).** A few if-rules (tuned on dev) choose between the core planner, `lr1` (our earlier
   two-phase planner, which makes few moves) and Tetris, from κ, the hole fraction and the atom count.
7. **Closed loop.** After the moves, a new image is taken; remaining holes (from losses) are repaired by the same
   planner (few holes → relay mode), at most 3 rounds.

## 5. Worked example: 6 × 6 grid, 4 × 4 target, P model

Generated by the real planner (`numpy.random.default_rng(39)`, p = 0.55). Legend: `#` atom in target, `.` hole in
target, `o` atom outside (reservoir), `_` empty outside. 20 atoms, 16 target sites, 7 holes.

```
start          1: (5,2) up 2     2–4: three diagonal hops     5: (3,5)↖      6–8: bottom-row relays
oooo__         oooo__            o_____                       o_____         o_____
o#..._         o#..._            o####_                       o####_         o####_
o###._         o###._            o###._                       o####_         o####_
_#.##o         _####o            _####o                       _####_         _####_
_..##o         _..##o            _..##o                       _..##o         _####o
_oo_o_         _o__o_            _o__o_                       _o__o_         ______
```

- There are only 7 holes (≤ 120), so v4-rt goes straight to **relay repair**. It needs 8 single-atom moves and
  8 hand-off pairs. Each atom moves at most 2 sites.
- Tetris compresses rows and then columns: also 8 moves, but **17 hand-off pairs** (it moves many atoms that were
  already fine).
- Expected loss (spec timing): **v4-rt 0.091 atoms vs Tetris 0.187**, success probability 0.912 vs 0.829. That is
  the core idea of AtomSort: *move as few atoms as possible*.
- **S2** merges hops 2, 3 and 4 (three atoms in row 0, all moving diagonally (+1, +1)) into one AOD move with three
  column tones: 6 moves instead of 8. Sort time falls from 0.71 to 0.53 ms (spec) and from 4.05 to 3.04 ms
  (Darmstadt-like 175 µs ramps). Hand-offs are unchanged.
- At 6 × 6 the time cost is tiny. At 46 × 46 with p = 0.5 in the P model, v4-rt needs ~250 moves against Tetris's
  ~63. With 175 µs ramps that time costs more atoms than v4 saves on hand-offs. That is the M1 finding, and the
  reason for T2/S2/S1.

## 6. How we know a plan is legal and the numbers are right

- Every plan of every planner is replayed through one reference checker (`model/legality.py`).
- The compiled checker and batcher are fuzzed against the Python ground truth (`tests/`).
- The analytic loss is checked against Monte Carlo simulation (`tests/test_planners.py`; M3 closed-loop check).
- Seeds are split into dev (tuning) and held-out (reporting) sets that never overlap (`experiments/seedsets.json`).

## 7. What this model leaves out (be ready to say it)

- No hardware run: everything is simulation with literature parameters.
- Heating that accumulates over many moves, tone-count-dependent trap depth, and AOD intermodulation are not modelled.
- Imaging errors appear only in the closed-loop simulation; the open-loop headline assumes a correct image.
- The SLM comparison (M4) is a simplified model built from published timing and loss numbers, not their hardware.
