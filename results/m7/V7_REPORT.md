# AtomSort v7 — final report (test set 3, simulation only)

Full tables: [`V7_BENCHMARK.md`](V7_BENCHMARK.md). Dev tuning: `TUNING3.md` (U-model rule), `TUNING_GAP.md` (gap rule).
v7 frozen at commit 66a4489 before test set 3 (seeds `v7_test3`, registered before use) was evaluated, once.
Metric: charged loss (expected atoms lost while sorting + vacuum loss during planning, τ = 30 s), idle-machine planning
times (performance power profile, one process, one thread), paired bootstrap 95 % CIs.

## What v7 adds

1. **Gap transport (optional hardware model).** AOD traps may travel in the gaps between the rows and columns of static
   traps (idea credited to HiPARS, Winklmann & Schulz 2025; our own implementation, no HiPARS code). Off by default;
   a minimum static-trap pitch (4 µm, assumption) is required; exact clearance check (agrees with dense path sampling on
   152/152 random moves). Gap moves are validated by our legality checker like every other move.
2. **GT3 planner** for that hardware: one pick-up per hole (the minimum), multi-line transfers chosen by an exact
   partial matching with hardware-aware costs, compiled post-merge; ≈ 5 ms at 1,000 atoms, 20–40 ms at 5,000–11,000.
3. **Selector.** On gap hardware: GT3-S up to 6,000 atoms, GT3-L above when κ ≤ 4, else v6. Without gap transport:
   v6 plus a third loading band in the U model. Both tuned on dev only, ≤ 1 % worse than v6 in every dev cell.

## Results on hardware with gap transport (P model)

| test set 3 | v7 vs HiPARS* (W/T/L) | Δ vs HiPARS | v7 vs v6 | v7 vs psca-multi | v7 vs Tetris |
|---|---|---|---|---|---|
| ~1k atoms, 4 named timings × 3 loadings (12 cells) | **0 / 0 / 12** | +0.9 … +8.3 % | 12/0/0 (−27 … −43 %) | 12/0/0 | 12/0/0 |
| 1k–5.5k atoms (36 cells) | 21 / 2 / 13 | −24.8 … +8.3 % | 36/0/0 | 36/0/0 | 36/0/0 |
| 10k–24k atoms (36 cells) | **36 / 0 / 0** | −75.4 … −35.3 % | 4/32/0 | 36/0/0 | 36/0/0 |
| odd-shaped targets (12 cells) | 4 / 0 / 8 | −9.6 … +13.0 % | 12/0/0 | 12/0/0 | — |

\* HiPARS: authors' code; our runs of it are 29 % slower than the paper's reported time (`HIPARS_REPRODUCTION.md`).

- **v7 beats v6, psca-multi and Tetris everywhere on this hardware**, by 27–52 % at ~1k atoms: one pick-up per hole
  instead of shifting stored atoms.
- **Against HiPARS v7 still loses at ~1k atoms** (by 0.9–8.3 %, more on slow timings) and on 8 of 12 odd-shape cells.
  Both are close to the lower bound there (avoidable loss 1.8 vs 1.7 atoms at fast timing, p = 0.55); HiPARS makes
  slightly shorter transfers with the same number of operations, and plans in 4.4 ms vs v7's 5 ms.
- From ~2,800 atoms v7 is ahead in most cells (−2 to −25 %), and **at 10k–24k atoms by 35–75 %**: HiPARS plans for
  0.5–2.2 s there, v7 in 2–40 ms (it runs v6 on slow timings and above ~11k atoms on medium ones, GT3-L otherwise).

## Results on hardware without gap transport (U and P models)

- ~1k atoms, 576 timing cells per model: v7 = v6 (0/576/0 in both models; the new rule changes nothing there); v7 vs
  psca-multi 576/0/0 (U) and 575/0/1 (P); vs the best of the 17 earlier references 576/0/0 in both.
- 1k–24k atoms: v7 beats psca-multi in all 72 P-model cells and in 70 of 72 U-model cells.
- **The U-model selector gap is only partly fixed.** At loading 0.55 the line planner is now used at ~11k atoms on fast
  timing (−14.2 % vs v6, −10.3 % vs psca-multi), but at 16k and 22k atoms κ exceeds the tuned limit (κ grows with the
  number of atoms) and v7 still runs v5's slow planner: psca-multi is better by 11.9 % and 19.7 % there. The rule needs
  a size-normalised κ threshold; this is future work (it was not retuned on test data).

## Closed loop (imaging errors, ~1k atoms, standard hardware)

v7 = v6 in every cell (`results/m6/v6_closedloop_test3.md`).

## Honest summary of where v7 loses

1. HiPARS at ~1,000 atoms on gap hardware (all 12 cells, +0.9 to +8.3 %) and on 8 of 12 odd-shape cells.
2. psca-multi in the U model at loading 0.55, 16k–22k atoms, fast timing (+11.9 %, +19.7 %; selector threshold).
3. Everything is simulation; gap transport assumes that a half-site lane at 4 µm pitch is loss-free beyond the usual
   transport loss (an assumption shared with HiPARS's evaluation).
