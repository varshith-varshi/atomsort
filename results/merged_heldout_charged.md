# Merged held-out acceptance report (charged)

Inputs: results/v4_large_heldout_raw.csv + results/large_heldout_raw.csv (v1 references incl. atommovr). **exp_losses = planning-charged expected loss.** Fill success of v1-harness rows is blanked (not comparable across harnesses), so the success metric is omitted from the acceptance blocks below (see results/v4_acceptance_v4_large_heldout_*.md for same-harness fill success). In the blocks, '≥ atommovr best on time, loss and success' means time, loss and PLANNING TIME here. Planners marked * are ours.

## Means per configuration

| model | p | planner | n | sort time [ms] | exp. atoms lost | pick-ups | fill ≤3 rounds | plan [ms] |
|---|---|---|---|---|---|---|---|---|
| P | 0.5 | lr1 * | 200 | 10.2 | 18.24 | 1277 | 0.195 | 5.1 |
| P | 0.5 | lr1-contig * | 200 | 11.7 | 18.99 | 1203 | nan | 13.7 |
| P | 0.5 | lr1-loss * | 200 | 10.2 | 18.30 | 1277 | nan | 7.0 |
| P | 0.5 | lr1-norepair * | 200 | 10.2 | 18.30 | 1277 | nan | 6.8 |
| P | 0.5 | lr1-portfolio3 * | 200 | 11.3 | 19.03 | 1208 | nan | 22.8 |
| P | 0.5 | lr1-single * | 200 | 10.2 | 18.26 | 1277 | nan | 5.9 |
| P | 0.5 | v3b * | 200 | 45.2 | 17.25 | 944 | 0.525 | 18.3 |
| P | 0.5 | v4-any10 * | 200 | 43.8 | 16.86 | 904 | 0.530 | 13.5 |
| P | 0.5 | v4-rt * | 200 | 43.8 | 16.78 | 904 | 0.535 | 11.5 |
| P | 0.5 | amv-BCv2 | 200 | 19.9 | 122.62 | 6986 | nan | 1433.6 |
| P | 0.5 | amv-BCv2+m | 200 | 19.7 | 123.82 | 6983 | nan | 1473.7 |
| P | 0.5 | amv-BalanceAndCompact | 200 | 122.4 | 118.12 | 4703 | nan | 1904.7 |
| P | 0.5 | amv-BalanceAndCompact+m | 200 | 94.8 | 127.75 | 4286 | nan | 2360.7 |
| P | 0.5 | amv-GeneralizedBalance | 200 | 256.2 | 104.73 | 3926 | nan | 1594.4 |
| P | 0.5 | amv-GeneralizedBalance+m | 200 | 165.2 | 118.20 | 2579 | nan | 2498.6 |
| P | 0.5 | amv-Hungarian | 200 | 260.1 | 85.75 | 3152 | nan | 1252.6 |
| P | 0.5 | amv-Hungarian+m | 200 | 182.9 | 106.06 | 1964 | nan | 2302.0 |
| P | 0.5 | amv-ParallelHungarian | 200 | 177.9 | 952.12 | 3157 | nan | 76236.7 |
| P | 0.5 | amv-ParallelHungarian+m | 200 | 177.6 | 957.27 | 3151 | nan | 79559.4 |
| P | 0.5 | endres | 200 | 11.0 | 19.24 | 1188 | nan | 3.1 |
| P | 0.5 | hungarian | 200 | 172.9 | 40.98 | 1851 | nan | 386.5 |
| P | 0.5 | parhungarian | 200 | 114.1 | 60.76 | 1851 | nan | 1023.3 |
| P | 0.5 | shuttle | 200 | 11.7 | 269.10 | 29431 | nan | 24.7 |
| P | 0.5 | tetris | 200 | 10.0 | 18.79 | 1341 | 0.400 | 4.5 |
| P | 0.5 | tetris-repair | 200 | 10.0 | 18.83 | 1341 | nan | 5.6 |
| P | 0.5 | tetris-rr3 | 200 | 10.0 | 18.86 | 1341 | 0.520 | 6.6 |
| P | 0.55 | lr1 * | 200 | 9.0 | 16.30 | 1151 | 0.225 | 5.2 |
| P | 0.55 | lr1-contig * | 200 | 9.2 | 15.73 | 1041 | nan | 4.8 |
| P | 0.55 | lr1-loss * | 200 | 9.0 | 16.25 | 1151 | nan | 4.0 |
| P | 0.55 | lr1-norepair * | 200 | 9.0 | 16.24 | 1151 | nan | 3.7 |
| P | 0.55 | lr1-portfolio3 * | 200 | 9.2 | 15.91 | 1041 | nan | 9.5 |
| P | 0.55 | lr1-single * | 200 | 9.0 | 16.23 | 1151 | nan | 3.3 |
| P | 0.55 | v3b * | 200 | 25.3 | 14.60 | 858 | 0.560 | 10.6 |
| P | 0.55 | v4-any10 * | 200 | 24.5 | 14.37 | 837 | 0.595 | 8.2 |
| P | 0.55 | v4-rt * | 200 | 24.5 | 14.33 | 837 | 0.605 | 7.0 |
| P | 0.55 | amv-BCv2 | 200 | 17.3 | 89.55 | 5759 | nan | 739.1 |
| P | 0.55 | amv-BCv2+m | 200 | 17.2 | 89.74 | 5757 | nan | 744.6 |
| P | 0.55 | amv-BalanceAndCompact | 200 | 84.8 | 85.59 | 4130 | nan | 1020.0 |
| P | 0.55 | amv-BalanceAndCompact+m | 200 | 69.3 | 89.31 | 3893 | nan | 1194.7 |
| P | 0.55 | amv-GeneralizedBalance | 200 | 215.0 | 76.36 | 3422 | nan | 832.4 |
| P | 0.55 | amv-GeneralizedBalance+m | 200 | 133.6 | 78.65 | 2217 | nan | 1278.3 |
| P | 0.55 | amv-Hungarian | 200 | 219.1 | 61.69 | 2662 | nan | 645.4 |
| P | 0.55 | amv-Hungarian+m | 200 | 162.2 | 68.60 | 1778 | nan | 1109.8 |
| P | 0.55 | amv-ParallelHungarian | 200 | 148.1 | 936.31 | 2665 | nan | 45707.3 |
| P | 0.55 | amv-ParallelHungarian+m | 200 | 147.9 | 940.84 | 2661 | nan | 46179.1 |
| P | 0.55 | endres | 200 | 10.1 | 19.85 | 1269 | nan | 2.0 |
| P | 0.55 | hungarian | 200 | 155.1 | 33.22 | 1697 | nan | 202.9 |
| P | 0.55 | parhungarian | 200 | 97.0 | 44.06 | 1697 | nan | 544.4 |
| P | 0.55 | shuttle | 200 | 11.4 | 246.89 | 26352 | nan | 14.2 |
| P | 0.55 | tetris | 200 | 8.9 | 16.85 | 1214 | 0.430 | 4.7 |
| P | 0.55 | tetris-repair | 200 | 8.9 | 16.79 | 1214 | nan | 3.3 |
| P | 0.55 | tetris-rr3 | 200 | 8.9 | 16.94 | 1214 | 0.545 | 7.0 |
| P | 0.6 | lr1 * | 200 | 7.3 | 13.94 | 985 | 0.255 | 4.5 |
| P | 0.6 | lr1-contig * | 200 | 7.2 | 13.27 | 895 | nan | 4.6 |
| P | 0.6 | lr1-loss * | 200 | 7.3 | 13.92 | 985 | nan | 4.1 |
| P | 0.6 | lr1-norepair * | 200 | 7.3 | 13.90 | 985 | nan | 3.6 |
| P | 0.6 | lr1-portfolio3 * | 200 | 7.2 | 13.45 | 895 | nan | 8.7 |
| P | 0.6 | lr1-single * | 200 | 7.9 | 13.91 | 985 | nan | 3.3 |
| P | 0.6 | v3b * | 200 | 9.7 | 12.26 | 788 | 0.550 | 4.0 |
| P | 0.6 | v4-any10 * | 200 | 9.5 | 12.22 | 784 | 0.580 | 4.1 |
| P | 0.6 | v4-rt * | 200 | 9.5 | 12.19 | 784 | 0.590 | 3.3 |
| P | 0.6 | amv-BCv2 | 200 | 14.8 | 78.89 | 4828 | nan | 647.3 |
| P | 0.6 | amv-BCv2+m | 200 | 14.6 | 78.90 | 4826 | nan | 648.4 |
| P | 0.6 | amv-BalanceAndCompact | 200 | 41.1 | 78.88 | 3654 | nan | 921.2 |
| P | 0.6 | amv-BalanceAndCompact+m | 200 | 37.1 | 79.67 | 3591 | nan | 959.7 |
| P | 0.6 | amv-GeneralizedBalance | 200 | 181.3 | 73.45 | 3059 | nan | 796.8 |
| P | 0.6 | amv-GeneralizedBalance+m | 200 | 108.6 | 75.14 | 1977 | nan | 1161.4 |
| P | 0.6 | amv-Hungarian | 200 | 182.4 | 55.15 | 2222 | nan | 561.3 |
| P | 0.6 | amv-Hungarian+m | 200 | 141.1 | 64.08 | 1574 | nan | 969.4 |
| P | 0.6 | amv-ParallelHungarian | 200 | 121.2 | 1027.43 | 2225 | nan | 47073.1 |
| P | 0.6 | amv-ParallelHungarian+m | 200 | 121.0 | 1020.98 | 2221 | nan | 46638.1 |
| P | 0.6 | endres | 200 | 9.2 | 20.03 | 1328 | nan | 2.0 |
| P | 0.6 | hungarian | 200 | 136.8 | 31.07 | 1527 | nan | 189.6 |
| P | 0.6 | parhungarian | 200 | 80.9 | 42.37 | 1527 | nan | 515.3 |
| P | 0.6 | shuttle | 200 | 10.9 | 225.21 | 23507 | nan | 13.7 |
| P | 0.6 | tetris | 200 | 7.8 | 14.24 | 1017 | 0.510 | 4.1 |
| P | 0.6 | tetris-repair | 200 | 7.8 | 14.21 | 1017 | nan | 3.4 |
| P | 0.6 | tetris-rr3 | 200 | 7.8 | 14.32 | 1017 | 0.660 | 5.9 |
| U | 0.5 | lr1 * | 200 | 58.7 | 20.22 | 1277 | 0.165 | 13.7 |
| U | 0.5 | lr1-contig * | 200 | 66.1 | 20.94 | 1203 | nan | 15.6 |
| U | 0.5 | lr1-loss * | 200 | 58.7 | 20.11 | 1277 | nan | 10.7 |
| U | 0.5 | lr1-norepair * | 200 | 58.7 | 20.10 | 1277 | nan | 10.4 |
| U | 0.5 | lr1-portfolio3 * | 200 | 63.4 | 20.98 | 1213 | nan | 28.6 |
| U | 0.5 | lr1-single * | 200 | 72.5 | 20.62 | 1277 | nan | 11.6 |
| U | 0.5 | v3b * | 200 | 79.8 | 18.66 | 944 | 0.570 | 24.2 |
| U | 0.5 | v4-any10 * | 200 | 78.5 | 18.22 | 904 | 0.585 | 18.1 |
| U | 0.5 | v4-rt * | 200 | 78.5 | 18.17 | 904 | 0.580 | 16.7 |
| U | 0.5 | amv-BCv2 | 200 | 25.8 | 103.57 | 6986 | nan | 856.2 |
| U | 0.5 | amv-BCv2+m | 200 | 25.6 | 104.13 | 6983 | nan | 873.9 |
| U | 0.5 | amv-BalanceAndCompact | 200 | 122.4 | 92.90 | 4703 | nan | 1134.8 |
| U | 0.5 | amv-BalanceAndCompact+m | 200 | 94.8 | 95.18 | 4286 | nan | 1344.4 |
| U | 0.5 | amv-GeneralizedBalance | 200 | 256.2 | 82.99 | 3926 | nan | 937.0 |
| U | 0.5 | amv-GeneralizedBalance+m | 200 | 165.2 | 85.54 | 2579 | nan | 1475.7 |
| U | 0.5 | amv-Hungarian | 200 | 260.1 | 70.64 | 3152 | nan | 802.1 |
| U | 0.5 | amv-Hungarian+m | 200 | 182.9 | 74.66 | 1964 | nan | 1326.9 |
| U | 0.5 | amv-ParallelHungarian | 200 | 185.4 | 859.38 | 3157 | nan | 45040.8 |
| U | 0.5 | amv-ParallelHungarian+m | 200 | 185.0 | 863.37 | 3150 | nan | 45529.0 |
| U | 0.5 | endres | 200 | 88.0 | 22.85 | 1188 | nan | 30.2 |
| U | 0.5 | hungarian | 200 | 172.9 | 35.57 | 1851 | nan | 230.5 |
| U | 0.5 | parhungarian | 200 | 114.1 | 46.82 | 1851 | nan | 612.4 |
| U | 0.5 | shuttle | 200 | 11.7 | 268.74 | 29431 | nan | 14.5 |
| U | 0.5 | tetris | 200 | 71.8 | 21.30 | 1341 | 0.430 | 15.1 |
| U | 0.5 | tetris-repair | 200 | 71.8 | 21.18 | 1341 | nan | 11.5 |
| U | 0.5 | tetris-rr3 | 200 | 71.8 | 21.95 | 1341 | 0.480 | 33.5 |
| U | 0.55 | lr1 * | 200 | 47.3 | 17.98 | 1151 | 0.200 | 11.0 |
| U | 0.55 | lr1-contig * | 200 | 51.8 | 17.81 | 1041 | nan | 16.6 |
| U | 0.55 | lr1-loss * | 200 | 47.3 | 18.12 | 1151 | nan | 14.5 |
| U | 0.55 | lr1-norepair * | 200 | 47.3 | 18.12 | 1151 | nan | 14.7 |
| U | 0.55 | lr1-portfolio3 * | 200 | 51.7 | 18.46 | 1042 | nan | 33.6 |
| U | 0.55 | lr1-single * | 200 | 59.1 | 18.60 | 1151 | nan | 15.5 |
| U | 0.55 | v3b * | 200 | 58.0 | 16.03 | 858 | 0.660 | 15.1 |
| U | 0.55 | v4-any10 * | 200 | 57.2 | 15.79 | 837 | 0.630 | 12.4 |
| U | 0.55 | v4-rt * | 200 | 57.2 | 15.74 | 837 | 0.620 | 11.1 |
| U | 0.55 | amv-BCv2 | 200 | 21.4 | 103.97 | 5759 | nan | 1122.5 |
| U | 0.55 | amv-BCv2+m | 200 | 21.3 | 105.50 | 5757 | nan | 1163.2 |
| U | 0.55 | amv-BalanceAndCompact | 200 | 84.8 | 105.73 | 4130 | nan | 1565.9 |
| U | 0.55 | amv-BalanceAndCompact+m | 200 | 69.3 | 111.08 | 3893 | nan | 1791.3 |
| U | 0.55 | amv-GeneralizedBalance | 200 | 215.0 | 92.03 | 3422 | nan | 1254.9 |
| U | 0.55 | amv-GeneralizedBalance+m | 200 | 133.6 | 105.98 | 2217 | nan | 2032.8 |
| U | 0.55 | amv-Hungarian | 200 | 219.1 | 74.03 | 2662 | nan | 975.0 |
| U | 0.55 | amv-Hungarian+m | 200 | 162.2 | 89.51 | 1778 | nan | 1681.6 |
| U | 0.55 | amv-ParallelHungarian | 200 | 155.5 | 1058.30 | 2665 | nan | 70610.3 |
| U | 0.55 | amv-ParallelHungarian+m | 200 | 155.2 | 1064.12 | 2660 | nan | 71437.4 |
| U | 0.55 | endres | 200 | 82.5 | 23.07 | 1269 | nan | 14.2 |
| U | 0.55 | hungarian | 200 | 155.1 | 37.63 | 1697 | nan | 317.9 |
| U | 0.55 | parhungarian | 200 | 97.0 | 55.34 | 1697 | nan | 843.5 |
| U | 0.55 | shuttle | 200 | 11.4 | 247.17 | 26352 | nan | 21.4 |
| U | 0.55 | tetris | 200 | 58.5 | 19.01 | 1214 | 0.440 | 11.6 |
| U | 0.55 | tetris-repair | 200 | 58.5 | 19.12 | 1214 | nan | 14.4 |
| U | 0.55 | tetris-rr3 | 200 | 58.5 | 19.57 | 1214 | 0.530 | 26.2 |
| U | 0.6 | lr1 * | 200 | 37.6 | 15.42 | 985 | 0.200 | 9.6 |
| U | 0.6 | lr1-contig * | 200 | 40.1 | 14.92 | 895 | nan | 11.0 |
| U | 0.6 | lr1-loss * | 200 | 37.6 | 15.44 | 985 | nan | 10.0 |
| U | 0.6 | lr1-norepair * | 200 | 37.6 | 15.43 | 985 | nan | 9.8 |
| U | 0.6 | lr1-portfolio3 * | 200 | 40.0 | 15.41 | 896 | nan | 22.8 |
| U | 0.6 | lr1-single * | 200 | 47.1 | 15.84 | 985 | nan | 10.1 |
| U | 0.6 | v3b * | 200 | 38.9 | 13.68 | 788 | 0.580 | 8.6 |
| U | 0.6 | v4-any10 * | 200 | 38.7 | 13.63 | 784 | 0.595 | 8.5 |
| U | 0.6 | v4-rt * | 200 | 38.7 | 13.60 | 784 | 0.580 | 7.7 |
| U | 0.6 | amv-BCv2 | 200 | 15.9 | 84.14 | 4828 | nan | 774.0 |
| U | 0.6 | amv-BCv2+m | 200 | 15.7 | 85.03 | 4826 | nan | 795.4 |
| U | 0.6 | amv-BalanceAndCompact | 200 | 41.1 | 87.43 | 3654 | nan | 1131.8 |
| U | 0.6 | amv-BalanceAndCompact+m | 200 | 37.1 | 89.10 | 3591 | nan | 1192.5 |
| U | 0.6 | amv-GeneralizedBalance | 200 | 181.3 | 78.40 | 3059 | nan | 918.0 |
| U | 0.6 | amv-GeneralizedBalance+m | 200 | 108.6 | 85.51 | 1977 | nan | 1418.9 |
| U | 0.6 | amv-Hungarian | 200 | 182.4 | 60.55 | 2222 | nan | 692.6 |
| U | 0.6 | amv-Hungarian+m | 200 | 141.1 | 69.55 | 1574 | nan | 1103.8 |
| U | 0.6 | amv-ParallelHungarian | 200 | 128.5 | 1103.23 | 2225 | nan | 57172.3 |
| U | 0.6 | amv-ParallelHungarian+m | 200 | 128.3 | 1096.16 | 2220 | nan | 55928.9 |
| U | 0.6 | endres | 200 | 73.5 | 23.03 | 1328 | nan | 9.5 |
| U | 0.6 | hungarian | 200 | 136.8 | 32.49 | 1527 | nan | 223.6 |
| U | 0.6 | parhungarian | 200 | 80.9 | 47.37 | 1527 | nan | 636.6 |
| U | 0.6 | shuttle | 200 | 10.9 | 225.32 | 23507 | nan | 16.5 |
| U | 0.6 | tetris | 200 | 46.9 | 16.11 | 1017 | 0.480 | 9.6 |
| U | 0.6 | tetris-repair | 200 | 46.9 | 16.12 | 1017 | nan | 9.7 |
| U | 0.6 | tetris-rr3 | 200 | 46.9 | 16.64 | 1017 | 0.590 | 22.2 |

## Acceptance report for `v4-rt` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 43.85 | tetris | 10.04 | +336.5% [+329.6%, +343.3%] | 2.6e-33 | amv-BCv2+m | 19.75 |
| exp_losses | 16.78 | tetris | 18.79 | -10.7% [-11.2%, -10.2%] | 2.6e-33 | amv-Hungarian | 85.75 |
| plan_time_ms | 11.46 | endres | 3.127 | +266.4% [+235.0%, +301.0%] | 2.6e-33 | amv-Hungarian | 1253 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 24.47 | tetris | 8.87 | +175.9% [+168.1%, +183.8%] | 2.6e-33 | amv-BCv2+m | 17.16 |
| exp_losses | 14.33 | tetris-repair | 16.79 | -14.7% [-15.2%, -14.2%] | 2.6e-33 | amv-Hungarian | 61.69 |
| plan_time_ms | 7.014 | endres | 1.985 | +253.4% [+231.2%, +275.9%] | 2.6e-33 | amv-Hungarian | 645.4 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.469 | tetris | 7.781 | +21.7% [+17.0%, +26.3%] | 3.7e-13 | amv-BCv2+m | 14.61 |
| exp_losses | 12.19 | tetris-repair | 14.21 | -14.2% [-14.8%, -13.6%] | 2.6e-33 | amv-Hungarian | 55.15 |
| plan_time_ms | 3.347 | endres | 1.969 | +69.9% [+60.0%, +80.3%] | 1.7e-30 | amv-Hungarian | 561.3 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.48 | shuttle | 11.69 | +571.4% [+563.9%, +578.9%] | 2.6e-33 | amv-BCv2+m | 25.62 |
| exp_losses | 18.17 | tetris-repair | 21.18 | -14.2% [-14.6%, -13.8%] | 2.6e-33 | amv-Hungarian | 70.64 |
| plan_time_ms | 16.72 | tetris-repair | 11.51 | +45.3% [+36.2%, +56.2%] | 6.8e-32 | amv-Hungarian | 802.1 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 57.22 | shuttle | 11.42 | +400.9% [+393.8%, +408.1%] | 2.6e-33 | amv-BCv2+m | 21.29 |
| exp_losses | 15.74 | tetris | 19.01 | -17.2% [-17.7%, -16.7%] | 2.6e-33 | amv-Hungarian | 74.03 |
| plan_time_ms | 11.09 | tetris | 11.58 | -4.2% [-9.6%, +1.2%] | 0.00041 | amv-Hungarian | 975 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.67 | shuttle | 10.87 | +255.8% [+250.8%, +260.8%] | 2.6e-33 | amv-BCv2+m | 15.74 |
| exp_losses | 13.6 | tetris | 16.11 | -15.6% [-16.1%, -15.0%] | 2.6e-33 | amv-Hungarian | 60.55 |
| plan_time_ms | 7.744 | endres | 9.532 | -18.8% [-23.9%, -13.1%] | 1.6e-14 | amv-Hungarian | 692.6 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**

## Acceptance report for `v4-any10` (groups with ≥1000 atoms)

Paired over identical seeds. rel. diff = (ours − ref)/ref with paired bootstrap 95% CI (for fill success: difference in proportions). Negative = ours lower. p = paired test (exact McNemar for success, Wilcoxon signed-rank otherwise), Holm-corrected over all tests in this report. The best reference is the post-hoc best of ~20 reference methods on the same data, which biases comparisons *against* our method.

## P model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 43.85 | tetris | 10.04 | +336.5% [+329.6%, +343.3%] | 2.6e-33 | amv-BCv2+m | 19.75 |
| exp_losses | 16.86 | tetris | 18.79 | -10.3% [-10.8%, -9.8%] | 2.6e-33 | amv-Hungarian | 85.75 |
| plan_time_ms | 13.5 | endres | 3.127 | +331.5% [+290.6%, +373.3%] | 2.6e-33 | amv-Hungarian | 1253 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 24.47 | tetris | 8.87 | +175.9% [+168.1%, +183.8%] | 2.6e-33 | amv-BCv2+m | 17.16 |
| exp_losses | 14.37 | tetris-repair | 16.79 | -14.4% [-14.9%, -13.9%] | 2.6e-33 | amv-Hungarian | 61.69 |
| plan_time_ms | 8.161 | endres | 1.985 | +311.2% [+282.8%, +343.2%] | 2.6e-33 | amv-Hungarian | 645.4 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**

## P model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 9.469 | tetris | 7.781 | +21.7% [+17.0%, +26.3%] | 5.5e-13 | amv-BCv2+m | 14.61 |
| exp_losses | 12.22 | tetris-repair | 14.21 | -14.0% [-14.5%, -13.4%] | 2.6e-33 | amv-Hungarian | 55.15 |
| plan_time_ms | 4.066 | endres | 1.969 | +106.5% [+95.9%, +117.4%] | 1.2e-32 | amv-Hungarian | 561.3 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **True**

## U model, N=46, p=0.5, target 0.6·N  (~1059 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 78.48 | shuttle | 11.69 | +571.4% [+563.9%, +578.9%] | 2.6e-33 | amv-BCv2+m | 25.62 |
| exp_losses | 18.22 | tetris-repair | 21.18 | -14.0% [-14.4%, -13.5%] | 2.6e-33 | amv-Hungarian | 70.64 |
| plan_time_ms | 18.08 | tetris-repair | 11.51 | +57.0% [+50.5%, +63.8%] | 2.6e-33 | amv-Hungarian | 802.1 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.55, target 0.6·N  (~1162 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 57.22 | shuttle | 11.42 | +400.9% [+393.8%, +408.1%] | 2.6e-33 | amv-BCv2+m | 21.29 |
| exp_losses | 15.79 | tetris | 19.01 | -16.9% [-17.4%, -16.5%] | 2.6e-33 | amv-Hungarian | 74.03 |
| plan_time_ms | 12.42 | tetris | 11.58 | +7.2% [+1.8%, +13.1%] | 2.9e-07 | amv-Hungarian | 975 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **True**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **False**
* ≥ atommovr best on time, loss and success: **False**

## U model, N=46, p=0.6, target 0.6·N  (~1270 atoms, 200 seeds)

| metric | ours | best reference | value | diff [95% CI] | p (Holm) | best atommovr | value |
|---|---|---|---|---|---|---|---|
| sort_time_ms | 38.67 | shuttle | 10.87 | +255.8% [+250.8%, +260.8%] | 2.6e-33 | amv-BCv2+m | 15.74 |
| exp_losses | 13.63 | tetris | 16.11 | -15.4% [-15.9%, -14.8%] | 2.6e-33 | amv-Hungarian | 60.55 |
| plan_time_ms | 8.475 | endres | 9.532 | -11.1% [-15.5%, -6.0%] | 4.4e-09 | amv-Hungarian | 692.6 |

* time −15% OR loss −15% at ≤ time of the best-loss reference: **False**
* fill success ≥ best reference (point estimate): **True**; not significantly worse (Holm p ≥ 0.05): **True**
* planning < 10 ms: **True**
* ≥ atommovr best on time, loss and success: **False**
