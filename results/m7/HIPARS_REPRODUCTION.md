# HiPARS reproduction (authors' code)

Winklmann & Schulz, *HiPARS: Highly-Parallel Atom Rearrangement Sequencer*, IEEE QCE 2025, arXiv:2509.12083. Code: https://github.com/jonaswinklmann/resorting (commit 6322030, LGPL-2.1), built unchanged in `external/resorting`. Script: `experiments/m7/hipars_repro.py`.

Procedure = the authors' benchmark (`resorting_cpp/test/main.cpp`, iteration 8): target n_t sites, total array 1.5× the target side, filling f, cost offset 120 µs, linear cost 4.49/0.55 µs per site, 16 × 16 tones, ≤ 256 traps, `scripts/sortingConfig.cfg` otherwise. Execution time t_m(d) = 120 µs + 4.49 µm × d / v per move, d = Σ over sub-steps of the Euclidean norm of the largest row and column displacement.

| case | n_t | f | success | moves | distance (sites) | exec. time, v = 0.13 µm/µs (ms) | v = 0.55 (ms) | planning (ms) |
|---|---|---|---|---|---|---|---|---|
| headline_400_f075 | 400 | 0.75 | 1.000 | 17.3 ± 1.1 | 145 | 7.08 ± 0.49 | 3.26 | 3.83 |
| runtime_225_f075 | 225 | 0.75 | 1.000 | 11.6 ± 0.9 | 79 | 4.13 ± 0.36 | 2.04 | 2.02 |
| f050_400 | 400 | 0.5 | 0.997 | 20.3 ± 1.1 | 241 | 10.77 ± 0.76 | 4.41 | 4.91 |
| no_between_400_f075 | 400 | 0.75 | 0.000 | nan ± nan | nan | nan ± nan | nan | 0.03 |

**Headline check:** paper ≈ 5.5 ms for n_t = 400, f = 0.75 at v = 0.13 µm/µs; ours 7.08 ms (+28.8 %). Planning time at n_t = 225, f = 0.75: paper ≈ 2.8 ms (i7-1165G7); ours 2.02 ms (i7-13620H).

## Investigation of the +28.8 % deviation (criterion ≤ ~15 %)

All variants: n_t = 400 or 225, f = 0.75 / 0.5, total side 1.5 × target side, 300 random arrays each.

| build | settings | exec. time n_t = 400, f = 0.75 (ms, v = 0.13) | moves | success | planning (ms) |
|---|---|---|---|---|---|
| current HEAD 6322030 | repo config, cost 4.49/0.55 | 7.08 | 17.3 | 1.000 | 3.8 |
| current HEAD | cost 4.49/0.13 (the reported time function) | 7.09 | 19.1 | 1.000 | 4.6 |
| current HEAD | no atom moved twice | 7.09 | 17.2 | 1.000 | 3.8 |
| current HEAD | distance = max(row, col) instead of Euclidean | 6.82 | — | — | — |
| paper-era 774f18b (2025-07-25) | 120 µs, 4.49/0.55, empty trap onto occupied allowed, single move per atom | 5.81 | 16.0 | **0.27** | 46 |
| paper-era 774f18b | same, multiple moves per atom | 5.20 | 15.5 | **0.20** | 58 |

The paper reports ≈ 5.5 ms, ≈ 2.8 ms planning at n_t = 225 and a success rate that equals the probability of having
enough atoms (≈ 1 here). The current code matches the success rate and the planning time but its sequences take 29 %
longer; the paper-era code with the settings the paper states matches the execution time (−5.5 to +5.6 %) but fails
on 73–80 % of the arrays and plans 15–20× slower, so those cannot be the settings behind the paper's figures. The
exact paper configuration is not recoverable from the repository (its benchmark driver `test/main.cpp` was added in
2026-08). **Decision:** we use the authors' current code unchanged (it is what they distribute and maintain) and report
the 29 % deviation in execution time; the reproduction criterion is therefore met only for success rate and planning
time, not for execution time. Both builds stay in `external/` for inspection.

**Hardware model.** HiPARS's composite moves first shift the traps half a site diagonally so that atoms travel in the
gaps between rows and columns of static traps. With `allowMovesBetweenRows = allowMovesBetweenCols = false` (our
lattice-line move model) the current code finds no solution on any array (success 0). HiPARS is therefore compared in
its own model: its plans are evaluated with our loss and time models (one pick-up and drop per carried atom per
composite move, transport per sub-step), and the comparison is marked as a different hardware model.
