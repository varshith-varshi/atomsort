#!/bin/bash
# Paper phase A (DECISION_LOG P-1..P-4). Replaces results/idle_timing_waiter.sh (same idle passes + the 5k pass),
# and also waits for the time-model runs so that the idle timing is really idle.
cd /home/white-devil/p1
export PYTHONPATH=
busy() { pgrep -f "[a]tomsort.eval.benchmark" >/dev/null || pgrep -f "[f]inal_runs.sh" >/dev/null || pgrep -f "[a]tomsort.v4.experiments" >/dev/null || pgrep -f "[a]tomsort.eval.exact_eval" >/dev/null || pgrep -f "[t]imemodel_check" >/dev/null || pgrep -f "[t]imemodel_runs.sh" >/dev/null || pgrep -f "[a]tomsort.v4.bench" >/dev/null; }
# 1. after the time-model runs: v4 held-out large70 (same load conditions as the headline run)
while pgrep -f "[t]imemodel_runs.sh" >/dev/null; do sleep 120; done
echo "large70 start $(date)"
.venv/bin/python -m atomsort.v4.bench --suite large70 --heldout --procs 3 --planners tetris,tetris-rr3,lr1,v3b,v4-rt,v4-any10 > results/v4_large70_log.txt 2>&1
echo "large70 done $(date)"
# 2. idle passes once nothing else runs
while busy; do sleep 120; done
sleep 60
echo "idle timing start $(date) load $(cat /proc/loadavg)"
.venv/bin/python -m atomsort.eval.v3_timing > results/v3_timing_log.txt 2>&1
.venv/bin/python -m atomsort.v4.timing > results/v4_timing_log.txt 2>&1
.venv/bin/python -m atomsort.eval.timing5k > results/timing5k_log.txt 2>&1
echo "PIPELINE_DONE $(date) load $(cat /proc/loadavg)"
