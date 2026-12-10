#!/usr/bin/env bash
# Extract selected members of the remote cpa_binaries.tar using HTTP Range requests (offset/size from tar_list_remote.py).
# Usage: fetch_tar_members.sh LISTING.tsv GREP_PATTERN OUTDIR
set -euo pipefail
URL=https://dl.fbaipublicfiles.com/dlp/cpa_binaries.tar
grep -E "$2" "$1" | awk -F'\t' '$3=="0" && $2>0' | while IFS=$'\t' read -r off size typ name; do
  out="$3/$name"; mkdir -p "$(dirname "$out")"
  if [ -f "$out" ] && [ "$(stat -c %s "$out")" = "$size" ]; then echo "skip $name"; continue; fi
  curl -sS --retry 5 -A rba-client -r "$off-$((off+size-1))" -o "$out" "$URL"
  [ "$(stat -c %s "$out")" = "$size" ] || { echo "SIZE MISMATCH $name"; exit 1; }
  echo "ok $name $size"
done
