#!/usr/bin/env bash
# 1-epoch timing runs (scGPT and scGenePT_GO-all, seed 42) -> /data/rba/runs/15_scGenePT/timing/
set -uo pipefail
D=/home/ubuntu/rba-experiments/scripts/papers/15_scGenePT
nvidia-smi --query-gpu=memory.used --format=csv -lms 2000 > /data/rba/runs/15_scGenePT/timing_nvsmi.csv 2>/dev/null &
NV=$!
$D/run_one.sh scgpt 42 /data/rba/runs/15_scGenePT/timing/ --num-epochs 1
$D/run_one.sh scgenept_go_all_gpt_concat 42 /data/rba/runs/15_scGenePT/timing/ --num-epochs 1
kill $NV
