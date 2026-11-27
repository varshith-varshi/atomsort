# EXPERIMENT LOG (v5 work, from 2026-11-27)

One line per experiment: date | what | command | key numbers | conclusion. Older experiments are in DECISION_LOG.md.

| date | what | command | key numbers | conclusion |
|---|---|---|---|---|
| 2026-11-27 | M0: froze baseline | `git tag v4-baseline 636c0e8` | — | v4-rt code path frozen |
| 2026-11-27 | M0: reviewed existing time-model runs (pre-v5, DECISION_LOG P-3; 10 planners, 1200 held-out instances) | `python -m atomsort.eval.timemodel_check --setting {darmstadt,barredo}` (run before this session) | v4-rt vs best external ref (Tetris), charged loss. Darmstadt (175 µs ramps, a 891): U −10.4/−15.0/−17.1%, P **+8.9**/−3.5/−12.4%. Barredo (300 µs, a 80): U −3.9/−10.7/−17.3%, P **+42.3/+16.0**/−8.3% (p = 0.5/0.55/0.6) | The headline does not survive slow hardware in the P model at p ≤ 0.55. Input to M1. `darmstadt_tau10` was still running at the time of writing. |
