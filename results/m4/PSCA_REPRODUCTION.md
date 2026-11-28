# PSCA reproduction (fidelity check, Step 1)

Tian et al., *Parallel assembly of arbitrary defect-free atom arrays with a multitweezer algorithm*, PRApplied 19, 034048 (2023), arXiv:2209.08038. Our implementation: `atomsort/planners/psca.py`. Script: `python -m experiments.m4.psca_reproduction` → `results/m4/psca_reproduction.json`.

Move = one AOD move (one row or column, at most DOP mobile tweezers), the paper's unit. Per-tone (P) move model, square lattice (the paper's lattice is triangular; in lattice coordinates the two AOD axes play the same role, so move *counts* are unaffected, only physical distances). No loss, no timing. 10000 random loadings per point (as in the paper), mean ± standard error.

## 1. 15 × 15 target from a 20 × 20 base, 75 % loading (paper Fig. 2c)

| DOP | paper | ours (default reading) | difference | target filled |
|---|---|---|---|---|
| 2 | 160.0(2) | 138.65 ± 0.14 | -13.3 % | 1.0000 |
| 3 | 110 (read off Fig. 2c) | 95.71 ± 0.10 | -13.0 % | 1.0000 |
| 4 | — | 76.12 ± 0.08 | — | 1.0000 |
| 5 | 65 (read off Fig. 2c) | 61.92 ± 0.07 | -4.7 % | 1.0000 |
| 7 | — | 49.25 ± 0.06 | — | 1.0000 |
| 10 | 40 (read off Fig. 2c) | 40.66 ± 0.05 | +1.7 % | 1.0000 |
| 15 | 29.61(3) | 26.85 ± 0.04 | -9.3 % | 1.0000 |
| 20 | — | 26.85 ± 0.04 | — | 1.0000 |
| unlimited | — | 26.85 ± 0.04 | — | 1.0000 |

Largest deviation from the paper over the five DOPs it reports: **13.3 %** (criterion: ≤ ~15 %).

### Which reading of the row-sorting step

The paper describes row sorting in words only (Sec. III A): rows nearest half-filled first, each row sort "aims to help the columns that are most in need of atoms", and afterwards "each column has the same number of atoms as required". Two details are open: how many atoms one row sort transfers, and whether surplus atoms of target columns are also pushed out (exact balance). We implemented four readings and chose, BEFORE any benchmark run, the one that reproduces Fig. 2c:

| reading | DOP 2 | 3 | 5 | 10 | 15 | worst deviation |
|---|---|---|---|---|---|---|
| calibrated (one transfer/row, exact balance) [default] | 138.7 | 95.7 | 61.9 | 40.7 | 26.9 | 13 % |
| one transfer/row, deficit-only | 120.3 | 83.8 | 55.1 | 36.6 | 26.2 | 25 % |
| all transfers/row, exact balance | 124.3 | 85.2 | 54.4 | 34.8 | 21.4 | 28 % |
| all transfers/row, deficit-only [psca-multi] | 109.9 | 75.8 | 49.0 | 31.3 | 20.4 | 31 % |
| paper | 160.0 | ~110 | ~65 | ~40 | 29.61 | |

Only the default reading is within 15 % at every DOP. The others need *fewer* moves than the paper reports, so they are not weaker variants of PSCA. The loosest one (`psca-multi`: every transfer a row allows, deficits only) is benchmarked alongside the default, and "best PSCA" is the best of all variants and DOPs.

The remaining gap at low DOP (ours −13 % at DOP 2 and 3) means that the paper's line moves carry slightly more atoms than ours. The most likely cause is that our row sort shifts fewer atoms per transfer: we take the donor nearest the receiving column (the paper does not say how it picks donors). At DOP ≥ 5 the agreement is within 10 %.

## 2. Scaling of the number of moves with target size N = L² (75 % loading; paper Fig. 2b)

The paper gives no base-array size for this sweep; we keep its 20 : 15 ratio (base side = round(4L/3)). 2000 loadings per point. Exponent b from fits over N = 16…400 (L = 4…20), ± standard error: pure power law moves = a N^b, and power law with offset moves = a N^b + c.

| reading | DOP | b (pure power) | b (with offset) | moves at N = 100 / 225 / 400 | paper |
|---|---|---|---|---|---|
| calibrated (one transfer/row, exact balance) [default] | 15 | 0.693 ± 0.026 | 1.23 ± 0.10 | 17.8 / 27.0 / 53.7 | 0.48(2); ≈ 16 / ≈ 25 / ≈ 35 read off Fig. 2b |
| calibrated (one transfer/row, exact balance) [default] | unlimited | 0.597 ± 0.012 | 0.53 ± 0.06 | 17.8 / 26.9 / 36.0 | 0.48(2); ≈ 16 / ≈ 25 / ≈ 35 read off Fig. 2b |
| all transfers/row, deficit-only [psca-multi] | 15 | 0.669 ± 0.025 | 1.19 ± 0.10 | 13.9 / 20.4 / 40.3 | 0.48(2); ≈ 16 / ≈ 25 / ≈ 35 read off Fig. 2b |
| all transfers/row, deficit-only [psca-multi] | unlimited | 0.573 ± 0.013 | 0.44 ± 0.04 | 13.9 / 20.4 / 26.9 | 0.48(2); ≈ 16 / ≈ 25 / ≈ 35 read off Fig. 2b |

With DOP 15, targets wider than 15 sites need two moves per column compression, so above N = 225 the count jumps (≈ 53 moves at N = 400). The paper's Fig. 2b shows ≈ 35 at N = 400, which matches our unlimited-DOP numbers. The paper's "up to 15 simultaneous mobile tweezers" most likely describes how many were used at N = 225, not a cap applied at every N.

## 3. Scaling in the MTA1 comparison (55 % loading, Ebadi et al. 2021 geometry; paper Fig. 3a)

The paper gives only "the geometry and initial loading probability (55 %) from Ref. [1]" (target rows interleaved with reservoir rows, about 2 sites per target site). PSCA uses a compact central target, so we tried three base geometries with that 2 : 1 site ratio. We also read the paper's 17 PSCA points off Fig. 3a and fitted them with exactly the same procedure.

| points | b (pure power) | b (with offset) | moves at N = 16 / 100 / 225 / 400 | filled at N = 400 |
|---|---|---|---|---|
| **paper, read off Fig. 3a** | 0.508 ± 0.008 | 0.39 ± 0.00 | 6.2 / 17.4 / 25.5 / 33.1 | — |
| ours: 2L rows x L cols, target on alternate rows (MTA1 layout) | DOP unlimited | 0.566 ± 0.006 | 0.47 ± 0.01 | 4.7 / 14.4 / 22.3 / 29.8 | 0.999 |
| ours: 2L rows x L cols, target on alternate rows (MTA1 layout) | DOP 15 | 0.601 ± 0.009 | 0.77 ± 0.05 | 4.7 / 14.4 / 22.3 / 35.7 | 0.999 |
| ours: 2L rows x L cols | DOP unlimited | 0.566 ± 0.006 | 0.47 ± 0.01 | 4.7 / 14.4 / 22.3 / 29.8 | 0.999 |
| ours: 2L rows x L cols | DOP 15 | 0.697 ± 0.032 | 1.33 ± 0.11 | 4.7 / 14.4 / 22.3 / 48.2 | 0.999 |
| ours: 2L rows x (L+2) cols | DOP unlimited | 0.598 ± 0.003 | 0.65 ± 0.00 | 7.0 / 20.2 / 33.2 / 47.8 | 1.000 |
| ours: 2L rows x (L+2) cols | DOP 15 | 0.698 ± 0.030 | 1.23 ± 0.09 | 7.0 / 20.2 / 33.2 / 67.1 | 1.000 |
| ours: square, side round(sqrt(2) L) | DOP unlimited | 0.858 ± 0.008 | 0.94 ± 0.04 | 7.1 / 32.9 / 67.0 / 112.5 | 0.943 |
| ours: square, side round(sqrt(2) L) | DOP 15 | 0.899 ± 0.017 | 1.18 ± 0.05 | 7.1 / 32.9 / 67.0 / 130.8 | 0.943 |

The paper states N^0.388(2). A pure power-law fit to its own plotted points does not give that number (row "paper, read off"), so the quoted exponent must come from a different fit, most likely one with an offset. The fair test is therefore our points against the paper's points, fitted the same way.

## Note on the task statement

The task asked for "≈ N^0.39 for compact arrays at 75 % loading". In the paper, N^0.388(2) is the PSCA exponent in the MTA1 comparison (55 % loading, Ebadi geometry, Fig. 3a). For compact arrays at 75 % loading (Fig. 2b) the paper reports N^0.48(2). We followed the paper and report both (logged in DEVIATIONS.md).
