#!/usr/bin/env bash
# Plan C (orchestrator-approved 2026-12-10): all 100 runs, 2 worker processes in parallel inside ONE GPU job.
# Runs are ordered SAMS-VAE (25) -> CPA-VAE -> CVAE -> SVAE+ and dealt alternately to the two workers.
# Each run is identical to a sequential run (same config/seed/code); only wall time changes.
source /home/ubuntu/rba-experiments/scripts/papers/17_SAMS-VAE/env.sh
cd /data/rba/runs/17_SAMS-VAE
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 NUMEXPR_NUM_THREADS=4
$PY /home/ubuntu/rba-experiments/scripts/papers/17_SAMS-VAE/run_batch.py configs/runs_worker0.txt > /data/rba/logs/17_SAMS-VAE/train_worker0.log 2>&1 &
P0=$!
sleep 90   # stagger data loading (RAM peak)
$PY /home/ubuntu/rba-experiments/scripts/papers/17_SAMS-VAE/run_batch.py configs/runs_worker1.txt > /data/rba/logs/17_SAMS-VAE/train_worker1.log 2>&1 &
P1=$!
wait $P0; R0=$?; wait $P1; R1=$?
echo "worker0 rc=$R0 worker1 rc=$R1"
exit $(( R0 || R1 ))
