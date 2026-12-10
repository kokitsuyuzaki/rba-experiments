#!/usr/bin/env bash
# Usage: run_biolord.sh <out_label> <latent_lr> [extra args...]   (run via scripts/gpu_run.sh)
set -euo pipefail
LABEL=$1; LR=$2; shift 2
cd /home/ubuntu/rba-experiments/scripts/papers/13_biolord
export BIOLORD_RAW=/data/rba/raw/biolord/
export BIOLORD_NOPERT_PKL=/data/rba/cache/13_biolord/src/biolord_reproducibility/data/perturbations/norman/no_perturb_subgroup_analysis.pkl
export BIOLORD_OUT=/data/rba/runs/13_biolord/biolord/$LABEL
export WANDB_MODE=disabled WANDB_DIR=/data/rba/runs/13_biolord/wandb
mkdir -p $WANDB_DIR
/usr/bin/time -v /data/conda/envs/rba-biolord/bin/python base_experiment_norman.py --optimal_params True --latent_lr $LR "$@"
