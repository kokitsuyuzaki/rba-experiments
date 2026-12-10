#!/usr/bin/env bash
# Create a conda env from envs/<name>.yml serially (global lock: shared pkgs cache), export lock file, register kernel.
# Usage: scripts/conda_create.sh <envs/NAME.yml>   (env name is taken from the yml 'name:' field)
set -euo pipefail
YML="$1"; REPO=/home/ubuntu/rba-experiments
NAME=$(grep -m1 '^name:' "$YML" | awk '{print $2}')
export CONDA_PKGS_DIRS=/data/conda/pkgs TMPDIR=/data/tmp PIP_CACHE_DIR=/data/rba/cache/pip
mkdir -p /data/rba/logs/conda
exec 9>/data/rba/locks/conda.lock
flock 9
/data/conda/miniforge3/bin/mamba env create -y -f "$YML" > /data/rba/logs/conda/$NAME.log 2>&1
/data/conda/envs/$NAME/bin/python -m pip install -q ipykernel >> /data/rba/logs/conda/$NAME.log 2>&1 || true
/data/conda/envs/$NAME/bin/python -m ipykernel install --user --name "$NAME" >> /data/rba/logs/conda/$NAME.log 2>&1
/data/conda/miniforge3/bin/conda env export -n "$NAME" --no-builds > "${YML%.yml}.lock.yml"
echo "created $NAME"
