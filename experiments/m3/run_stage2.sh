#!/usr/bin/env bash
# M3 stage 2 (after the N = 46 idle timing): scaling dev -> idle timing (alone) -> size-rule tuning (dev) ->
# held-out scaling + slow-ref check -> idle timing (alone) -> all held-out reports with the FINAL policy ->
# closed-loop check -> M2 robustness -> M4 SLM comparison.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
idle() { while pgrep -f "experiments\.m[0-9]\.(gen|sweep|closedloop|slow|imaging)" >/dev/null || \
               awk '{exit !($1 >= 3.0)}' /proc/loadavg; do sleep 20; done; echo "idle ok $(date) load $(cat /proc/loadavg)"; }
echo "stage2 start $(date)"
[ -f results/m3/scaling_dev.pkl ] || $PY -m experiments.m3.gen_scaling --set dev --procs 6
idle; $PY -m experiments.m3.idle_timing_scaling --set dev
$PY -m experiments.m3.tune_scaling
echo "POLICY_FROZEN $(date)"
$PY -m experiments.m3.gen_scaling --set heldout --procs 6 > results/m3/gen_scaling_heldout.log 2>&1 &
$PY -m experiments.m3.slow_refs_check --procs 6 > results/m3/slow_refs.log 2>&1 &
wait
idle; $PY -m experiments.m3.idle_timing_scaling --set heldout
echo "TIMING_DONE $(date)"
$PY -m experiments.m3.report_heldout > results/m3/report_heldout.log 2>&1
$PY -m experiments.m3.report_scaling > results/m3/report_scaling.log 2>&1

$PY -c "from experiments.m3.slow_refs_check import report; report()" > /dev/null
echo "REPORTS_DONE $(date)"
$PY -m experiments.m3.closedloop_check --procs 10 > results/m3/closedloop.log 2>&1
echo "CLOSEDLOOP_DONE $(date)"
$PY -m experiments.m2.gen_m2 --settings oat --procs 8 > results/m2_gen.log 2>&1
$PY -m experiments.m2.report_m2 --settings oat > results/m2_report.log 2>&1
if [ -f results/m2/grid2.json ]; then
  $PY -m experiments.m2.gen_m2 --settings grid2 --procs 8 >> results/m2_gen.log 2>&1
  $PY -m experiments.m2.report_m2 --settings grid2 >> results/m2_report.log 2>&1
fi
$PY -m experiments.m2.figure_m2
$PY -m experiments.m2.imaging_m2 --procs 10 > results/m2_imaging.log 2>&1
echo "M2_DONE $(date)"
$PY -m experiments.m4.slm_compare > results/m4_report.log 2>&1
echo "STAGE2_DONE $(date)"
