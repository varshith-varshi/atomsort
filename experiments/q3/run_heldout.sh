#!/usr/bin/env bash
# Q3/Q4 held-out evaluation (seeds 600000+, used once). BDB budget B chosen on dev (experiments/q3/run_dev.sh,
# rule: largest time saving with eps not significantly worse than BATCH2D).
set -e
cd "$(dirname "$0")/../.."
export PYTHONPATH=.
B=${BDB_B:?set BDB_B from experiments/q3/select_budget.py}
MAIN=NONE,ANC-ONLY,ORACLE,IDEAL-MOVES,SEQ,PAR,AOYAMA,LAZY-2,BATCH2D,BDB-distance-B$B
ABL=BATCH2D,BDB-distance-B1,BDB-distance-B2,BDB-distance-B3,BDB-data-first-B$B,BDB-ancilla-first-B$B,BDB-boundary-first-B$B,BDB-random-B$B
SENS=ORACLE,IDEAL-MOVES,SEQ,PAR,AOYAMA,BATCH2D,BDB-distance-B$B
shots() { case $1 in 11) echo 2000;; 9) echo 3000;; *) echo 4000;; esac; }
run() { .venv/bin/python -m experiments.q3.run --set heldout "$@"; }
# main
for cfg in "slow 5" "slow 7" "slow 9" "slow 11" "fast 5" "fast 7" "fast 9" \
           "fast_acloss 5" "fast_acloss 7" "fast_acloss 9" "fast_acloss 11"; do
  set -- $cfg
  run --profile $1 --d $2 --policies $MAIN --shots $(shots $2) > results/q3/heldout_$1_d$2.log 2>&1 &
done
wait
# ablations
for cfg in "fast_acloss 9" "fast_acloss 11" "slow 9"; do
  set -- $cfg
  run --profile $1 --d $2 --policies $ABL --shots $(shots $2) --tag _abl > results/q3/heldout_$1_d$2_abl.log 2>&1 &
done
# sensitivity (scenario d = 9)
run --profile fast_acloss --d 9 --policies $SENS --shots 2000 --tag _sens_fpga --t-soft 0 > results/q3/sens_fpga.log 2>&1 &
run --profile fast_acloss --d 9 --policies $SENS --shots 2000 --tag _sens_stream --t-soft 0.0093 > results/q3/sens_stream.log 2>&1 &
run --profile fast_acloss --d 9 --policies $SENS --shots 2000 --tag _sens_slowmove --a-max 891 > results/q3/sens_slowmove.log 2>&1 &
run --profile fast_acloss --d 9 --policies $SENS --shots 2000 --tag _sens_gap100 --gap 100 > results/q3/sens_gap100.log 2>&1 &
run --profile fast_acloss --d 9 --policies $SENS --shots 2000 --tag _sens_loss05 --loss-scale 0.5 > results/q3/sens_loss05.log 2>&1 &
run --profile fast_acloss --d 9 --policies $SENS --shots 2000 --tag _sens_loss2 --loss-scale 2 > results/q3/sens_loss2.log 2>&1 &
wait
echo HELDOUT_DONE
