# AtomSort — loss-aware rearrangement planning for neutral-atom tweezer arrays

[![tests](https://github.com/[AUTHOR-TO-FILL]/atomsort/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)
· MIT licence · **simulation only — no result here has been run on hardware**

> **Paper (branch `paper`):** `paper/main.tex` / `paper/main.pdf` — *Loss-aware parallel rearrangement planning for
> neutral-atom tweezer arrays with planning time charged as atom loss*. Paper tables and figures:
> `paper/reproduce.sh` (v1–v4) and `paper/scripts/paper_v5.py` (v5). Claims are traced to data in
> [CLAIMS_CHECK.md](CLAIMS_CHECK.md); references are verified live in `paper/refcheck/verify_report.md`.

## The problem in plain English

A neutral-atom quantum computer holds one atom in each of hundreds to thousands of laser "tweezers" on a grid.
Loading is random: each trap gets an atom only about half the time. Before every computation the machine takes a
picture and **moves atoms** with steerable laser beams (crossed acousto-optic deflectors, AODs) until a target block
is completely filled. Every pick-up, every millisecond of moving — and every millisecond the computer spends
*planning* — costs a little probability of losing atoms. AtomSort plans those moves so that as few atoms as possible
are lost, and checks every move against the hardware's rules (tones never cross, no tweezer sweeps over a stored atom,
every atom at a row/column intersection moves).

Built on, and benchmarked against, Bernien Lab's [atommovr](https://github.com/bernienlab/atommovr).

## Install

```bash
git clone https://github.com/[AUTHOR-TO-FILL]/atomsort && cd atomsort
python3 -m venv .venv
.venv/bin/pip install -r requirements-lock.txt      # exact versions used for every result (Python 3.12)
.venv/bin/pip install -e . --no-deps
# optional, for the atommovr reference planners:
git clone https://github.com/bernienlab/atommovr.git external/atommovr && git -C external/atommovr checkout cca2553
```

## Quickstart

```python
import numpy as np
from atomsort.config_v2 import V2Config
from atomsort.model import random_occupancy, centered_square
from atomsort.model.v2_eval import v2_validate
from atomsort.v6.planner import plan_v6
from atomsort.v5.timemodel import TimeProfile, digest, CompactDigest

occ = random_occupancy(46, 0.55, rng=1)                 # random loading, 46 x 46 sites
tgt = centered_square(46, 28)                           # 28 x 28 target
cfg = V2Config(uniform_displacement=False)              # P model: one displacement per AOD tone
hw  = TimeProfile(t_pick=175e-6, t_drop=175e-6, a_max=891.0)   # your hardware's move timing
plan = plan_v6(occ, tgt, cfg, hw)                       # AtomSort v6 (adapts to the timing; 1st call compiles)
print(plan.info["chosen"], len(plan.moves), v2_validate(occ, plan.moves, cfg, tgt)["legal"])
print(CompactDigest.of(digest(occ, plan.moves, tgt, cfg)).evaluate(hw, plan.info["plan_time_s"]))
```

**One command reproduces the headline table:**

```bash
./reproduce_all.sh headline       # tests + plan 1200 held-out arrays + idle timing + table (~30 min, 8 cores)
./reproduce_all.sh quick          # same table in minutes if the plans/timings already exist locally
./reproduce_all.sh                # everything: M1-M5 experiments, figures, demo (many CPU-hours)
```
Output: `results/m3/M3_FIXES_HELDOUT.md`. Timing passes wait for an idle machine (no other benchmark, load < 3).

Live demo: open `demo/index.html` in a browser (no server needed), or
`demo/index.html?N=46&p=0.5&model=P&prof=darmstadt&speed=1&auto=1`. Video: `demo/atomsort_demo.mp4`.

## Results (simulation, honest summary)

### AtomSort v7 (current) — test set 3

Full report: [`results/m7/V7_REPORT.md`](results/m7/V7_REPORT.md) (tables: `results/m7/V7_BENCHMARK.md`). v7 adds an
optional **gap-transport hardware model** (AOD traps travel in the gaps between static rows and columns; idea credited
to HiPARS, our own implementation), the **GT3 planner** for it (one pick-up per hole, compiled, ≈ 5 ms at 1,000 atoms),
and selector changes. Tuned on dev only, evaluated once on fresh seeds `v7_test3`.

| hardware with gap transport (P model) | v7 vs HiPARS* | v7 vs v6 / psca-multi / Tetris |
|---|---|---|
| ~1k atoms (12 cells) | 0 / 0 / 12 (+0.9 … +8.3 %) | wins all (v6: −27 … −43 %) |
| 1k–5.5k atoms (36 cells) | 21 / 2 / 13 (−24.8 … +8.3 %) | wins all |
| 10k–24k atoms (36 cells) | **36 / 0 / 0 (−75.4 … −35.3 %)** | psca-multi and Tetris: wins all |
| odd shapes (12 cells) | 4 / 0 / 8 (−9.6 … +13.0 %) | wins all |

\* HiPARS: authors' code; reproduction 29 % slower than the paper's reported time.

Without gap transport, v7 equals v6 at ~1k atoms and beats psca-multi in 142 of 144 size-series cells; the U-model
selector fix works at ~11k atoms but not at 16k–22k (psca-multi still +11.9 / +19.7 % at loading 0.55, fast timing).
v7 still loses to HiPARS at ~1k atoms on gap hardware.

### AtomSort v6 (previous) — test set 2, 1k–20k atoms

Full report: [`results/m6/V6_REPORT.md`](results/m6/V6_REPORT.md) (tables: `results/m6/V6_BENCHMARK.md`; what changed:
`results/m6/WHAT_CHANGED_v5_to_v6.md`). v6 adds a line planner (PSCA-style two phases with a hole-first row order, one
order-preserving move per line, a compiled executor that merges nested lines, and a rows-or-columns-first choice) and a
loading-aware selector tuned on development sets only with a 1 % per-cell guard against v5. Evaluated once on fresh
test seeds (`v6_test2`), idle-machine planning times, paired bootstrap 95 % CIs. 18 reference planners: the 17 below
plus PSCA (`psca-multi`, its strongest reading).

| | U model | P model |
|---|---|---|
| ~1k atoms, 576 timing cells: W/T/L vs psca-multi | 576 / 0 / 0 | 571 / 4 / 1 |
| ~1k atoms: W/T/L vs best of the 17 earlier references | 576 / 0 / 0 | 576 / 0 / 0 |
| 10k–20k atoms, 36 cells: Δ charged loss vs v5 | −32.4 … 0.0 % (W/T/L 12/24/0 with \|Δ\| < 0.1 % as tie) | −25.8 … −5.0 % (36/0/0) |
| 10k–20k atoms: W/T/L vs psca-multi | 32 / 1 / 3 (Δ −20.0 … +22.1 %) | 36 / 0 / 0 (Δ −7.0 … −1.0 %) |
| planning time at 20,045 atoms (v5 → v6) | 1104.6 → 29.8 ms (**×37.4**) | 23.4 → 4.2 ms (×5.5) |

Where v6 still loses: U model at loading 0.55 with 10k–20k atoms on fast timing (psca-multi better by up to 22 %:
the selector keeps v5's slow lr1 there), one P-model cell at ~5k atoms (+1.7 % vs v5), five odd-shape cells vs
psca-multi, and closed-loop fill success at U, p = 0.5 on fast timings. Test set 1 (an earlier selector, which lost to
v5 at loading 0.6) is kept as history in `results/m6/V6_BENCHMARK_test1.md`.

**Reference #19: HiPARS (Winklmann & Schulz 2025), authors' code — reproduction 29 % slower than the paper's reported
time; different hardware model.** HiPARS carries atoms through the gaps between rows and columns of stored atoms, which
our move model does not allow; its plans are evaluated with our loss and time models (P model only). Full report:
[`results/m7/HIPARS_BENCHMARK.md`](results/m7/HIPARS_BENCHMARK.md).

| test set 2, P model | v6 vs HiPARS (W/T/L) | Δ charged loss v6 vs HiPARS |
|---|---|---|
| ~1k atoms, 576 timing cells | 0 / 0 / 576 | +33.6 … +92.0 % (HiPARS picks up ~356 atoms vs v6's ~959) |
| 1k–5.5k atoms, 72 cells | 4 / 2 / 30 | |
| 10k–24k atoms, 36 cells | 36 / 0 / 0 | −77.0 … −35.5 % (HiPARS plans for 0.5–2.3 s) |

**Future work** (not benchmarked; status in `results/m7/NEW_REFERENCES_STATUS.md`): ATLAS (re-implemented and
reproduced), bird and red-rec (re-implemented; red-rec does not yet reproduce its 1024-atom result), aro and Zhang et al.
2026 (not implemented); the U-model selector gap at loading 0.55 above 10k atoms; moves through gaps between stored atoms.

### AtomSort v5 (previous version, kept for reference)

Metric: **charged loss** = expected atoms lost while executing the plan + atoms lost to vacuum decay while the
planner runs (τ = 30 s). Δ = AtomSort v5 vs the best of 17 reference planners (always Tetris or Tetris + repair),
on the **new held-out set** (1200 arrays, ≈1000–1300 atoms, seeds never used for tuning), paired bootstrap 95% CI
within ±0.9 points. Loading p = 0.5 / 0.55 / 0.6. Source: `results/m3/M3_FIXES_HELDOUT.md`.

| hardware timing (per-move ramp, acceleration) | U model (shared displacement) | P model (per-tone displacement) |
|---|---|---|
| fast, problem spec (15 µs, 6400 m/s²) | −15.0 / −16.9 / −15.0 % | −11.4 / −15.0 / −13.8 % |
| Darmstadt-like (175 µs, 891 m/s²) | −9.6 / −13.6 / −16.9 % | −2.8 / −5.1 / −12.4 % |
| Barredo 2016-like (300 µs, 80 m/s²) | −12.5 / −12.9 / −17.4 % | −2.3 / −2.0 / −10.4 % |

Across all 192 timing settings swept × 3 loading values × 2 move models, v5 has a lower charged loss than the best
of these 17 references in every cell (576/576 per model). The frozen v4 planner lost in 211 of the 576 P-model cells.

**Reference #18: PSCA (Tian et al., PRApplied 19, 034048 (2023)), added after the v5 results above** — same instances,
seeds and metric (`results/m4/PSCA_BENCHMARK.md`; implementation and paper reproduction in `atomsort/planners/psca.py`,
`results/m4/PSCA_REPRODUCTION.md`, `DEVIATIONS.md`). The paper-faithful PSCA (DOP 7) loses to v5 in every setting
(v5 −28 to −49 %). But a looser, minimal-transfer reading of PSCA (`psca-multi`) is a stronger reference than Tetris:
in the **P model v5 wins only 226 of 576 timing cells, ties 20 and loses 330** (by up to 13 %, mostly at loading
≤ 0.55 and on slow timings), and above ~2700 atoms it loses in most P-model cells (by up to 23 %). In the U model v5
wins 560 of 576. So the "every cell" statement above holds only against the original 17 references.

**Limitations (read before quoting):**
- Simulation only; loss and time models are literature-based approximations (`PARAMETERS.md`). Heating build-up and
  tone-count-dependent loss are not modelled.
- On slow hardware in the P model at loading ≤ 0.55 the margin is small (≈ 2–5%), and it comes from the selector
  switching to our earlier planner lr1. In a closed-loop Monte Carlo (imaging errors, repair rounds) on the slowest
  timing (Barredo-like) the P-model result is a **tie** with Tetris, and fill success at loading 0.6 is lower
  (`results/m3/closedloop_check.md`).
- Fill success (fraction of defect-free arrays) is not significantly better than the best reference at 200 trials.
- SLM/hologram parallel assembly: in our simplified model it has fewer expected defects than AtomSort in every setting
  tried (M4). AtomSort's claims are about AOD-based rearrangement.
- The advantage needs hand-offs to be costly: with 0.999 survival per moved atom (10× better than assumed) AtomSort
  loses to Tetris in many settings (M2).
- Larger arrays, robustness to the loss parameters and the SLM comparison: `results/m3/SCALING.md`,
  `results/m2/`, `results/m4/SLM_COMPARISON.md`.

## Repository layout

```
atomsort/model/        rules of the game: moves, legality checker, time & loss models
atomsort/planners/     v1–v3 planners and all reference planners (Tetris, Hungarian, Endres, ...)
atomsort/external/     atommovr adapter
atomsort/v4/           frozen real-time planner (tag v4-baseline), hardware profiles, API/CLI, closed loop
atomsort/v5/           time profiles, S2 batching, overhead-aware policy + selector (plan_v5, frozen: tag v5-baseline-psca)
atomsort/v6/           line planner (LP2/LP3/LP4, compiled), loading-aware selector (production: plan_v6)
experiments/           one folder per milestone (config + scripts); seedsets.json = dev/held-out split
results/               tables and figures (large intermediates are regenerated, not committed)
demo/                  interactive page + video
docs/                  literature, idea bank, code tour, how-it-works, results explained, judge Q&A, changelog
paper/                 LaTeX paper, generators and reference checks
tests/                 legality, regression (frozen v4 numbers), v5 and v6 modules (incl. 10k/20k legality); run by CI
```

Start with [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) and [docs/CODE_TOUR.md](docs/CODE_TOUR.md).
Older documents (v1–v4): `LAB_SUMMARY.md`, `INTEGRATION.md`, `API.md`, `RESULTS.md`, `DECISION_LOG.md`,
`LEARNING_GUIDE.md`, `run_all.sh` (v1–v4 pipeline, unchanged).

## Legacy planners (v1–v4)

All earlier planners are still available through `atomsort.eval.benchmark.get_planner(name)`: `endres`, `tetris`,
`tetris-repair`, `tetris-rr3`, `shuttle`, `hungarian`, `parhungarian`, `amv-<Algo>` (atommovr, run from source),
`lr1` (our v1 method), `v3b`, `v4-rt` (frozen v4), `v4-any10`. The v4 API/CLI is unchanged:
`atomsort plan --grid random:46,0.55,1 --target center:28 --json s.json`.

## Testing

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q tests
```
CI runs the same on every push (`.github/workflows/ci.yml`). See [CONTRIBUTING.md](CONTRIBUTING.md).

## Citation

```bibtex
@misc{atomsort2026,
  author = {Sai Varshith},
  title  = {Loss-aware parallel rearrangement planning for neutral-atom tweezer arrays with planning time charged as atom loss},
  year   = {2026},
  note   = {Code: https://github.com/[AUTHOR-TO-FILL]/atomsort, commit [HASH-TO-FILL]}
}
```
Please also cite atommovr (Harle, Chen, Bao, Bernien, *Quantum* 10, 2177 (2026)) when using the reference planners.
