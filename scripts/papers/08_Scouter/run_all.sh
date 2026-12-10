#!/usr/bin/env bash
# All Scouter GPU runs for 08 (run inside gpu_run.sh): main (scELMo, Scouter split) -> sensitivity (GenePT V1) -> additional (scELMo, GEARS split)
set -uo pipefail
S=/home/ubuntu/rba-experiments/scripts/papers/08_Scouter
$S/run_splits.sh /data/rba/raw/scelmo/ensem_emb_gpt3.5all_new.pickle /data/rba/runs/08_Scouter/scouter_scelmo 1 2 3 4 5
$S/run_splits.sh /data/rba/raw/genept/data_embedding/GPT_3_5_gene_embeddings.pickle /data/rba/runs/08_Scouter/scouter_genept_v1 1 2 3 4 5
$S/run_splits.sh /data/rba/raw/scelmo/ensem_emb_gpt3.5all_new.pickle /data/rba/runs/08_Scouter/scouter_scelmo_gears_split 1 2 3 4 5 -- --split_table '/data/rba/processed/08_Scouter/gears_split/scouter_format_gears_split_{split}.tsv'
echo ALL_DONE
