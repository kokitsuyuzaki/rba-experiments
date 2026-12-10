#!/usr/bin/env bash
# RBA 15 scGenePT: one fine-tune (official train.py logic via train_eval.py). Called through scripts/gpu_run.sh.
# usage: run_one.sh <model_type> <seed> <outputs_dir/> [extra train.py args...]
set -euo pipefail
MT="$1"; SEED="$2"; OUT="$3"; shift 3
export CUDA_HOME=/data/conda/envs/rba-scgenept
cd /data/rba/processed/15_scGenePT
exec /data/conda/envs/rba-scgenept/bin/python /home/ubuntu/rba-experiments/scripts/papers/15_scGenePT/train_eval.py \
  --model-type "$MT" --rnd-seed "$SEED" --dataset norman \
  --pretrained-model-dir /data/rba/models/15_scGenePT/s3/models/ --outputs_dir "$OUT" "$@"
