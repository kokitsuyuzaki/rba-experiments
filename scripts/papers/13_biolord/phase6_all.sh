#!/usr/bin/env bash
# Phase 6 C1: all production ablation runs (CPU only, 4 threads each, 4 concurrent).
# ABL0 (original configuration) is NOT re-run for every seed: the Phase 2 runs
# /data/rba/runs/13_biolord/biolord/cpu_lr0.1_seed{42,0,1} are used as the paired control.
# `none_seed42` is a control run that must reproduce cpu_lr0.1_seed42 exactly.
set -u
cd /home/ubuntu/rba-experiments
L=/data/rba/logs/13_biolord/phase6
mkdir -p $L
S=scripts/papers/13_biolord/phase6_run.sh
JOBS=(
  "none_seed42 none 42 1"
  "go_zero_seed42 go_zero 42 1"
  "go_zero_seed0 go_zero 0 1"
  "go_zero_seed1 go_zero 1 1"
  "go_shuffle_perm1 go_shuffle 42 1"
  "go_shuffle_perm2 go_shuffle 42 2"
  "go_shuffle_perm3 go_shuffle 42 3"
  "lin_dec_seed42 lin_dec 42 1"
  "lin_dec_seed0 lin_dec 0 1"
  "lin_dec_seed1 lin_dec 1 1"
  "lin_all_seed42 lin_all 42 1"
)
i=0
for j in "${JOBS[@]}"; do
  set -- $j
  $S "$1" "$2" "$3" "$4" > "$L/$1.log" 2>&1 &
  i=$((i+1))
  if [ $((i % 4)) -eq 0 ]; then wait; fi
done
wait
for j in "${JOBS[@]}"; do
  set -- $j
  printf '%-20s %s\n' "$1" "$(grep -c 'Exit status: 0' "$L/$1.log")"
done
echo PHASE6_C1_ALLDONE
