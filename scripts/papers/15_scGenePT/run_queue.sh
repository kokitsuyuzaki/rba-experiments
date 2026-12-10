#!/usr/bin/env bash
# Sequential queue of full fine-tunes; each run is a separate gpu_run.sh job (other papers can interleave).
# Skips runs whose rba_run_info.json exists. usage: run_queue.sh "<seeds>" "<model types>"
SEEDS="$1"; MODELS="$2"; OUT=/data/rba/runs/15_scGenePT/outputs/
cd /home/ubuntu/rba-experiments
for s in $SEEDS; do for m in $MODELS; do
  d="$OUT/norman/$m/seed_$s"
  [ -f "$d/rba_run_info.json" ] && { echo "skip $m $s"; continue; }
  scripts/gpu_run.sh 15_scGenePT "full_${m}_s${s}" -- scripts/papers/15_scGenePT/run_one.sh "$m" "$s" "$OUT"
done; done
echo QUEUE_DONE
