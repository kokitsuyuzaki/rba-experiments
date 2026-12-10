#!/usr/bin/env bash
# CPU evaluation of seeds (waits for each seed's predictions). Max 3 concurrent, 4 threads each.
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
mkdir -p /data/rba/logs/12_scLAMBDA
for s in "$@"; do
  until [ -f /data/rba/runs/12_scLAMBDA/main/seed$s/meta.json ]; do sleep 30; done
  while [ $(jobs -r | wc -l) -ge 3 ]; do sleep 10; done
  ( cd /data/tmp && /data/conda/envs/rba-sclambda/bin/python /home/ubuntu/rba-experiments/scripts/papers/12_scLAMBDA/evaluate.py $s main > /data/rba/logs/12_scLAMBDA/eval_seed$s.log 2>&1 ) &
done
wait; echo ALL_EVAL_DONE
