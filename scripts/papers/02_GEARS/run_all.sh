#!/usr/bin/env bash
# 02 GEARS main runs (launch via scripts/gpu_run.sh). GEARS (15 epochs) and No-Perturb (0 epochs) for seeds 1..5,
# as GEARS_misc/paper/fig2_train.py. Skips runs whose run_info.json already exists.
set -u
cd /data/rba/processed/02_GEARS
PY=/data/conda/envs/rba-gears/bin/python
S=/home/ubuntu/rba-experiments/scripts/papers/02_GEARS/run_gears.py
for seed in ${SEEDS:-1 2 3 4 5}; do
  for model in no_perturb gears; do
    out=/data/rba/runs/02_GEARS/${model}_seed${seed}
    [ -f $out/run_info.json ] && { echo "skip $out"; continue; }
    echo "=== $(date -Is) $model seed $seed"
    $PY $S --seed $seed --model $model --out $out || echo "FAILED $model $seed"
  done
done
echo "=== ALL DONE $(date -Is)"
