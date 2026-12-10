#!/usr/bin/env bash
# Heavy GPU job (>6 GPU h, orchestrator-approved): waits until no non-heavy job is pending in the GPU queue,
# then queues via gpu_run.sh. Same usage as gpu_run.sh. flock is not FIFO; this keeps short smoke/timing jobs ahead.
set -uo pipefail
Q=/data/rba/logs/gpu_queue.tsv
pending_light() {
  awk -F'\t' '$4=="QUEUED"{q[$5]=$2"\t"$3} $4=="START"||$4 ~ /^END/||$4 ~ /^CANCEL/{delete q[$5]} END{for(p in q) print p"\t"q[p]}' "$Q" |
  while IFS=$'\t' read -r pid paper label; do
    kill -0 "$pid" 2>/dev/null || continue
    grep -qP "\tHEAVY_WAIT\t$pid\t" "$Q" && continue   # skip other heavy jobs
    echo "$pid"
  done
}
echo -e "$(date -Is)\t$1\t$2\tHEAVY_WAIT\t$$\t-" >> "$Q"
while [ -n "$(pending_light)" ]; do sleep 60; done
exec env RBA_HEAVY_PID=$$ "$(dirname "$0")/gpu_run.sh" "$@"
