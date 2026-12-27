#!/usr/bin/env bash
# Phase 6 C1: run one biolord ablation configuration on CPU (no GPU, no scripts/gpu_run.sh).
# Usage: phase6_run.sh <out_label> <ablation> <model_seed> <perm_seed> [extra args...]
set -euo pipefail
LABEL=$1; ABL=$2; MSEED=$3; PSEED=$4; shift 4
cd /home/ubuntu/rba-experiments/scripts/papers/13_biolord
export CUDA_VISIBLE_DEVICES=""
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 NUMEXPR_NUM_THREADS=4
export BIOLORD_RAW=/data/rba/raw/biolord/
export BIOLORD_NOPERT_PKL=/data/rba/cache/13_biolord/src/biolord_reproducibility/data/perturbations/norman/no_perturb_subgroup_analysis.pkl
export BIOLORD_OUT=/data/rba/runs/13_biolord/phase6_ablation/$LABEL
export WANDB_MODE=disabled WANDB_DIR=/data/rba/runs/13_biolord/wandb
mkdir -p "$WANDB_DIR" "$BIOLORD_OUT"
/usr/bin/time -v /data/conda/envs/rba-biolord/bin/python phase6_ablation_experiment.py \
  --optimal_params True --latent_lr 0.1 --model_seed "$MSEED" \
  --ablation "$ABL" --perm_seed "$PSEED" "$@"
