#!/usr/bin/env bash
# Wait (outside the GPU lock) until the 03 smoke test finished with rc=0, then queue split S via gpu_run.sh.
set -uo pipefail
S=$1; SMOKE=/data/rba/logs/03_AttentionPert/smoke_split1_ep1.log
until [ -f "$SMOKE" ] && grep -q "^# end: .* rc=" "$SMOKE"; do sleep 60; done
grep -q "rc=0" "$SMOKE" || { echo "smoke failed; not queuing split $S"; exit 1; }
cd /home/ubuntu/rba-experiments && exec scripts/gpu_run.sh 03_AttentionPert split$S -- scripts/papers/03_AttentionPert/run_split.sh $S 5 20 /data/rba/runs/03_AttentionPert/preds
