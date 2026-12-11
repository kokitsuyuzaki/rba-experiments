#!/usr/bin/env bash
# GPU timing for paper 05 (run via scripts/gpu_run.sh). 20 train steps + 20 eval steps each, then exit.
set -eu
PY=/data/conda/envs/rba-scfoundation/bin/python
COMMON="--gears_dir /data/rba/raw/scfoundation/repo/GEARS --data_dir /data/rba/processed/05_scFoundation/data/ --data_name gse133344_k562gi_oe_pert227_84986_19264_withtotalcount --seed 1 --np_seed 0 --mode profile --profile_steps 20"
/usr/bin/time -v $PY -u /home/ubuntu/rba-experiments/scripts/papers/05_scFoundation/run_fork.py $COMMON \
  --result_dir /data/rba/runs/05_scFoundation/profile_scfoundation --epochs 15 --batch_size 6 --test_batch_size 6 \
  --accumulation_steps 5 --hidden_size 512 --mode_gears v1 --highres 0 --lr 0.01 --model_type maeautobin \
  --bin_set autobin_resolution_append --finetune_method frozen --singlecell_model_path /data/rba/models/05_scFoundation/models.ckpt
/usr/bin/time -v $PY -u /home/ubuntu/rba-experiments/scripts/papers/05_scFoundation/run_fork.py $COMMON \
  --result_dir /data/rba/runs/05_scFoundation/profile_gears_baseline --epochs 15 --batch_size 30 --test_batch_size 30 --hidden_size 128
