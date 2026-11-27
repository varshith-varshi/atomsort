#!/usr/bin/env bash
# Q1 gate: 3 profiles x d in {3,5,7} x 2 decoders, run in parallel (no timing is measured: simulated time only).
set -e
cd "$(dirname "$0")/../.."
export PYTHONPATH=.
for dec in realistic exact; do
  for prof in slow fast fast_acloss; do
    for d in 3 5 7; do
      shots=4000; [ "$d" = 7 ] && shots=3000
      .venv/bin/python -m experiments.q1.gate --profile $prof --d $d --shots $shots --decoder $dec \
        > results/q1/gate_${prof}_d${d}_${dec}.log 2>&1 &
    done
  done
  wait
done
echo GATE_DONE
