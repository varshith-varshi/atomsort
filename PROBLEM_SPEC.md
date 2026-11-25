# PROBLEM_SPEC — defect-free atom rearrangement with a 2D AOD

All parameters live in `atomsort/config.py`; every default is an *assumption* (see
DECISION_LOG.md D1–D14). Code references point to the implementation of each rule.

## 1. Objects

* **Grid.** Static SLM traps at integer sites (r, c), 0 ≤ r < n_r, 0 ≤ c < n_c,
  pitch `a = spacing` (default 4 µm). State: occupancy `X ∈ {0,1}^{n_r×n_c}`.
* **Loading.** X_rc ~ Bernoulli(p) i.i.d., p ∈ [0.5, 0.6].
* **Target.** `T ∈ {0,1}^{n_r×n_c}`; default a centred L×L square, L = round(ratio·N).
  Goal: reach any X with X ≥ T (spare atoms may remain anywhere).
* **Plan.** A sequence of AOD moves executed one after another.

## 2. AOD move

A move is `μ = (R, C, δR, δC)`. R = (r_1 < … < r_k) are the rows that get an AOD row
tone, C = (c_1 < … < c_l) the columns that get a column tone, δR ∈ Z^k, δC ∈ Z^l.
Tweezers exist at all k·l intersections; the tweezer at (r_i, c_j) travels in a
straight line to (r_i + δR_i, c_j + δC_j). Every atom at an intersection is picked,
carried and dropped. The rest of the array is untouched.

Two move models (`Config.uniform_displacement`):

* **U (default, the original spec):** δR_i = dr ∀i and δC_j = dc ∀j (one common
  displacement d = (dr, dc)).
* **P (per-tone, used by Endres 2016, Tetris, PSCA, Bluvstein 2024):** independent
  tone displacements, subject to rule L2 below.

## 3. Legality (ground truth: `atomsort/model/legality.py::check_move`)

Let I = R × C, M = X ∧ I (picked atoms), S = X ∧ ¬I (stationary atoms).

* **L1** R, C non-empty, strictly increasing, inside the grid; not all displacements 0.
* **L2** (tones) U: all tones share one displacement. Both models:
  r_{i+1} − r_i ≥ s and (r_{i+1}+δR_{i+1}) − (r_i+δR_i) ≥ s, the same for columns,
  with s = `min_tone_sep_sites` (default 1); |R| ≤ `max_row_tones`, |C| ≤
  `max_col_tones` if set. Tones ramp simultaneously and linearly in frequency, so each
  gap is linear in time. Hence it is ≥ s throughout, and **tones never cross**.
* **L3** All tweezer destinations lie inside the grid.
* **L4** |M| ≥ 1.
* **L5 (no collisions, no fly-over, no accidental pickup)** For every tweezer τ
  (loaded, and also empty ones if `empty_tweezer_clearance`, the default), every
  stationary atom s ∈ S has distance > `clearance_sites` (default 0.5 sites) from τ's
  straight path, endpoint included.
  ⇒ no landing on an occupied site, no axis-aligned flying over an occupied site,
  no empty tweezer sweeping an atom away. A (1,1) diagonal passes 0.707 sites
  from its neighbours and is allowed; a (1,2) knight move passes 0.447 sites from
  two sites and is blocked if either holds an atom.
* **L6 (spectators)** There is no way to skip an atom at an intersection, so M is
  *defined* as X ∧ I. A planner that wants an atom to stay must keep it off
  R × C. Optional check: `check_move(..., expected=mask)`.

Moving atoms never collide: two tweezers differ in a row tone or a column tone. By L2
that coordinate difference stays ≥ s ≥ 1 > clearance for the whole move.

**Monotonicity lemma.** If μ is legal for X, it is legal for any X' ≤ X with
X' ∧ I ≠ 0: removing atoms only removes obstacles. So a plan stays executable when
atoms are lost. Planned moves that lost all their atoms are executed empty; the
controller cannot know about the loss before re-imaging.

## 4. Time model (`atomsort/model/timing.py`)

t(μ) = t_pick + t_drop + 2·sqrt(d_max·a / a_max), where d_max = hypot(max|δR|, max|δC|)
is the longest tweezer trajectory in sites (all tones share one time profile).
Defaults: t_pick = t_drop = 15 µs; a_max = 6400 m/s², chosen so a 1-site transport
takes 50 µs (a 1-site move takes 80 µs in total). The sorting time is Σ t(μ). Each
feedback round adds t_image = 20 ms. The time model is pluggable
(`ConstantVelocityTime` is provided as an alternative).

## 5. Loss model (`atomsort/model/loss.py`)

Each atom carried by μ over distance d (its own tweezer's distance) survives with
probability s_h · s_t^d · s_h (pick, transport, drop; s_h = 0.995,
s_t = 0.999/site). Every atom in the array survives elapsed time t with probability
exp(−t/τ), τ = 30 s. Events are independent between atoms. With the monotonicity
lemma, the probability that a plan's noiseless result (filling T) survives is

  P_success = Π_{atoms i ending in T} S_i,  where S_i = Π(handling factors of i) · exp(−T_sort/τ).

`analyse_plan` computes this exactly; `simulate/` checks it by Monte Carlo
(test `test_analytic_success_matches_monte_carlo`).

## 6. Objectives (reported separately, never merged silently)

1. **Fill success** within at most K = 3 rounds of plan → execute → image
   (`simulate.run_with_feedback`), plus the single-round analytic P_success.
2. **Total sorting time** Σ t(μ) of the first-round plan (and the total over rounds).
3. **Expected atom losses** during the first-round plan (all atoms, and target atoms only).
4. **Planning time** (wall clock, single core, Python 3.12 + numpy + numba).
5. Number of parallel steps (= AOD moves) and atom moves (= pick-ups).

## 7. Lower bounds (`atomsort/bounds/`)

h = #holes, m = |T|.

* Total atom travel ≥ EMD (atoms → T, Euclidean). This reduces exactly to spares → holes.
* Time ≥ t_pick + t_drop + 2·sqrt(D*·a/a_max), with D* = bottleneck assignment distance.
* Pick-ups of atoms ending in T ≥ h. Hence
  P_success ≤ s_h^{2h} · s_t^{EMD} · exp(−m·T_LB/τ).
* Parallel steps ≥ 1 (no stronger general bound known to us). The exact optimum is
  found by exhaustive search for N ≤ 6 (`bounds/exact.py`).

## 8. Interface

```python
from atomsort.planners import get_planner
plan = get_planner("lr1")(grid_bool_array, target_bool_array, cfg)   # -> Plan(moves, info)
```
Every planner's output must pass `validate_plan`. All tests and benchmarks enforce this.
