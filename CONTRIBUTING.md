# Contributing to AtomSort

Thanks for your interest. AtomSort is a research code base, so the rules below protect the reproducibility of the
published numbers.

## Ground rules
1. **The v4 code path is frozen** (`git tag v4-baseline`; `atomsort/v4/`, `atomsort/planners/`, `atomsort/model/`).
   New work goes in new modules (`atomsort/v5/...`) behind flags. `tests/test_v4_regression.py` fails if a v4 plan or
   number changes.
2. **Never tune on a held-out set.** Seed ranges are fixed in `experiments/seedsets.json`: tune on `new_dev`
   (200000+, 210000+ for scaling), report on `new_heldout` (300000+, 310000+). The old held-out set (100000+) is
   evaluation-only.
3. **Every plan must pass the reference legality checker** (`atomsort.model.legality.validate_plan`). Benchmarks replay
   every plan through it and abort on an illegal plan.
4. **Every experiment** has a script in `experiments/`, a config file, fixed seeds, outputs in `results/`, and one line
   in `EXPERIMENT_LOG.md`. Timing numbers are only measured on an idle machine (single process, no other benchmark).

## Development setup
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-lock.txt
.venv/bin/pip install -e . --no-deps
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q tests
```
The atommovr reference planners need `external/atommovr` (Bernien Lab, pinned commit `cca2553`):
`git clone https://github.com/bernienlab/atommovr.git external/atommovr && git -C external/atommovr checkout cca2553`.

## Pull requests
- Add tests for new modules (legality, fill, and agreement with the frozen path where it applies).
- Report results that get worse as they are; the docs keep a list of limitations.
- Keep generated data (`results/**/*.pkl`, raw CSVs) out of git; commit the script that regenerates it.
