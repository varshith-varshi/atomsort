# Closed-loop Monte Carlo check of the analytic charged loss (NEW HELD-OUT subset)

120 instances (first seeds of each cell), 10 MC repetitions each, common random numbers across planners. Charged = loss + idle first-round planning charge (repair-round planning not charged).

## A. Perfect imaging: MC first-round loss vs analytic E_ch (same plans)

| model | p | profile | planner | analytic | MC round 1 (±2 s.e.) |
|---|---|---|---|---|---|
| P | 0.5 | barredo | tetris | 22.16 | 21.54 ± 0.64 |
| P | 0.5 | barredo | v4-rt | 32.08 | 32.11 ± 0.92 |
| P | 0.5 | barredo | v5 | 21.66 | 21.18 ± 0.73 |
| P | 0.5 | darmstadt | tetris | 19.86 | 19.88 ± 0.68 |
| P | 0.5 | darmstadt | v4-rt | 21.85 | 21.42 ± 0.70 |
| P | 0.5 | darmstadt | v5 | 19.32 | 19.04 ± 0.68 |
| P | 0.5 | spec | tetris | 18.70 | 18.95 ± 0.65 |
| P | 0.5 | spec | v4-rt | 16.80 | 16.88 ± 0.58 |
| P | 0.5 | spec | v5 | 16.80 | 16.88 ± 0.58 |
| P | 0.55 | barredo | tetris | 20.04 | 19.84 ± 0.61 |
| P | 0.55 | barredo | v4-rt | 22.85 | 22.86 ± 0.70 |
| P | 0.55 | barredo | v5 | 19.44 | 19.65 ± 0.62 |
| P | 0.55 | darmstadt | tetris | 17.79 | 18.03 ± 0.60 |
| P | 0.55 | darmstadt | v4-rt | 16.97 | 17.17 ± 0.58 |
| P | 0.55 | darmstadt | v5 | 16.63 | 16.79 ± 0.62 |
| P | 0.55 | spec | tetris | 16.61 | 16.51 ± 0.55 |
| P | 0.55 | spec | v4-rt | 14.05 | 14.11 ± 0.58 |
| P | 0.55 | spec | v5 | 14.05 | 14.11 ± 0.58 |
| P | 0.6 | barredo | tetris | 17.08 | 17.04 ± 0.60 |
| P | 0.6 | barredo | v4-rt | 15.48 | 15.69 ± 0.56 |
| P | 0.6 | barredo | v5 | 15.23 | 15.38 ± 0.56 |
| P | 0.6 | darmstadt | tetris | 14.89 | 14.90 ± 0.57 |
| P | 0.6 | darmstadt | v4-rt | 13.10 | 13.48 ± 0.54 |
| P | 0.6 | darmstadt | v5 | 13.08 | 13.47 ± 0.53 |
| P | 0.6 | spec | tetris | 13.69 | 13.48 ± 0.47 |
| P | 0.6 | spec | v4-rt | 11.89 | 11.68 ± 0.53 |
| P | 0.6 | spec | v5 | 11.89 | 11.68 ± 0.53 |
| U | 0.5 | barredo | tetris | 46.81 | 47.27 ± 0.97 |
| U | 0.5 | barredo | v4-rt | 45.74 | 46.62 ± 0.91 |
| U | 0.5 | barredo | v5 | 41.15 | 42.34 ± 1.03 |
| U | 0.5 | darmstadt | tetris | 30.28 | 30.08 ± 0.83 |
| U | 0.5 | darmstadt | v4-rt | 27.50 | 27.08 ± 0.74 |
| U | 0.5 | darmstadt | v5 | 27.43 | 26.87 ± 0.78 |
| U | 0.5 | spec | tetris | 20.98 | 20.97 ± 0.63 |
| U | 0.5 | spec | v4-rt | 18.10 | 17.83 ± 0.60 |
| U | 0.5 | spec | v5 | 18.10 | 17.83 ± 0.60 |
| U | 0.55 | barredo | tetris | 41.60 | 42.66 ± 0.97 |
| U | 0.55 | barredo | v4-rt | 37.21 | 37.89 ± 0.87 |
| U | 0.55 | barredo | v5 | 36.01 | 36.74 ± 0.92 |
| U | 0.55 | darmstadt | tetris | 26.91 | 27.01 ± 0.73 |
| U | 0.55 | darmstadt | v4-rt | 22.94 | 23.06 ± 0.62 |
| U | 0.55 | darmstadt | v5 | 23.12 | 23.31 ± 0.62 |
| U | 0.55 | spec | tetris | 18.60 | 18.47 ± 0.59 |
| U | 0.55 | spec | v4-rt | 15.40 | 15.40 ± 0.50 |
| U | 0.55 | spec | v5 | 15.40 | 15.40 ± 0.50 |
| U | 0.6 | barredo | tetris | 35.24 | 35.33 ± 0.95 |
| U | 0.6 | barredo | v4-rt | 29.33 | 29.68 ± 0.85 |
| U | 0.6 | barredo | v5 | 29.33 | 29.68 ± 0.85 |
| U | 0.6 | darmstadt | tetris | 22.53 | 22.01 ± 0.70 |
| U | 0.6 | darmstadt | v4-rt | 18.89 | 18.88 ± 0.57 |
| U | 0.6 | darmstadt | v5 | 18.89 | 18.88 ± 0.57 |
| U | 0.6 | spec | tetris | 15.35 | 15.70 ± 0.53 |
| U | 0.6 | spec | v4-rt | 13.17 | 13.38 ± 0.50 |
| U | 0.6 | spec | v5 | 13.17 | 13.38 ± 0.50 |

Largest |MC − analytic| over all 90 groups = 2.5 standard errors.

## B. Default imaging (0.1% false pos./neg.), up to 3 repair rounds: v5 vs best reference

Δ = relative difference of mean total charged loss (all rounds) vs the best of tetris / tetris-repair in that cell; the analytic Δ (open loop, same instances) is shown next to it.

| model | p | profile | v5 MC Δ | analytic Δ | sign agrees | v5 success | best-ref success | v4-rt MC Δ |
|---|---|---|---|---|---|---|---|---|
| U | 0.5 | spec | -16.3% | -13.7% | yes | 0.26 | 0.18 | -16.3% |
| U | 0.5 | darmstadt | -13.8% | -9.4% | yes | 0.12 | 0.07 | -13.4% |
| U | 0.5 | barredo | -9.8% | -12.1% | yes | 0.03 | 0.02 | -1.1% |
| U | 0.55 | spec | -18.8% | -17.2% | yes | 0.23 | 0.16 | -18.8% |
| U | 0.55 | darmstadt | -13.2% | -14.1% | yes | 0.14 | 0.10 | -13.1% |
| U | 0.55 | barredo | -9.6% | -13.5% | yes | 0.05 | 0.04 | -7.6% |
| U | 0.6 | spec | -14.2% | -14.2% | yes | 0.23 | 0.23 | -14.2% |
| U | 0.6 | darmstadt | -15.5% | -16.1% | yes | 0.18 | 0.17 | -15.5% |
| U | 0.6 | barredo | -12.4% | -16.8% | yes | 0.07 | 0.07 | -12.4% |
| P | 0.5 | spec | -12.7% | -10.1% | yes | 0.17 | 0.12 | -12.7% |
| P | 0.5 | darmstadt | -4.9% | -2.7% | yes | 0.15 | 0.12 | +5.7% |
| P | 0.5 | barredo | +0.7% | -2.3% | **no** | 0.09 | 0.10 | +43.3% |
| P | 0.55 | spec | -18.2% | -15.4% | yes | 0.17 | 0.17 | -18.2% |
| P | 0.55 | darmstadt | -6.6% | -6.5% | yes | 0.18 | 0.19 | -2.7% |
| P | 0.55 | barredo | -0.2% | -3.0% | yes | 0.09 | 0.12 | +12.8% |
| P | 0.6 | spec | -14.3% | -13.2% | yes | 0.26 | 0.18 | -14.3% |
| P | 0.6 | darmstadt | -11.1% | -12.2% | yes | 0.18 | 0.17 | -6.9% |
| P | 0.6 | barredo | -3.2% | -10.8% | yes | 0.08 | 0.18 | +2.5% |

Sign agreement (v5 better/worse than best reference): 17/18 cells.

## C. Closed loop with paired bootstrap 95% CIs (default imaging; pairs = instance × MC repetition)

| model | p | profile | v5 lost Δ vs best ref [CI] | verdict | success v5 / ref | success diff [CI] |
|---|---|---|---|---|---|---|
| P | 0.5 | barredo | +0.7% [-2.1, +3.6] | tie | 0.09 / 0.10 | -0.01 [-0.07, +0.04] |
| P | 0.5 | darmstadt | -4.9% [-7.5, -2.1] | v5 better | 0.15 / 0.12 | +0.03 [-0.04, +0.09] |
| P | 0.5 | spec | -13.3% [-16.9, -9.5] | v5 better | 0.17 / 0.12 | +0.04 [-0.02, +0.11] |
| P | 0.55 | barredo | -0.3% [-4.1, +3.5] | tie | 0.09 / 0.12 | -0.03 [-0.09, +0.04] |
| P | 0.55 | darmstadt | -6.9% [-10.0, -3.6] | v5 better | 0.18 / 0.19 | -0.01 [-0.09, +0.07] |
| P | 0.55 | spec | -18.4% [-21.6, -14.9] | v5 better | 0.17 / 0.17 | +0.01 [-0.07, +0.08] |
| P | 0.6 | barredo | -3.4% [-7.2, +0.6] | tie | 0.08 / 0.18 | -0.10 [-0.17, -0.04] |
| P | 0.6 | darmstadt | -11.4% [-15.3, -7.5] | v5 better | 0.18 / 0.17 | +0.01 [-0.07, +0.09] |
| P | 0.6 | spec | -14.3% [-18.1, -10.1] | v5 better | 0.26 / 0.18 | +0.07 [-0.01, +0.15] |
| U | 0.5 | barredo | -9.8% [-12.1, -7.4] | v5 better | 0.03 / 0.02 | +0.01 [-0.03, +0.04] |
| U | 0.5 | darmstadt | -13.8% [-16.3, -11.2] | v5 better | 0.12 / 0.07 | +0.05 [-0.01, +0.10] |
| U | 0.5 | spec | -16.7% [-20.0, -13.1] | v5 better | 0.26 / 0.18 | +0.07 [-0.01, +0.15] |
| U | 0.55 | barredo | -9.7% [-12.1, -7.3] | v5 better | 0.05 / 0.04 | +0.01 [-0.03, +0.05] |
| U | 0.55 | darmstadt | -13.3% [-16.5, -10.1] | v5 better | 0.14 / 0.10 | +0.04 [-0.03, +0.10] |
| U | 0.55 | spec | -18.9% [-22.1, -15.6] | v5 better | 0.23 / 0.16 | +0.07 [-0.01, +0.14] |
| U | 0.6 | barredo | -12.4% [-14.9, -9.9] | v5 better | 0.07 / 0.07 | -0.01 [-0.06, +0.04] |
| U | 0.6 | darmstadt | -15.5% [-18.4, -12.6] | v5 better | 0.18 / 0.17 | +0.01 [-0.07, +0.08] |
| U | 0.6 | spec | -14.2% [-17.9, -10.0] | v5 better | 0.23 / 0.23 | -0.01 [-0.10, +0.08] |
