#!/usr/bin/env bash
# Usage: train_run.sh <run_name> <train.py args...>   (call through scripts/gpu_run.sh)
# Runs the (patched) scFoundation GEARS fork train.py from its GEARS dir (encoders.py imports ../model/load.py).
set -euo pipefail
RUN=$1; shift
OUT=/data/rba/runs/07_AIDO.Cell/$RUN; mkdir -p "$OUT"
cd /data/rba/cache/07_AIDO.Cell/work/GEARS
export PYTHONHASHSEED=0
exec /data/conda/envs/rba-aido-cell/bin/python -u train.py \
  --data_dir=/data/rba/processed/07_AIDO.Cell/data/ \
  --data_name=gse133344_k562gi_oe_pert227_84986_19264_withtotalcount \
  --seed=1 --result_dir="$OUT/" "$@"
