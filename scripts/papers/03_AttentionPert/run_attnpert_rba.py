"""03 AttentionPert: run the OFFICIAL run_attnpert.py unmodified (via runpy) and capture test predictions.

The only addition is a pass-through wrapper around attnpert.attnpert.deeper_analysis (called once per repeat on the
best-val model's test_res, attnpert/attnpert.py train()). The wrapper stores the per-condition mean prediction
(test conditions x real genes) + per-cell counts to <rba_out>/split<seed>_rep<j>.npz, prints peak GPU memory, and then
calls the original function, so the official log output (test_combo_seen*_* lines) is unchanged.
-record_pred (official, ~GBs of sparse npz per run) is not used.

Usage (cwd must be the working dir containing ./data, as the official script uses relative paths):
  python run_attnpert_rba.py --repo <AttentionPert dir> --rba_out <dir> -- <official run_attnpert.py args>
"""
import os
import runpy
import sys
import time

import numpy as np

argv = sys.argv[1:]
sep = argv.index("--")
own, official = argv[:sep], argv[sep + 1:]
opts = dict(zip(own[0::2], own[1::2]))
repo, out = opts["--repo"], opts["--rba_out"]
os.makedirs(out, exist_ok=True)
sys.path.insert(0, repo)

import torch  # noqa: E402
import attnpert.attnpert as AP  # noqa: E402  (official module; executes torch.manual_seed(0) as in the original run)

_orig = AP.deeper_analysis
_state = {"rep": 0, "t0": time.time()}
split = official[official.index("--split") + 1] if "--split" in official else "1"


def deeper_analysis_capture(adata, test_res, *a, **k):
    pc = test_res["pert_cat"]
    conds = np.unique(pc)
    means = np.stack([test_res["pred"][pc == c].mean(0) for c in conds]).astype(np.float32)
    counts = np.array([(pc == c).sum() for c in conds])
    fn = os.path.join(out, f"split{split}_rep{_state['rep']}.npz")
    np.savez_compressed(fn, conditions=conds, pred_mean=means, n_cells=counts)
    peak = torch.cuda.max_memory_allocated() / 2**30 if torch.cuda.is_available() else float("nan")
    print(f"[RBA] saved {fn}; peak_gpu_alloc_GB={peak:.2f}; elapsed_min={(time.time()-_state['t0'])/60:.1f}", flush=True)
    _state["rep"] += 1
    return _orig(adata, test_res, *a, **k)


AP.deeper_analysis = deeper_analysis_capture
sys.argv = [os.path.join(repo, "run_attnpert.py")] + official
runpy.run_path(os.path.join(repo, "run_attnpert.py"), run_name="__main__")
