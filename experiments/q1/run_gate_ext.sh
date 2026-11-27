#!/usr/bin/env bash
# Q1 gate extension: larger codes (d = 9, 11), realistic decoder, slow profile and the fast_acloss scenario.
set -e
cd "$(dirname "$0")/../.."
export PYTHONPATH=.
for prof in slow fast_acloss; do
  .venv/bin/python -m experiments.q1.gate --profile $prof --d 9 --shots 1500 --decoder realistic > results/q1/gate_${prof}_d9_realistic.log 2>&1 &
  .venv/bin/python -m experiments.q1.gate --profile $prof --d 11 --shots 1000 --decoder realistic > results/q1/gate_${prof}_d11_realistic.log 2>&1 &
done
wait
echo GATE_EXT_DONE
