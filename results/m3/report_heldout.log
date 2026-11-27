# M3 held-out results: T2 + S2 + S1 (NEW HELD-OUT, seeds 300000+, 200/cell, N = 46)

Charged loss E_ch = E + n(1 − e^(−t_plan/τ)), τ = 30 s; t_plan from the idle-machine component timing. Δ = relative difference vs the best fast reference in that cell and profile (chosen by charged loss); negative = AtomSort loses fewer atoms. Paired bootstrap 95% CI.

## Named hardware settings (Δ vs best reference, %, p = 0.5 / 0.55 / 0.6)

### U model

| setting | best ref | v4-rt | T2 only | S2 only | T2+S2 core | v5 | v5-all | lr1 |
|---|---|---|---|---|---|---|---|---|
| spec | tetris/tetris-repair | -15.0 / -16.9 / -15.0 | -15.0 / -16.9 / -15.0 | -13.7 / -15.6 / -13.4 | -15.0 / -16.9 / -15.0 | -15.0 / -16.9 / -15.0 | -13.1 / -15.0 / -12.9 | -5.0 / -5.5 / -4.2 |
| darmstadt | tetris/tetris-repair | -10.9 / -14.5 / -16.9 | -10.9 / -14.5 / -16.9 | -11.1 / -14.2 / -16.0 | -10.9 / -14.5 / -16.9 | -9.6 / -13.6 / -16.9 | -10.3 / -13.4 / -15.5 | -9.4 / -10.0 / -9.6 |
| darmstadt_cj | tetris/tetris-repair | -7.6 / -12.4 / -16.2 | -7.6 / -12.4 / -16.2 | -8.0 / -12.3 / -15.3 | -7.6 / -12.4 / -16.2 | -9.1 / -12.1 / -16.2 | -8.5 / -11.8 / -14.9 | -9.1 / -9.7 / -9.3 |
| psca_atlas | tetris/tetris-repair | -10.4 / -14.1 / -15.3 | -10.4 / -14.1 / -15.3 | -9.9 / -13.3 / -14.1 | -10.4 / -14.1 / -15.3 | -10.4 / -14.1 / -15.3 | -8.9 / -12.5 / -13.6 | -6.8 / -7.4 / -6.5 |
| caltech | tetris/tetris-repair | -10.9 / -14.6 / -18.3 | -10.9 / -14.6 / -18.3 | -11.8 / -14.9 / -17.6 | -10.9 / -14.6 / -18.3 | -11.7 / -13.4 / -18.3 | -11.8 / -14.5 / -17.3 | -11.7 / -12.4 / -12.4 |
| barredo | tetris/tetris-repair | -4.4 / -10.2 / -17.4 | -4.4 / -10.2 / -17.4 | -6.0 / -10.9 / -17.0 | -4.4 / -10.2 / -17.4 | -12.5 / -12.9 / -17.4 | -11.5 / -13.2 / -17.1 | -12.5 / -13.2 / -13.4 |

### P model

| setting | best ref | v4-rt | T2 only | S2 only | T2+S2 core | v5 | v5-all | lr1 |
|---|---|---|---|---|---|---|---|---|
| spec | tetris-repair | -11.4 / -15.0 / -13.8 | -11.4 / -15.0 / -13.8 | -12.2 / -15.3 / -13.5 | -11.4 / -15.0 / -13.8 | -11.4 / -15.0 / -13.8 | -10.7 / -14.2 / -12.8 | -3.0 / -3.4 / -2.0 |
| darmstadt | tetris-repair | +8.0 / -3.5 / -12.0 | +8.0 / -3.5 / -12.0 | +1.3 / -7.1 / -12.3 | +0.5 / -7.6 / -12.4 | -2.8 / -5.1 / -12.4 | -1.2 / -7.0 / -11.5 | -2.8 / -3.2 / -2.6 |
| darmstadt_cj | tetris-repair | +11.0 / -1.8 / -11.5 | +11.0 / -1.8 / -11.5 | +3.8 / -5.6 / -11.8 | +3.0 / -6.2 / -11.8 | -2.7 / -4.7 / -11.8 | -0.6 / -5.9 / -11.0 | -2.7 / -3.1 / -2.5 |
| psca_atlas | tetris-repair | -1.6 / -9.2 / -12.7 | -1.6 / -9.2 / -12.7 | -5.1 / -11.0 / -12.6 | -5.5 / -11.2 / -12.7 | -5.2 / -11.2 / -12.7 | -4.9 / -10.5 / -11.7 | -2.9 / -3.3 / -2.1 |
| caltech | tetris-repair | +21.4 / +4.2 / -11.3 | +19.5 / +2.6 / -11.6 | +10.4 / -1.9 / -12.0 | +9.1 / -1.6 / -11.5 | -2.6 / -3.5 / -11.4 | -0.3 / -3.2 / -10.8 | -2.7 / -3.1 / -3.2 |
| barredo | tetris-repair | +41.5 / +16.2 / -8.4 | +35.7 / +10.5 / -10.5 | +25.1 / +7.2 / -9.6 | +19.9 / +4.0 / -10.4 | -2.3 / -2.0 / -10.4 | -0.1 / -1.9 / -10.0 | -2.3 / -2.7 / -3.1 |

CI half-widths: max over the named rows = 0.8 points (v5).

## Whole grid (192 profiles × 3 cells per model): win / tie / loss vs best fast reference

| planner | U win/tie/loss | P win/tie/loss | U Δ range | P Δ range |
|---|---|---|---|---|
| v4-rt | 568/8/0 | 346/19/211 | -17.9…+0.2% | -16.1…+54.7% |
| T2 only | 568/8/0 | 346/19/211 | -17.9…+0.2% | -16.1…+46.3% |
| S2 only | 576/0/0 | 399/19/158 | -17.0…-1.5% | -16.1…+34.6% |
| T2+S2 core | 568/8/0 | 409/24/143 | -17.9…+0.2% | -16.1…+26.9% |
| v5 | 576/0/0 | 576/0/0 | -17.9…-6.1% | -16.1…-1.1% |
| v5-all | 576/0/0 | 544/32/0 | -17.4…-7.7% | -15.3…+0.0% |
| lr1 | 576/0/0 | 576/0/0 | -14.1…-3.6% | -3.5…-1.9% |

**U: v5 vs frozen v4-rt** win/tie/loss 126/34/416, Δ -11.5…+4.3%. **v5 vs best single planner of its portfolio** (T2+S2 core / lr1 / tetris, chosen per cell in hindsight): 14/94/468 (a 'loss' here can be a deterministic +0.001% from the 12 µs gate), cells worse by >0.5% / >1% / >2%: 134 / 96 / 40 of 576, worst Δ +4.31% (r300_a15000_vinf_bangbang, p = 0.5). v5 worse than v4-rt by >0.5% / >1% / >2%: 82 / 64 / 24 cells.

**P: v5 vs frozen v4-rt** win/tie/loss 436/39/101, Δ -36.7…+3.6%. **v5 vs best single planner of its portfolio** (T2+S2 core / lr1 / tetris, chosen per cell in hindsight): 26/95/455 (a 'loss' here can be a deterministic +0.001% from the 12 µs gate), cells worse by >0.5% / >1% / >2%: 100 / 78 / 48 of 576, worst Δ +6.30% (r175_a15000_vinf_bangbang, p = 0.55). v5 worse than v4-rt by >0.5% / >1% / >2%: 36 / 28 / 9 cells.

## S1: how often each planner is chosen (share of instance × profile pairs)

| model | profiles | gate: core / lr1 / tetris | run-all: core / lr1 / tetris |
|---|---|---|---|
| U | grid (192) | 74% / 26% / 0% | 72% / 28% / 0% |
| U | named (6) | 68% / 32% / 0% | 75% / 25% / 0% |
| P | grid (192) | 57% / 43% / 0% | 68% / 32% / 0% |
| P | named (6) | 61% / 39% / 0% | 70% / 30% / 0% |

## Cost of selection

- gate (features + rules): median 12 µs per plan.
- run-all mode: plans core + lr1 + tetris and scores 3 plans (compiled scorer); median planning time 10.8 ms vs 3.1 ms (gate).
- regret of the gate vs an oracle choosing the best of the three in hindsight (atoms, mean): U 0.234, P 0.128.
- end-to-end plan_v5 (Darmstadt profile) spot check, median 3.1 ms over 120 instances.
