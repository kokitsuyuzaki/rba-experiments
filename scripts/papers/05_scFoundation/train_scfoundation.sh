#!/usr/bin/env bash
# Paper 05: scFoundation + GEARS, exactly run_sh/run_singlecell_maeautobin-0.1B-res0-norman.sh settings.
set -u
# allocator setting only (does not change numerics); approved 2026-12-12 as OOM mitigation (reserved VRAM 44.5/46 GB in profiling)
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
OUT=/data/rba/runs/05_scFoundation/scfoundation_seed1; mkdir -p $OUT
/usr/bin/time -v /data/conda/envs/rba-scfoundation/bin/python -u /home/ubuntu/rba-experiments/scripts/papers/05_scFoundation/run_fork.py \
  --mode train --gears_dir /data/rba/raw/scfoundation/repo/GEARS --data_dir /data/rba/processed/05_scFoundation/data/ \
  --data_name gse133344_k562gi_oe_pert227_84986_19264_withtotalcount --seed 1 --np_seed 0 --result_dir $OUT \
  --epochs 15 --batch_size 6 --test_batch_size 6 --accumulation_steps 5 --hidden_size 512 --mode_gears v1 --highres 0 --lr 0.01 \
  --model_type maeautobin --bin_set autobin_resolution_append --finetune_method frozen \
  --singlecell_model_path /data/rba/models/05_scFoundation/models.ckpt
