#!/usr/bin/env bash
# Train scLAMBDA (200 epochs, defaults) on splits 0..9 sequentially.
set -u
for s in 0 1 2 3 4 5 6 7 8 9; do
  if [ -f /data/rba/runs/12_scLAMBDA/main/seed$s/meta.json ]; then echo "skip $s"; continue; fi
  /data/conda/envs/rba-sclambda/bin/python /home/ubuntu/rba-experiments/scripts/papers/12_scLAMBDA/train_predict.py $s 200 main 2>&1 | grep -v -i numba | tr '\r' '\n' | grep -v "it/s\]$"
done
