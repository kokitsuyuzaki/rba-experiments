#!/usr/bin/env bash
# Run ONE GPU job at a time (global queue via flock). Usage (inside tmux, so it survives SSH loss):
#   tmux new -d -s <NN_Method>_<label> "scripts/gpu_run.sh <NN_Method> <label> -- <command...>"
# Logs: /data/rba/logs/<NN_Method>/<label>.log ; queue journal: /data/rba/logs/gpu_queue.tsv
set -uo pipefail
PAPER="$1"; LABEL="$2"; shift 2; [ "$1" == "--" ] && shift
LOGDIR=/data/rba/logs/$PAPER; mkdir -p "$LOGDIR"; LOG=$LOGDIR/$LABEL.log
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-8} MKL_NUM_THREADS=${MKL_NUM_THREADS:-8} OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-8} NUMEXPR_NUM_THREADS=${NUMEXPR_NUM_THREADS:-8}
export TMPDIR=/data/tmp
echo -e "$(date -Is)\t$PAPER\t$LABEL\tQUEUED\t$$\t$LOG" >> /data/rba/logs/gpu_queue.tsv
exec 9>/data/rba/locks/gpu.lock
flock 9
echo -e "$(date -Is)\t$PAPER\t$LABEL\tSTART\t$$\t$LOG" >> /data/rba/logs/gpu_queue.tsv
{ echo "# cmd: $*"; echo "# start: $(date -Is) host: $(hostname) pid: $$"; } > "$LOG"
"$@" >> "$LOG" 2>&1; RC=$?
echo "# end: $(date -Is) rc=$RC" >> "$LOG"
echo -e "$(date -Is)\t$PAPER\t$LABEL\tEND rc=$RC\t$$\t$LOG" >> /data/rba/logs/gpu_queue.tsv
exit $RC
