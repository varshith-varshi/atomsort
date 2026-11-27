#!/usr/bin/env bash
# Reproduce every table and figure of the paper.
#   paper/reproduce.sh          from the archived raw results (results/raw_archive/*.csv.gz), ~2 minutes
#   paper/reproduce.sh --rerun  first re-run the held-out experiments behind the paper (tens of CPU-hours;
#                               planning times depend on the machine and its load, losses are deterministic)
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=
PY=.venv/bin/python
[ -x "$PY" ] || { python3 -m venv .venv; .venv/bin/pip install -q -r requirements.txt; }
if [ "${1:-}" = "--rerun" ]; then
  [ -d external/atommovr ] || git clone https://github.com/bernienlab/atommovr.git external/atommovr
  (cd external/atommovr && git checkout -q cca2553985bb9d81b19cae9b83074df4816502f9)
  $PY -m atomsort.eval.benchmark --suite large --heldout --procs 14                       # v1 references incl. atommovr
  $PY -m atomsort.v4.bench --suite large --heldout --procs 3 --planners tetris,tetris-rr3,lr1,v3b,v4-rt,v4-any10
  $PY -m atomsort.v4.bench --suite large70 --heldout --procs 3 --planners tetris,tetris-rr3,lr1,v3b,v4-rt,v4-any10
  for s in darmstadt barredo darmstadt_tau10; do $PY -m atomsort.eval.timemodel_check --setting $s --procs 3; done
  for e in targets profiles scaling reload closedloop; do $PY -m atomsort.v4.experiments $e; done
  # idle machine only:
  $PY -m atomsort.v4.timing; $PY -m atomsort.eval.timing5k
else
  for f in results/raw_archive/*.csv.gz; do
    out=results/$(basename "${f%.gz}"); [ -f "$out" ] || gunzip -c "$f" > "$out"
  done
fi
$PY -m atomsort.eval.merged_heldout
$PY paper/scripts/paper_data.py
if command -v pdflatex >/dev/null; then paper/build.sh; else echo "pdflatex not found: tables/figures regenerated, PDF not built"; fi
