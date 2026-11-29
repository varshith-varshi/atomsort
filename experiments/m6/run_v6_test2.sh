#!/usr/bin/env bash
# v6 FINAL evaluation on TEST SET 2 with the round-2 (loading-aware, v5-guarded) selector policy.
#   phase "gen":  plan every candidate on the test-2 arrays (can overlap other work)
#   phase "eval": idle timing (alone; load < 4), closed loop, report  -- after test set 1 has finished
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
export ATOMSORT_V6_POLICY="$PWD/atomsort/v6/policy_v2.json"
if [ "${1:-all}" != "eval" ]; then
  for w in heldout targets scaling; do nice -n 10 $PY -m experiments.m6.gen_set --set test2 --what $w --procs ${PROCS:-6}; done
  echo TEST2_GEN_DONE
fi
if [ "${1:-all}" != "gen" ]; then
  test -f "$ATOMSORT_V6_POLICY" || { echo "policy_v2.json missing"; exit 1; }
  while pgrep -f "idle_set --set test |closedloop_test --procs" >/dev/null || awk '{exit !($1 >= 4.0)}' /proc/loadavg; do sleep 20; done
  for w in heldout targets scaling; do $PY -m experiments.m6.idle_set --set test2 --what $w --reps 3; done
  $PY -m experiments.m6.closedloop_test --set test2 --procs 12
  $PY -m experiments.m6.report_test --set test2
  echo V6_TEST2_DONE
fi
