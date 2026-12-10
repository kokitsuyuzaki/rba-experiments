#!/usr/bin/env bash
# One GPU-queue slot: (1) smoke test = official [PS] config with training capped at 120 batches (timing at batch 100),
# full val/test evaluation; (2) if the smoke run succeeded and the projected full run is < 6 GPU h, the full run
# (official [PS] config: epochs=1, batch 16, lr 1e-4, bf16 autocast, seed 0).
set -uo pipefail
S=/home/ubuntu/rba-experiments/scripts/papers/16_SC-MAMBA2
T0=$(date +%s)
$S/run_fig4.sh /data/rba/runs/16_SC-MAMBA2/smoke 120 > /data/rba/logs/16_SC-MAMBA2/smoke_inner.log 2>&1; RC=$?
T1=$(date +%s); echo "smoke rc=$RC seconds=$((T1-T0))"
[ $RC -ne 0 ] && { tail -30 /data/rba/logs/16_SC-MAMBA2/smoke_inner.log; exit $RC; }
MS=$(grep -o "ms/batch *[0-9.]*" /data/rba/logs/16_SC-MAMBA2/smoke_inner.log | tail -1 | awk '{print $2}')
# projected = 2,800 train batches x ms/batch + (smoke wall time, which already contains the full val+test evaluation)
PROJ=$(python3 -c "print(round((2800*$MS/1000 + $((T1-T0)))/3600, 2))")
echo "ms_per_batch=$MS projected_full_hours=$PROJ"
python3 -c "import sys; sys.exit(0 if $PROJ < 6 else 1)" || { echo "projected > 6 GPU h: stop, ask coordinator"; exit 3; }
$S/run_fig4.sh /data/rba/runs/16_SC-MAMBA2/full_ps_seed0 > /data/rba/logs/16_SC-MAMBA2/full_inner.log 2>&1; RC=$?
echo "full rc=$RC seconds=$(( $(date +%s)-T1 ))"; exit $RC
