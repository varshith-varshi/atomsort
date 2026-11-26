# Integration guide (atomsort v4)

This guide is for a lab or company that wants to drive an AOD rearrangement stage with atomsort.
**Status:** atomsort is simulation-validated only. Treat its outputs as proposals that your own
hardware interlocks must check.

## 1. Install

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e .                 # core: numpy<2.1, scipy, numba, pandas, matplotlib, pillow
pip install -e '.[test]'         # pytest + hypothesis (then: pytest -q tests)
pip install -e '.[adapters]'     # pulser-core, bloqade (optional exports)
atomsort --version               # 4.0.0
```

Tested with Python 3.12 on Linux x86-64. Exact versions are in `requirements-lock.txt`.

## 2. Describe your machine (hardware profile)

Copy `atomsort/v4/profiles/spec_default.json` and fill in **every** key. Each entry has the form
`{"value": ..., "source": "..."}`. A source is required: cite a measurement or write ASSUMPTION.

| key | meaning |
|---|---|
| spacing_um | SLM trap pitch |
| t_pick_us, t_drop_us | SLM→AOD and AOD→SLM transfer ramps |
| a_max_m_s2 | bang-bang acceleration; one-site motion takes 2√(pitch/a) |
| s_handoff | survival per transfer; a move costs s_handoff² |
| s_transport_per_site | per-site transport survival (1.0 if folded into s_handoff) |
| tau_vacuum_s | lifetime; charged for sorting, imaging **and planning** time |
| t_image_ms | one image incl. readout |
| uniform_displacement | true: one displacement per move (U); false: per-tone ramps (P) |
| min_tone_sep_sites, max_row_tones, max_col_tones | AOD tone rules (null = unlimited) |
| clearance_sites | how close a moving tweezer may pass a stationary atom (< 1) |
| img_false_pos, img_false_neg, img_loss | imaging error model |
| um_per_MHz, f_center_MHz, f_bandwidth_MHz | AOD calibration for the RF export |

`load_profile(path)` refuses missing keys, unknown keys, values outside physical ranges and missing
sources, and names the offending key. Optionally, run
`python -m atomsort.v4.calibrate my_profile.json` once. It calibrates the anytime planner's priors on
development instances and writes `<name>.priors.json`.

## 3. Real-time loop

```python
from atomsort.v4 import plan, warmup
warmup("my_machine.json")                # at start-up: compiles all kernels (seconds; cached on disk)

occ = camera_to_occupancy(image)         # your threshold / classification -> 2-D bool
res = plan(occ, target_mask, profile="my_machine.json")              # deterministic v4-rt
# or: plan(..., deterministic=False, budget_ms=10)  -> anytime portfolio (timing-dependent choice)
sched = res.schedule(t_start_us=0)       # RF tone schedule (dict), see §4
assert res.validate_schedule()["ok"]
send_to_awg(sched)                       # your code
```

- `res.stats` holds the expected losses (with and without the planning charge), sort time, planning time and the number of moves.
- The plan is replayed through the strict checker before it is returned, so an illegal plan raises instead.
- For multi-round operation with imperfect imaging, keep a `closedloop.BeliefTracker`:
  `update(meas)` after each image, `predict(res.moves, cfg)` after execution, and plan on `tracker.view(target)`.
  Fill a site only when it is confidently empty, and declare done only when every target site has P(atom) > 0.99 (DECISION_LOG V4-5).

## 4. RF schedule format (`atomsort-rf/1`)

The schedule is JSON. Top-level fields: grid, pitch_um, um_per_MHz, f_center_MHz, f_min_MHz, f_max_MHz, site_center,
total_time_us, and `moves[]`. Each move has:
- `t0_us`, `t_pick_us`, `t_move_us`, `t_drop_us`, and `profile` = "bang-bang";
- `row_tones[]` and `col_tones[]`, each entry `{site, f_start_MHz, f_end_MHz}`.

All tones of a move ramp up together, sweep together with position fraction x(u) = 2u² (u < ½) or 1 − 2(1−u)², and
ramp down together. `rf.tone_frequencies(seg, t)` samples the instantaneous frequencies and amplitude for AWG synthesis.
The CSV version has one row per tone per move.

`validate_schedule` checks:
- the band;
- tone order and separation in MHz at the start and end of each move;
- that moves don't overlap in time;
- that the moves re-derived from the frequencies alone are legal under the frozen checker.

Its CLI form is `atomsort validate --grid occ.npy --target center:28 --schedule s.json`.

**You must add** amplitude calibration, tone phases, intermodulation management and your AWG's sample format.

## 5. CLI

```bash
atomsort profiles
atomsort plan --grid occ.npy --target center:28 --profile my.json --json s.json --csv s.csv
atomsort plan --grid random:46,0.55,1 --target 'zones:4,4,12,38;26,4,12,38'
atomsort simulate --grid random:46,0.55,1 --target center:28 --err 0.003 --bayes --rounds 10
```

Exit codes: 0 means OK, 1 means the schedule failed validation, 2 means bad input.

## 6. Adapters

- **Pulser** (`adapters.to_pulser`): grid → `RegisterLayout`, occupied target → `Register` on that layout. Pass `device=` to validate against device limits; for example, AnalogDevice rejects a 784-atom register (maximum 80).
- **Bloqade** (`adapters.to_bloqade`): `ListOfLocations` with a `filling` mask, so a program sees the actual defects.
- **Not possible:** neither package represents AOD moves, so the rearrangement itself is exported only as the atomsort RF schedule.
- **atommovr:** `atomsort/external/atommovr_adapter.py` (benchmark adapter, v1).

## 7. Guarantees and non-guarantees

**Guaranteed in simulation:**
- the plans are legal under the stated rules (strict checker, property tests and fuzzing);
- `deterministic=True` outputs are deterministic;
- inputs are validated.

**Not guaranteed:**
- hardware behaviour;
- timing on your controller (re-measure with `python -m atomsort.v4.timing`);
- performance beyond ~1300 atoms in the P model (see RESULTS §2);
- anything listed in RESULTS §4.
