#!/usr/bin/env bash
# v6 FINAL evaluation on the TEST sets (run once, after atomsort/v6/policy.json is frozen).
#   1. plan every candidate on the test arrays (8 processes)
#   2. idle-machine timing (1 process; waits until the 1-min load < 4 -- the desktop's browsers keep it at ~3.5)
#   3. closed loop with imaging errors (12 processes)
#   4. report (results/m6/V6_BENCHMARK.md)
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
export ATOMSORT_V6_POLICY="$PWD/atomsort/v6/policy_round1.json"   # test set 1 = round-1 policy (policy.json is now round 2)
test -f "$ATOMSORT_V6_POLICY" || { echo "policy.json missing: tune first"; exit 1; }
for w in heldout targets scaling; do $PY -m experiments.m6.gen_set --set test --what $w --procs 8; done
while awk '{exit !($1 >= 4.0)}' /proc/loadavg; do sleep 20; done
for w in heldout targets scaling; do $PY -m experiments.m6.idle_set --set test --what $w --reps 3; done
$PY -m experiments.m6.closedloop_test --procs 12
$PY -m experiments.m6.report_test
echo V6_TEST_DONE
