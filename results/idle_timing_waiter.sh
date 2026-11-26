#!/bin/bash
# waits until the v1 final runs and the v4 experiments are finished, then runs the idle timing passes alone
cd /home/white-devil/p1
export PYTHONPATH=/home/white-devil/p1
while pgrep -f "[a]tomsort.eval.benchmark" >/dev/null || pgrep -f "[f]inal_runs.sh" >/dev/null || pgrep -f "[a]tomsort.v4.experiments" >/dev/null || pgrep -f "[a]tomsort.eval.exact_eval" >/dev/null; do sleep 120; done
sleep 60
.venv/bin/python -m atomsort.eval.v3_timing > results/v3_timing_log.txt 2>&1
.venv/bin/python -m atomsort.v4.timing > results/v4_timing_log.txt 2>&1
