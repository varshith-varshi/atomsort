#!/usr/bin/env bash
# PSCA reference benchmark (Tian et al. 2023): reproduction -> plans -> idle timing (alone) -> closed loop -> report.
# Usage: experiments/m4/run_psca.sh      (needs results/m3/cands_heldout.pkl, scaling_heldout.pkl and the M3 idle timings)
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
PROCS=${PROCS:-8}
[ -f results/m4/psca_reproduction.json ] || $PY -m experiments.m4.psca_reproduction
$PY -m experiments.m4.psca_gen --what heldout --procs "$PROCS"
$PY -m experiments.m4.psca_gen --what scaling --procs "$PROCS"
$PY -m experiments.m4.psca_gen --what targets --procs "$PROCS"
# idle timing: no other benchmark python process, 1-min load < 3
while pgrep -f "experiments\.m[0-9]\.(gen|sweep|closedloop|slow|psca_gen|psca_closedloop|psca_reproduction)" >/dev/null || \
      awk '{exit !($1 >= 3.0)}' /proc/loadavg; do sleep 20; done
$PY -m experiments.m4.psca_idle_timing --reps 3
$PY -m experiments.m4.psca_closedloop --procs "$PROCS"
$PY -m experiments.m4.psca_report
echo "PSCA_DONE $(date)"
