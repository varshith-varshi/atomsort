#!/usr/bin/env bash
# Added baseline AOYAMA-ST (state transfer of re-placed data atoms charged) on the SAME held-out seeds and shot counts
# as run_heldout.sh, so it pairs shot-by-shot with the main runs. Added after the first held-out results; it is a
# baseline (no parameters tuned), not one of our policies.
set -e
cd "$(dirname "$0")/../.."
export PYTHONPATH=.
shots() { case $1 in 11) echo 2000;; 9) echo 3000;; *) echo 4000;; esac; }
for cfg in "slow 5" "slow 7" "slow 9" "slow 11" "fast 5" "fast 7" "fast 9" \
           "fast_acloss 5" "fast_acloss 7" "fast_acloss 9" "fast_acloss 11"; do
  set -- $cfg
  .venv/bin/python -m experiments.q3.run --set heldout --profile $1 --d $2 --policies AOYAMA-ST --shots $(shots $2) \
      --tag _aoyst > results/q3/heldout_$1_d$2_aoyst.log 2>&1 &
done
wait
echo AOYST_DONE
