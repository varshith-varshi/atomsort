#!/usr/bin/env bash
# Q3 dev tuning: BDB batch budget B in {1,2,3} (distance priority) vs BATCH2D and PAR, dev seeds only.
set -e
cd "$(dirname "$0")/../.."
export PYTHONPATH=.
POL=PAR,BATCH2D,BDB-distance-B1,BDB-distance-B2,BDB-distance-B3
for cfg in "fast_acloss 9" "fast_acloss 11" "fast_acloss 7" "slow 9" "fast 7"; do
  set -- $cfg
  .venv/bin/python -m experiments.q3.run --set dev --profile $1 --d $2 --policies $POL --shots 2000 \
     > results/q3/dev_$1_d$2.log 2>&1 &
done
wait
echo DEV_DONE
