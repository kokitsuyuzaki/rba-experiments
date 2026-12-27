"""Phase 6 C3 (11 TxPert) — is the V3 ('zero fallback') prediction for a fully-substituted
condition numerically identical to the control the official metric divides out?

If yes, its pearson_delta is a float32 rounding artifact, not a score, and must be reported as
degenerate rather than as "V3 performs poorly". Checks, for seed 1:
  max |pred_V3 - CELL_TYPE_MEAN_CONTROL[ct][1].loc[batch]| over the cells of each condition where
  every constituent single was substituted, next to the L2 norm of the true delta.
CPU only. Usage: python -I phase6_c3_degeneracy_check.py --cache DIR --task norman_gem_s1 --out FILE
"""
import os, sys, argparse, json

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for v in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"]:
    os.environ.setdefault(v, "4")
REPO = "/data/rba/raw/txpert_repo/TxPert"
sys.path.insert(0, REPO)
from pathlib import Path
import numpy as np
import pandas as pd
import torch

torch.set_num_threads(4)
import gspp.constants as cs

ap = argparse.ArgumentParser()
ap.add_argument("--cache", required=True)
ap.add_argument("--task", default="norman_gem_s1")
ap.add_argument("--out", required=True)
a = ap.parse_args()
cs.CACHE_DIR = Path(a.cache)

from gspp.data.datamodule import PertDataModule
from gspp.models.baselines import MeanBaseline
import gspp.metrics as gm
from gspp.utils import set_seed

set_seed(1)
dm = PertDataModule(batch_size=64, match_cntr=True, avg_cntr=True, embed_cntr=True, obsm_key="raw",
                    task_type=a.task, mode="baseline", train_cell_types="K562", test_cell_type="K562")
dm.prepare_data(); dm.setup("fit")
CT = "K562"
mb = MeanBaseline(); mb.prepare_baseline(**mb.parse_inputs(dm))
local = set(mb.delta_dict[CT].keys())
gv, gn = mb.global_delta[CT]["single"]
mb.global_delta[CT]["single"] = (torch.zeros_like(gv), gn)
res = mb.apply_baseline(dm.test_data)

gm.compute_mean_control(dm.adata, CT)
batch_ctrl = gm.CELL_TYPE_MEAN_CONTROL[CT][1]

pert_cat, batches = res["pert_cat"], res["experimental_batch"].astype(str)
rows = []
for k in sorted(set(pert_cat)):
    genes = [g for g in k.split("+") if g != "ctrl"]
    if any((dm.pert2id[g],) in local for g in genes):
        continue  # not fully substituted
    sel = pert_cat == k
    ctrl = batch_ctrl.loc[batches[sel], :].to_numpy()
    pred, truth = res["pred"][sel], res["truth"][sel]
    rows.append({"condition": k, "n_cells": int(sel.sum()),
                 "max_abs_pred_minus_metric_control": float(np.abs(pred - ctrl).max()),
                 "l2_pred_delta": float(np.linalg.norm((pred - ctrl).mean(0))),
                 "l2_truth_delta": float(np.linalg.norm((truth - ctrl).mean(0)))})
t = pd.DataFrame(rows)
t.to_csv(a.out, sep="\t", index=False)
print(json.dumps({"n_fully_substituted_conditions": len(t),
                  "max_abs_pred_minus_metric_control": float(t.max_abs_pred_minus_metric_control.max()),
                  "max_l2_pred_delta": float(t.l2_pred_delta.max()),
                  "median_l2_truth_delta": float(t.l2_truth_delta.median())}, indent=1))
