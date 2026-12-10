#!/usr/bin/env bash
# 03 AttentionPert: one official run_attnpert.py job (called via scripts/gpu_run.sh inside tmux).
# Usage: run_split.sh <split> <repeat> <epochs> <pred_out_dir>
set -euo pipefail
S=$1; R=$2; EP=$3; OUT=$4
cd /data/rba/runs/03_AttentionPert/work            # official script uses ./data and ./result_process relative paths
export PYTHONPATH=/data/rba/models/03_AttentionPert/src/AttentionPert
/data/conda/envs/rba-attentionpert/bin/python -u /home/ubuntu/rba-experiments/scripts/papers/03_AttentionPert/run_attnpert_rba.py \
  --repo /data/rba/models/03_AttentionPert/src/AttentionPert --rba_out "$OUT" -- \
  --split "$S" --repeat "$R" --epochs "$EP" --batch_size 128 --valid_every 1 --dataset_name norman
