# v4 audit (independent, read-only)

Scope: atomsort/v4/* and tests/test_v4.py. The ground truth is model/legality.py check_move/validate_plan.
Machine load average during the audit was about 16-18. Every script was niced and finished in under 2 minutes.
The scripts are in the session scratchpad: fuzz1.py (planner legality), fuzz2.py, repro_budget2.py (tone budgets), fuzz3.py (checker, score and kernel equivalence), rfapi.py (RF validator and API), lat.py (latency).

## CRITICAL

**C1. A tone-budget profile can produce illegal plans: the API either raises or, with `check=False`, returns them.**

- Where: rt_core.plan_rt, "lines" mode (more than 120 holes and a rectangular target), with any finite tone budget for which `_tone_split` returns None.
  - `_tone_split` returns None when a vertical move has more row tones than the budget, i.e. the budget is smaller than the move's extent along its motion axis.
  - The fallback `_line_pipeline(occ, target, cfg)` then calls the frozen `lines.execute_line_phase(..., axis=1)`. That function applies the budget in the transposed frame. Its column phase emits moves such as `Move(R=[0,1], C=[5], d=(4,0))` with `max_row_tones=1`.
- Minimal repro of the frozen executor: `cfg = V2Config(max_row_tones=3)`; six atoms in column 2, each moving down by 1. `execute_line_phase(axis=1)` returns one move with 6 row tones, and the checker reports "L2: too many row tones".
- Through the public API (N=46, p=0.55): `plan(occ, t, profile=<spec_default with tones (3,None)|(2,3)|(1,4)>, check=False)` returns a plan that `validate_plan` rejects ("L2: too many row tones"). The same happens with darmstadt and tones (None,3).
  - With `check=True` the user instead gets `RuntimeError("internal error ... please report")`.
  - Forcing lines mode (`small_holes=0`) gave illegal plans on all 5 profiles for every budget in {(1,2),(1,4),(2,1),(2,3),(3,2),(4,1),(3,None)}.
- Why the tests miss it: every budget test uses N ≤ 22, which has fewer than 120 holes, so only relay mode runs (test_random_profiles_fuzz, test_property_all_profiles).
- Built-in profiles at N=46 are not affected: 1×1 goes to single mode, and 50×50 is larger than N.
- Fix:
  - With a budget, route the fallback to `rt_relay_repair` (or swap the row/column budgets for axis=1 in the fallback).
  - Always run fast_validate before returning, and fall back to relay/singles if it fails.
  - Add N=46 tests with budgets of 1–8 on one or both axes.

## MAJOR

**M1. `ZeroDivisionError` whenever `clearance_sites >= 0.70` on every real-machine profile.**
- rt_core.py `rt_relay_repair` (the `clearance_sites >= 0.70` branch) passes the raw `cfg` to v3 `cell_relay_repair`. Its step cost divides by `log(s_transport_per_site)`, and all 4 literature profiles set `s_transport_per_site = 1.0`.
- `_v4x` and `anytime` inherit the problem; anytime then raises "no candidate produced a legal plan".
- The profile schema accepts clearance up to 0.999.
- Repro: cryo profile with `clearance_sites=0.8` → `plan()` raises ZeroDivisionError. In the fuzz this happened in 167/1862 instances, all with clearance 0.72 or 0.95.
- Fix: pass `cost_cfg(cfg)` there.

**M2. The darmstadt_mla_2026 profile probably misrepresents the hardware, and v4-rt is the wrong default for it.**
- Lattice:
  - The 3.65 µm "combined interleaved array" spacing equals the MLA pitch 5.16 µm / √2 = 3.649 µm. That points to the nearest-neighbour distance of two interleaved square lattices (a checkerboard), not to a square grid with 3.65 µm pitch.
  - This is my inference; LITERATURE.md does not settle it.
- Tone budget:
  - `max_row_tones = max_col_tones = 50` allows up to 2500 simultaneous tweezers.
  - The source says "up to 50 parallelized transport tweezers" (D2 addendum), and Sec. III.2 says "up to 38".
  - The paper also uses 1-D passes.
- Default planner:
  - On this profile v4-rt scores 16.67 expected losses against lr1 12.23 and tetris 12.48 (results/v4_profiles.csv; the priors file shows a 0.299 gain for lr1).
  - So the default deterministic `plan()` is about 36% worse than frozen planners on the only parallel-hardware profile.
- Fix: model the lattice as a mask or checkerboard, cap the total tweezer count (or use 50×1), and pick the method per profile.

**M3. String target specs silently produce wrong targets.**
- targets.py `centered_rect`/`rect` use negative or overflowing slices:
  - `plan(occ20x20, "center:30")` is accepted with a 5×5 corner target (rows and columns 15–19).
  - `"rect:18,18,5,5"` is silently cut to 2×2.
  - `"rect:-2,0,3,3"` fails with the misleading "target has no sites".
- Malformed specs raise `ValueError`, not the `InputError` the docstring promises.
- Fix: bounds-check every spec and raise `InputError`.

**M4. The RF validator is weaker than documented.**
- What it does catch: tone crossing (swapped `f_end`, reported as both a separation and an L2 failure) and out-of-band tones (500 MHz). Unit handling is correct: µs from `2·sqrt(d·pitch/a)·1e6`, and the f↔site mapping is consistent.
- What it accepts:
  1. The default window is 75 ± 100 MHz, i.e. [-25, 175] MHz, which includes negative frequencies. The profile schema never checks `f_center - bw/2 > 0`.
  2. A tone 0.4 site off the lattice passes, because `schedule_to_moves` rounds.
  3. `t_move = 0.01 µs` passes, an acceleration far above `a_max`; durations are never checked against cfg.
  4. A negative `t_pick` passes.
  5. The window is read from the schedule itself, so editing `f_min` passes.
- Fix:
  - Validate against `profile.rf` and cfg, not against the schedule's own fields.
  - Require on-lattice frequencies (|residual| < 1e-6 site) and `t_move ≥` the bang-bang minimum.
  - Require nonnegative durations.
  - Require positive frequencies.

**M5. Provenance of the held-out numbers.**
- atomsort/v4/rt_core.py has mtime 18:50:33. The held-out run took 473 s and ended at 18:53:18, so the file was edited mid-run.
- The numba cache files from 18:50 have identical .nbc sizes with every line number shifted by +1, which suggests the compiled kernels are unchanged (a one-line edit near the top).
- The Python-level code that ran (plan_rt, _tone_split) cannot be verified, and v4 is untracked in git.
- Fix: commit, record the hash in the log, and re-run (or at least re-run a subset and diff).

**M6. The reported planning time is not the user-facing latency.**
- `api.plan` reports `plan_time_ms` of about 8–12 ms, but the call takes 63–85 ms wall with the default `check=True`, because the frozen Python `validate_plan` runs on about 400 moves.
- `expected_losses_incl_planning` uses only the 8–12 ms.
- For a real-time control loop that is about 8× off.
- Fix: report the total latency and charge it, or validate with fast_validate in-loop and run the strict check offline.

## MINOR

- **Bayes tracker vs simulator** (closedloop.py `BeliefTracker.predict`):
  - An atom arriving on a possibly occupied site is combined as `1-(1-old)(1-v)` (OR). The simulator kills both atoms (collision), so the correct value is `old(1-v) + v(1-old)`; the tracker overestimates by `2·old·v`.
  - Swept-atom losses are not predicted.
  - `update` is correct: it applies imaging loss, then the readout likelihood, which matches `image()`. Decay is correct.
  - Success is measured on the TRUE grid, as it should be.
- **Closed-loop experiment RNG:**
  - The seed `[off+s, k, 7]` is shared across planners and policies (good), but differs per round cap k. So there are no common random numbers across k, and P(success) is non-monotone in k (v4-rt/bayes: k3 0.23, k4 0.10).
  - The streams also diverge once the plans differ.
  - Wall-clock planning time under load is charged to the true grid, so runs are not reproducible.
  - With n=30 per cell, the SE is about 0.09; most k comparisons are noise.
- **The headline metric hides the feedback-success picture.**
  - success_fb over 3 rounds: v4-rt is not better than v3b in U p=.55 (0.640 vs 0.670) or P p=.5 (0.510 vs 0.525).
  - tetris-rr3 beats v4-rt at p=.6 (P: 0.635 vs 0.590).
  - All of these are within 1–2 SE (about 0.035). State that the "better in all six cells" claim covers expected loss only.
- **About half of v4-rt's charged advantage over v3b comes from planning time measured under load.** U p=.5: −0.516 atoms charged vs −0.225 uncharged. The ranking still holds uncharged in all six cells (paired: 82–100% of instances favour v4-rt, SE 0.003–0.006).
- **The `anytime._GAIN` comment does not match the data.**
  - The comment says "seeds 0-19", but results/v4_dev_raw.csv contains only seeds 0–9.
  - Recomputing the v4-x gain from that file gives 0.0123, against 0.011 in the code.
  - The *.priors.json files use 3 dev seeds × 3 p (9 instances): small, but dev-only.
  - No sign of held-out tuning: priors files were written at 09:40–09:42, held-out at 18:53, and `calibrate.py` uses seeds 0..k-1 with the dev RNG key.
- **The fast checker truncates the tone separation.** fastcheck `_cfg_args` does `int(min_tone_sep_sites)`. With `V2Config(min_tone_sep_sites=1.5)` fast_validate accepts a move the frozen checker rejects. Profiles force integers; only programmatic configs are exposed.
- **anytime timing state:**
  - `anytime._COST` is a process-global EWMA, so v4-any choices depend on process history and load (including in the bench).
  - The first candidate always runs even if it exceeds the budget.
- **calibrate gain:** it becomes NaN/inf if v4-rt ever fails to fill (`inc.mean()` = inf).
- **timing.py** uses the min of 3 runs. That is optimistic for a real-time claim; also report the p99 of single cold-cache runs.
- **Profile sources compared against LITERATURE.md:**
  - cryo `s_handoff` = √0.9905 comes from p_move 99.05%. D1's own "Transfer" line reads the per-moved-atom loss as about 1.3% (p_t = 98.70%). Justify the choice or use √0.987.
  - rt_rb `a_max` 6400 gives about 56 µs per 5 µm. A2 records about 10 nm/µs, i.e. about 500 µs, so the profile is 9× faster than its source. It is marked ASSUMPTION, but the profile is described as "Barredo numbers".
  - rt_rb spacing 5 µm cites a constraint (≥5 µm), not a pitch. Schymik's 5 µm "pitch" is recorded in A4 only as a step length.
  - Everything else checks out: cryo 4.5 µm, τ=2000 s, 0.15% image loss, single tweezer; darmstadt t_pick 175 = (478−128)/2, a_max 891 reproduces 128 µs, √0.993, τ=10 s, t_image 78.6 ms, fidelity mapping; Barredo 0.3 ms, √0.993, τ=10 s; Schymik a_max 8000 → 50 µs, √0.985, τ=20 s.
  - MHz calibration values are honestly marked ASSUMPTION.

## Claims verified

- **Held-out run:**
  - Seeds 100000–100199; 1200 instances × 6 planners.
  - Identical instances for all planners (atoms and holes constant per instance); all plans filled.
  - Charged expected loss vs tetris reproduced exactly: U −14.9/−17.5/−15.9 %, P −10.9/−15.2/−14.7 %.
  - v4-rt beats v3b in all six cells, both charged and uncharged.
- **fast_validate ≡ check_move:**
  - 175,171 random moves (U/P, clearance incl. 0.7071, separation 1–3, budgets, empty-tweezer on/off, displacements up to ±6).
  - 0 mismatches in verdict, reason class or final state.
  - It also agreed with validate_plan on all 7,416 fuzzed v4 plans.
- **fast_score ≡ v2_analyse** on 397 random legal multi-move plans (losses, time, hand-offs, p_success).
- **`_phase_u` is bit-identical to frozen `lines_nb._phase`:** 600 random displacement fields (multi/etc variants), plus the repo test.
- **`_exec_relay` is exact for clearance < 0.70.** Default plan_rt, 1,862 random instances (5 profiles × 10 config variants × rect/ring/checker/zones/random targets): 1,678 plans legal and filled, 0 illegal; the other 167 crashed per M1. Clearance ≥ 0.70 is routed to the frozen code.
- **`_tone_split` is sound whenever accepted.** It is always re-checked by fast_validate; there were 0 illegal "lines+split" plans.
- **RF:** tone crossing and out-of-band are detected; µs/MHz units are correct.
- **Determinism and input checks:** deterministic output in one process (3 identical runs). Grid/target input checks work: NaN, 3-D, strings, 0.5, 2, shape mismatch, empty target, budget, unknown method.
- **Tests:** tests/test_v4.py passes 17/17.

## Not verified

- Idle-machine timings: that pass has not run yet.
- The `_GAIN` values on dev seeds 0–19: only seeds 0–9 are on disk.
- What exactly changed in rt_core.py at 18:50.
- Literature numbers against the papers themselves (checked only against LITERATURE.md).
- The darmstadt lattice geometry (M2 is an inference).
- Anything about real hardware.
