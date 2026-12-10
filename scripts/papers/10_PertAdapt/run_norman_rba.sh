#!/usr/bin/env bash
# PertAdapt scFoundation+PertAdapt on Norman, official run_sh/run_norman.sh settings adapted to 1 GPU.
# Usage: run_norman_rba.sh <seed> <per_gpu_batch> <accumulation_steps>
# Original: 4 GPUs x batch 4 x accumulation 2 (effective 32). 1 GPU: batch 4 x accumulation 8 keeps effective 32
# (DDP grad averaging over 4 ranks x 2 accum == 8 accumulated micro-batches / 8). Deviation recorded in docs/audits/10_PertAdapt.md.
set -euo pipefail
SEED=${1:-1}; BS=${2:-4}; ACC=${3:-8}
cd /data/rba/runs/10_PertAdapt/code/scFoundation/PertAdapter
export PERTADAPT_GO_MASK=/data/rba/raw/pertadapt_onedrive/go_mask_19264.npz
RES=/data/rba/runs/10_PertAdapt/results/seed${SEED}_bs${BS}_acc${ACC}; mkdir -p $RES
/data/conda/envs/rba-pertadapt/bin/torchrun --standalone --nnodes=1 --nproc_per_node 1 train_ddp.py \
  --data_dir=/data/rba/processed/10_PertAdapt/data \
  --data_name=gse133344_k562gi_oe_pert227_84986_19264_withtotalcount \
  --split=simulation --seed=${SEED} --result_dir=${RES} --epochs=20 --valid_every=1 \
  --batch_size=${BS} --test_batch_size=${BS} --hidden_size=512 --bin_set=autobin_resolution_append \
  --model_type=maeautobin --finetune_method=frozen --singlecell_model_path=../model/models/models.ckpt \
  --mode=v1 --highres=0 --accumulation_steps=${ACC} --loss=loss_adapt --ddp_loss_weight=5.0 --lr=0.01 \
  --model_class=GEARS_Model_Pert_Adapter_New --proj_name=PertAdapt --exp_name=rba_seed${SEED}
