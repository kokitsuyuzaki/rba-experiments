#!/usr/bin/env bash
# Run the (minimally patched) official Fig3_AB_PerturbPred.py. Usage: run_scgpt.sh <seed> <save_dir> [epochs] [max_train_batches]
set -euo pipefail
export RBA_SEED=$1 RBA_SAVE_DIR=$2 RBA_EPOCHS=${3:-15} RBA_MAX_TRAIN_BATCHES=${4:-0}
export WANDB_MODE=disabled PYTHONUNBUFFERED=1
mkdir -p "$RBA_SAVE_DIR"
cd /data/rba/runs/04_scGPT/code/tutorials
/data/conda/envs/rba-scgpt/bin/python Fig3_AB_PerturbPred.py
