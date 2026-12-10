#!/usr/bin/env bash
# After the smoke test (and GEARS seed 0) finished with rc=0, queue the main runs one by one through gpu_run.sh.
cd /home/ubuntu/rba-experiments
until grep -q "^# end:" /data/rba/logs/04_scGPT/smoke.log 2>/dev/null; do sleep 60; done
grep -q "^# end: .* rc=0" /data/rba/logs/04_scGPT/smoke.log || { echo "smoke failed; not starting main runs"; exit 1; }
for s in 0 1 2; do
  scripts/gpu_run.sh 04_scGPT scgpt_seed$s -- scripts/papers/04_scGPT/run_scgpt.sh $s /data/rba/runs/04_scGPT/scgpt_seed$s 15 0 || exit 1
  if [ $s = 0 ]; then
    for g in 1 2; do WANDB_MODE=disabled scripts/gpu_run.sh 04_scGPT gears_seed$g -- /data/conda/envs/rba-scgpt/bin/python scripts/papers/04_scGPT/run_gears_baseline.py /data/rba/runs/04_scGPT/gears_seed$g $g; done
  fi
done
