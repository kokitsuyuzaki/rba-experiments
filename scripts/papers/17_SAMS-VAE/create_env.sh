#!/usr/bin/env bash
# Create rba-sams-vae from the OFFICIAL explicit lock (insitro/sams-vae@10d781c env/conda-linux-64.lock),
# serially under the global conda lock (same conventions as scripts/conda_create.sh).
# Reason: envs/17_SAMS-VAE.yml (version pins) does not solve any more with the current nvidia channel
# (cuda 11.7 sub-packages), see /data/rba/logs/conda/rba-sams-vae.log. The explicit lock pins every URL+md5.
set -euo pipefail
REPO=/home/ubuntu/rba-experiments; NAME=rba-sams-vae
LOCK=/data/rba/raw/sams_vae_repo/sams-vae/env/conda-linux-64.lock
export CONDA_PKGS_DIRS=/data/conda/pkgs TMPDIR=/data/tmp PIP_CACHE_DIR=/data/rba/cache/pip
exec 9>/data/rba/locks/conda.lock
flock 9
/data/conda/miniforge3/bin/mamba create -y -n "$NAME" --file "$LOCK" > /data/rba/logs/conda/$NAME.explicit.log 2>&1
/data/conda/envs/$NAME/bin/python -m pip install -q ipykernel >> /data/rba/logs/conda/$NAME.explicit.log 2>&1 || true
/data/conda/envs/$NAME/bin/python -m ipykernel install --user --name "$NAME" >> /data/rba/logs/conda/$NAME.explicit.log 2>&1
/data/conda/miniforge3/bin/conda env export -n "$NAME" --no-builds > $REPO/envs/17_SAMS-VAE.lock.yml
echo "created $NAME"
