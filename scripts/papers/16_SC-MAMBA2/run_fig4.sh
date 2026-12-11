#!/usr/bin/env bash
# Run the minimally fixed official single-GPU script (reproduce/Fig4_PerturbPred.py -> Fig4_PerturbPred_rba.py).
# Usage (inside gpu_run.sh): run_fig4.sh <save_dir> [max_train_batches]
set -euo pipefail
export RBA_SAVE_DIR="$1"; [ -n "${2:-}" ] && export RBA_MAX_BATCHES="$2"
export CC=/data/conda/envs/rba-sc-mamba2/bin/gcc   # triton 2.1 JIT needs a C compiler for its launcher stub (none on the host; conda-forge gcc 12 in the env)
export PYTHONPATH=/data/rba/runs/16_SC-MAMBA2/work/pylib   # scmamba2 package; gears = pip cell-gears 0.0.2
cd /data/rba/runs/16_SC-MAMBA2/work/SC-MAMBA2
/data/conda/envs/rba-sc-mamba2/bin/python -c "import torch, mamba_ssm, causal_conv1d, gears.version as gv; print('torch', torch.__version__, torch.version.cuda, (torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0)) if torch.cuda.is_available() else 0, 'mamba_ssm', mamba_ssm.__version__, 'cell-gears', gv.__version__)"
exec /data/conda/envs/rba-sc-mamba2/bin/python reproduce/Fig4_PerturbPred_rba.py
