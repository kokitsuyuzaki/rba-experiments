#!/usr/bin/env bash
# Evaluate the 6 published Norman seed-42 checkpoints (S3) with the official evaluate-perturbation.py path.
set -uo pipefail
export CUDA_HOME=/data/conda/envs/rba-scgenept RBA_EVAL_BS=16
M=/data/rba/models/15_scGenePT/s3/models/; F=$M/finetuned; O=/data/rba/runs/15_scGenePT/published_seed42
cd /data/rba/processed/15_scGenePT
P=/data/conda/envs/rba-scgenept/bin/python; S=/home/ubuntu/rba-experiments/scripts/papers/15_scGenePT/eval_published.py
$P $S scgpt $F/scgpt/norman/best_model_seed_42.pt $M $O/scgpt
$P $S scgenept_go_all_gpt_concat $F/scgenept_go_all/norman/best_model_gpt3.5_ada_rnd_seed_42_concat.pt $M $O/scgenept_go_all_gpt_concat
$P $S scgenept_ncbi+uniprot_gpt $F/scgenept_ncbi+uniprot/norman/best_model_gpt3.5_ada_rnd_seed_42.pt $M $O/scgenept_ncbi+uniprot_gpt
$P $S scgenept_go_c_gpt_concat $F/scgenept_go_c/norman/best_model_gpt3.5_ada_rnd_seed_42_concat.pt $M $O/scgenept_go_c_gpt_concat
$P $S scgenept_go_f_gpt_concat $F/scgenept_go_f/norman/best_model_gpt3.5_ada_rnd_seed_42_concat.pt $M $O/scgenept_go_f_gpt_concat
$P $S scgenept_go_p_gpt_concat $F/scgenept_go_p/norman/best_model_gpt3.5_ada_rnd_seed_42_concat.pt $M $O/scgenept_go_p_gpt_concat
