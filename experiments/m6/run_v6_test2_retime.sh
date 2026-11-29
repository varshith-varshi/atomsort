#!/usr/bin/env bash
# Re-run of the TEST SET 2 idle timing + closed loop + report after the first timing run turned out to have been made
# with the laptop in the "power-saver" profile (all planners ~2x slower than on the dev sets). Plans are unchanged
# (timing-independent); policy unchanged (policy_v2.json). First run archived in results/m6/powersaver_test2/.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
export ATOMSORT_V6_POLICY="$PWD/atomsort/v6/policy_v2.json"
echo "power profile: $(powerprofilesctl get)"
while awk '{exit !($1 >= 4.0)}' /proc/loadavg; do sleep 20; done
for w in heldout targets scaling; do $PY -m experiments.m6.idle_set --set test2 --what $w --reps 3; echo "profile after $w: $(powerprofilesctl get)"; done
$PY -m experiments.m6.closedloop_test --set test2 --procs 12
$PY -m experiments.m6.report_test --set test2
echo V6_TEST2_DONE
