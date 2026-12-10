#!/usr/bin/env bash
# Orchestrator-approved conditional submission (2026-12-10): wait for smoke_aido; submit the AIDO.Cell+GEARS full run
# via gpu_run_heavy.sh only if smoke_aido ended rc=0 and the estimated total (15 epochs + test) <= 45 GPU h.
set -uo pipefail
L=/data/rba/logs/07_AIDO.Cell/smoke_aido.log; D=/data/rba/logs/07_AIDO.Cell/submit_decision.log
until grep -q "^# end" "$L" 2>/dev/null; do sleep 60; done
RC=$(grep "^# end" "$L" | sed 's/.*rc=//')
EST=$(grep "^ESTIMATE" "$L")
EP=$(echo "$EST" | sed -n 's/.*train + val eval) \([0-9.]*\) min.*/\1/p'); TE=$(echo "$EST" | sed -n 's/.*test eval \([0-9.]*\) min.*/\1/p')
TOT=$(python3 -c "print(round(($EP*15+$TE)/60,1))" 2>/dev/null || echo NA)
echo "$(date -Is) smoke rc=$RC epoch_min=$EP test_min=$TE total_h=$TOT" >> "$D"
if [ "$RC" = "0" ] && [ "$TOT" != "NA" ] && python3 -c "import sys; sys.exit(0 if $TOT <= 45 else 1)"; then
  echo "$(date -Is) SUBMIT heavy aido_bs30_lr1e-2_seed1" >> "$D"
  cd /home/ubuntu/rba-experiments
  exec env RBA_SKIP_TRAIN_EVAL=1 scripts/gpu_run_heavy.sh 07_AIDO.Cell aido_bs30_lr1e-2_seed1 -- scripts/papers/07_AIDO.Cell/train_run.sh aido_bs30_lr1e-2_seed1 --epochs=15 --batch_size=6 --accumulation_steps=5 --test_batch_size=6 --hidden_size=640 --model_type=aidocell --finetune_method=frozen --mode=v1 --highres=0 --lr=0.01
else
  echo "$(date -Is) NOT SUBMITTED (rc or estimate condition failed) -> report to orchestrator" >> "$D"
fi
