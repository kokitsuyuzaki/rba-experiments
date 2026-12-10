#!/usr/bin/env bash
# 09 scLong: one fine-tuning run (README settings), single L40S. Usage: run_rep.sh <rep> [epochs]
# Deviations: nproc_per_node=1 (orig 4); accumulation_steps 32 (orig 8) + RBA_LOSS_SCALE=0.25 so that the effective batch (512)
# and gradient scale equal 4-GPU DDP averaging. Split seed 1 (identified from No-Change values, see audit report).
set -euo pipefail
REP=$1; EPOCHS=${2:-16}
M=/data/rba/models/09_scLong; SRC=/data/rba/runs/09_scLong/src/scLong_rba
RUN=/data/rba/runs/09_scLong/rep${REP}; mkdir -p $RUN/result_process/preds $RUN/res; cd $RUN
export PYTHONPATH=$SRC:$SRC/GEARS RBA_LOSS_SCALE=0.25
/data/conda/envs/rba-sclong/bin/torchrun --standalone --nnodes=1 --nproc_per_node 1 $SRC/GEARS/train_dual_ddp_reduce_dec.py \
  --data_dir=/data/rba/processed/09_scLong/data --data_name=norman --seed=1 --result_dir=$RUN/res \
  --epochs=$EPOCHS --batch_size=16 --valid_every=1 --test_batch_size=16 --hidden_size=1024 \
  --model_type GO_CONT_SCFM --finetune_method frozen --mode v1 --accumulation_steps 32 --lr=0.001 -record_pred \
  --scfm_genes_list_path $M/selected_genes_27k.txt --scfm_hyper_params_path $M/gocont_4096_48m_pretrain_1b_mix.pkl \
  --scfm_ckpt_path $M/gocont_4096_48m_pretrain_1b_mix_2024-02-05_16-23-37.pth --scfm_gene2vec_file $M/selected_gene2vec_27k.npy \
  --run_name scLong_rep${REP}
