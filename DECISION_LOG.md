# DECISION_LOG

Each entry records: **choice** · alternatives · why · what changes if the assumption is wrong.
Physical constraints were never relaxed silently. Where the spec was ambiguous, the
conservative reading was taken. Iteration entries (I-…) record benchmark-driven changes.

## Model assumptions

**D1 Geometry: square SLM lattice, pitch 4 µm.** Alt.: triangular / arbitrary trap
positions (Schymik 2020). Why: the spec's default. If wrong: legality (path_offsets)
works on any integer lattice. Non-lattice geometries need a geometric checker
(trap coordinates instead of indices).

**D2 Move model: U (uniform displacement) as the default, P (per-tone) as an option.**
The spec says all picked atoms translate "by the same displacement". The literature
review showed that Endres 2016, Tetris, PSCA and Bluvstein 2024 drive each AOD tone
independently ("rows and columns never cross"). So the strongest baselines need the P
model. We implement both, keep U as the default (spec) and report both.
Alternative: U only. That would cripple the line-based baselines; Tetris would need
several moves per row. If hardware supports P (most AOD systems do), the P results are
the relevant ones.

**D3 Empty tweezers must also keep clearance (`empty_tweezer_clearance=True`).** A
row × column AOD creates tweezers at every intersection, including empty sites. A
deep moving tweezer sweeping over a trapped atom can drag or heat it (the spectator
problem). Conservative: forbid it. Alternative: ignore empty tweezers (as atommovr's
parallel-equals-sequential criterion and HiPARS' "do not cross occupied sites" seem
to). If wrong (empty tweezers harmless), more rectangles become legal. Every
rank-1 planner gains; the flag exists to quantify it.

**D4 Path clearance 0.5 sites from stationary atoms, straight-line moves only.** No
fly-over along a row or column; the (1,1) diagonal squeezes between sites. Alt.:
multi-segment trajectories or half-pitch lanes (Barredo "type 1" moves need ≥5 µm
pitch). Conservative because we use one straight segment per pick/drop. If wrong
(curved / half-pitch lanes allowed): far fewer domino pushes, so Hungarian-type plans
gain the most.

**D5 Time model: t = 15 µs + 2·sqrt(d/a_max) + 15 µs, a_max = 6400 m/s².** "1-site move
≈ 50 µs" was read as the *transport* part. This is the slower, conservative reading;
the total is 80 µs. Alternative reading: a total of 50 µs, giving a_max = 40000 m/s².
If wrong: transport becomes cheaper relative to pick/drop, which favours plans with
fewer moves even more. Pluggable (`ConstantVelocityTime` provided).

**D6 Loss model: independent per-atom events, 0.995 per pick and per drop,
0.999 per site, τ = 30 s.** As specified. Consequence found in testing: at ≥1000 atoms
handoff loss dominates success (a 900-site target with ~1000 pick-ups has
P ≈ e^{−10}). So single-shot success is ~0 for every method, and feedback rounds
decide the fill probability. If hardware handoff survival is 0.999+ (Manetsch 2025
report 99.81% one-way, i.e. ≈0.998), the conclusions shift towards time-optimal
methods.

**D7 Imaging 20 ms per round, max 3 rounds.** The spec's value; rounds = 3 is our choice
(Lee 2017 used up to 9; PSCA up to 10). If more rounds are allowed, success rises for
all methods; relative order is mostly preserved.

**D8 Atoms already in the target are fixed in the Hungarian baselines.** Lee 2017 and
atommovr ParHungarian assign spares → holes only. This also minimises pick-ups. For the
EMD bound this restriction is provably without loss (see bounds/lower.py).

## Algorithm design

**D9 My method = loss-aware balanced two-phase planning + displacement-labelled rank-1
batching + batched repair (lr1).** Alternatives considered: (a) a fitness-driven greedy
over all 2D moves (HiPARS): no loss model, and its own paper reports planning time
exceeding execution time above ~700 qubits. (b) unit-step lattice shuttling (Aoyama
2026): O(√N) time but each atom is moved O(n) times; implemented as a baseline, and
its expected losses are 10–30× the others. (c) a pure Hungarian + batching
("hung-batch"): fewest pick-ups at small N, but domino chains explode with N. Kept as a
portfolio member at small hole counts. Why (lr1): each atom moves at most twice in the
line phases, long moves amortise the fixed 30 µs pick/drop, and the row structure
lets the rank-1 cover put many rows in one move.

**D10 Rank-1 cover heuristic: seed row + all compatible rows + one column-extension
round.** AOD-Cover is NP-complete (Decataldo 2026) and biclique cover is hard to
approximate. Exact SMT/ASP (Tan 2024; Decataldo 2026) is far too slow for the 10 ms
budget. Greedy seeding by the largest ready set is the row-packing idea of Tan 2024.

**D11 Portfolio selection by analytic P_success.** P_success already prices time
through vacuum loss (exp(−m·T/τ)) and handling through the handoff factors, so one
scalar covers both objectives in physical units. Ties are broken by shorter time.
hung-batch is only tried when holes ≤ 120 (above that it never won in development
runs and costs >100 ms).

**D12 Water-filling (least-supplied column first) row assignment, rows nearest the
target first.** From Tetris/PSCA. It gives every target column ≥ H atoms when
achievable. The loss-aware variant prefers columns where the row already has an atom
(zero-cost "stay") and leaves rows untouched once all columns are saturated.

**D13 Exact search only up to 6×6.** The U-model move set has ~(2^N)²(2N−1)² members
(5,928 for 5×5) and the reachable state space explodes. A time-indexed ILP for 8×8
would need ~10⁷ move variables per step. Not attempted; stated as an open item.

**D14 atommovr integrated by running its code, not re-implementing it.** Cloned from
github.com/bernienlab/atommovr (v0.2.0, MIT). Plans are translated step-by-step into our
move model and re-checked by our legality checker (atomsort/external). Where a step is
not a single legal move in our physics, it is split into legal pieces, never relaxed.
ParallelLBAP builds its bundled C library (needs setuptools). ParallelLBAP and
ParallelHungarian are skipped above N = 30 / 50 respectively because their planning
takes tens of seconds.

**D15 numba fast path.** The readable numpy implementation (lines.py) remains the
reference. The compiled twin (lines_nb.py) is tested to produce identical plans
(tests/test_fastpath.py). It is needed for the < 10 ms target; numpy alone was
≈60 ms at 1000 atoms because of per-call overhead.

**D16 Held-out seeds.** All development used seeds < 1000. Final RESULTS use
seeds ≥ 100000 (`--heldout`), never looked at before the final run.

## Iterations (benchmark-driven)

(appended below as they happen)

**I-1 Literature-driven move model change (P model added).** After reading
Tetris/PSCA/Endres, re-implementing their per-tone moves required D2. Without it the
"strongest published baselines" would have been strawmen.

**I-2 Planning time 0.5 s → ~60 ms (numpy) → ~8 ms (numba) at ~1000 atoms.**
Diagnosis (cProfile): ~1.6 ms of numpy call overhead per AOD move with ~12 candidate
evaluations each. Fixes: (a) round-based executor that covers a whole equal-delta
snapshot with rectangles (one validity evaluation per move; a proof that same-delta
rectangles of one snapshot cannot block each other is in LEARNING_GUIDE §4); (b) numba
twin of the executor + `line_map` (identical output, tested); (c) a trusted
`Move.fast` constructor; (d) prefix-sum vectorisation of the contiguous-window
search; (e) numba plan scorer for the portfolio.

**I-3 Bug found by the benchmark: U-model executor stuck.** It only tried the 4 most
frequent displacements, which can all be blocked. Fix: keep scanning until 4
*ready* displacement classes are found. The front-most mover of every line is always
ready, which guarantees progress.

**I-4 Tone-separation > 1 was violated by line phases** (test caught it). Fix: greedy
front-first column filter (`_col_filter`). The shuttle baseline is declared
inapplicable when tone gaps > 1 are required (it needs every tone).

**I-5 EMD bound 12 s → 0.03 s (N = 50)** by an exact reduction (atoms already on target
sites can stay in an optimal assignment; triangle-inequality exchange argument).

**I-6 Loss improvement attempt 1: reservoir rows first in the row phase.** Hypothesis:
target-row atoms are moved twice (row phase + column phase), so let reservoir rows
supply the columns. Result (dev seeds, N = 46–50, U): handoffs 1132 → 1450 (worse).
Reason: reservoir atoms then move twice, and target atoms still move in the column
phase. Rejected (planner `lr1-res` kept for reference).

**I-7 Loss attempt 2: minimal-move column balancing (single transfers).** Fill only
the real column deficits with one-atom moves. Result: only 26 transfers were
possible, because inside the band the nearest atom is always in another deficit
column. The column phase + repair then exploded (1270 handoffs). Rejected.

**I-8 Loss attempt 3: minimal-move balancing with chain transfers (`lr1-min`).**
Row-phase pick-ups fell 737 → 466, but column-phase pick-ups rose 352 → 740. Reason:
row compaction of the target rows does most of the hole filling; leaving atoms
scattered vertically forces long vertical chains. Net 1132 → 1234 (worse). Kept as a
variant, not in the portfolio.

**I-9 Loss attempt 4: penalty weights** (moved-atom weight 2–20 in both phases):
≤ 1% change. Kept the defaults (no tuning on test data).

**I-10 Time attempt: phase-order choice (transpose: columns first).** Symmetric on
average (+3–6% time). Rejected and removed.

**I-11 Feasibility check for merging double moves into one diagonal move.** Tetris
moves 496 atoms in both phases and lr1-contig 302. But only 12–40 of those have a
clear straight diagonal path (no-fly-over rule), so the idea cannot give the ≥15%
gain. It is listed as an open problem (it needs multi-segment trajectories, D4).

**I-12 Evidence on reachability (tiny grids, exact Dijkstra on pick-ups).** At 5×5 the
optimal pick-up count equals the number of holes (2.50 vs 2.44). Hungarian reaches
2.78 there, while every two-phase planner needs ~4. At ≥1000 atoms, Hungarian's
domino chains need 1814 pick-ups for 370 holes, and the two-phase planners need
~1060–1280. So the two-phase family is ~2.9× above the trivial bound h, but the
true optimum under the no-fly-over rule is unknown at that size.

**I-13 Time attempt (P model): bottleneck window objective (LBAP idea from atommovr).**
In the P model a line's move lasts as long as its longest shift. Choosing windows
by min-max displacement: −0.5% to −1.7% time, +1% handoffs. Proximity-first
slot choice ("near"): +4% time. Both reverted. The slot choice forced by column
balancing, not the window, sets the longest shift.

**I-14 Fill-success attempt: edge-chain repair (cheapest axis chain to a spare)** —
on round-2 states (≈17 holes) it needed 101–157 pick-ups vs 62–134 for batched
Hungarian + domino (which exploits diagonal gaps). Rejected. The Hungarian cost
exponent α ∈ {0.5…3} (Lee 2017 use 1.5) had no effect (106.5 vs 106.3 pick-ups).

**I-15 Final configuration of lr1 (frozen before any held-out run).** Dev data
(8 seeds) showed the 3-variant portfolio planning in 17–23 ms (U, 1000 atoms) and the
two-phase variants doing poorly in feedback rounds. They re-plan nearly full grids
with 160–260 pick-ups, where batched Hungarian needs ~120. Rule: holes > 120 →
lr1-loss alone; holes ≤ 120 → best of {lr1-loss, hung-batch} by analytic
P_success. Dev check (30 seeds, N = 46, 50): fill success U 0.50 (Tetris 0.50),
P 0.59 (Tetris 0.53); planning 7.6 ms (U, under 14-process load) / 2.8 ms (P). The
old portfolio is kept as the ablation `lr1-portfolio3`.

**I-16 Independent audit (fresh agent) and responses.** The audit verified the
legality checker against an independent brute-force geometric checker (≈22k random
cases, 0 mismatches). It also verified analytic loss vs Monte Carlo (within 2σ), the
bounds, and the bitmask exact search (0 mismatches on 4×4). Major findings and fixes:
1. *Feedback-round planning time was not recorded* (lr1 round 2 takes 20–65 ms,
   because batched Hungarian dominates). Fix: per-round planning time and cycle time
   (planning + moves + image) are now recorded. The < 10 ms claim is stated for
   round 1 only.
2. *atommovr unit-step translation is pessimistic under our √d time model.* Fix: added
   "+m" variants that merge consecutive single-atom unit steps into one straight
   legal move. Both raw and merged versions are reported, and the reference set uses
   whichever is better.
3. *Slow references silently excluded from "best reference".* Fix: the acceptance
   report lists them per group.
4. *Weak statistics for fill success.* Fix: exact McNemar test on discordant pairs,
   Wilcoxon for continuous metrics, Holm correction over all tests, and an explicit
   statement that the best reference is a post-hoc maximum (biased against us).
Minor fixes: `lr1-portfolio3` counted as ours; cached `path_offsets` read-only;
atommovr planning time = their algorithm time only; exact-search docstring and
time ratios only for exactly solved instances. Added `tetris-repair` (Tetris + our
repair stage) to separate assignment/batching gains from repair gains. Also:
`_rect_for` safety is now evaluated lazily per candidate column (identical output).

**I-17 Scaling suite.** Our Python Hungarian baseline needs minutes per plan at
N = 100 (~1800 holes). In the scaling suite it is run only up to N = 50; its trend is
clear there.

**I-18 Bottleneck bound performance bug.** The binary search started at radius² = 2N²
(neighbour lists of ~10⁷ pairs). Also, scipy's Hopcroft–Karp
`maximum_bipartite_matching` took seconds on nearly-feasible graphs. Fix: exponential
search upward from 1, and the feasibility test as unit-capacity max-flow (Dinic).
N = 50: 14.6 s → 0.09 s; N = 100: 2 s. Still exact against brute force (6×6).

**I-19 Compute budget for the held-out runs.** With ~25 planners (incl. 12 atommovr
variants), 3 Monte Carlo feedback rounds each and full legality replay of every plan,
an N = 70 instance costs ~150 CPU-s. The ≥ 1000-atom acceptance set therefore uses
N = 46 (≈1060–1270 atoms) with 200 held-out seeds per (model, p). N = 70
(≈2450–2940 atoms) is a supplementary set with 50 held-out seeds, labelled as such.
atommovr's ParallelLBAP (≈27 s/plan at N = 30) runs only for N ≤ 20, and
ParallelHungarian (≈40 s/plan at N = 46) for N ≤ 46. Each acceptance-report group
lists them when excluded.

---

# Version 2 (branch `v2`; v1 frozen at git tag `v1`)

**V2-0 Process.** v1 code, results and documents are untouched; v2 lives in new
modules: `config_v2.py`, `model/v2_moves.py`, `model/v2_eval.py`,
`planners/v2_paths.py`, `planners/v2_hybrid.py`, `eval/v2_bench.py`. All v2
development uses seeds < 1000 (dev suite: seeds 0–19). The final comparison runs on
the same held-out seeds (≥ 100000) and settings as v1. v2 rows are paired
seed-by-seed with v1 rows (instances generated by the identical seed → grid code).

**V2-1 Literature push.** 46 new sources read (partial or abstract-only marked), 6
inaccessible (LITERATURE §D–K). Key quantitative finding: every measured system loses
≈1–2% per moved atom (Pasqal 1.3%, Darmstadt 1.5%, KAIST 1–2%). This confirms
pick-ups as the dominant lever.

**V2-2 Physical-realism gate.** IDEAS.md / LITERATURE §J:
- multi-segment single-pick-up trajectories (X1) ACCEPTED, with stops at corners and a
  conservative per-corner survival of 0.999 (KAIST 2410.22627, Bluvstein 2112.03923,
  Lu 2510.11451, HCA 2011.10390);
- half-pitch lanes, fly-over and 3D overhead transport REJECTED (no cost data / not at
  our 4 µm pitch / Monte Carlo only).

The X1 checker was validated against an independent brute-force geometric checker on
25,000 random moves (0 mismatches, > 1000 legal; tests/test_v2_moves.py).

**V2-3 Idea X1 (paths through empty space, one pick-up per hole), first version.**
Measured: at t = 0, 90–99% of holes are reachable through 8-connected empty paths
(p = 0.5–0.6, N = 46), vs 37–57% with 4-connectivity. But greedy farthest-first
filling routed only 159–214 of ~360 holes. Diagnosis: filling consumes the empty
network (percolation). At the end, **0** remaining holes are reachable, and more
segments (6 → 30) only raised the routed fraction from ~50% to ~56%. With the domino
fallback for the rest: loss 19.7 vs lr1 17.9 (worse). → superseded by V2-4.

**V2-4 Path-domino relay (new; generalises HCA's obstacle clearing).** Dijkstra over
(site, direction) from all spare atoms. Entering an occupied site costs one extra
pick-up: that atom is relayed forward, front-most first. In the original model every
turn also costs a pick-up. Every hole is routed. Pick-ups (dev, U, N = 46): Tetris
1217, lr1 1168, **original-model relay 924 (−21% vs lr1)**, X1 relay 685–707 (−40%).

**V2-5 Loss-calibrated path cost (idea O2).** One pick-up = 2 ln s_h / ln s_t ≈ 10
sites of transport. Effect on relay: loss 17.15 → 16.84 (U).

**V2-6 Batching relay singles (idea O5 via v1 reorder_batch).** 924 single moves →
852 AOD moves only. Relay hops are scattered across rows and columns, so rank-1
rectangles stay tiny.

**V2-7 Loss decomposition (key diagnosis).** Dev, N = 46, p = 0.55:

| planner | handoff | transport | vacuum |
|---|---|---|---|
| Tetris U | 12.5 | 4.5 | 2.3 |
| lr1 U | 12.0 | 4.5 | 1.9 |
| relay-b | 9.3 | 3.7 | 4.1 |
| Tetris P | 12.5 | 4.5 | 0.35 |

The relay's pick-up savings are largely cancelled by vacuum loss from its sequential
execution (106 ms vs 9 ms for Tetris in the P model).

**Sensitivity (not the target):** with τ = 2000 s (Pasqal 4 K value), relay is
−23% vs Tetris and the X1 relay −28%; with τ = 30 s, −11% (U) and ≈0% (P).

**V2-8 Ideas O4 (portfolio by expected loss) and O1 (relay repair in lr1).**
Implemented as `v2o-port`, `v2x-port`, `v2o-lr1r`; evaluated in the dev suite (next
entry).

**V2-9 Wave scheduling of relays (attempt to recover parallelism).** Relays accepted
in one Dijkstra round are cell-disjoint, so their head moves are simultaneously legal.
Heads sharing a row (same dr, per-column dc in the P model) or a column are packed
into one AOD move. Result (dev, N = 46):

| | AOD moves | sort time | loss |
|---|---|---|---|
| U, relay-w | 879 | 109 ms | 16.68 |
| U, relay-b | 837 | 104 ms | 16.49 |
| P, relay-w | 834 | 104 ms | 16.51 |

No gain. Diagnosis: the cheapest paths from one shortest-path tree share corridors,
so only ~1–2 relays per round are disjoint, and their heads rarely share a row or
column. Relay execution is inherently near-sequential under the rank-1 AOD rule.
Kept as `v2o-relay-w` (documented), not used further.

**V2-10 Hybrid H: relays only for column supply, then v1's parallel column phase
(`v2o-colrelay`).** Replaces lr1's row phase, the main source of double moves.
Dev (N = 46, p = 0.55, 2 seeds):

| model | colrelay loss | Tetris loss | relay-b loss | colrelay time | colrelay pick-ups |
|---|---|---|---|---|---|
| U | 16.50 | 18.53 | 16.49 | 66 ms (vs 104 ms for relay-b) | — |
| P | 15.64 (best P so far) | 16.57 | 16.49 | 44 ms | 1005 |

**V2-11 Dev-suite result and final v2 configuration (fixed before held-out).** 20 dev
seeds, N = 46. v2 expected loss vs Tetris:

| model | p = 0.5 | p = 0.55 | p = 0.6 |
|---|---|---|---|
| U | −14.2% | −11.7% | −5.5% |
| P | −5% | −3.7% | −2% |

The relay repair (`v2o-lr1r`) raised P-model fill success to 0.80–0.85 vs 0.60–0.70
(Tetris), noisy at n = 20.

Final v2 configuration = `v2o-port2` (lowest analytic expected loss among lr1,
colrelay and relay-b). Single planners stay as ablations; X1 = `v2x-relay` and
`v2x-port`. Fairness: added the reference `tetris-rr` (Tetris + the same relay
repair / relay feedback plans).

Expectation before held-out: the 15% loss target is **not** expected to be met at
τ = 30 s, except possibly U at p = 0.5.

**V2-12 v2 held-out run aborted (not reported).** Three reasons:
- the independent v2 audit's critical finding C1: relay planners plan for 0.5–4 s, and
  that planning time is not charged as vacuum loss, which invalidates their loss and
  fill numbers;
- the run oversubscribed the CPU together with the v1 reference run (load ≈ 25 on 16
  CPUs; v1 made no progress for 5 h);
- the v2 final configuration is superseded by v3.

No v2 held-out numbers exist or will be quoted. v2 remains a development-only
result, and its numbers in this log come from small-sample prototypes (see the audit
corrections in V2-13).

**V2-13 Corrections from the independent v2 audit** (all accepted):
- **C1 (critical).** Relay planners take 0.5–4 s to plan, and planning time was never
  charged as vacuum loss (also not in v1, harmless at ~10 ms). At τ = 30 s, 3 s of
  planning loses ≈9% of all atoms. **v2's loss and fill claims are therefore not
  valid as physical results.** Fixed in v3: `eval/v3_bench.py` charges
  atoms·(1 − e^(−t_plan/τ)) in round 1 (`exp_losses_plan`) and applies vacuum during
  planning in every feedback round, for every planner.
- **M1.** Overlapping benchmark runs (load ≈ 25 on 16 CPUs) inflated planning times. →
  Final planning times come from a separate timing pass on an idle machine; the v2
  held-out run was aborted (V2-12).
- **M2.** X1 planners were compared against original-model references only. → X1
  results are reported only in a separate, labelled section; no X1 claim is made.
- **M3.** Number corrections:
  - V2-4, V2-7, V2-9 and V2-10 come from an ad-hoc prototype script (2–3 seeds,
    `random_occupancy(N, p, 7000+s)`, averaged over p = 0.5/0.55/0.6), not from
    committed benchmark data. "Development seeds < 1000" (V2-0) was therefore not true
    for those prototypes (7000+). These are not held-out seeds: the generator and seed
    tuple differ from the benchmark's.
  - V2-11 fill success for v2o-lr1r (P model) is 0.60 / 0.85 / 0.80 at
    p = 0.5 / 0.55 / 0.6, vs Tetris 0.30 / 0.60 / 0.70. The earlier ranges omitted
    p = 0.5.
- **Minor fixes:**
  - v2_report default methods;
  - `--suite sens` removed in v3;
  - per-worker warm-up before timing (v3_bench);
  - v3 planners always end with a Hungarian fallback (no incomplete plans).

---

# Version 3 (branch `v2`, commits after `0811bdd`)

Same rules: original move model, τ = 30 s, strict checker, development seeds only for
choices, the same held-out set as v1 for the final numbers.

**V3-1 Diagnosis carried over.** v2's relays save ~25% of pick-ups but execute almost
sequentially. In the column-supply hybrid, the supply relays alone cost 342 moves /
42 ms (prototype, 3 seeds).

**V3-2 Reservoir-row parallel supply** (user's ideas 1 + 6; Tetris/PSCA balancing + HCA
chains). Column deficits are filled only by horizontal chain transfers (≤ k atoms per
chain) inside rows OUTSIDE the target rows. Target atoms are never moved horizontally,
and each reservoir row's transfers form one order-preserving map, run in parallel by
v1's line executor. Then the parallel column phase, then relay repair.

Prototype (2–3 seeds, N = 46, mean over p), loss vs Tetris:

| chain cap | U | P |
|---|---|---|
| 6 | −15.6% | −13.3% |
| 3 (best) | −18% | −15.8% |

Hungarian repair instead of relay repair destroys the gain (U 18.6 vs 15.5), and a
second supply pass in target rows is neutral. Planning: 0.35–3 s (relay repair).

**V3-3 Making it real-time (idea 5).** Steps, with planning times measured on a machine
loaded with the v1 run (inflated):
1. accept every relay of a Dijkstra round that is still legal on the live grid (a relay
   changes occupancy only at its source and hole) + exact cheap hop check →
   ~180 ms;
2. numba supply (0.1 ms) + early-exit Dijkstra → 40–100 ms;
3. per-hole local searches: correct but slow (holes are far from spares after the
   column phase);
4. **cell-level Dijkstra** (8× fewer states, turn cost charged against the incoming
   direction: approximate) + skipping holes whose spare was taken this round →
   **median 12.7 ms (P) / 17.5 ms (U) under load**, at +2% loss vs the exact-turn
   version.

Cascaded supply (more parallel supply, fewer repair holes) trades pick-ups for time:
+1–2% loss, so not used.

**V3-4 Fair reference.** `tetris-rr3` = Tetris + the same fast cell relay repair (and
the same repair-only plan in feedback rounds as `v3a`).

**V3-5 Candidates for the dev suite:**
- `v3` (exact-turn global repair);
- `v3-cell` (fast);
- `v3a` (v3-cell; repair-only when ≤ 120 holes).

References: tetris, tetris-rr3, shuttle, plus every v1 reference (incl. atommovr) when
the held-out data are merged.

**V3-6 Dev suite (20 dev seeds, N = 46, `results/v3_dev_raw.csv`) and dev sweep.**
v3-cell loss vs Tetris (before planning charge):

| model | p = 0.5 | p = 0.55 | p = 0.6 |
|---|---|---|---|
| U | −13.6% | −14.7% | −14.4% |
| P | −10.2% | −12.7% | −13.3% |

Fill success ≤ 3 rounds: v3a (repair-only feedback plans) is best:
- U: 0.55 / 0.70 / 0.60, vs Tetris 0.40 / 0.50 / 0.20;
- P: 0.60 / 0.25 / 0.60, vs Tetris 0.25 / 0.40 / 0.55 (noisy at n = 20).

lr1's fill success collapses (0.10–0.25) once its 300–600 ms feedback-round plans are
charged as vacuum loss.

Dev sweep (same 20 dev seeds, mean over p): chain cap {2, 3, 4} × row-distance weight
{0, 0.5, 1.5} × column moved-atom weight {2, 10}. Chain cap 2 is best (U −15.0%,
P −12.7%); the other knobs matter ≤ 0.3%. With exact-turn repair (`v3b-x`): U −15.7%,
P −13.5%.

**Frozen for the held-out run:**
- `v3b` (cap 2, fast cell repair) = real-time candidate;
- `v3b-x` (cap 2, exact-turn repair) = quality candidate.

Both are reported, with planning time charged as vacuum loss.
Fixed a fairness bug: `tetris-rr3` replayed Tetris's plan through the full validator
to get the final grid (≈100 ms of planning); it now applies moves unchecked.

**V3-7 Held-out result (frozen v3; 200 held-out seeds per configuration, N = 46,
`results/v3_large_heldout_raw.csv`, paired statistics in
`results/v3_acceptance_prelim.md`; references so far only those computed in the same
harness: tetris, tetris-rr3, lr1).** Expected loss (execution, v1 definition) vs the
best reference (Tetris; tetris-rr3 is identical in round 1), with 95% CI:

| planner | model | p = 0.5 | p = 0.55 | p = 0.6 |
|---|---|---|---|---|
| v3b-x | U | −15.0% [−15.6, −14.5] | −18.4% | −15.6% |
| v3b-x | P | −11.7% | −16.7% | −14.5% |
| v3b | U | −14.3% | −16.8% | −15.2% |
| v3b | P | −10.9% | −14.8% | −14.0% |

Fill success ≤ 3 rounds, v3b-x vs the best reference (tetris-rr3):
- U: +0.07, +0.06, +0.09 (none significant after Holm);
- P: +0.035, +0.05, and **−0.105** at p = 0.6 (not significant after Holm, Holm p =
  0.24; the point estimate is lower).

→ v3b-x meets "≥ 15% lower loss at equal-or-better fill success" in the **U model at
all three p** (p = 0.5 right at the edge), and in the P model only at p = 0.55.

**Pending:**
- merge of the v1 held-out references (atommovr etc.) once that run finishes;
- the idle-machine planning-time charge.

## Version 4 — hardware-ready engine (branch v4; v1–v3 code and results untouched)

**V4-1 Scope / freeze.** All v4 code lives in `atomsort/v4/` (+ `tests/test_v4.py`, `examples/`, `pyproject.toml`).
Frozen v1/v2/v3 modules are imported, never edited; v4 planners are added to the planner registry at import time.

**V4-2 Real-time core (`rt_core.py`, `phase_fast.py`).** Profiling v3b at N = 46 (under load) showed
~13 global Dijkstra rounds in the relay repair (≈5.5 ms) and the U-model line phases (≈6 ms).
(a) Repair: holes processed deepest-first, each routed by an **A\* reverse search** on the live grid with an
admissible-in-practice heuristic (turn-free spare-distance map; costs only grow as spares are used, except at
used-spare cells — so not strictly admissible, a heuristic). Path → straight single-atom segments → exact per-hop
check, all compiled. One global Dijkstra variant (keep global path if spare unused, else local search) was tried
first; A\* alone was equally good and simpler. (b) U-model line phase: bookkeeping-only rewrite (incremental row
counts, per-delta row lists, cheap rejects first), **bit-identical output** to the frozen kernel (test).
Dev result (seeds 0–19): loss 15.36 vs v3b 15.49 (U), 14.13 vs 14.26 (P); plan time −35 %.

**V4-3 Anytime + value of computation.** Required behaviour: "return lr1's plan immediately, improve until the budget
expires". Dev data (results/v4_dev_*) showed that with planning charged as vacuum loss, extra search *hurts*:
anytime-50 ms was worse than v4-rt alone (U −6.4 % vs −15.5 % vs Tetris). Decisions: (i) first incumbent = v4-rt
(faster AND better than lr1 on every dev instance); `first="lr1"` is available for the literal behaviour;
(ii) a candidate runs only if prior_gain × incumbent_loss > atoms·(1−e^(−t_pred/τ)) (value of computation);
priors measured on **development seeds only** per hardware profile (`calibrate.py`, `profiles/*.priors.json`);
(iii) every candidate is checked by the compiled checker; illegal → discarded; the best legal plan is returned.
Effect: on τ = 30 s the portfolio ≈ v4-rt; on the Darmstadt-like profile it selects the budget-split lr1 (−27 % loss).

**V4-4 Hardware variants.** Single moving tweezer (1×1 tones): compiled relay planner only (v4-rt 30–55 ms vs
lr1/Hungarian 0.6–2 s and 30–50 % lower loss). Tone budgets: plan unbudgeted, split over-budget moves perpendicular
to their motion (horizontal move: rows never interact when clearance < 1, so any row subset is legal), re-check the
whole plan, fall back to the frozen budget-aware executor if needed. Edge cases found by tests: s_transport = 1 or
s_handoff = 1 broke the frozen step-cost formula (division by log 1) → `cost_cfg` used for path weights only.

**V4-5 Closed loop with imaging errors.** Model in `closedloop.py` (assumptions stated there: unseen atom swept by a
moving tweezer is lost; drop onto an occupied trap loses both). Finding: at 0.3–1 % read error, naive
image→plan loops collapse (collisions on unseen atoms: 26–76 atoms lost per run). Fusing two images (OR) or a
confirmation image traded collisions for false "full" declarations. **Bayesian belief tracker** (predict with the
executed plan, update with the imaging likelihood; a target site is a hole only if P(atom) < 0.02; success declared
only if every target site has P(atom) > 0.99): collisions −90…−95 %, false declarations ≈ 0, success at 0.3 % error
0.10 → 0.50 (12 rounds), at 1 % 0.00 → 0.20. Initial threshold 0.5 for declaring success was wrong (a well-confirmed
atom lost in vacuum gives P = 0.58 after one empty read) → 0.99. Round count: best rate of defect-free arrays per
second is at the round cap (8–12) because repair rounds are cheap (~25 ms) — the stop rule "measured full" ends
most runs earlier.

**V4-6 RF export.** Linear frequency↔position map (um_per_MHz, f_center from the profile — ASSUMPTIONS, must be
calibrated), one segment per move (ramp-up, bang-bang sweep, ramp-down). `validate_schedule` checks band, tone order
and separation in MHz, timing, and re-derives moves from frequencies and replays them through the frozen checker.

**V4-7 Profiles.** JSON with a mandatory `source` per value. Numbers re-checked verbatim against the HTML full texts
of 2604.07205 and 2608.12021 (LITERATURE D1/D2 addendum). Earlier draft values not supported by our notes
(Darmstadt pitch/acceleration/detection, a "3 µm = 1 MHz" calibration) were removed or re-sourced before use.

**V4-8 Evaluation.** Held-out (seeds ≥ 100000, N = 46, 200 seeds × 3 p × 2 models), planning-charged loss primary:
v4-rt vs Tetris U −14.9/−17.5/−15.9 %, P −10.9/−15.2/−14.7 %; better than v3b in all six cells. Strict
"≥15 % at equal-or-better time and success" met in U at p = 0.55/0.6 only; P fails on sort time (relays are serial).
Scaling (dev): advantage holds in U to 7200 atoms; in P, v4-rt **loses** to Tetris above ~2500 atoms (planning time and
serial relays). Planning times measured under heavy load; idle pass scheduled after the v1 run (`results/idle_timing_waiter.sh`).

**V4-9 Independent audit (results/v4_audit.md) and fixes (commit f1dd607).** The audit reproduced every held-out headline
number exactly. It confirmed fast checker = frozen checker (175k moves, 7.4k plans), fast scorer = v2_analyse,
the U phase kernel bit-identical, relay repair legal (1678/1678 plans across profiles/targets) and no tuning on held-out data.
Findings and fixes:
- **C1 (critical):** with small AOD tone budgets in lines mode (N = 46), the frozen budget-aware executor applies the
  budget in the transposed frame for column phases, so `plan` raised (check=True) or returned an illegal plan
  (check=False). Built-in profiles were not affected. Fix: every lines-mode plan is re-checked, and an illegal one is
  replaced by the compiled relay planner. Regression tests use N = 46 with 5 budgets × 2 models.
- **M1:** clearance ≥ 0.70 together with s_transport = 1 → ZeroDivisionError (raw cfg passed to the v3 repair) → `cost_cfg`.
- **M2:** Darmstadt profile. 3.65 µm is probably the nearest-neighbour distance of two interleaved lattices
  (5.16/√2), and a per-axis tone cap of 50 allows 2500 tweezers where the paper says ≤ 50. Both are now documented as
  approximations in the profile. Deterministic `plan()` also runs every candidate whose dev-calibrated prior gain is
  > 5 % and keeps the lowest-loss legal one (still deterministic).
- **M3:** out-of-grid target specs were silently clipped → now an `InputError`.
- **M4:** the RF validator accepted negative or edited windows, off-lattice tones, too-fast sweeps and negative ramps →
  all checked now, against the profile window. Profiles with a non-positive RF window are rejected (assumed centre moved to 150 MHz).
- **M5:** rt_core.py was edited during the first held-out run (whitespace-level per the numba cache, but unprovable) →
  re-run from the clean commit f1dd607; the numbers in RESULTS.md are from that re-run.
- **M6:** `plan()` reported planner time only, while the frozen re-check added 60–80 ms. The default check is now the
  compiled checker, and `stats` gains `check_time_ms`, `call_time_ms` and `expected_losses_incl_call`.
- **Minor:** the Bayes predict step now applies the same "both lost" collision rule as the simulator; the fast checker
  no longer truncates a fractional tone separation; `anytime.reset_cost_model()` added (estimates are process-global);
  the rt_rb profile's a_max was re-derived from Barredo's ~10 nm/µs (6400 → 80 m/s²); pitch sources now honestly say ASSUMPTION.
- **Not fixed (documented):** min-of-3 timing is optimistic (median also reported); closed-loop seeds differ per round
  cap, so success vs k is noisy at n = 30.

**V4-10 Clean re-run (commit f1dd607).** Held-out losses are identical to V4-8. With the planning charge (load-dependent): v4-rt vs Tetris U −14.7/−17.2/−15.6 %, P −10.7/−15.0/−14.4 %, still better than v3b in all six cells. The profile and closed-loop experiments were re-run after the rt_rb a_max and Bayes-rule fixes. RESULTS.md carries these numbers.

## Paper phase (branch `paper`; planner code and benchmark settings frozen)

**P-0 Rules.** No frozen planner code or benchmark setting was changed. New code is limited to evaluation wrappers
(`eval/merged_heldout.py`, `eval/timemodel_check.py`, `eval/timing5k.py`) and paper scripts (`paper/scripts/`).
All paper numbers are generated from result CSVs by `paper/scripts/paper_data.py`; CLAIMS_CHECK.md maps each claim to its source.

**P-2 Merged held-out comparison (A2).** `python -m atomsort.eval.merged_heldout` merges the v4 held-out run with
the finished v1 `large` held-out suite (all v1 references + 10 atommovr variants at N = 46 = five algorithms, raw and "+m"; ParallelLBAP only runs at N ≤ 20).
Harness check: for the 2400 (instance, planner) pairs present in both files (tetris, lr1), expected loss and sort time
are bit-identical. v1 rows receive the same planning charge from their own recorded planning times. Fill success is
not comparable across the harnesses (the v3 harness charges planning inside feedback rounds and uses another RNG
stream), so the merged report leaves success out; success is compared only against tetris / tetris-rr3 in the same harness.
Result: the best reference by charged loss is still Tetris or tetris-repair in every cell; v4-rt vs best reference:
U −14.2 / −17.2 / −15.6 %, P −10.7 / −14.7 / −14.2 %. (The earlier v4 report compared against Tetris only: U −14.7 at p = 0.5
and P −15.0 / −14.4 at p = 0.55 / 0.6; tetris-repair is slightly better than Tetris there, so these three cells drop by 0.2–0.5 points.)
No atommovr variant is close (best plain loss amv-Hungarian+m 26.5 vs v4-rt 15.3, U p = 0.55). atommovr planning times
(0.7–70 s median) come from the library's Python code plus our adapter, so the paper puts more weight on the plain comparison for them.

**P-5 Idle-timing waiter replaced.** `results/idle_timing_waiter.sh` did not wait for the time-model runs; it was stopped
and replaced by `results/paper_pipeline.sh` (same v3/v4 idle passes, plus the 5k pass; also waits for timemodel_check and v4.bench).
