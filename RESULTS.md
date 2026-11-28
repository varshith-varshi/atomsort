# RESULTS

**Everything here is simulation-validated only.** No result has been run on hardware. Every plan
reported was replayed through the frozen strict legality checker (`model/legality.py`), and no
illegal plan was ever accepted. Held-out seeds are ≥ 100000; development used seeds 0–29.

Model and loss definitions are in PROBLEM_SPEC.md. Decisions are in DECISION_LOG.md: D*, I-* (v1),
V2-*, V3-* and V4-*.

## 0. Status of the evaluation pipeline

| item | status |
|---|---|
| v3 held-out (v3b, v3b-x, Tetris refs) | done: `results/v3_large_heldout_*`, `v3_acceptance_prelim.md` |
| v4 held-out (v4-rt, v4-any10, v3b, lr1, tetris, tetris-rr3) | done, re-run at commit f1dd607: `results/v4_large_heldout_*`, `v4_acceptance_v4_large_heldout_{charged,plain}.md` |
| v1 held-out reference run (endres, hungarian, shuttle, parhungarian, atommovr …) | `large` suite **done** and merged (`python -m atomsort.eval.merged_heldout`, DECISION_LOG P-2); supplementary suites main / large70 / targets / exact still running (`results/final_runs.log`) |
| independent audit | done: `results/v4_audit.md`; fixes in DECISION_LOG V4-9 |
| idle-machine planning time (v3 + v4) | **scheduled**: `results/idle_timing_waiter.sh` runs `eval/v3_timing` and `v4/timing` alone once the v1 run ends → `results/v4_timing_summary.txt` |

All planning times below were measured while a 14-process benchmark ran on the same 16-thread laptop
CPU (i7-13620H). They are therefore pessimistic. The < 10 ms claim is only made from the idle pass.

## 1. v4 headline (held-out, ~1060–1270 atoms, N = 46, target 28×28, 200 seeds per cell)

The primary metric is the **planning-charged expected loss**, defined as
exp_losses + atoms·(1 − e^(−t_plan/τ)), with τ = 30 s.
Each cell gives the relative difference vs the **best of all 17 references** on identical instances (merged v1 + v4
held-out runs, `python -m atomsort.eval.merged_heldout` → `results/merged_heldout_{charged,plain,pairs}.*`; DECISION_LOG P-2),
with a paired bootstrap 95% CI. The best reference is Tetris or tetris-repair (Tetris + our batched repair) in every cell.

Losses are from the clean re-run at commit f1dd607 (audit M5); they are bit-identical to the first run. Only the
load-dependent planning times, and therefore the charge, moved, by ≤ 0.4 points.

| planner | model | p = 0.5 | p = 0.55 | p = 0.6 |
|---|---|---|---|---|
| **v4-rt** | U | −14.2% [−14.6, −13.7] (vs tetris-repair) | **−17.2%** [−17.7, −16.7] (vs tetris) | **−15.6%** [−16.1, −15.0] (vs tetris) |
| **v4-rt** | P | −10.7% [−11.2, −10.2] (vs tetris) | −14.7% [−15.2, −14.2] (vs tetris-repair) | −14.2% [−14.8, −13.6] (vs tetris-repair) |
| v4-rt vs Tetris only (earlier report) | U / P | −14.7 / −10.7% | −17.2 / −15.0% | −15.6 / −14.4% |
| v4-any10 | U | −14.5% | −16.9% | −15.4% |
| v4-any10 | P | −10.3% | −14.7% | −14.2% |
| v3b (v3 real-time) | U | −12.4% | −15.7% | −15.1% |
| v3b | P | −8.2% | −13.3% | −13.9% |
| v3b-x (v3 quality, from the v3 run) | U | −0.6% | −8.7% | −12.3% |
| v3b-x | P | +4.7% | −4.2% | −9.8% |

(Rows below the first two are vs Tetris, from the v4 same-harness report.)
Without the planning charge (v1 definition), v4-rt reaches U −15.3 / −17.5 / −15.5% and P −12.1 / −15.7 / −14.3% vs
Tetris. This is better than v3b in all six cells. The v3b numbers are reproduced exactly from the v3 run, which serves as a harness check.
No atommovr variant is close: the best by plain loss, amv-Hungarian+m, loses 26.5 atoms vs 15.3 for v4-rt (U, p = 0.55).

![v4 held-out Pareto](results/figures/v4_pareto_heldout.png)

*Figure: mean sort time vs planning-charged loss per planner and fill level (`python -m atomsort.v4.plots`).
The paper's Fig. 2 (`paper/figures/fig_pareto.pdf`) includes all 17 references.*

**Other metrics for v4-rt on held-out data (re-run):**
- **Fill success within 3 rounds:** U 0.580 / 0.620 / 0.580 against tetris-rr3 0.480 / 0.530 / 0.590. P 0.535 / 0.605 / 0.590 against 0.520 / 0.545 / 0.660. None of the differences is significant after Holm correction.
- **Median planning time under load:** U 15.0 / 10.1 / 6.9 ms against v3b 21.7 / 14.3 / 7.9 ms. P 10.8 / 6.4 / 3.1 ms against v3b 16.4 / 9.9 / 3.6 ms.
- **Sort time:** U 78.5 / 57.2 / 38.7 ms against Tetris 71.8 / 58.5 / 46.9 ms. In the P model it is **longer**: 43.8 / 24.5 / 9.5 ms against 10.0 / 8.9 / 7.8 ms, because relays execute one after another.

**Definition-of-done check (strict: ≥ 15% lower loss at equal-or-better sort time, fill success not worse):**
- **Met** in the U model at p = 0.55 and 0.6.
- **Missed by 0.3 points** at U p = 0.5 (−14.7%).
- **Not met in the P model.** The loss gain is there, but sort time is longer than Tetris's.
- The criterion "beats atommovr on every metric" is **not yet checkable** for v4, because that needs the v1 merge.

## 2. v4 experiments (development seeds)

**Real-time core** (V4-2): the U-model line phase is bit-identical to the frozen kernel. The repair now uses
A\* search. On dev seeds this gives 35% less planning time and slightly lower loss than v3b.

**Anytime and value of computation** (V4-3, `results/v4_dev_*`). Spending a larger budget makes things *worse* once
planning is charged. Planning-charged loss vs Tetris in the U model:

| budget | v4-rt | 10 ms | 50 ms, no value-of-computation rule |
|---|---|---|---|
| U | −15.5% | −15.4% | −6.4% |

So the value-of-computation rule is the default.

**Hardware profiles** (`results/v4_profiles.csv`, N = 46, p = 0.55, 6 dev seeds). Mean planning-charged expected loss:

| profile | v4-rt | best anytime | lr1 | Tetris | Hungarian |
|---|---|---|---|---|---|
| spec_default (τ 30 s) | **15.52** | 15.56 | 17.32 | 18.05 | 32.64 |
| cryo_pasqal_2026 (1 tweezer, τ 2000 s) | **7.47** | 7.47 | 10.84 | 11.11 | 15.92 |
| darmstadt_mla_2026 (P, ≤ 50 tones per axis, τ 10 s) | 17.43 | **13.92** (50 ms; picks budget-split lr1) | 27.12 | 28.65 | 128.6 |
| rt_rb_single_tweezer (Barredo-like, 10 nm/µs) | **144.2** | 144.4 | 234.5 | 227.6 | 246.7 |
| rt_schymik_2020 | **18.31** | 18.41 | 45.00 | 42.91 | 44.86 |

Since audit M2, the deterministic `plan()` on the Darmstadt profile also runs the calibrated lr1-split candidate and
keeps the better plan.

**Arbitrary and zoned targets** (`results/v4_targets.csv`, 10 dev seeds). v4-rt filled every instance:
two-zone layout, ring, checkerboard, 20×40 rectangle and 28×28 square.
- Our lr1 and tetris-rr3 implementations handle only rectangular targets (a limitation of our two-phase code, not of the Tetris algorithm); they raise errors on 120 cases.
- Against Hungarian, v4-rt has 8–46% lower planning-charged loss on the three non-rectangular shapes (checkerboard, ring, two zones), e.g. ring 10.3 vs 18.4 and zones 13.3 vs 24.5 (U); 52–66% on the rectangle and square.

**Scaling** (`results/v4_scaling.csv`, p = 0.5, 3 dev seeds, under load). Median planning time and planning-charged loss for v4-rt vs Tetris:

| atoms | U plan [ms] | U loss v4 / tetris | P plan [ms] | P loss v4 / tetris |
|---|---|---|---|---|
| 1069 | 13.7 | 18.0 / 20.6 | 9.3 | 16.6 / 18.3 |
| 2460 | 40.8 | 58.7 / 66.8 | 34.3 | 50.6 / 49.4 |
| 5046 | 145 | 199 / 261 | 104 | **152 / 119** |
| 7222 | 266 | 399 / 651 | 216 | **296 / 188** |

v4 keeps its advantage in the U model up to 7200 atoms. **In the P model it loses to Tetris above ~2500 atoms.**
Planning time grows roughly as atoms^1.5–1.6 (log-log fit of v4-rt, 200–7200 atoms; an earlier "^1.8" was not supported by the data), and serial relays dominate. The ≥15% claim therefore holds only at ~1000–1300 atoms.

**Closed loop with imaging errors** (`python -m atomsort.v4.experiments closedloop` → `results/v4_closedloop.csv`;
30 dev seeds, N = 46, p = 0.55; true success, best round cap by rate; ± ≈ 0.17 at 95% for 30 runs):

| read error | v4-rt naive | v4-rt + Bayes tracker | collisions at k = 8, naive → Bayes | tetris-rr3 naive → Bayes |
|---|---|---|---|---|
| 0.1% | 0.60 (k = 8) | 0.73 (k = 12) | 8.1 → 0.4 atoms | 0.67 → 0.77 |
| 0.3% | 0.10 | **0.47** (k = 12) | 26.7 → 1.3 | 0.10 → 0.50 |
| 1% | 0.00 | **0.20** (k = 6) | 74.1 → 3.6 | 0.00 → 0.20 |

(Re-run after the audit fixed the Bayes collision rule. Collision losses at k = 8 fall by about 95%.) False declarations of success are ≤ 0.03 per cell. At 0.1% the tracker makes no measurable difference
(within noise). At ≥ 0.3% it is the difference between a loop that works and one that doesn't, whatever the planner.
The best round cap is high (8–12) because repair rounds are cheap (~25–40 ms).

**Continuous reloading** (`results/v4_reload.csv`, 10 seeds × 8 cycles; assumptions: 2% of target atoms lost per
experiment, 100 ms reservoir reload, 200 ms fresh MOT load). Success 0.55 vs 0.50, mean cycle 0.28 s vs 0.45 s.
That is ≈ 1.8× more defect-free arrays per second.

## 3. Earlier versions (unchanged; details in the files)

- **v1:** lr1 portfolio, two-phase line planning. Held-out reference run in progress. Earlier prelim and dev tables are in `results/` and DECISION_LOG I-*.
- **v2:** path-domino relays, the extended move model X1, hybrids. Results are in `results/v2_*` and DECISION_LOG V2-13; see the audit corrections listed there.
- **v3:** reservoir-row parallel supply plus fast relay repair. Results are in `results/v3_acceptance_prelim.md`. Plain-loss gains vs Tetris for v3b-x were U −15.0 / −18.4 / −15.6% and P −11.7 / −16.7 / −14.5%.

## 4. Assumptions a lab must check before trusting any number

1. **Loss model:** independent losses, s_handoff per pick-up and per drop, s_transport per site, and vacuum e^(−t/τ). There is no heating build-up and no dependence on how many tones the AOD drives.
2. **Bang-bang motion and constant ramps.** Real constant-jerk profiles (Darmstadt) or optimal-control ramps change move times.
3. **Clearance 0.5 sites, and empty tweezers forbidden over atoms.** These set what counts as legal.
4. **Linear AOD frequency↔position map.** The um_per_MHz, centre and bandwidth values are assumptions. Intermodulation, amplitude equalisation and tone-count limits on power are not modelled.
5. **Imaging error model:** independent per-site false positives and negatives. Two closed-loop rules are assumptions: an unseen atom swept by a tweezer is lost, and two atoms in one trap are both lost.
6. **Planning time is from a laptop CPU.** An FPGA or embedded controller is different, and JIT warm-up must happen before the experiment.
7. **Profile values** marked ASSUMPTION in `atomsort/v4/profiles/*.json`.
