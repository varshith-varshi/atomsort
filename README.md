# atomsort — atom rearrangement planner for neutral-atom tweezer arrays

> **Paper (branch `paper`):** `paper/main.tex` / `paper/main.pdf` — *Loss-aware parallel rearrangement planning for
> neutral-atom tweezer arrays with planning time charged as atom loss*. Reproduce every table and figure with
> `paper/reproduce.sh` (from the archived raw results in `results/raw_archive/`, ~2 min) or `paper/reproduce.sh --rerun`
> (re-runs the held-out experiments; tens of CPU-hours). Claims are traced to data in [CLAIMS_CHECK.md](CLAIMS_CHECK.md);
> references are verified in `paper/refcheck/REFCHECK.md`. **All results are from simulation; nothing has been run on hardware.**
> License: MIT ([LICENSE](LICENSE)).
>
> Requirements: Python ≥ 3.10 (tested 3.12.3), `pip install -r requirements.txt` (or `./run_all.sh` creates `.venv`);
> the atommovr baselines need `git clone https://github.com/bernienlab/atommovr external/atommovr` (commit `cca2553`);
> building the PDF needs pdflatex + revtex4-2 (`paper/build.sh`).

> **v4 (hardware-ready engine, simulation-validated only):** `pip install -e .`, then
> `atomsort plan --grid random:46,0.55,1 --target center:28 --json s.json`, or in Python
> `from atomsort.v4 import plan; plan(occ, "center:28", profile="spec_default")`.
> Start with [LAB_SUMMARY.md](LAB_SUMMARY.md), then [INTEGRATION.md](INTEGRATION.md), [API.md](API.md),
> [RESULTS.md](RESULTS.md) and `examples/*.ipynb`. Hardware profiles live in `atomsort/v4/profiles/`;
> v4 tests are in `tests/test_v4.py`. v1–v3 below are unchanged.

Plans legal parallel AOD moves that turn a randomly loaded tweezer array into a
defect-free target. It also simulates the plans with stochastic loss and benchmarks
them against published methods (including the atommovr library) and against lower
bounds.

## One-command quick start

```bash
./run_all.sh            # setup venv -> tests -> all benchmarks -> figures (several hours on 16 cores)
./run_all.sh quick      # setup -> tests -> 2-minute benchmark -> figures
```

`run_all.sh` creates `.venv` from `requirements.txt` (numpy, scipy, matplotlib,
pillow, pytest, numba, plus pandas/xarray/imageio/setuptools for atommovr). It clones
atommovr into `external/` if missing and runs everything with fixed seeds. If your
shell exports a `PYTHONPATH` (e.g. ROS), the script clears it.

## Use it from Python

```python
import numpy as np
from atomsort.config import Config
from atomsort.model import random_occupancy, centered_square, validate_plan, analyse_plan
from atomsort.planners import get_planner
from atomsort.viz import before_after, animate_plan

cfg  = Config()                         # every physical parameter; Config(uniform_displacement=False) = per-tone AOD
occ  = random_occupancy(30, 0.55, rng=1)
tgt  = centered_square(30, 18)
plan = get_planner("lr1")(occ, tgt, cfg)
print(validate_plan(occ, plan, cfg, tgt)["legal"], analyse_plan(occ, plan, tgt, cfg)["sort_time"])
animate_plan(occ, plan, tgt, "plan.gif", cfg)
```

## Planners (`plan(grid, target, cfg) -> Plan`)

| name | what it is |
|---|---|
| `endres` | Endres 2016-style compression (rows, then columns; one line per move) |
| `tetris` | Tetris/PSCA-style balanced row sort + column compression, one line per move |
| `tetris-repair` | the above + our batched-Hungarian repair stage (separates repair gains) |
| `shuttle` | Aoyama et al. 2026-style unit-step lattice shuttling (simplified) |
| `hungarian` | Lee 2017 Hungarian + Barredo 2016 domino rule, sequential |
| `parhungarian` | the above + atommovr ParHungarian-style greedy parallelisation |
| `amv-<Algo>` | atommovr's own algorithms (Hungarian, ParallelHungarian, ParallelLBAP, BalanceAndCompact, BCv2, GeneralizedBalance), run from its source and translated step-by-step into our legal-move model |
| `amv-<Algo>+m` | same, with consecutive unit steps of one atom merged into one straight legal move (fairer under our √d time model) |
| **`lr1`** | **ours**: loss-aware balanced two-phase plan + displacement-labelled rank-1 batching + batched repair; with ≤120 holes (feedback rounds) it picks between that and `hung-batch` by analytic success probability |
| `lr1-loss`, `hung-batch` | the two plans lr1 chooses from |
| `lr1-contig`, `lr1-min`, `lr1-res`, `lr1-portfolio3` | other variants tried during development (see DECISION_LOG) |
| `lr1-single`, `lr1-norepair` | ablations (one line per move; no repair stage) |

## Layout

```
atomsort/config.py        all parameters (assumptions)    PROBLEM_SPEC.md   formal problem
atomsort/model/           grid, moves, legality checker, time & loss models
atomsort/simulate/        Monte Carlo executor + feedback rounds
atomsort/planners/        all planners (lines.py = two-phase engine, singles.py = Hungarian machinery,
                          lines_nb.py = numba twin of lines.py)
atomsort/bounds/          EMD / bottleneck / loss lower bounds, exhaustive optimum for N ≤ 6
atomsort/external/        atommovr adapter
atomsort/eval/            benchmark harness, tables, plots
atomsort/viz/             before/after figures, move-by-move GIFs
tests/                    pytest suite (legality of every planner in both move models, MC vs analytic, ...)
results/                  CSV tables and figures produced by the benchmarks
```

Results: `results/acceptance_*.md` (target check), `results/tables.md` (all tables,
generated by `python -m atomsort.eval.tables`), `results/figures/`.

Documents: `PROBLEM_SPEC.md`, `LITERATURE.md` (review), `DECISION_LOG.md`, `RESULTS.md`,
`LEARNING_GUIDE.md` (study guide), `paper/writeup.md` (technical write-up draft).
