# Profile of AtomSort v5 (frozen) and references from ~1k to ~100k atoms (Step 0 of v6)

DEV data only: random loading p = 0.5, centred square target of side 0.6 N, seeds 510000+ (never used for the final test set). One planner run per (planner, model, array, timing) in a fresh process after a warm-up plan on a small array; planning time is a single wall-clock measurement on a 16-thread laptop CPU (i7-13620H) while other light work ran, so treat it as indicative (the final benchmark uses idle medians). Charged loss with tau = 30 s. Script: `python -m experiments.m6.profile_scale` (+ `--report`). Scope: ~1k to ~20k atoms (N = 45 to 200); runs at 50k-100k atoms were made before the scope changed and are not reported.

## Medians per size

| planner | model | timing | N | atoms | runs | plan ms | moves | pick-ups | sort ms | E_ch | E_ch / atoms | S1 choice | peak RSS MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| psca-multi | P | spec | 45 | 1000 | 3 | 0.3 | 45 | 1043 | 7.9 | 15.7 | 1.57 % | psca-multi | 180 |
| psca-multi | P | spec | 71 | 2515 | 3 | 0.6 | 71 | 2627 | 15.0 | 46.1 | 1.83 % | psca-multi | 180 |
| psca-multi | P | spec | 100 | 4984 | 3 | 1.0 | 98 | 5187 | 24.1 | 103.8 | 2.08 % | psca-multi | 180 |
| psca-multi | P | spec | 141 | 9934 | 3 | 1.6 | 136 | 10418 | 39.3 | 260.7 | 2.62 % | psca-multi | 181 |
| psca-multi | P | spec | 200 | 19877 | 2 | 2.9 | 192 | 20925 | 64.7 | 659.5 | 3.32 % | psca-multi | 182 |
| psca-multi | U | spec | 45 | 1000 | 3 | 1.3 | 506 | 1043 | 68.9 | 17.7 | 1.77 % | psca-multi | 180 |
| psca-multi | U | spec | 71 | 2515 | 3 | 3.0 | 1237 | 2627 | 196.1 | 61.2 | 2.43 % | psca-multi | 180 |
| psca-multi | U | spec | 100 | 4984 | 3 | 6.7 | 2417 | 5187 | 427.0 | 169.8 | 3.41 % | psca-multi | 181 |
| psca-multi | U | spec | 141 | 9934 | 3 | 12.4 | 4800 | 10418 | 994.7 | 566.5 | 5.70 % | psca-multi | 182 |
| psca-multi | U | spec | 200 | 19877 | 2 | 29.7 | 9534 | 20925 | 2288.5 | 2050.3 | 10.31 % | psca-multi | 184 |
| tetris | P | spec | 45 | 1000 | 3 | 1.4 | 60 | 1206 | 9.5 | 16.8 | 1.68 % | tetris | 179 |
| tetris | P | spec | 71 | 2515 | 3 | 2.5 | 96 | 3333 | 18.4 | 52.9 | 2.10 % | tetris | 179 |
| tetris | P | spec | 100 | 4984 | 3 | 3.8 | 133 | 6653 | 28.7 | 119.4 | 2.40 % | tetris | 180 |
| tetris | P | spec | 141 | 9934 | 3 | 5.9 | 189 | 13671 | 47.4 | 288.1 | 2.90 % | tetris | 180 |
| tetris | P | spec | 200 | 19877 | 2 | 9.3 | 266 | 27675 | 77.7 | 707.3 | 3.56 % | tetris | 182 |
| tetris | U | spec | 45 | 1000 | 3 | 4.8 | 517 | 1206 | 67.3 | 18.8 | 1.88 % | tetris | 179 |
| tetris | U | spec | 71 | 2515 | 3 | 34.2 | 1344 | 3333 | 204.2 | 70.3 | 2.80 % | tetris | 180 |
| tetris | U | spec | 100 | 4984 | 3 | 238.6 | 2538 | 6653 | 435.0 | 223.5 | 4.48 % | tetris | 182 |
| tetris | U | spec | 141 | 9934 | 3 | 1957.8 | 5215 | 13671 | 1016.1 | 1214.5 | 12.23 % | tetris | 185 |
| tetris | U | spec | 200 | 19877 | 2 | 15928.3 | 10342 | 27675 | 2330.3 | 10276.2 | 51.70 % | tetris | 191 |
| v5 | P | barredo | 45 | 1000 | 3 | 15.5 | 60 | 1154 | 106.7 | 20.0 | 2.00 % | lr1 | 185 |
| v5 | P | barredo | 71 | 2515 | 3 | 17.0 | 96 | 3236 | 198.0 | 67.9 | 2.70 % | lr1 | 185 |
| v5 | P | barredo | 100 | 4984 | 3 | 19.3 | 133 | 6446 | 303.9 | 165.1 | 3.31 % | lr1 | 185 |
| v5 | P | barredo | 141 | 9934 | 3 | 25.6 | 189 | 13369 | 489.1 | 433.1 | 4.36 % | lr1 | 186 |
| v5 | P | barredo | 200 | 19877 | 2 | 47.7 | 266 | 27266 | 786.0 | 1176.6 | 5.92 % | lr1 | 188 |
| v5 | P | spec | 45 | 1000 | 3 | 24.0 | 235 | 847 | 39.2 | 16.0 | 1.60 % | core | 185 |
| v5 | P | spec | 71 | 2515 | 3 | 66.7 | 399 | 2121 | 83.0 | 54.0 | 2.15 % | core | 186 |
| v5 | P | spec | 100 | 4984 | 3 | 20.2 | 133 | 6446 | 29.0 | 120.4 | 2.42 % | lr1 | 185 |
| v5 | P | spec | 141 | 9934 | 3 | 26.3 | 189 | 13369 | 47.7 | 292.2 | 2.94 % | lr1 | 186 |
| v5 | P | spec | 200 | 19877 | 2 | 47.8 | 266 | 27266 | 78.0 | 729.4 | 3.67 % | lr1 | 188 |
| v5 | U | barredo | 45 | 1000 | 3 | 18.4 | 415 | 1154 | 635.0 | 37.2 | 3.72 % | lr1 | 184 |
| v5 | U | barredo | 71 | 2515 | 3 | 31.4 | 1120 | 3236 | 1913.5 | 205.8 | 8.18 % | lr1 | 184 |
| v5 | U | barredo | 100 | 4984 | 3 | 74.7 | 2070 | 6446 | 3887.4 | 719.7 | 14.44 % | lr1 | 185 |
| v5 | U | barredo | 141 | 9934 | 3 | 272.2 | 4354 | 13369 | 9221.4 | 2915.9 | 29.35 % | lr1 | 188 |
| v5 | U | barredo | 200 | 19877 | 2 | 1421.1 | 8826 | 27266 | 21078.0 | 11272.0 | 56.71 % | lr1 | 193 |
| v5 | U | spec | 45 | 1000 | 3 | 26.0 | 463 | 847 | 71.7 | 17.0 | 1.70 % | core | 185 |
| v5 | U | spec | 71 | 2515 | 3 | 45.5 | 1175 | 2121 | 221.1 | 63.3 | 2.52 % | core | 186 |
| v5 | U | spec | 100 | 4984 | 3 | 110.2 | 2350 | 4113 | 508.5 | 197.0 | 3.95 % | core | 187 |
| v5 | U | spec | 141 | 9934 | 3 | 278.8 | 4354 | 13369 | 869.5 | 636.3 | 6.41 % | lr1 | 190 |
| v5 | U | spec | 200 | 19877 | 2 | 1247.2 | 8826 | 27266 | 2029.3 | 2714.9 | 13.66 % | lr1 | 195 |

## Fitted scaling exponents (log-log least squares over all sizes available, vs number of atoms)

| planner | model | timing | planning time | sort time | moves | pick-ups | sizes |
|---|---|---|---|---|---|---|---|
| psca-multi | P | spec | N^0.71 ± 0.03 | N^0.70 ± 0.00 | N^0.48 ± 0.00 | N^1.00 ± 0.00 | 1000–19877 |
| psca-multi | U | spec | N^1.05 ± 0.03 | N^1.17 ± 0.01 | N^0.98 ± 0.00 | N^1.00 ± 0.00 | 1000–19877 |
| tetris | P | spec | N^0.62 ± 0.01 | N^0.70 ± 0.01 | N^0.50 ± 0.00 | N^1.05 ± 0.01 | 1000–19877 |
| tetris | U | spec | N^2.74 ± 0.12 | N^1.18 ± 0.01 | N^1.00 ± 0.01 | N^1.05 ± 0.01 | 1000–19877 |
| v5 | P | barredo | N^0.35 ± 0.09 | N^0.67 ± 0.01 | N^0.50 ± 0.00 | N^1.05 ± 0.01 | 1000–19877 |
| v5 | P | spec | N^0.07 ± 0.25 | N^0.12 ± 0.21 | N^-0.06 ± 0.20 | N^1.19 ± 0.06 | 1000–19877 |
| v5 | U | barredo | N^1.45 ± 0.22 | N^1.17 ± 0.02 | N^1.02 ± 0.01 | N^1.05 ± 0.01 | 1000–19877 |
| v5 | U | spec | N^1.28 ± 0.17 | N^1.10 ± 0.04 | N^0.98 ± 0.01 | N^1.19 ± 0.07 | 1000–19877 |

(N here = number of atoms. Literature reference points: Tetris reports ~N^1.03 parallel displacements and PSCA ~N^0.39–0.48 moves in their own settings; see results/m4/PSCA_REPRODUCTION.md.)

## Where v5 spends its planning time (cProfile, one plan after warm-up, functions by own time)

**N = 141 (U model, spec timing; S1 chose lr1; total profiled 420 ms)**

| function | own time ms | cumulative ms | calls |
|---|---|---|---|
| `atomsort/planners/lines_nb.py:313 execute_phase_fast` | 352.0 | 377.9 | 2 |
| `.venv/lib/python3.12/site-packages/llvmlite/binding/ffi.py:210 __call__` | 14.8 | 26.1 | 1019 |
| `atomsort/planners/lines.py:503 execute_line_phase` | 8.4 | 398.1 | 2 |
| `atomsort/model/move.py:53 fast` | 6.7 | 7.6 | 4277 |
| `atomsort/planners/lines.py:93 assign_balanced_rows` | 3.9 | 18.8 | 1 |
| `~:0 <method 'tolist' of 'numpy.ndarray' objects>` | 2.8 | 2.8 | 12831 |
| `.venv/lib/python3.12/site-packages/numba/core/serialize.py:30 _numba_unpickle` | 2.6 | 2.7 | 13019 |
| `.venv/lib/python3.12/site-packages/numba/core/event.py:243 notify` | 1.3 | 3.2 | 2046 |
| `atomsort/planners/planners.py:30 _two_phase` | 1.3 | 419.9 | 1 |
| `.venv/lib/python3.12/site-packages/numba/core/event.py:209 broadcast` | 1.2 | 4.6 | 2046 |
| `atomsort/planners/lines.py:41 line_map` | 1.2 | 11.4 | 188 |
| `.venv/lib/python3.12/site-packages/numba/core/event.py:404 end_event` | 1.0 | 4.6 | 1023 |

**N = 141 (P model, spec timing; S1 chose lr1; total profiled 22 ms)**

| function | own time ms | cumulative ms | calls |
|---|---|---|---|
| `atomsort/planners/lines_nb.py:313 execute_phase_fast` | 9.2 | 9.3 | 2 |
| `atomsort/planners/lines.py:93 assign_balanced_rows` | 4.0 | 9.1 | 1 |
| `atomsort/planners/lines.py:41 line_map` | 1.3 | 1.6 | 188 |
| `.venv/lib/python3.12/site-packages/numpy/_core/_methods.py:96 _clip` | 0.9 | 1.3 | 206 |
| `atomsort/planners/lines.py:503 execute_line_phase` | 0.6 | 10.7 | 2 |
| `~:0 <method 'reduce' of 'numpy.ufunc' objects>` | 0.5 | 0.5 | 258 |
| `.venv/lib/python3.12/site-packages/numpy/_core/numeric.py:675 flatnonzero` | 0.4 | 1.3 | 230 |
| `atomsort/planners/lines.py:270 assign_columns` | 0.4 | 1.7 | 1 |
| `.venv/lib/python3.12/site-packages/numpy/_core/fromnumeric.py:48 _wrapfunc` | 0.3 | 2.3 | 539 |
| `~:0 <method 'tolist' of 'numpy.ndarray' objects>` | 0.3 | 0.3 | 564 |
| `.venv/lib/python3.12/site-packages/numpy/_core/getlimits.py:399 __init__` | 0.3 | 0.3 | 412 |
| `atomsort/model/move.py:53 fast` | 0.3 | 0.3 | 188 |

**N = 200 (U model, spec timing; S1 chose lr1; total profiled 1770 ms)**

| function | own time ms | cumulative ms | calls |
|---|---|---|---|
| `atomsort/planners/lines_nb.py:313 execute_phase_fast` | 1710.5 | 1715.0 | 2 |
| `atomsort/planners/lines.py:503 execute_line_phase` | 16.3 | 1752.6 | 2 |
| `atomsort/model/move.py:53 fast` | 11.9 | 13.7 | 8874 |
| `~:0 <method 'tolist' of 'numpy.ndarray' objects>` | 5.4 | 5.4 | 26622 |
| `atomsort/planners/lines.py:93 assign_balanced_rows` | 4.8 | 10.8 | 1 |
| `.venv/lib/python3.12/site-packages/numba/core/serialize.py:30 _numba_unpickle` | 4.5 | 4.5 | 26887 |
| `atomsort/planners/planners.py:30 _two_phase` | 3.3 | 1769.7 | 1 |
| `atomsort/planners/lines.py:41 line_map` | 2.0 | 2.3 | 265 |
| `~:0 <built-in method __new__ of type object at 0xa44b40>` | 1.8 | 1.8 | 8874 |
| `~:0 <method 'append' of 'list' objects>` | 1.4 | 1.4 | 8874 |
| `.venv/lib/python3.12/site-packages/numpy/_core/_methods.py:96 _clip` | 1.0 | 1.4 | 290 |
| `~:0 <built-in method builtins.len>` | 0.9 | 0.9 | 8876 |

**N = 200 (P model, spec timing; S1 chose lr1; total profiled 52 ms)**

| function | own time ms | cumulative ms | calls |
|---|---|---|---|
| `atomsort/planners/lines_nb.py:313 execute_phase_fast` | 34.0 | 34.2 | 2 |
| `atomsort/planners/lines.py:93 assign_balanced_rows` | 5.1 | 11.7 | 1 |
| `atomsort/planners/lines.py:41 line_map` | 2.2 | 2.6 | 265 |
| `atomsort/planners/lines.py:503 execute_line_phase` | 1.2 | 36.6 | 2 |
| `.venv/lib/python3.12/site-packages/numpy/_core/_methods.py:96 _clip` | 1.1 | 1.6 | 290 |
| `~:0 <method 'reduce' of 'numpy.ufunc' objects>` | 0.7 | 0.7 | 359 |
| `atomsort/planners/lines.py:270 assign_columns` | 0.6 | 3.1 | 1 |
| `~:0 <method 'tolist' of 'numpy.ndarray' objects>` | 0.5 | 0.5 | 795 |
| `.venv/lib/python3.12/site-packages/numpy/_core/numeric.py:675 flatnonzero` | 0.5 | 1.8 | 324 |
| `.venv/lib/python3.12/site-packages/numpy/_core/fromnumeric.py:48 _wrapfunc` | 0.4 | 2.9 | 759 |
| `.venv/lib/python3.12/site-packages/numpy/_core/getlimits.py:399 __init__` | 0.4 | 0.4 | 580 |
| `atomsort/model/move.py:53 fast` | 0.3 | 0.4 | 265 |

