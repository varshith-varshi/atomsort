#!/usr/bin/env bash
# One command to reproduce everything (fixed seeds).  Usage: ./run_all.sh [quick|v4]
#   v4: only the v4 stage (dev + held-out benchmark, experiments, closed loop, reports, idle timing)
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH=                       # isolate from e.g. ROS python paths
PROCS=${PROCS:-$(( $(nproc) > 2 ? $(nproc) - 2 : 1 ))}
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q --upgrade pip
  .venv/bin/pip install -q -r requirements.txt
fi
if [ ! -d external/atommovr ]; then
  mkdir -p external && git clone --depth 1 https://github.com/bernienlab/atommovr.git external/atommovr || \
    echo "atommovr not available: its baselines will be skipped"
fi
PY=.venv/bin/python
$PY -m pytest -q -p no:cacheprovider tests
if [ "${1:-}" = "v4" ]; then
  $PY -m atomsort.v4.bench --suite dev --procs "$PROCS"
  $PY -m atomsort.v4.bench --suite large --heldout --procs "$PROCS" --planners tetris,tetris-rr3,lr1,v3b,v4-rt,v4-any10
  $PY -m atomsort.v4.report --raw results/v4_large_heldout_raw.csv --extra results/large_heldout_raw.csv
  for e in targets profiles scaling reload closedloop; do $PY -m atomsort.v4.experiments $e; done
  $PY -m atomsort.v4.timing          # run on an otherwise idle machine
  echo "done: see RESULTS.md"; exit 0
fi
if [ "${1:-}" = "quick" ]; then
  $PY -m atomsort.eval.benchmark --suite quick --procs "$PROCS"
else
  $PY -m atomsort.eval.benchmark --suite exact   --procs "$PROCS"
  $PY -m atomsort.eval.benchmark --suite scaling --procs 4 --heldout
  $PY -m atomsort.eval.benchmark --suite targets --procs "$PROCS" --heldout
  $PY -m atomsort.eval.benchmark --suite main    --procs "$PROCS" --heldout
  $PY -m atomsort.eval.benchmark --suite large   --procs "$PROCS" --heldout
  $PY -m atomsort.eval.benchmark --suite large70 --procs "$PROCS" --heldout
  $PY -m atomsort.eval.report --raw results/large_heldout_raw.csv
  $PY -m atomsort.eval.tables
fi
$PY -m atomsort.eval.plots
$PY -m atomsort.eval.examples
echo "done: see results/ and RESULTS.md"
