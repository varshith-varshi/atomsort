# CODE TOUR — how the AtomSort code base is organised (read this in order)

Written for you, the author, to study and defend the code. It assumes you know Python and basic algorithms
(sorting, shortest paths, assignment). Physics words are explained in `docs/HOW_IT_WORKS.md`.

The repository grew in versions: v1 → v2 → v3 → v4 (frozen, tag `v4-baseline`) → v5 (this release).
**Old versions were never edited**; each new version added modules next to the old ones. So you will see
`planners/` (v1–v3), `v4/` and `v5/`. The production planner is `atomsort.v5.planner.plan_v5`. It *calls* v4
and v1–v3 code; it does not copy it.

```
atomsort/
  config.py, config_v2.py   every physical parameter (one frozen dataclass)
  model/                    the "rules of the game": grid, moves, legality checker, time, loss
  planners/                 v1–v3 planners + all reference planners (Tetris, Hungarian, Endres, ...)
  external/                 adapter that runs Bernien Lab's atommovr algorithms inside our rules
  simulate/                 Monte Carlo executor (stochastic loss, feedback rounds)
  v4/                       compiled real-time planner (v4-rt), hardware profiles, API/CLI, closed loop
  v5/                       time profiles (T1), batching (S2), overhead-aware policy + selector (T2, S1), demo data
  eval/, bounds/, viz/      benchmark harness, lower bounds, figures
experiments/                one folder per milestone: config.json + scripts that write results/
tests/                      pytest suite (legality, regression, every v5 module)
demo/                       interactive page + video exporter
paper/                      LaTeX paper and its build/reproduce scripts
```

---

## Stop 1 — the rules: `atomsort/config.py` and `atomsort/model/`

Everything else depends on these. If you understand this stop, you can judge whether any plan is legal.

| file | what it does | why it exists |
|---|---|---|
| `config.py` (`Config`) | one frozen dataclass holding every assumption: site spacing 4 µm, `t_pick = t_drop = 15 µs`, `a_max = 6400 m/s²`, `s_handoff = 0.995`, `s_transport_per_site = 0.999`, `tau_vacuum = 30 s`, `clearance_sites = 0.5`, `uniform_displacement` (U vs P model), tone budgets | one place to change the physics; every number has a source in `PARAMETERS.md` |
| `config_v2.py` (`V2Config`) | `Config` + multi-segment moves (`allow_multisegment`, off by default) | the benchmarks use `V2Config` |
| `model/grid.py` | `random_occupancy(n, p, rng)`: each site loaded with probability p | the random starting array |
| `model/target.py` | `centered_square`, `side_for_ratio`: the target region | what "defect-free" means |
| `model/move.py` | `Move(rows, cols, dr, dc)` and `Plan` | one AOD operation = a set of row tones × column tones |
| `model/legality.py` | **`check_move`, `apply_move`, `validate_plan`** | **the ground truth.** Every plan of every planner is replayed through it |
| `model/v2_eval.py` | `v2_validate`, `v2_analyse` (exact expected loss and sort time of a plan) | the analytic loss used for all headline numbers |

**Functions you must understand (Stop 1):**
1. `Move` (`model/move.py`): tweezers sit at *all* intersections of the row set and column set, and *every* atom at
   an intersection moves. Read the docstring: "spectator" atoms are the reason AOD planning is hard.
2. `check_move` (`model/legality.py`): rules L1–L5. L2 = tones keep their order (no crossing) and ≥1 site
   separation, at start and end. L5 = no tweezer, *even an empty one*, passes within 0.5 sites of an atom that stays.
3. `path_offsets`: which lattice sites a straight path "touches" (within the clearance). It is used by the checker,
   the batcher (S2) and the closed loop.
4. `v2_analyse` (`model/v2_eval.py`): expected loss E = Σ_atoms (1 − survival). Survival = s_handoff² per move of
   that atom × s_site^distance × e^(−T_sort/τ).

## Stop 2 — the time model and the metric: `atomsort/v5/timemodel.py`

| function | what it does |
|---|---|
| `TimeProfile` | the hardware's move timing: ramps (`t_pick`, `t_drop`), `a_max`, optional velocity cap `v_max`, motion shape (bang-bang or constant jerk), `tau` |
| `TimeProfile.motion_time(d)` | time to travel d sites: 2√(d/a) bang-bang; with a velocity cap the long moves cruise at v |
| `digest(occ, moves, target, cfg)` → `PlanDigest` | replays a plan once and stores the time-independent part of the loss (per atom) plus every move's distances |
| `CompactDigest.evaluate(profile, t_plan)` | exact expected loss under ANY timing, plus the **planning charge** n·(1 − e^(−t_plan/τ)) |

Why it exists: plans do not depend on timing (checked on 1200 + 1200 instances), so we plan once and evaluate
198 hardware timings exactly. At the spec profile it reproduces `v2_analyse` bit for bit (`tests/test_v5_timemodel.py`).
**The charged loss `exp_losses_plan` is the headline metric.**

## Stop 3 — the reference planners: `atomsort/planners/`

| name (registry key) | file | idea |
|---|---|---|
| `tetris`, `tetris-repair`, `tetris-rr3` | `planners.py`, `lines.py` | balance atoms between rows, then compress columns; one AOD move per line (Wang et al. 2023) |
| `endres` | `planners.py` | 1D compression, rows then columns (Endres 2016) |
| `hungarian`, `parhungarian` | `singles.py` | min-cost assignment, then single-atom moves (Lee 2017, Barredo 2016) |
| `shuttle` | `shuttle.py` | unit-step lattice shuttling (Aoyama 2026, simplified) |
| `amv-*` | `external/atommovr_adapter.py` | atommovr's algorithms run from source, translated move by move into our rules |
| `lr1` | `planners.py` | **our v1 method**: loss-aware row balancing + batched lines + repair |

Functions to know: `get_planner(name)` (`eval/benchmark.py`), `assign_balanced_rows` and `assign_columns`
(`lines.py`, how a line is balanced), `translate_step` (`external/atommovr_adapter.py`, why atommovr plans become
legal moves in our model).

## Stop 4 — the v4 real-time planner: `atomsort/v4/rt_core.py` (frozen)

`plan_rt(occ, target, cfg, mc=2, ...)` is the AtomSort core. Three phases:
1. **reservoir supply** (`_supply_nb` in `planners/v3_fast.py`): for columns that lack atoms, row moves bring atoms in
   from the reservoir (the loaded sites outside the target), using short chains (`mc` = max atoms pushed in a chain).
2. **column compression** (`execute_line_phase_v4` in `v4/phase_fast.py`): every column slides its atoms into the
   target; in the P model one AOD move shifts a whole column, each atom by its own distance.
3. **relay repair** (`_repair_nb`, `_local_reverse`, `_exec_relay`): each remaining hole is filled by a "domino"
   relay: an A* search from the hole finds the cheapest chain of atoms ending at a spare atom; each atom in the chain
   moves one hop. Cost = pick-ups (+256 each) + turns + steps.

Then `_finish` (fallback repairs) and a final legality re-check with the compiled checker `v4/fastcheck.py`
(which mirrors `legality.check_move` rule for rule; `tests/test_v4.py` fuzzes both against each other).

Other v4 files: `anytime.py` (registers `v4-rt`, time-budgeted variants), `profiles.py` + `profiles/*.json`
(hardware profiles, every value with a source), `api.py`/`cli.py` (`atomsort plan ...`), `closedloop.py`
(image → plan → execute on the true grid → re-image), `rf.py` (AOD frequency schedule export).

## Stop 5 — the v5 improvements: `atomsort/v5/`

| file | idea id | what it does |
|---|---|---|
| `batching.py` | S2 | **`batch_plan_fast`**: merges independent single-atom relay hops into shared AOD moves. A hop may overtake earlier hops only if their footprints are disjoint (so they commute); every merged move must pass the ground-truth rules (no spectators, empty tweezers sweep clear). The Python `batch_plan` is the readable reference; the numba `_batch_nb` gives identical output (tested). |
| `planner.py` | T2 + S1 | **`plan_v5(occ, target, cfg, profile)`**: computes the overhead ratio κ (`overhead_ratio`) = vacuum cost of one extra AOD move over the whole array ÷ cost of one extra pick-up; looks up the supply chain length `mc` and batching window from the tuned policy (`policy.json`); the **gate** (`gate_choice`) picks core / lr1 / tetris from κ, hole fraction and atom count. `s1="all"` instead runs all three and keeps the best analytic plan. |
| `policy.json` | — | the tuned policy (dev set only). `policy_n46.json` = the version before the size rules were added |
| `fast_repair.py` | M3 (a) | an attempted speed-up of the relay repair (refreshed A* heuristic). **It did not help** and is not used by `plan_v5`; kept so the negative result can be reproduced |
| `demo_trace.py` | M5 | stochastic replay of a plan for the demo |

Functions you must be able to explain to a judge:
1. `overhead_ratio` (`v5/planner.py`): why the best plan depends on the hardware. With 15 µs ramps a move is cheap
   (κ ≈ 0.3) and pick-ups dominate; with 175–300 µs ramps a move costs more atoms than a pick-up (κ > 1).
2. `gate_choice` + the rules in `policy.json`: a handful of human-readable if-rules, tuned on the dev set.
3. `_batch_run` (`v5/batching.py`, Python version): the commutation argument (disjoint footprints ⇒ same final state).

## Stop 6 — evaluation and experiments

- `experiments/seedsets.json`: which seeds are dev, held-out, old held-out. **Read this before touching data.**
- `experiments/m1/`: time-model sensitivity (old held-out, frozen v4).
- `experiments/m3/`: `gen_candidates.py` (plans every candidate once per instance), `tune_dev.py` (T2/S1 tuning on dev),
  `idle_timing.py` (planning times on an idle machine), `report_heldout.py` (the v5 tables), `closedloop_check.py`
  (Monte Carlo check of the analytic numbers), `gen_scaling.py` / `tune_scaling.py` (sizes up to ~8600 atoms).
- `experiments/m2/`: robustness sweep. `experiments/m4/`: SLM comparison model.
- `atomsort/eval/report.py` → `_boot_rel`: the paired bootstrap used for every confidence interval.

## Stop 7 — tests (`tests/`)

`test_model.py` (each legality rule on hand-made cases), `test_planners.py` (every planner legal in both models; MC
agrees with analytic), `test_v4.py` (compiled checker = ground truth, profiles, closed loop, 5000-atom stress),
`test_v4_regression.py` (frozen v4 numbers reproduce exactly), `test_v5_timemodel.py`, `test_v5_planner.py`
(batching keeps final state and handling loss, compiled = Python, v5 legal in every mode).
Run: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q tests`.

## Suggested reading order (about 3 hours)
`config.py` → `model/move.py` → `model/legality.py` (`check_move`) → `model/v2_eval.py` (`v2_analyse`) →
`v5/timemodel.py` → `planners/planners.py` (Tetris) → `v4/rt_core.py` (`plan_rt`, then `_repair_nb`) →
`v5/batching.py` (`batch_plan`) → `v5/planner.py` (`plan_v5`) → `experiments/m3/report_heldout.py`.
