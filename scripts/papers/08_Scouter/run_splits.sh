#!/usr/bin/env bash
# Run the Scouter wrapper for several splits sequentially (inside gpu_run.sh). Usage: run_splits.sh <embd> <outdir> <splits...> [-- extra args]
set -euo pipefail
EMBD=$1; OUT=$2; shift 2
SPLITS=(); while [ $# -gt 0 ] && [ "$1" != "--" ]; do SPLITS+=("$1"); shift; done; [ $# -gt 0 ] && shift
PY=/data/conda/envs/rba-scouter/bin/python
for s in "${SPLITS[@]}"; do
  EXTRA=("$@"); EXTRA=("${EXTRA[@]//\{split\}/$s}")
  echo "=== split $s $(date -Is)"; $PY -I /home/ubuntu/rba-experiments/scripts/papers/08_Scouter/run_scouter_norman_rba.py --split $s --embd $EMBD --out $OUT "${EXTRA[@]}"
done
