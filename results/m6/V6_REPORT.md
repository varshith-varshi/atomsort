# AtomSort v6 — final report (simulation only)

Full tables: [`V6_BENCHMARK.md`](V6_BENCHMARK.md) (test set 2, headline). History: [`V6_BENCHMARK_test1.md`](V6_BENCHMARK_test1.md)
(test set 1). One-page design summary: [`WHAT_CHANGED_v5_to_v6.md`](WHAT_CHANGED_v5_to_v6.md). Gap analysis that motivated
v6: `results/m5/GAP_ANALYSIS.md`; profile: `PROFILE.md`; selector tuning: `TUNING2.md` (dev sets only).

Metric throughout: charged loss E_ch = expected atoms lost while sorting + atoms lost to vacuum while the planner runs
(τ = 30 s), with idle-machine planning times. Δ = v6 relative to the named planner, paired bootstrap 95 % CI;
W/T/L = CI below / spanning / above 0. Scope: 1k–20k atoms (N = 46 … 200 sites per side), U model (one shared
displacement per AOD move) and P model (per-tone displacements), 192 timing settings + 6 named hardware timings.

## Headline (test set 2, seeds `v6_test2`, evaluated once with the frozen round-2 policy)

| | U model | P model |
|---|---|---|
| ~1k atoms, 576 timing cells: v6 vs psca-multi (strongest reference) | **576 / 0 / 0** | **571 / 4 / 1** |
| ~1k atoms: v6 vs the best of the 17 earlier references | 576 / 0 / 0 | 576 / 0 / 0 |
| ~1k atoms: v6 vs v5 (strict CI) | 189 / 0 / 387 | 394 / 137 / 45 |
| ~1k atoms: v6 vs v5, \|Δ\| < 0.1 % counted as a tie | 189 / 387 / 0 | 394 / 182 / 0 |
| 10k–20k atoms (36 cells): v6 vs v5 | 12 / 0 / 24 (all 24 "losses" \|Δ\| < 0.01 %), Δ −32.4 … 0.0 % | **36 / 0 / 0**, Δ −25.8 … −5.0 % |
| 10k–20k atoms: v6 vs psca-multi | 32 / 1 / 3, Δ −20.0 … +22.1 % | **36 / 0 / 0**, Δ −7.0 … −1.0 % |
| 10k–20k atoms: v6 vs Tetris | 36 / 0 / 0, Δ −81.8 … −20.1 % | 36 / 0 / 0, Δ −17.1 … −9.9 % |
| planning time at 20,045 atoms (spec timing, p = 0.5) | v5 1104.6 ms → v6 29.8 ms (**×37.4**, CI 36.7–38.2) | v5 23.4 ms → v6 4.2 ms (×5.5) |
| planning-time scaling exponent (1k–20k atoms) | v5 N^1.75 → v6 N^0.81 | v5 N^0.31 (noisy) → v6 N^0.71 |
| time to first move at 20k atoms | 0.89 ms | 0.70 ms |

The v6-vs-v5 "losses" in the strict count are cells where v6 picks exactly v5's plan and is charged a few
microseconds more selector time; the paired CI resolves that difference (|Δ| ≤ 0.007 %), which is why the table
also gives the count with |Δ| < 0.1 % treated as a tie. In the ~1k-atom timing sweep no cell is worse than v5 by more
than 0.1 %. In the 1k–20k scaling set one cell is: P model, 4,989–5,506 atoms (N = 100), loading 0.6, spec timing,
**+1.7 % [+1.1, +2.2] vs v5** (v6 uses LP4 there; the 1 % guard held on every dev cell) — a real regression,
reported as such.

Speed: v6 is ≥ 10× faster than v5 in the U model from 5k atoms on (×10.9 at 5k, ×16.5 at 10k, ×28.1 at 15k, ×37.4 at
20k). In the P model v5 was already fast (its selector picks lr1 there); v6 is ×3–×35 faster. Same machine, same
arrays, every plan passes the legality checker.

## Where v6 still loses, and why

1. **U model, loading 0.55, 10k–20k atoms, fast (spec) timing: psca-multi is better by +4.3 / +10.4 / +22.1 %**
   (10.9k / 16.4k / 22.0k atoms). v6's selector keeps v5's lr1 at loading ≥ 0.525 in the U model at every size, and
   lr1's planning time (median 0.16–0.81 s at these sizes; psca-multi 8–21 ms, LP4 10–24 ms) is charged as vacuum loss. The line planner LP4 would win there (dev:
   −14 to −29 % vs v5), but the round-2 rule has a single loading threshold, which the tuner put at 0.525 to keep v5's
   win at loading 0.55 below ~10k atoms; a size-dependent threshold was not in the rule's grid. Not retuned on test
   data — this is the first gap for v7. (At the slower timings the same cells are wins: −2 to −13 %.)
2. **P model, one timing setting at ~1k atoms** (15 µs ramps, 15,000 m/s², 0.13 m/s velocity cap, p = 0.5):
   +4.5 % [3.8, 5.2] vs psca-multi (v6 picks core there).
3. **Non-rectangular targets vs psca-multi:** P spec zones2 +3.6 %, checker +6.5 %; U darmstadt zones2 +16.1 %,
   checker +17.8 %; U barredo rect20x40 +22.2 % (v6 uses v5's core / lr1 there; v6 = v5 within 0.1 % on these
   cells). Over the 30 shape × timing × model cells v6 beats psca-multi in 21, ties 4 and loses these 5 (ring: −12 to −42 %).
4. **Closed loop, U model, p = 0.5, spec timing:** v6 loses 9.3 % [4.9, 13.9] more atoms than v5 over the repair
   rounds and fills defect-free less often (0.13 vs 0.23), because LP2 (chosen there) leaves more defects for the
   repair rounds under imaging errors; at the Darmstadt timing (same cell) v6 loses fewer atoms (−6.5 %) but also
   fills defect-free less often (0.07 vs 0.15). In every other closed-loop cell v6 is better than or tied with v5, and
   it loses fewer atoms than psca-multi and the best Tetris in all 18 cells.

5. **P model, ~5k atoms, loading 0.6, spec timing: +1.7 % vs v5** (see above).

## What changed in the evaluation, honestly

- **Test set 1** (seeds `v6_test`, round-1 policy: κ and size only) beat every reference but lost to v5 at loading 0.6
  in the U model by up to 11.0 % (U: 165 cells worse than v5 by > 0.1 %). That run exposed the selector problem; the
  rule was redesigned on dev data only (loading feature + 1 % per-cell guard vs v5), frozen (commit 9d3f531) and
  evaluated once on test set 2. Test set 1 is reported in `V6_BENCHMARK_test1.md`; its 10k–20k timing was stopped
  because it overlapped the test-set-2 planning jobs (not idle), so test set 1 has no scaling section.
- **Power profile.** The first timing run of test set 2 was made with the laptop in the `power-saver` power profile:
  every planner was ~2× slower than on the dev sets (archived, unused, in `powersaver_test2/`). The timing was repeated
  in the `performance` profile, whose timings match the dev timings (LP3, U, ~1k atoms: 1.04 ms vs 1.08 ms on dev).
  Plans and policy were unchanged; only planning times were re-measured. All numbers above are from the repeat.
- **Odd-shape v5 timing.** The first report charged v5 0 ms of planning on non-rectangular targets (its time had not
  been measured, and a default of 0 was used). v5's time is now measured and the default removed; this changed only
  the v6-vs-v5 column of the shape table (from +1.5 % to ±0.0 %).

## Ablation (test set 2; each line-planner variant alone, no selector)

Charged loss at ~1k atoms (spec / Barredo timing) and ~15.5k atoms (spec):

| variant | U 1k spec | U 1k barredo | P 1k spec | U 15.5k spec | P 15.5k spec |
|---|---|---|---|---|---|
| psca-multi (lean PSCA) | 16.90 | 40.92 | 14.83 | 1030.9 | 364.8 |
| + hole-first row order + min-movers column map (PSCA execution) | 16.29 | 39.56 | 14.29 | 1000.3 | 350.2 |
| LP2 (rows collapsed, v5's line engine) | 16.01 | 35.54 | 14.30 | 1211.2 | 355.6 |
| LP3 (compiled executor + nested-line merging) | 16.00 | 36.39 | 14.29 | 923.2 | 350.2 |
| LP4 (+ orientation choice) | **15.78** | 35.79 | **14.08** | **919.5** | **349.5** |

Hole-first row order is the main source of the gain over PSCA (−3.6 % at 1k, −4.0 % at 15.5k in the P model). In the
U model the merging executor matters most at scale: LP3 is −10.4 % vs psca-multi at 15.5k atoms, while LP2 is +17.5 %
(its engine's planning time). The minimal-movers column map and the collapse of rows to one move per line change the
loss by < 0.5 %; they guarantee at most one pick-up per atom per phase and make the column phase fast.

## Avoidable loss

Lower bound per array: LB = LB_h + (n − LB_h)(1 − e^(−T_min/τ)), with LB_h from the hand-off count and an
earth-mover bound on the transport (exact EMD up to 10^7 matrix entries, otherwise a nearest-spare relaxation, which is
58–74 % of the exact EMD where both are available, so the bound is loose at 10k–20k atoms). At ~1k atoms, P model,
spec timing, p = 0.55: E_ch(v6) = 13.9, LB = 6.2, avoidable 7.8 (v5 7.9, psca-multi 8.5). At 22k atoms (P, spec):
avoidable 364 (v5 461, psca-multi 383).

## What did not work

- A generalised rank-1 move cover (`atomsort/v6/mt2.py`): no gain over the line planner, kept as a dead end.
- Exact merging (`lp3-exact`) vs the fast nested-line rule: no loss benefit, slower.
- Round-1 selector (κ and size only): hid the U-model loading-0.6 regression behind average regret (test set 1).
- A size-dependent loading threshold was not in the round-2 grid; that is why gap 1 above remains.
