# QEC paper claims check

71 claims, 0 failures

| claim | value | ok |
|---|---|---|
| table I fast d=5 | `FAST & 5 & 5.15 & 5.46 & 5.57 & 5.56 & 5.54 & 5.55 & 5.55 & $-0.2\%$ & 1.9\% \\` | yes |
| table I fast d=7 | `FAST & 7 & 5.15 & 5.65 & 5.88 & 5.87 & 5.80 & 5.81 & 5.84 & $-0.5\%$ & 3.7\% \\` | yes |
| table I fast d=9 | `FAST & 9 & 5.15 & 5.80 & 6.19 & 6.17 & 6.01 & 6.04 & 6.11 & $-1.0\%$ & 6.1\% \\` | yes |
| table I fast_acloss d=5 | `SCEN & 5 & 5.15 & 5.69 & 5.95 & 5.94 & 5.85 & 5.92 & 5.89 & $-0.9\%$ & 4.1\% \\` | yes |
| table I fast_acloss d=7 | `SCEN & 7 & 5.15 & 5.88 & 6.43 & 6.39 & 6.11 & 6.35 & 6.25 & $-2.3\%$ & 8.0\% \\` | yes |
| table I fast_acloss d=9 | `SCEN & 9 & 5.15 & 5.95 & 6.91 & 6.82 & 6.22 & 6.72 & 6.52 & $-4.4\%$ & 12.8\% \\` | yes |
| table I fast_acloss d=11 | `SCEN & 11 & 5.15 & 5.97 & 7.46 & 7.30 & 6.25 & 7.03 & 6.79 & $-6.9\%$ & 18.2\% \\` | yes |
| table I slow d=5 | `SLOW & 5 & 163.8 & 182.0 & 184.3 & 184.2 & 183.4 & 185.1 & 183.7 & $-0.2\%$ & 1.2\% \\` | yes |
| table I slow d=7 | `SLOW & 7 & 279.2 & 304.0 & 308.7 & 308.4 & 305.9 & 318.3 & 307.1 & $-0.4\%$ & 1.4\% \\` | yes |
| table I slow d=9 | `SLOW & 9 & 429.5 & 456.8 & 465.1 & 464.3 & 458.9 & 502.8 & 461.6 & $-0.6\%$ & 1.6\% \\` | yes |
| table I slow d=11 | `SLOW & 11 & 620.0 & 647.8 & 660.7 & 659.2 & 650.0 & 752.1 & 654.6 & $-0.7\%$ & 1.7\% \\` | yes |
| SEQ, PAR, BATCH2D fail on identical shots (all configs) | `` | yes |
| ORACLE vs SEQ max discordant shots | `at most 3 of` | yes |
| shot counts 4000/3000/2000 | `` | yes |
| shot counts | `4000 shots ($d\le7$), 3000 ($d=9$) or 2000 ($d=11$)` | yes |
| abstract refill share | `6--31\%` | yes |
| results refill share | `6--31\%` | yes |
| abstract cited saving | `0.2--1.0` | yes |
| slow saving | `0.2--0.7` | yes |
| fast saving | `0.2--1.0` | yes |
| abstract scenario saving | `2.3--6.9` | yes |
| slow move share | `1.2--1.7` | yes |
| slow closure | `24--47` | yes |
| IDEAL-MOVES bound | `1.2--6\%` | yes |
| NONE and ANC-ONLY fail 1000 cycles (>= 99.95%) in every lossy config | `` | yes |
| NONE/SEQ ratio | `5--360` | yes |
| slow d=9 example | `4.1\% to 0.067\%` | yes |
| LAZY-2 saving | `3--10` | yes |
| LAZY-2 worse count | `in 7 of 8 lossy` | yes |
| LAZY-2 max ratio | `up to $2\times$` | yes |
| B1 saving | `0.5--8\%` | yes |
| B1 error ratio | `4--16$\times$` | yes |
| B2 saving | `0.1--4\%` | yes |
| B2 p at SCEN d=11 | `$p=0.039$` | yes |
| priority p min | `$p\ge0.21$` | yes |
| B = 3 chosen on dev | `` | yes |
| AOYAMA-ST slow d=11 | `752 vs 655` | yes |
| AOYAMA-ST slower than BATCH2D on SLOW, all d, and SCEN d<=11 | `` | yes |
| AOYAMA-ST worse count | `in 4 of 11 configurations` | yes |
| AOYAMA-ST slow d=11 fails | `36 vs 21 failures` | yes |
| AOYAMA-ST slow d=11 p<0.01 | `p=0.0007` | yes |
| AOYAMA-ST faster on FAST | `0--1.2\%` | yes |
| scaling model vs co-sim | `within 1.3\%` | yes |
| SLOW move share < 2% up to d=25 | `` | yes |
| FAST move share d=25 | `34\%` | yes |
| SCEN move share d=25 | `53\%` | yes |
| saving d=25 | `8.5\% and 24.4\%` | yes |
| abstract up to 24% | `up to 24\%` | yes |
| AOYAMA-ST faster than BATCH2D at every FAST d (timing) | `` | yes |
| AOYAMA-ST overtakes (timing) | `from SCEN $d=15$ on` | yes |
| sensitivity loss05: identical failing shots | `` | yes |
| sensitivity fpga: identical failing shots | `` | yes |
| sensitivity fpga282: identical failing shots | `` | yes |
| sensitivity loss2: identical failing shots | `` | yes |
| sensitivity gap100: identical failing shots | `` | yes |
| sensitivity stream: identical failing shots | `` | yes |
| sensitivity slowmove: identical failing shots | `` | yes |
| sensitivity fpga = $-5.0\%$ | `$-5.0\%$` | yes |
| sensitivity gap100 = $-6.4\%$ | `$-6.4\%$` | yes |
| sensitivity slowmove = $-7.7\%$ | `$-7.7\%$` | yes |
| sensitivity loss2 = $-8.8\%$ | `$-8.8\%$` | yes |
| sensitivity loss05 = $-1.9\%$ | `$-1.9\%$` | yes |
| sensitivity stream = $-2.0\%$ | `$-2.0\%$` | yes |
| sensitivity base | `base $-4.4\%$` | yes |
| v6 plan time U | `29.8\,ms (uniform displacement)` | yes |
| v6 plan time P | `4.2\,ms (per-tone` | yes |
| v6 speed-ups | `37.4 and 5.5 times faster` | yes |
| v6 vs v5 P 10k-24k | `5.0--25.8\%` | yes |
| HiPARS 1k range | `34--92\%` | yes |
| HiPARS wins every 1k cell | `[0, 0, 576]` | yes |
| v6 wins every 10k-24k cell vs HiPARS | `[36, 0, 0]` | yes |
