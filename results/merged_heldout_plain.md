# Merged held-out acceptance report (plain)

Inputs: results/v4_large_heldout_raw.csv + results/large_heldout_raw.csv (v1 references incl. atommovr). exp_losses = plain (no planning charge). Fill success of v1-harness rows is blanked (not comparable across harnesses), so the success metric is omitted from the acceptance blocks below (see results/v4_acceptance_v4_large_heldout_*.md for same-harness fill success). In the blocks, '≥ atommovr best on time, loss and success' means time, loss and PLANNING TIME here. Planners marked * are ours.

## Means per configuration

| model | p | planner | n | sort time [ms] | exp. atoms lost | pick-ups | fill ≤3 rounds | plan [ms] |
|---|---|---|---|---|---|---|---|---|
| P | 0.5 | lr1 * | 200 | 10.2 | 18.06 | 1277 | 0.195 | 5.1 |
| P | 0.5 | lr1-contig * | 200 | 11.7 | 18.51 | 1203 | nan | 13.7 |
| P | 0.5 | lr1-loss * | 200 | 10.2 | 18.06 | 1277 | nan | 7.0 |
| P | 0.5 | lr1-norepair * | 200 | 10.2 | 18.06 | 1277 | nan | 6.8 |
| P | 0.5 | lr1-portfolio3 * | 200 | 11.3 | 18.23 | 1208 | nan | 22.8 |
| P | 0.5 | lr1-single * | 200 | 10.2 | 18.06 | 1277 | nan | 5.9 |
| P | 0.5 | v3b * | 200 | 45.2 | 16.61 | 944 | 0.525 | 18.3 |
| P | 0.5 | v4-any10 * | 200 | 43.8 | 16.38 | 904 | 0.530 | 13.5 |
| P | 0.5 | v4-rt * | 200 | 43.8 | 16.38 | 904 | 0.535 | 11.5 |
| P | 0.5 | amv-BCv2 | 200 | 19.9 | 73.61 | 6986 | nan | 1433.6 |
| P | 0.5 | amv-BCv2+m | 200 | 19.7 | 73.59 | 6983 | nan | 1473.7 |
| P | 0.5 | amv-BalanceAndCompact | 200 | 122.4 | 53.67 | 4703 | nan | 1904.7 |
| P | 0.5 | amv-BalanceAndCompact+m | 200 | 94.8 | 48.89 | 4286 | nan | 2360.7 |
| P | 0.5 | amv-GeneralizedBalance | 200 | 256.2 | 50.47 | 3926 | nan | 1594.4 |
| P | 0.5 | amv-GeneralizedBalance+m | 200 | 165.2 | 34.87 | 2579 | nan | 2498.6 |
| P | 0.5 | amv-Hungarian | 200 | 260.1 | 42.77 | 3152 | nan | 1252.6 |
| P | 0.5 | amv-Hungarian+m | 200 | 182.9 | 28.94 | 1964 | nan | 2302.0 |
| P | 0.5 | amv-ParallelHungarian | 200 | 177.9 | 40.05 | 3157 | nan | 76236.7 |
| P | 0.5 | amv-ParallelHungarian+m | 200 | 177.6 | 39.99 | 3151 | nan | 79559.4 |
| P | 0.5 | endres | 200 | 11.0 | 19.13 | 1188 | nan | 3.1 |
| P | 0.5 | hungarian | 200 | 172.9 | 27.48 | 1851 | nan | 386.5 |
| P | 0.5 | parhungarian | 200 | 114.1 | 25.46 | 1851 | nan | 1023.3 |
| P | 0.5 | shuttle | 200 | 11.7 | 268.23 | 29431 | nan | 24.7 |
| P | 0.5 | tetris | 200 | 10.0 | 18.63 | 1341 | 0.400 | 4.5 |
| P | 0.5 | tetris-repair | 200 | 10.0 | 18.63 | 1341 | nan | 5.6 |
| P | 0.5 | tetris-rr3 | 200 | 10.0 | 18.63 | 1341 | 0.520 | 6.6 |
| P | 0.55 | lr1 * | 200 | 9.0 | 16.09 | 1151 | 0.225 | 5.2 |
| P | 0.55 | lr1-contig * | 200 | 9.2 | 15.54 | 1041 | nan | 4.8 |
| P | 0.55 | lr1-loss * | 200 | 9.0 | 16.09 | 1151 | nan | 4.0 |
| P | 0.55 | lr1-norepair * | 200 | 9.0 | 16.09 | 1151 | nan | 3.7 |
| P | 0.55 | lr1-portfolio3 * | 200 | 9.2 | 15.54 | 1041 | nan | 9.5 |
| P | 0.55 | lr1-single * | 200 | 9.0 | 16.10 | 1151 | nan | 3.3 |
| P | 0.55 | v3b * | 200 | 25.3 | 14.19 | 858 | 0.560 | 10.6 |
| P | 0.55 | v4-any10 * | 200 | 24.5 | 14.06 | 837 | 0.595 | 8.2 |
| P | 0.55 | v4-rt * | 200 | 24.5 | 14.06 | 837 | 0.605 | 7.0 |
| P | 0.55 | amv-BCv2 | 200 | 17.3 | 61.32 | 5759 | nan | 739.1 |
| P | 0.55 | amv-BCv2+m | 200 | 17.2 | 61.29 | 5757 | nan | 744.6 |
| P | 0.55 | amv-BalanceAndCompact | 200 | 84.8 | 46.82 | 4130 | nan | 1020.0 |
| P | 0.55 | amv-BalanceAndCompact+m | 200 | 69.3 | 44.05 | 3893 | nan | 1194.7 |
| P | 0.55 | amv-GeneralizedBalance | 200 | 215.0 | 44.59 | 3422 | nan | 832.4 |
| P | 0.55 | amv-GeneralizedBalance+m | 200 | 133.6 | 30.26 | 2217 | nan | 1278.3 |
| P | 0.55 | amv-Hungarian | 200 | 219.1 | 37.00 | 2662 | nan | 645.4 |
| P | 0.55 | amv-Hungarian+m | 200 | 162.2 | 26.46 | 1778 | nan | 1109.8 |
| P | 0.55 | amv-ParallelHungarian | 200 | 148.1 | 34.38 | 2665 | nan | 45707.3 |
| P | 0.55 | amv-ParallelHungarian+m | 200 | 147.9 | 34.33 | 2661 | nan | 46179.1 |
| P | 0.55 | endres | 200 | 10.1 | 19.77 | 1269 | nan | 2.0 |
| P | 0.55 | hungarian | 200 | 155.1 | 25.39 | 1697 | nan | 202.9 |
| P | 0.55 | parhungarian | 200 | 97.0 | 23.19 | 1697 | nan | 544.4 |
| P | 0.55 | shuttle | 200 | 11.4 | 246.34 | 26352 | nan | 14.2 |
| P | 0.55 | tetris | 200 | 8.9 | 16.67 | 1214 | 0.430 | 4.7 |
| P | 0.55 | tetris-repair | 200 | 8.9 | 16.67 | 1214 | nan | 3.3 |
| P | 0.55 | tetris-rr3 | 200 | 8.9 | 16.67 | 1214 | 0.545 | 7.0 |
| P | 0.6 | lr1 * | 200 | 7.3 | 13.75 | 985 | 0.255 | 4.5 |
| P | 0.6 | lr1-contig * | 200 | 7.2 | 13.08 | 895 | nan | 4.6 |
| P | 0.6 | lr1-loss * | 200 | 7.3 | 13.75 | 985 | nan | 4.1 |
| P | 0.6 | lr1-norepair * | 200 | 7.3 | 13.75 | 985 | nan | 3.6 |
| P | 0.6 | lr1-portfolio3 * | 200 | 7.2 | 13.08 | 895 | nan | 8.7 |
| P | 0.6 | lr1-single * | 200 | 7.9 | 13.77 | 985 | nan | 3.3 |
| P | 0.6 | v3b * | 200 | 9.7 | 12.09 | 788 | 0.550 | 4.0 |
| P | 0.6 | v4-any10 * | 200 | 9.5 | 12.05 | 784 | 0.580 | 4.1 |
| P | 0.6 | v4-rt * | 200 | 9.5 | 12.05 | 784 | 0.590 | 3.3 |
| P | 0.6 | amv-BCv2 | 200 | 14.8 | 51.84 | 4828 | nan | 647.3 |
| P | 0.6 | amv-BCv2+m | 200 | 14.6 | 51.81 | 4826 | nan | 648.4 |
| P | 0.6 | amv-BalanceAndCompact | 200 | 41.1 | 40.51 | 3654 | nan | 921.2 |
| P | 0.6 | amv-BalanceAndCompact+m | 200 | 37.1 | 39.76 | 3591 | nan | 959.7 |
| P | 0.6 | amv-GeneralizedBalance | 200 | 181.3 | 40.17 | 3059 | nan | 796.8 |
| P | 0.6 | amv-GeneralizedBalance+m | 200 | 108.6 | 26.99 | 1977 | nan | 1161.4 |
| P | 0.6 | amv-Hungarian | 200 | 182.4 | 31.63 | 2222 | nan | 561.3 |
| P | 0.6 | amv-Hungarian+m | 200 | 141.1 | 23.73 | 1574 | nan | 969.4 |
| P | 0.6 | amv-ParallelHungarian | 200 | 121.2 | 29.14 | 2225 | nan | 47073.1 |
| P | 0.6 | amv-ParallelHungarian+m | 200 | 121.0 | 29.09 | 2221 | nan | 46638.1 |
| P | 0.6 | endres | 200 | 9.2 | 19.95 | 1328 | nan | 2.0 |
| P | 0.6 | hungarian | 200 | 136.8 | 23.07 | 1527 | nan | 189.6 |
| P | 0.6 | parhungarian | 200 | 80.9 | 20.75 | 1527 | nan | 515.3 |
| P | 0.6 | shuttle | 200 | 10.9 | 224.62 | 23507 | nan | 13.7 |
| P | 0.6 | tetris | 200 | 7.8 | 14.07 | 1017 | 0.510 | 4.1 |
| P | 0.6 | tetris-repair | 200 | 7.8 | 14.07 | 1017 | nan | 3.4 |
| P | 0.6 | tetris-rr3 | 200 | 7.8 | 14.07 | 1017 | 0.660 | 5.9 |
| U | 0.5 | lr1 * | 200 | 58.7 | 19.73 | 1277 | 0.165 | 13.7 |
| U | 0.5 | lr1-contig * | 200 | 66.1 | 20.39 | 1203 | nan | 15.6 |
| U | 0.5 | lr1-loss * | 200 | 58.7 | 19.73 | 1277 | nan | 10.7 |
| U | 0.5 | lr1-norepair * | 200 | 58.7 | 19.73 | 1277 | nan | 10.4 |
| U | 0.5 | lr1-portfolio3 * | 200 | 63.4 | 19.97 | 1213 | nan | 28.6 |
| U | 0.5 | lr1-single * | 200 | 72.5 | 20.21 | 1277 | nan | 11.6 |
| U | 0.5 | v3b * | 200 | 79.8 | 17.81 | 944 | 0.570 | 24.2 |
| U | 0.5 | v4-any10 * | 200 | 78.5 | 17.58 | 904 | 0.585 | 18.1 |
| U | 0.5 | v4-rt * | 200 | 78.5 | 17.58 | 904 | 0.580 | 16.7 |
| U | 0.5 | amv-BCv2 | 200 | 25.8 | 73.81 | 6986 | nan | 856.2 |
| U | 0.5 | amv-BCv2+m | 200 | 25.6 | 73.78 | 6983 | nan | 873.9 |
| U | 0.5 | amv-BalanceAndCompact | 200 | 122.4 | 53.67 | 4703 | nan | 1134.8 |
| U | 0.5 | amv-BalanceAndCompact+m | 200 | 94.8 | 48.89 | 4286 | nan | 1344.4 |
| U | 0.5 | amv-GeneralizedBalance | 200 | 256.2 | 50.47 | 3926 | nan | 937.0 |
| U | 0.5 | amv-GeneralizedBalance+m | 200 | 165.2 | 34.87 | 2579 | nan | 1475.7 |
| U | 0.5 | amv-Hungarian | 200 | 260.1 | 42.77 | 3152 | nan | 802.1 |
| U | 0.5 | amv-Hungarian+m | 200 | 182.9 | 28.94 | 1964 | nan | 1326.9 |
| U | 0.5 | amv-ParallelHungarian | 200 | 185.4 | 40.30 | 3157 | nan | 45040.8 |
| U | 0.5 | amv-ParallelHungarian+m | 200 | 185.0 | 40.23 | 3150 | nan | 45529.0 |
| U | 0.5 | endres | 200 | 88.0 | 21.79 | 1188 | nan | 30.2 |
| U | 0.5 | hungarian | 200 | 172.9 | 27.48 | 1851 | nan | 230.5 |
| U | 0.5 | parhungarian | 200 | 114.1 | 25.46 | 1851 | nan | 612.4 |
| U | 0.5 | shuttle | 200 | 11.7 | 268.23 | 29431 | nan | 14.5 |
| U | 0.5 | tetris | 200 | 71.8 | 20.77 | 1341 | 0.430 | 15.1 |
| U | 0.5 | tetris-repair | 200 | 71.8 | 20.77 | 1341 | nan | 11.5 |
| U | 0.5 | tetris-rr3 | 200 | 71.8 | 20.77 | 1341 | 0.480 | 33.5 |
| U | 0.55 | lr1 * | 200 | 47.3 | 17.56 | 1151 | 0.200 | 11.0 |
| U | 0.55 | lr1-contig * | 200 | 51.8 | 17.17 | 1041 | nan | 16.6 |
| U | 0.55 | lr1-loss * | 200 | 47.3 | 17.56 | 1151 | nan | 14.5 |
| U | 0.55 | lr1-norepair * | 200 | 47.3 | 17.56 | 1151 | nan | 14.7 |
| U | 0.55 | lr1-portfolio3 * | 200 | 51.7 | 17.16 | 1042 | nan | 33.6 |
| U | 0.55 | lr1-single * | 200 | 59.1 | 18.00 | 1151 | nan | 15.5 |
| U | 0.55 | v3b * | 200 | 58.0 | 15.44 | 858 | 0.660 | 15.1 |
| U | 0.55 | v4-any10 * | 200 | 57.2 | 15.31 | 837 | 0.630 | 12.4 |
| U | 0.55 | v4-rt * | 200 | 57.2 | 15.31 | 837 | 0.620 | 11.1 |
| U | 0.55 | amv-BCv2 | 200 | 21.4 | 61.47 | 5759 | nan | 1122.5 |
| U | 0.55 | amv-BCv2+m | 200 | 21.3 | 61.44 | 5757 | nan | 1163.2 |
| U | 0.55 | amv-BalanceAndCompact | 200 | 84.8 | 46.82 | 4130 | nan | 1565.9 |
| U | 0.55 | amv-BalanceAndCompact+m | 200 | 69.3 | 44.05 | 3893 | nan | 1791.3 |
| U | 0.55 | amv-GeneralizedBalance | 200 | 215.0 | 44.59 | 3422 | nan | 1254.9 |
| U | 0.55 | amv-GeneralizedBalance+m | 200 | 133.6 | 30.26 | 2217 | nan | 2032.8 |
| U | 0.55 | amv-Hungarian | 200 | 219.1 | 37.00 | 2662 | nan | 975.0 |
| U | 0.55 | amv-Hungarian+m | 200 | 162.2 | 26.46 | 1778 | nan | 1681.6 |
| U | 0.55 | amv-ParallelHungarian | 200 | 155.5 | 34.66 | 2665 | nan | 70610.3 |
| U | 0.55 | amv-ParallelHungarian+m | 200 | 155.2 | 34.60 | 2660 | nan | 71437.4 |
| U | 0.55 | endres | 200 | 82.5 | 22.52 | 1269 | nan | 14.2 |
| U | 0.55 | hungarian | 200 | 155.1 | 25.39 | 1697 | nan | 317.9 |
| U | 0.55 | parhungarian | 200 | 97.0 | 23.19 | 1697 | nan | 843.5 |
| U | 0.55 | shuttle | 200 | 11.4 | 246.34 | 26352 | nan | 21.4 |
| U | 0.55 | tetris | 200 | 58.5 | 18.56 | 1214 | 0.440 | 11.6 |
| U | 0.55 | tetris-repair | 200 | 58.5 | 18.56 | 1214 | nan | 14.4 |
| U | 0.55 | tetris-rr3 | 200 | 58.5 | 18.56 | 1214 | 0.530 | 26.2 |
| U | 0.6 | lr1 * | 200 | 37.6 | 15.02 | 985 | 0.200 | 9.6 |
| U | 0.6 | lr1-contig * | 200 | 40.1 | 14.45 | 895 | nan | 11.0 |
| U | 0.6 | lr1-loss * | 200 | 37.6 | 15.02 | 985 | nan | 10.0 |
| U | 0.6 | lr1-norepair * | 200 | 37.6 | 15.02 | 985 | nan | 9.8 |
| U | 0.6 | lr1-portfolio3 * | 200 | 40.0 | 14.45 | 896 | nan | 22.8 |
| U | 0.6 | lr1-single * | 200 | 47.1 | 15.41 | 985 | nan | 10.1 |
| U | 0.6 | v3b * | 200 | 38.9 | 13.32 | 788 | 0.580 | 8.6 |
| U | 0.6 | v4-any10 * | 200 | 38.7 | 13.27 | 784 | 0.595 | 8.5 |
| U | 0.6 | v4-rt * | 200 | 38.7 | 13.27 | 784 | 0.580 | 7.7 |
| U | 0.6 | amv-BCv2 | 200 | 15.9 | 51.88 | 4828 | nan | 774.0 |
| U | 0.6 | amv-BCv2+m | 200 | 15.7 | 51.86 | 4826 | nan | 795.4 |
| U | 0.6 | amv-BalanceAndCompact | 200 | 41.1 | 40.51 | 3654 | nan | 1131.8 |
| U | 0.6 | amv-BalanceAndCompact+m | 200 | 37.1 | 39.76 | 3591 | nan | 1192.5 |
| U | 0.6 | amv-GeneralizedBalance | 200 | 181.3 | 40.17 | 3059 | nan | 918.0 |
| U | 0.6 | amv-GeneralizedBalance+m | 200 | 108.6 | 26.99 | 1977 | nan | 1418.9 |
| U | 0.6 | amv-Hungarian | 200 | 182.4 | 31.63 | 2222 | nan | 692.6 |
| U | 0.6 | amv-Hungarian+m | 200 | 141.1 | 23.73 | 1574 | nan | 1103.8 |
| U | 0.6 | amv-ParallelHungarian | 200 | 128.5 | 29.44 | 2225 | nan | 57172.3 |
| U | 0.6 | amv-ParallelHungarian+m | 200 | 128.3 | 29.38 | 2220 | nan | 55928.9 |
| U | 0.6 | endres | 200 | 73.5 | 22.63 | 1328 | nan | 9.5 |
| U | 0.6 | hungarian | 200 | 136.8 | 23.07 | 1527 | nan | 223.6 |
| U | 0.6 | parhungarian | 200 | 80.9 | 20.75 | 1527 | nan | 636.6 |
| U | 0.6 | shuttle | 200 | 10.9 | 224.62 | 23507 | nan | 16.5 |
| U | 0.6 | tetris | 200 | 46.9 | 15.70 | 1017 | 0.480 | 9.6 |
| U | 0.6 | tetris-repair | 200 | 46.9 | 15.70 | 1017 | nan | 9.7 |
| U | 0.6 | tetris-rr3 | 200 | 46.9 | 15.70 | 1017 | 0.590 | 22.2 |

## Acceptance report for `v4-rt` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 43.85 | tetris | 10.04 | +336.5% [+329.6%, +343.3%] | 2.6e-33 | amv-BCv2+m | 19.75 |
| exp_losses | 16.38 | tetris | 18.63 | -12.1% [-12.5%, -11.7%] | 2.6e-33 | amv-Hungarian+m | 28.94 |
| plan_time_ms | 11.46 | endres | 3.127 | +266.4% [+235.0%, +301.0%] | 2.6e-33 | amv-Hungarian | 1253 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 24.47 | tetris | 8.87 | +175.9% [+168.1%, +183.8%] | 2.6e-33 | amv-BCv2+m | 17.16 |
| exp_losses | 14.06 | tetris | 16.67 | -15.7% [-16.1%, -15.2%] | 2.6e-33 | amv-Hungarian+m | 26.46 |
| plan_time_ms | 7.014 | endres | 1.985 | +253.4% [+231.2%, +275.9%] | 2.6e-33 | amv-Hungarian | 645.4 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.469 | tetris | 7.781 | +21.7% [+17.0%, +26.3%] | 3.7e-13 | amv-BCv2+m | 14.61 |
| exp_losses | 12.05 | tetris | 14.07 | -14.3% [-14.9%, -13.8%] | 2.6e-33 | amv-Hungarian+m | 23.73 |
| plan_time_ms | 3.347 | endres | 1.969 | +69.9% [+60.0%, +80.3%] | 1.7e-30 | amv-Hungarian | 561.3 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.48 | shuttle | 11.69 | +571.4% [+563.9%, +578.9%] | 2.6e-33 | amv-BCv2+m | 25.62 |
| exp_losses | 17.58 | tetris | 20.77 | -15.3% [-15.7%, -15.0%] | 2.6e-33 | amv-Hungarian+m | 28.94 |
| plan_time_ms | 16.72 | tetris-repair | 11.51 | +45.3% [+36.2%, +56.2%] | 6.8e-32 | amv-Hungarian | 802.1 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 57.22 | shuttle | 11.42 | +400.9% [+393.8%, +408.1%] | 2.6e-33 | amv-BCv2+m | 21.29 |
| exp_losses | 15.31 | tetris | 18.56 | -17.5% [-18.0%, -17.1%] | 2.6e-33 | amv-Hungarian+m | 26.46 |
| plan_time_ms | 11.09 | tetris | 11.58 | -4.2% [-9.6%, +1.2%] | 0.00041 | amv-Hungarian | 975 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.67 | shuttle | 10.87 | +255.8% [+250.8%, +260.8%] | 2.6e-33 | amv-BCv2+m | 15.74 |
| exp_losses | 13.27 | tetris | 15.7 | -15.5% [-16.0%, -15.0%] | 2.6e-33 | amv-Hungarian+m | 23.73 |
| plan_time_ms | 7.744 | endres | 9.532 | -18.8% [-23.9%, -13.1%] | 1.6e-14 | amv-Hungarian | 692.6 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**

## Acceptance report for `v4-any10` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 43.85 | tetris | 10.04 | +336.5% [+329.6%, +343.3%] | 2.6e-33 | amv-BCv2+m | 19.75 |
| exp_losses | 16.38 | tetris | 18.63 | -12.1% [-12.5%, -11.7%] | 2.6e-33 | amv-Hungarian+m | 28.94 |
| plan_time_ms | 13.5 | endres | 3.127 | +331.5% [+290.6%, +373.3%] | 2.6e-33 | amv-Hungarian | 1253 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 24.47 | tetris | 8.87 | +175.9% [+168.1%, +183.8%] | 2.6e-33 | amv-BCv2+m | 17.16 |
| exp_losses | 14.06 | tetris | 16.67 | -15.7% [-16.1%, -15.2%] | 2.6e-33 | amv-Hungarian+m | 26.46 |
| plan_time_ms | 8.161 | endres | 1.985 | +311.2% [+282.8%, +343.2%] | 2.6e-33 | amv-Hungarian | 645.4 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.469 | tetris | 7.781 | +21.7% [+17.0%, +26.3%] | 5.5e-13 | amv-BCv2+m | 14.61 |
| exp_losses | 12.05 | tetris | 14.07 | -14.3% [-14.9%, -13.8%] | 2.6e-33 | amv-Hungarian+m | 23.73 |
| plan_time_ms | 4.066 | endres | 1.969 | +106.5% [+95.9%, +117.4%] | 1.2e-32 | amv-Hungarian | 561.3 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.48 | shuttle | 11.69 | +571.4% [+563.9%, +578.9%] | 2.6e-33 | amv-BCv2+m | 25.62 |
| exp_losses | 17.58 | tetris | 20.77 | -15.3% [-15.7%, -15.0%] | 2.6e-33 | amv-Hungarian+m | 28.94 |
| plan_time_ms | 18.08 | tetris-repair | 11.51 | +57.0% [+50.5%, +63.8%] | 2.6e-33 | amv-Hungarian | 802.1 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 57.22 | shuttle | 11.42 | +400.9% [+393.8%, +408.1%] | 2.6e-33 | amv-BCv2+m | 21.29 |
| exp_losses | 15.31 | tetris | 18.56 | -17.5% [-18.0%, -17.1%] | 2.6e-33 | amv-Hungarian+m | 26.46 |
| plan_time_ms | 12.42 | tetris | 11.58 | +7.2% [+1.8%, +13.1%] | 2.9e-07 | amv-Hungarian | 975 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.67 | shuttle | 10.87 | +255.8% [+250.8%, +260.8%] | 2.6e-33 | amv-BCv2+m | 15.74 |
| exp_losses | 13.27 | tetris | 15.7 | -15.5% [-16.0%, -15.0%] | 2.6e-33 | amv-Hungarian+m | 23.73 |
| plan_time_ms | 8.475 | endres | 9.532 | -11.1% [-15.5%, -6.0%] | 4.4e-09 | amv-Hungarian | 692.6 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**
