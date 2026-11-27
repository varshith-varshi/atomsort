# EXPERIMENT LOG (v5 work, from 2026-11-27)

One line per experiment: date | what | command | key numbers | conclusion. Older experiments are in DECISION_LOG.md.

| date | what | command | key numbers | conclusion |
|---|---|---|---|---|
| 2026-11-27 | M0: froze baseline | `git tag v4-baseline 636c0e8` | — | v4-rt code path frozen |
| 2026-11-27 | M0: reviewed existing time-model runs (pre-v5, DECISION_LOG P-3; 10 planners, 1200 held-out instances) | `python -m atomsort.eval.timemodel_check --setting {darmstadt,barredo}` (run before this session) | v4-rt vs best external ref (Tetris), charged loss. Darmstadt (175 µs ramps, a 891): U −10.4/−15.0/−17.1%, P **+8.9**/−3.5/−12.4%. Barredo (300 µs, a 80): U −3.9/−10.7/−17.3%, P **+42.3/+16.0**/−8.3% (p = 0.5/0.55/0.6) | The headline does not survive slow hardware in the P model at p ≤ 0.55. Input to M1. `darmstadt_tau10` was still running at the time of writing. |
| 2026-11-27 | M1: new seed sets defined and verified disjoint | `python -m experiments.check_seedsets` | 90 pairwise checks, 0 overlapping instances | new_dev ≥ 200000, new_heldout ≥ 300000 (experiments/seedsets.json) |
| 2026-11-27 | M1: T1 time-model module + tests | `pytest tests/test_v5_timemodel.py` | 12 passed; spec profile bit-identical to v2_analyse | evaluation-only flags: v_max, constant jerk, ramps |
| 2026-11-27 | M1: plan sweep, old held-out, 10 fast planners × 28 planner configs; 11 slow refs once | `experiments/m1/run_m1_timemodel_check.sh` | 0/1200 plans changed with timing for any planner; spec losses match v4 headline to 4e-13 (7200 pairs) and v1 refs to 8e-13 (11280 pairs) | v4-rt plans are timing-blind |
| 2026-11-27 | M1: idle-machine planning time | `python -m experiments.m1.idle_timing_timemodel_check --reps 3` | v4-rt median 1.3–7.1 ms (max 10.4); Tetris 1.3–5.2; load avg 0.9–2.1 | planning is 1–13% of plan+sort cycle |
| 2026-11-27 | M1: time-model sensitivity report (192 profiles + 6 named) | `python -m experiments.m1.report_timemodel_check` | U: 568 win / 8 tie / 0 loss of 576; P: 350 / 15 / 211. Darmstadt P +8.2/−3.8/−12.3%, Barredo P +41.9/+16.0/−8.2%, U all −4…−18% | **headline fails in P model at p ≤ 0.55 with realistic ramps (rule 6)**; see results/m1/M1_SUMMARY.md |
