#!/usr/bin/env bash
# v7 FINAL evaluation on TEST SET 3 (run once; v7 frozen at commit 66a4489).
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
export ATOMSORT_V6_POLICY="$PWD/atomsort/v6/policy_v2.json"      # v6 = the frozen round-2 policy
for w in heldout targets scaling; do nice -n 10 $PY -m experiments.m6.gen_set --set test3 --what $w --procs 10; done
for w in heldout targets scaling; do nice -n 10 $PY -m experiments.m7.gen_gap --what $w --procs 10; done
echo GEN_DONE
echo "power profile: $(powerprofilesctl get)"
while awk '{exit !($1 >= 4.0)}' /proc/loadavg; do sleep 20; done
for w in heldout targets scaling; do $PY -m experiments.m6.idle_set --set test3 --what $w --reps 3; echo "profile after $w: $(powerprofilesctl get)"; done
OMP_NUM_THREADS=1 $PY -m experiments.m7.hipars_bench time test3
echo "profile after hipars: $(powerprofilesctl get)"
$PY -m experiments.m6.closedloop_test --set test3 --procs 12 > results/m7/closedloop_test3.log 2>&1 || echo CLOSEDLOOP_FAILED
echo V7_TEST3_DONE
