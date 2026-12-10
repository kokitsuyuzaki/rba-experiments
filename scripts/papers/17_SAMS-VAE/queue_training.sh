#!/usr/bin/env bash
# Queue the 100 Fig. 4-left runs as 4 GPU jobs (25 runs each, one model per job), after the smoke timing.
# Already finished runs are skipped by run_batch.py, so this can be re-run safely.
cd /home/ubuntu/rba-experiments
S=scripts/papers/17_SAMS-VAE
for m in sams_vae_correlated cpa_vae conditional_vae svaeplus; do
  tmux new -d -s 17_train_$m "cd /home/ubuntu/rba-experiments && scripts/gpu_run.sh 17_SAMS-VAE train_$m -- bash -c 'source $S/env.sh && cd /data/rba/runs/17_SAMS-VAE && \$PY /home/ubuntu/rba-experiments/$S/run_batch.py configs/runs_$m.txt'"
  sleep 1
done
tmux ls | grep ^17_train
