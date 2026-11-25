#!/usr/bin/env bash
# Final held-out runs (seeds >= 100000). Scaling suite was run first (--procs 4).
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=
PY=.venv/bin/python
$PY -m atomsort.eval.benchmark --suite large --procs 14 --heldout
$PY -m atomsort.eval.benchmark --suite main --procs 14 --heldout
$PY -m atomsort.eval.benchmark --suite large70 --procs 14 --heldout
$PY -m atomsort.eval.benchmark --suite targets --procs 14 --heldout
$PY -m atomsort.eval.benchmark --suite exact --procs 14
echo FINAL_RUNS_DONE
