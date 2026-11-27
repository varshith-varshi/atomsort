#!/usr/bin/env bash
# M3 (fixes) orchestrator: held-out candidates -> idle timing (alone) -> closed-loop MC -> reports.
# Usage: experiments/m3/run_m3_fixes.sh   (dev tuning is separate: gen_candidates --set dev; tune_dev)
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
[ -f results/m3/cands_heldout.pkl ] || $PY -m experiments.m3.gen_candidates --set heldout --procs 8
# idle timing: no other benchmark python process, 1-min load < 3 (desktop browsers only)
while pgrep -f "gen_candidates|sweep_timemodel|closedloop_check|v3_bench|v4.bench|merged_heldout" >/dev/null || \
      awk '{exit !($1 >= 3.0)}' /proc/loadavg; do sleep 20; done
echo "idle timing start $(date) load $(cat /proc/loadavg)"
$PY -m experiments.m3.idle_timing --reps 3
echo "idle timing done $(date) load $(cat /proc/loadavg)"
$PY -m experiments.m3.report_heldout > results/m3/report_heldout.log 2>&1
$PY -m experiments.m3.closedloop_check --procs 12
echo "M3_FIXES_DONE $(date)"
