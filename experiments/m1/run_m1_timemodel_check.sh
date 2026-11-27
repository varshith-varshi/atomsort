#!/usr/bin/env bash
# Milestone 1 orchestrator. The name contains "timemodel_check" on purpose: results/paper_pipeline.sh holds its own
# idle-timing passes while any timemodel_check process runs, so the two never overlap.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH=.
PY=.venv/bin/python
log() { echo "[$(date '+%F %T')] $*"; }
others_busy() { pgrep -f "[a]tomsort.eval.benchmark" >/dev/null || pgrep -f "[a]tomsort.v4.bench" >/dev/null || \
                pgrep -f "[f]inal_runs.sh" >/dev/null || pgrep -f "[a]tomsort.v4.experiments" >/dev/null || \
                pgrep -f "[a]tomsort.eval.exact_eval" >/dev/null || pgrep -f "[a]tomsort.eval.v3_timing" >/dev/null || \
                pgrep -f "[a]tomsort.v4.timing" >/dev/null || pgrep -f "[a]tomsort.eval.timing5k" >/dev/null; }
log "fast sweep start (load $(cut -d' ' -f1-3 /proc/loadavg))"
$PY -m experiments.m1.sweep_timemodel_check --group fast --procs 4
log "waiting for the targets benchmark before the slow sweep"
while pgrep -f "[a]tomsort.eval.benchmark --suite targets" >/dev/null; do sleep 60; done
log "slow sweep start"
$PY -m experiments.m1.sweep_timemodel_check --group slow --procs 12
log "waiting for an idle machine"
while others_busy || awk '{exit !($1 > 1.0)}' /proc/loadavg; do sleep 60; done
log "idle timing start (load $(cut -d' ' -f1-3 /proc/loadavg))"
$PY -m experiments.m1.idle_timing_timemodel_check --reps 3
log "report"
$PY -m experiments.m1.report_timemodel_check || log "report failed (run it by hand)"
log "M1_DONE"
