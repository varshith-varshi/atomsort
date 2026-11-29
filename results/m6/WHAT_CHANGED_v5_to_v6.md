# What changed from v5 to v6, and why (one page)

**Why a v6 at all.** Adding the Loh lab's PSCA as reference #18 showed that a lean reading of it (`psca-multi`) beats v5
in the per-tone (P) model on slow hardware and above ~2,500 atoms. The gap analysis on the development sets
(`results/m5/GAP_ANALYSIS.md`) found two causes: where v5's selector chose lr1, its water-filling row phase made 10–20 %
more pick-ups than necessary; where it chose its relay core, the plan needed many sequential AOD moves (253 instead of 48
at 1,000 atoms), whose vacuum cost dominates when ramps are slow. Profiling (`results/m6/PROFILE.md`) also showed that
v5's planning time at 10k–20k atoms (26 ms to 1.2 s) is almost all one function, the general rank-1 move cover.

**What is new (each change, and why it lowers charged loss).**

| change | what it does | why it helps |
|---|---|---|
| Line planner (LP) | PSCA's two-phase structure (rows give columns what they lack, then columns compress), one AOD move per line, order-preserving (collision-free by construction) | few moves, so little vacuum loss during sorting |
| Hole-first row order | rows with the most empty target sites are sorted first, so a transferred atom tends to land directly on a hole | fewer atoms shifted later in the column phase → ~3 % fewer pick-ups; the main source of the gain over PSCA |
| One map per row | all row sweeps composed into one order-preserving map, executed once | no atom picked up twice in the row phase (a guarantee; measured gain ≈ 0) |
| Minimal-movers column map, O(k log k) | column map weights a pick-up as 10 sites of transport; for contiguous targets the optimum is found from prefix sums | slightly fewer pick-ups; mainly makes the column phase fast |
| Compiled executor with nested-line merging (U model) | splits each line into equal-displacement waves in linear time; lines whose groups nest share one AOD move | ~15 % fewer moves than PSCA in the U model → shorter sorting; ~50× faster than v5's general engine at 20k atoms |
| Orientation choice (LP4) | plans rows-first and columns-first, keeps the lower first-order loss | removes per-array bad luck: 0.4–1.5 % lower loss |
| Pipelined output | the global row assignment is done first; after it the first moves are known | moves can start while the rest is planned (time to first move reported) |
| Selector v6 (round 2) | picks among v5's core, lr1, LP2, LP4 from the move model, the hardware's move-overhead ratio κ, the number of atoms and the **loading fraction** (from the image); tuned on dev sets only with a **1 % per-cell guard** against v5 | uses the line planner where it wins and keeps v5's planners where they win (high loading in the U model) |
| Odd-shape fix | the selector never hands a non-rectangular target to a rectangle-only planner | v5 crashed in 226 of 900 such cases; v6 plans all |

**What did not change.** The physics model (legality rules, time and loss models), the metrics (charged loss with
planning time charged as vacuum loss), the reference planners, and v5's own planners (used unchanged inside v6).

**How it was evaluated (and the one thing that went wrong).** Everything was tuned on development sets only. A first
frozen selector (κ and array size only) was evaluated once on test set 1; it beat every reference but lost to v5 at
loading 0.6 in the U model (by up to 11 %), because average regret hid those cells. The rule was redesigned on the
development sets only (loading feature + per-cell guard), frozen and committed, and evaluated once on a fresh test set 2.
All headline numbers come from test set 2; test set 1 is reported as the run that exposed the selector problem.

**Result (test set 2, the only numbers quoted as headline; `V6_REPORT.md`).** At ~1k atoms over 576 timing cells v6
beats psca-multi in 576 (U) and 571 (P) cells and the best of the 17 earlier references in all 576; it is never more
than 0.1 % worse than v5 there. At 10k–20k atoms v6 beats v5 by 5–26 % in all 36 P-model cells and psca-multi by
1–7 %; in the U model it is up to 32 % better than v5 at loading 0.5 and identical to v5 above. Planning is ×37 faster
than v5 at 20k atoms in the U model (1.10 s → 30 ms; exponent N^1.75 → N^0.81) and ×5.5 in the P model (23 → 4.2 ms).
**Where it loses:** U model, loading 0.55, 10k–20k atoms, fast timing (psca-multi +4 to +22 %, because the selector keeps
v5's slow lr1 there); P model ~5k atoms, loading 0.6, spec timing (+1.7 % vs v5); five odd-shape cells vs psca-multi
(+4 to +22 %); and closed-loop fill success at U, p = 0.5 on fast timings. These are the starting points for v7.
