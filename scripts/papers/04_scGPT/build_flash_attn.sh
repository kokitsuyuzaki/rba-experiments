#!/usr/bin/env bash
# Build flash-attn 1.0.1 (poetry.lock pin of the scGPT Zenodo snapshot) inside rba-scgpt.
# nvcc = CUDA 11.7.1 toolkit extracted (no installer, no driver) from NVIDIA's runfile into /data/rba/cache/04_scGPT/cuda-11.7.
# CPU-only build; MAX_JOBS=4 (resource_plan). setup.py emits sm_75/sm_80 cubins (L112-115); sm_80 SASS runs on sm_89.
set -euo pipefail
ENV=/data/conda/envs/rba-scgpt
export CUDA_HOME=/data/rba/cache/04_scGPT/cuda-11.7
export PATH=$ENV/bin:$CUDA_HOME/bin:$PATH MAX_JOBS=4 TMPDIR=/data/tmp PIP_CACHE_DIR=/data/rba/cache/pip
export NVCC_PREPEND_FLAGS="-ccbin $ENV/bin/g++"
cd /data/rba/cache/04_scGPT/flashattn
nvcc --version; $ENV/bin/g++ --version | head -1
$ENV/bin/python -m pip install --no-build-isolation --no-deps -v ./flash_attn-1.0.1.tar.gz
# scib 1.0.3 (poetry.lock) without dependencies: its rpy2 requirement does not build here; scgpt.utils only imports scib.
$ENV/bin/python -m pip install --no-deps scib==1.0.3
