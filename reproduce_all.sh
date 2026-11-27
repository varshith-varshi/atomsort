#!/usr/bin/env bash
# Regenerate every v5 table and figure (Milestones 1-5) and the paper's inputs, with fixed seeds.
#
#   ./reproduce_all.sh            full re-run (many CPU-hours on 16 threads; timing passes need an idle machine)
#   ./reproduce_all.sh headline   tests + the v5 headline table from scratch (~30 min on 8 cores)
#   ./reproduce_all.sh quick      as headline, but re-reports from local plans/timings if they exist (minutes)
#
# Timing passes (idle_timing*) are run ALONE: the script waits until no other benchmark runs and load < 3.
# Outputs: results/m1, results/m2, results/m3, results/m4, demo/. Large intermediates (*.pkl) are git-ignored and
# are recreated here. The v1-v4 pipeline is ./run_all.sh (unchanged); paper/reproduce.sh builds the paper tables.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH=
PY=.venv/bin/python
PROCS=${PROCS:-8}
if [ ! -x "$PY" ]; then
  python3 -m venv .venv && .venv/bin/pip install -q -r requirements-lock.txt && .venv/bin/pip install -q -e . --no-deps
fi
if [ ! -d external/atommovr ]; then
  git clone https://github.com/bernienlab/atommovr.git external/atommovr && git -C external/atommovr checkout cca2553
fi
idle() { while pgrep -f "experiments\.m[0-9]\.(gen|sweep|closedloop|slow)" >/dev/null || awk '{exit !($1 >= 3.0)}' /proc/loadavg; do sleep 20; done; }
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 $PY -m pytest -q -p no:cacheprovider tests
$PY -m experiments.check_seedsets

if [ "${1:-}" = "quick" ] && [ -f results/m3/cands_heldout.pkl ] && [ -f results/m3/idle_timing_heldout.csv ]; then
  $PY -m experiments.m3.report_heldout | head -60        # re-report from the local plans and timings (minutes)
  exit 0
fi
if [ "${1:-}" = "quick" ] || [ "${1:-}" = "headline" ]; then
  # headline table from scratch: plan the 1200 new held-out arrays, time on an idle machine, report (~30 min)
  $PY -m experiments.m3.gen_candidates --set heldout --procs "$PROCS"
  idle; $PY -m experiments.m3.idle_timing --reps 3
  idle; $PY -m experiments.m3.idle_timing_fscore
  $PY -m experiments.m3.report_heldout | head -60
  exit 0
fi

# M1: time-model sensitivity of frozen v4 (old held-out set)
experiments/m1/run_m1_timemodel_check.sh
# M3: T2 + S2 + S1 (dev tuning -> held-out), scaling, closed-loop check
$PY -m experiments.m3.gen_candidates --set dev --procs "$PROCS"
$PY -m experiments.m3.tune_dev
$PY -m experiments.m3.gen_scaling --set dev --procs "$PROCS"
idle; $PY -m experiments.m3.idle_timing_scaling --set dev
$PY -m experiments.m3.tune_scaling
$PY -m experiments.m3.gen_candidates --set heldout --procs "$PROCS"
$PY -m experiments.m3.gen_scaling --set heldout --procs "$PROCS"
idle; $PY -m experiments.m3.idle_timing --reps 3
idle; $PY -m experiments.m3.idle_timing_fscore
idle; $PY -m experiments.m3.idle_timing_scaling --set heldout
$PY -m experiments.m3.report_heldout
$PY -m experiments.m3.report_scaling
$PY -m experiments.m3.closedloop_check --procs "$PROCS"
$PY -m experiments.m3.slow_refs_check --procs "$PROCS"
# M2: robustness of v5
$PY -m experiments.m2.gen_m2 --settings oat --procs "$PROCS"
$PY -m experiments.m2.report_m2 --settings oat
if [ -f results/m2/grid2.json ]; then
  $PY -m experiments.m2.gen_m2 --settings grid2 --procs "$PROCS"; $PY -m experiments.m2.report_m2 --settings grid2
fi
$PY -m experiments.m2.imaging_m2 --procs "$PROCS"
$PY -m experiments.m2.figure_m2
# M4: SLM comparison model
$PY -m experiments.m4.slm_compare
# M5: demo
$PY demo/build_demo.py
$PY demo/make_video.py
echo "reproduce_all: done"
