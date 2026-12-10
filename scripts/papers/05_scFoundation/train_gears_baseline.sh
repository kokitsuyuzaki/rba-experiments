#!/usr/bin/env bash
# Paper 05: GEARS baseline of the scFoundation fork (19,264 genes, no scFoundation embedding).
# Settings = Plot.ipynb model path "split_simulation_seed_1_hidden_128_epochs_15_batch_30" (lr default 1e-3).
# run_sh/run_singlecell_norman.sh says epochs=20 batch=10 test_batch=32 -> NOT used (recorded deviation).
set -u
OUT=/data/rba/runs/05_scFoundation/gears_baseline_seed1; mkdir -p $OUT
/usr/bin/time -v /data/conda/envs/rba-scfoundation/bin/python -u /home/ubuntu/rba-experiments/scripts/papers/05_scFoundation/run_fork.py \
  --mode train --gears_dir /data/rba/raw/scfoundation/repo/GEARS --data_dir /data/rba/processed/05_scFoundation/data/ \
  --data_name gse133344_k562gi_oe_pert227_84986_19264_withtotalcount --seed 1 --np_seed 0 --result_dir $OUT \
  --epochs 15 --batch_size 30 --test_batch_size 30 --hidden_size 128
