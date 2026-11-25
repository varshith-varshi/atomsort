# IDEAS — candidate techniques for v2 (ranked by expected gain × realism)

Context (v1, development data, ≥1000 atoms):

- lr1 needs ≈1.35 pick-ups per target atom (~1100 at N = 46). The trivial bound is one
  per hole (~370).
- lr1's expected loss is 3–7% below Tetris.
- Loss is ~85% handling (pick-ups, transport) and ~15% vacuum (U model) or ~2% (P model).

So **pick-ups are the lever**. The literature agrees: every measured system loses ~1–2%
per moved atom (LITERATURE §K).

Legend:

- **O** = works in the ORIGINAL move model (primary target).
- **X** = needs an EXTENDED hardware model (secondary target; realism evidence required,
  Phase 2).
- Gain estimates are pre-implementation reasoning, not results; measured results are in
  DECISION_LOG (V2-…) and RESULTS.md.

| rank | id | technique | sources | why it should help vs lr1 | estimated gain (reasoning) | realism | cost |
|---|---|---|---|---|---|---|---|
| 1 | **X1** | **Multi-segment single-pick-up routing through empty space**: a spare atom follows a path of straight segments (8 directions, diagonal squeezes legal under our 0.5-site clearance) through empty traps to a hole, with one pick and one drop; fill farthest-from-supply first; domino fallback for unreachable holes | HCA 2011.10390 (≈1 move/defect), HCOA 2203.11890, KAIST 2410.22627, Bluvstein 2112.03923, Lu 2510.11451 | removes chain pushes and double row/column moves: pick-ups → ≈ #holes. At t = 0, 90–99% of holes are reachable through 8-connected empty paths (measured, p = 0.5–0.6) | expected loss −40…−55% (≈h·1.3% + vacuum vs ≈1.35m·1.3%); time similar or worse (mostly sequential) | SUPPORTED (corners modelled as stops; a per-corner survival penalty is added conservatively) | medium |
| 2 | O1 | **Farthest-first / connectivity-aware ordering** of single-atom fills (repair and hung-batch) | HCA, HCOA (articulation points) | keeps empty corridors open, so fewer domino chains | 5–15% fewer repair pick-ups; affects feedback rounds → fill success | original model | low |
| 3 | O2 | **Loss-calibrated objective everywhere**: window and assignment costs in physical units. A pick+drop pair costs −2 ln s_h ≈ 0.010; a site costs −ln s_t ≈ 0.001, so w_move ≈ 10 sites; vacuum term m·t/τ per move | ATLAS (per-move loss), Pasqal 2604.07205 (1.3%/moved atom) | v1 used w_move = 2, Tetris 0 | 1–4% loss | original | low |
| 4 | O3 | **Routing-aware assignment** (choose slots so equal displacements align across rows ⇒ bigger rank-1 rectangles) | Stade et al. 2505.22715 ("17% fewer steps"), Enola | fewer AOD moves in the U model ⇒ less time and less vacuum loss | U-model time −5…−15% | original | medium |
| 5 | O4 | **Per-instance selection by expected loss** among cheap variants (lr1-loss, lr1-contig, transposed) within the 10 ms budget | portfolio idea (v1) | instance-level best of 2–3 | 1–3% loss | original | low |
| 6 | O5 | **MIS / greedy-colouring packing** of single-move lists (Enola, ZAC, ARGON), replacing the in-order readiness of reorder_batch | Enola 2405.15095, ZAC 2411.11784, ARGON 2607.21216 | larger parallel groups in repair rounds | repair time −10…−30%; loss unchanged | original | medium |
| 7 | O6 | **Segment-per-pick-up path routing in the original model** (each straight segment is a separate move) | HCA paths, ATLAS L-paths | replaces k-atom chains by a 2–3-segment path of one atom | uncertain: prototype (greedy, ≤3 segments) was 40% worse; may help with farthest-first order | original | low (prototype exists) |
| 8 | O7 | **Repeated cheap passes** (alternating parallel row/column passes; re-image) instead of one long plan | Darmstadt 2608.12021, PSCA, Pasqal 2-stage | feedback rounds already do this; might improve fill success at the same loss | fill success +; loss ± | original | low |
| 9 | O8 | **Bottleneck-aware slot choice** (min-max shift per line) | Hoare 2610.21609, atommovr LBAP | in the P model a move lasts as long as its longest shift | already tried in v1 (I-13): ≤1.7%; low | original | — |
| 10 | O9 | **Tone budget / DOP cap** (PSCA: ≥7 tones ⇒ shallower traps ⇒ loss) | PSCA 2209.08038 | realism, not gain | negative for time | original (constraint) | low |
| 11 | X2 | Half-pitch interstitial lanes | Rines 2509.13247, Gyger 2402.04994, Barredo 2016 | would allow flying past occupied rows | large | **REJECTED**: no cost data at any pitch; Barredo needs ≥ 5 µm pitch (ours 4 µm) | — |
| 12 | X3 | Flying over occupied static traps | — | would remove the no-fly-over constraint | very large | **REJECTED**: unmeasured; PSCA reports heating when passing traps at speed | — |
| 13 | X4 | 3D overhead transport | Lu 2510.11451 | bypass the plane | large | **REJECTED**: Monte Carlo only, special optics | — |
| 14 | X5 | Faster transport profiles (optimal control: 3 µm in ~11 µs) | Pagano 2402.17831, Morandi 2501.10494 | changes the time model, not the plan | time −, same plans | hardware assumption; sensitivity only | — |

## Implementation order (Phase 3)

X1 (biggest expected gain; extended model) → O1 → O2 → O3 → O4 → O5 → O6. Each is
implemented as a separate planner in `atomsort/planners/v2_*.py`, tested, benchmarked on
**development seeds only**, logged in DECISION_LOG (V2-k), and kept or dropped on
evidence. Where a technique is fair to apply to baselines (e.g. O1 ordering in the
Hungarian repair, O2 costs in Tetris), it is applied to them as well and reported.
