# atomsort v4 API reference

Generated from the docstrings. Public entry points come first.


## `atomsort.v4.api`

Public v4 API.

    from atomsort.v4 import plan
    res = plan(grid, target, profile="spec_default", budget_ms=10)
    res.moves            # list of Move (rank-1 AOD moves; rows, cols, dr, dc)
    res.stats            # expected losses, sort time, planning time, legal, filled ...
    res.schedule()       # AOD RF tone schedule (dict), res.save_json / res.save_csv

Guarantees (simulation-validated only):
  * every returned plan is replayed through the frozen strict legality checker
    (``check=True``, default); an illegal plan raises instead of being returned;
  * ``deterministic=True`` (default) gives bit-identical output for identical
    input (one fixed planner, no timing-dependent choices); ``deterministic=False``
    enables the anytime portfolio, whose choice can depend on machine speed;
  * bad input raises ``InputError`` with a message naming the problem.

### `InputError`

(no docstring)

### `Result(moves: 'list', stats: 'dict', profile: 'Profile', occ: 'np.ndarray', target: 'np.ndarray', info: 'dict' = <factory>) -> None`

Result(moves: 'list', stats: 'dict', profile: 'Profile', occ: 'np.ndarray', target: 'np.ndarray', info: 'dict' = <factory>)

### `plan(grid, target, profile='spec_default', budget_ms=10.0, method='auto', deterministic=True, check=True, priors='auto') -> 'Result'`

Plan a rearrangement.

grid    : 2-D 0/1 array, the MEASURED occupancy (True = atom).
target  : 2-D 0/1 array of the same shape, or a spec string (see targets.parse_target).
profile : built-in profile name, path to a profile JSON, dict or Profile.
budget_ms : anytime budget (used when deterministic=False).
method  : "auto" (v4-rt, or the anytime portfolio if deterministic=False) or
          any registered planner name (e.g. "lr1", "tetris", "v3b").

### `warmup(profile='spec_default')`

Compile every numba kernel once (first call in a fresh process otherwise
pays ~0.5-40 s of JIT; compiled code is cached on disk afterwards).
Call this at control-system start-up, never inside the timing loop.


## `atomsort.v4.profiles`

Hardware profiles (v4): JSON files in atomsort/v4/profiles/ mapping a machine
description to a planner Config plus the extra numbers the closed loop and
the RF exporter need.  Every value carries a ``source`` string: either a
citation (paper + quantity as recorded in LITERATURE.md) or the word
ASSUMPTION.  ``load_profile`` refuses profiles with missing keys, wrong units
or physically impossible values and says exactly which key is wrong.

    prof = load_profile("cryo_pasqal_2026")      # or a path to a .json file
    prof.cfg            -> V2Config used by every planner / checker
    prof.imaging        -> dict(p_false_pos, p_false_neg, p_loss_image)
    prof.rf             -> dict(um_per_MHz, f_center_MHz, f_min_MHz, f_max_MHz)

### `Profile(name: 'str', description: 'str', cfg: 'V2Config', imaging: 'dict', rf: 'dict', sources: 'dict' = <factory>) -> None`

Profile(name: 'str', description: 'str', cfg: 'V2Config', imaging: 'dict', rf: 'dict', sources: 'dict' = <factory>)

### `ProfileError`

(no docstring)

### `list_profiles()`

(no docstring)

### `load_profile(name_or_path) -> 'Profile'`

(no docstring)

### `profile_from_dict(d: 'dict') -> 'Profile'`

(no docstring)


## `atomsort.v4.targets`

Target geometries for v4: rectangles, zoned layouts, arbitrary masks.

### `centered_rect(n, m, h, w)`

(no docstring)

### `checkerboard(n, m, h, w)`

(no docstring)

### `from_ascii(s)`

'#' or 'X' or '1' = target site, anything else = not.

### `parse_target(spec, shape)`

CLI/API helper.  spec: 'center:H' | 'center:HxW' | 'rect:r0,c0,h,w' |
'zones:r0,c0,h,w;r0,c0,h,w' | 'ring:OUTER,INNER' | 'checker:HxW' | path to .npy/.txt

### `rect(n, m, r0, c0, h, w)`

(no docstring)

### `ring(n, m, outer, inner)`

(no docstring)

### `zones(n, m, rects)`

Zoned layout: union of rectangles [(r0, c0, h, w), ...] (e.g. a compute zone + a storage zone).


## `atomsort.v4.rf`

Plan -> AOD RF tone schedule (DECISION_LOG V4-6).

Two crossed AODs: the ROW AOD's tones select grid rows (y), the COLUMN AOD's
tones select columns (x).  Site index s maps to frequency

    f(s) = f_center + (s - s_center) * pitch_um / um_per_MHz

(linear deflection; um_per_MHz and f_center come from the hardware profile and
MUST be calibrated on the machine -- the built-in values are assumptions).

Each move becomes one segment with three phases, absolute times in us:
    ramp-up   [t0, t0+t_pick]              tones at start frequencies, amplitude 0 -> 1
    transport [.., +t_move]                every tone sweeps f_start -> f_end with the
                                           bang-bang profile x(u) = 2u^2 (u<1/2),
                                           1-2(1-u)^2 (u>=1/2), u = time fraction
    ramp-down [.., +t_drop]                amplitude 1 -> 0 at end frequencies
All tones of a move share one time profile (so tone order/separation is
preserved throughout, as the legality checker assumes).

validate_schedule() re-derives the moves from the frequencies alone and replays
them through the frozen strict checker (model/legality.py), and checks the
frequency window, tone separation and timing.  Nothing here is hardware-
tested: it is a simulation-validated interchange format.

### `plan_to_schedule(moves, shape, cfg, rf, t_start_us=0.0)`

(no docstring)

### `schedule_to_moves(sched)`

Inverse map: frequencies -> lattice moves (rounding to the nearest site).

### `tone_frequencies(seg, t_us)`

Instantaneous (row_freqs, col_freqs, amplitude) of a segment at absolute time t_us.

### `validate_schedule(sched, occ, cfg, target=None, rf=None)`

Returns dict(ok, problems, legal, filled).  Checks:
frequency window (taken from the PROFILE's ``rf`` dict when given, not from
the schedule itself), every tone on a lattice site (|residual| < 0.05 site),
tone separation (in MHz) at start/end of every move, ramp times equal to the
profile's, transport time >= the bang-bang minimum for a_max,
non-overlapping monotone timing, and legality of the re-derived moves under
the frozen strict checker.

### `write_csv(sched, path)`

(no docstring)

### `write_json(sched, path)`

(no docstring)


## `atomsort.v4.closedloop`

v4 closed-loop simulator: image -> plan -> execute -> re-image -> repair,
with imaging errors and stochastic losses (DECISION_LOG V4-5).

Physics / measurement model (every number from the hardware profile; the
loss-on-unseen-atom rules below are ASSUMPTIONS, chosen conservative):
  * imaging: each real atom is lost with p_loss_image, then each site is
    misread: atom -> "empty" with p_false_neg, empty -> "atom" with p_false_pos.
    Imaging takes t_image; vacuum loss exp(-t/tau) applies to every waiting atom.
  * the planner sees ONLY the measured image.  Its plan is legal for that
    image, not necessarily for the true grid:
      - a "ghost" (false positive) at a tweezer intersection: nothing moves;
      - an unseen real atom at an intersection is carried along (it IS picked);
      - an unseen stationary atom within the clearance of any moving tweezer
        path (loaded, or empty if empty_tweezer_clearance) is LOST (ASSUMPTION:
        heating / accidental drag treated as loss);
      - an atom dropped onto an occupied site: BOTH atoms are lost (ASSUMPTION:
        light-assisted collisions in one trap).
    Transport survival per moved atom s_handoff^2 * s_site^dist, as everywhere.
  * planning time is wall clock of the planner and charged as vacuum loss.
  * stop rule: stop when the measured image shows a full target, or after
    ``max_rounds`` rearrangement rounds.  TRUE success = the real target is
    full at the end; "declared" success = the final image says so.

Continuous reloading (``reload_cycles``): after each experiment a fraction
``p_exp_loss`` of target atoms is lost (ASSUMPTION: e.g. readout loss), the
reservoir outside the target is re-loaded (each empty non-target site filled
with p_load, taking t_reload), and the loop repairs the target again instead
of re-sorting from scratch.

### `BeliefTracker(shape, prior, imaging, hole_thr=0.02)`

Per-site occupancy belief b = P(atom) across rounds (DECISION_LOG V4-5).

predict: apply the executed plan to b (an atom at an intersection moves
         with its tweezer and survives with s_handoff^2 s_site^d), vacuum
         decay for the elapsed time;
update : Bayes rule with the imaging error model (p_false_pos/neg, p_loss_image).
view   : the occupancy handed to the planner.  A target site counts as a
         HOLE only if b < hole_thr (confidently empty); otherwise it is
         treated as occupied, so the planner never drops an atom onto a
         site that may hold an unseen atom (collision = 2 atoms lost),
         at the price of sometimes waiting a round.  Outside the target
         a site is an atom if b > 0.5.

### `acquire(true, rng, imaging, cfg, n_images=1, fuse='or')`

Take n_images images (each t_image, vacuum loss during the exposure,
then imaging loss, then readout errors) and fuse them per site:
'or'  -> occupied if ANY image shows an atom  (false negatives ~ p_fn^n),
'and' -> occupied if ALL images show an atom  (false positives ~ p_fp^n).
Returns (true, measured, time spent).

### `best_round_count(results_by_k, t_load=0.2)`

results_by_k: {k: list of run dicts}.  Returns the k maximising the
rate of TRUE defect-free arrays per second, (P_success / (t_load + E[cycle]))
with t_load = time to load a fresh array (ASSUMPTION 200 ms), plus the table.

### `execute_true(true, moves, cfg, rng)`

Execute a plan on the TRUE grid (see module doc).  Returns (grid, T, events).

### `image(true, rng, im)`

(no docstring)

### `run_closed_loop(occ, target, planner, cfg, imaging, rng=None, max_rounds=3, charge_planning=True, n_images=1, fuse='or', confirm=False)`

confirm=True: when the fused image shows a full target, take ONE more
image; declare success only if it is also full, else keep repairing.

### `run_closed_loop_bayes(occ, target, planner, cfg, imaging, rng=None, max_rounds=3, prior=0.5, hole_thr=0.02, charge_planning=True)`

(no docstring)

### `run_continuous(occ, target, planner, cfg, imaging, rng=None, cycles=10, p_exp_loss=0.02, p_load=0.55, t_reload=0.1, max_rounds=3)`

Continuous-reloading mode.  Returns per-cycle dicts.


## `atomsort.v4.anytime`

v4 anytime planner (DECISION_LOG V4-3).

    plan = plan_anytime(occ, target, cfg, budget_s=0.010)

1. Produce a first legal plan immediately (``first``; default "v4-rt", the
   fastest planner we have; ``first="lr1"`` gives the behaviour literally
   asked for in the v4 brief -- see V4-3 for why it is not the default).
2. While the budget allows, run further candidates (cheapest first) and keep
   the best plan.  A candidate is only started if its PREDICTED run time
   (online estimate, ms per atom, EWMA) fits in the remaining budget, so the
   budget can be overshot by at most one mis-predicted candidate; the
   overshoot is recorded in ``plan.info``.
3. Every candidate is replayed through the compiled checker (fastcheck); an
   illegal candidate is discarded (never returned) and counted.
4. Ranking: filled first, then lowest expected loss.  Because all atoms wait
   while we plan, the vacuum loss of the elapsed planning time is reported
   (``info["exp_losses_plan"]``).  With ``voc=True`` (default) a candidate is
   only run if its value of computation is positive:
       prior_gain[name] * incumbent_loss  >  atoms * (1 - exp(-predicted_time / tau))
   prior_gain = mean relative loss reduction over the v4-rt incumbent measured
   on DEVELOPMENT seeds (V4-3).  If the incumbent does not fill the target,
   every candidate that fits the budget is run.  So a long-lived (cryogenic)
   machine spends its budget on the exact repair, a tau = 30 s one does not.

### `plan_anytime(occ, target, cfg, budget_s=0.01, first='v4-rt', order=('v4-rt', 'v4-x', 'lr1-split', 'v4-rt-c3', 'v4-rt-w1'), voc=True, priors=None)`

priors: {candidate: relative gain} (e.g. from calibrate.calibrate_priors
for the machine's profile); default = the spec-model dev priors _GAIN.

### `reset_cost_model()`

The run-time estimates are a process-global EWMA (choices therefore depend
on the process history and machine load -- audit); reset to the priors.


## `atomsort.v4.rt_core`

v4 real-time core: the v3b pipeline with the relay repair moved entirely into
numba (DECISION_LOG V4-2).

What changed versus v3 ``cell_relay_repair`` (frozen, untouched):
  * v3 ran up to ~13 global multi-source Dijkstra rounds per plan, because a
    hole whose spare was already used in the round was deferred to the next
    round.  v4 runs ONE global Dijkstra (same costs, same tie-breaking) to fix
    the hole order (deepest first, then cheapest), keeps the global path when
    its spare is still unused, and otherwise runs a LOCAL reverse Dijkstra from
    that hole on the live grid, stopping at the first spare it settles.
  * path -> straight single-atom segments -> exact per-hop legality check
    (all lattice sites on a segment must be empty; exact when
    clearance < 0.707, see v2_paths._fast_seg_ok) -> apply, all compiled.

The supply / column phases are the frozen v1/v3 kernels.  Every plan is still
replayed through the strict v1 checker by tests and benchmarks.

### `cost_cfg(cfg)`

Config used ONLY for path-cost weights: the frozen v3 step-cost formula
divides by log(s_transport_per_site), so a profile that folds distance loss
into the hand-off (s_transport_per_site = 1) gets a tiny per-site loss
(1e-6) for weighting.  Legality never depends on these numbers.

### `plan_rt(occ, target, cfg, mc=2, lam=0.5, col_w=2.0, small_holes=120)`

v4 real-time planner (v3b algorithm, compiled repair).

Hardware variants (V4-4): a single moving tweezer (1 x 1 tones) uses the
compiled relay planner alone; a finite tone budget plans without the budget
and splits over-budget moves perpendicular to their motion, then re-checks
the whole plan (falls back to the frozen budget-aware executor if needed).

### `rt_relay_repair(cur, target, cfg)`

Drop-in replacement of v3 cell_relay_repair.  Returns (moves, cur).

### `step_cost(cfg)`

(no docstring)


## `atomsort.v4.fastcheck`

v4 compiled legality checker + exact expected-loss scorer for rank-1 AOD moves.

``fast_validate`` mirrors model/legality.check_move rule for rule (L1-L5,
same clearance geometry, same tone rules); tests/test_v4.py cross-checks it
against the frozen ground-truth checker on random moves (legal and illegal)
and on every v4 plan.  It exists because the anytime planner and the RF
exporter must validate plans inside a millisecond budget; the frozen checker
(Python, ~20 us per move) stays the ground truth for benchmarks.

``fast_score`` returns the same expected_losses / sort_time / filled as
model/v2_eval.v2_analyse for plans of ordinary Moves.

### `fast_score(occ, moves, target, cfg, flat=None)`

expected_losses (v1/v2 definition), sort_time, filled, handoffs, log p_success.

### `fast_validate(occ, moves, cfg, target=None, flat=None)`

Same return dict as legality.validate_plan.


## `atomsort.v4.adapters`

Adapters to other neutral-atom software (v4; see INTEGRATION.md "Adapters").

What IS possible (and implemented):
  * Pulser (pulser-core 1.10.1): the SLM grid becomes a ``RegisterLayout`` (one
    trap per site, coordinates = site * pitch); the target (or the atoms that
    are actually present after a simulated closed loop) becomes a
    ``Register`` defined on that layout (``layout.define_register``), which
    is what Pulser devices with ``requires_layout=True`` expect.  Device limits
    (max atoms, min distance, radial extent) are checked by Pulser itself when
    a Sequence is built; ``to_pulser`` can optionally validate against a device.
  * Bloqade (bloqade-analog 0.16.9): the grid becomes a ``ListOfLocations``
    with a ``filling`` mask (vacant sites = defects left after rearrangement),
    so the downstream analog program sees the exact defect pattern.

What is NOT possible (documented, not faked):
  * neither package models AOD rearrangement moves: Pulser sequences act on a
    fixed register and Bloqade-analog programs on a fixed geometry.  The
    rearrangement itself is therefore exported as our own RF schedule
    (atomsort.v4.rf), not as a Pulser/Bloqade object.
  * no hardware submission is done or tested from here.
atommovr: see atomsort/external/atommovr_adapter.py (v1, unchanged).

### `site_coords(shape, pitch_um)`

(no docstring)

### `to_bloqade(occupied, pitch_um, region=None)`

Bloqade-analog ListOfLocations; ``filling`` False = vacant (defect).
region: optional bool mask of the sites to export (default: all).

### `to_pulser(occupied, pitch_um, device=None, prefix='q')`

Returns (layout, register).  ``occupied``: bool grid of sites that hold
an atom (e.g. the target, or the simulated final occupancy).


## `atomsort.v4.calibrate`

Per-profile calibration of the anytime planner's value-of-computation priors
(DECISION_LOG V4-3).  Runs every candidate on DEVELOPMENT instances (seeds
0..k-1, never the held-out range) for a hardware profile and records the mean
relative expected-loss reduction over the v4-rt incumbent and the run time.

    python -m atomsort.v4.calibrate cryo_pasqal_2026 [--N 46 --seeds 6]

writes atomsort/v4/profiles/<name>.priors.json, which atomsort.v4.api.plan
loads automatically for that profile.

### `calibrate_priors(profile, N=46, seeds=6, ps=(0.5, 0.55, 0.6))`

(no docstring)

### `load_priors(name)`

(no docstring)

### `main(argv=None)`

(no docstring)
