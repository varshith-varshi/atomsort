#!/usr/bin/env bash
# Phase A3 time-model sensitivity runs (DECISION_LOG P-3). Same held-out instances as the headline.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=
for s in darmstadt barredo darmstadt_tau10; do
  .venv/bin/python -m atomsort.eval.timemodel_check --setting $s --procs 3
done
echo TIMEMODEL_DONE
