#!/usr/bin/env bash
# Re-run of the published scGPT seed-42 checkpoint evaluation (OOM at batch 64 in published_eval_bs16 due to allocator
# fragmentation; the 5 scGenePT checkpoints succeeded at the official batch 64). Try 1: official batch 64 with
# expandable_segments allocator; if it fails, try 2: test batch 16 (deviation).
set -uo pipefail
export CUDA_HOME=/data/conda/envs/rba-scgenept
M=/data/rba/models/15_scGenePT/s3/models/; F=$M/finetuned; O=/data/rba/runs/15_scGenePT/published_seed42
cd /data/rba/processed/15_scGenePT
P=/data/conda/envs/rba-scgenept/bin/python; S=/home/ubuntu/rba-experiments/scripts/papers/15_scGenePT/eval_published.py
PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True RBA_EVAL_BS=64 $P $S scgpt $F/scgpt/norman/best_model_seed_42.pt $M $O/scgpt && exit 0
echo "RBA: batch 64 failed, retry with batch 16"
RBA_EVAL_BS=16 $P $S scgpt $F/scgpt/norman/best_model_seed_42.pt $M $O/scgpt
