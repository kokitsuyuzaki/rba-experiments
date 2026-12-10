#!/usr/bin/env bash
# Train CPA on Norman split2..split14 (original hparams, max_epochs 2000, max_minutes 240), P splits concurrently on the
# single GPU (results are independent per split; each process gets OMP threads = 8/P), then evaluate (Fig4d.ipynb cell 14).
# Usage (inside gpu_run.sh): run_all.sh P [splits...]
set -uo pipefail
P=${1:-1}; shift; SPLITS=${@:-$(seq 2 14)}
OUT=/data/rba/models/01_CPA/main; mkdir -p $OUT /data/rba/logs/01_CPA/main
export PYTHONPATH=/data/rba/raw/cpa/code/fbCPA PYTHONHASHSEED=0
T=$(( 8 / P )); [ $T -lt 1 ] && T=1
export OMP_NUM_THREADS=$T MKL_NUM_THREADS=$T OPENBLAS_NUM_THREADS=$T
PY=/data/conda/envs/rba-cpa/bin/python; S=/home/ubuntu/rba-experiments/scripts/papers/01_CPA
printf "%s\n" $SPLITS | xargs -P $P -I{} bash -c "[ -f $OUT/summary_split{}.json ] && echo skip {} || $PY $S/train_split.py {} $OUT/ > /data/rba/logs/01_CPA/main/train_split{}.log 2>&1; echo done split{} rc=\$?"
mkdir -p /data/rba/runs/01_CPA/eval
$PY $S/eval_cpa.py $OUT /data/rba/runs/01_CPA/eval/cpa_eval.tsv 2-14 cuda && echo ALL_DONE
