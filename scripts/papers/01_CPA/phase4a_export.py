"""Phase 4A — export CPA condition-mean predictions (Fig. 5D OOD combos, splits 2-14) to npz.

CPU only. Reproduces cpa-reproducibility Fig4d.ipynb cell 14 / fbCPA cpa/api.py evaluate_r2:
  genes_control = datasets['test'].subset_condition(control=True).genes
  mean_predict, _, _ = api.predict(genes_control, cov={'cell_type': ['A549']}, pert=[P], dose=['1+1'],
                                   return_anndata=False, sample=False)
  yp_m = mean_predict.mean(0)        <- the per-condition pseudobulk prediction exported here
  yt_m = ood cells of that condition, mean over cells
r2_score(yt_m, yp_m) is recomputed here and compared with /data/rba/runs/01_CPA/eval/cpa_eval.tsv (Phase 2).
Nothing in Phase 2/3 is overwritten; output goes to the directory given on the command line.

Usage: python phase4a_export.py OUT_DIR [splits, default 2-14]
"""
import json
import sys
import time

import numpy as np
import pandas as pd
import scanpy as sc
import scipy.sparse as sp
import torch
from sklearn.metrics import r2_score

import cpa

torch.set_num_threads(4)

OUT = sys.argv[1].rstrip("/")
a, b = (sys.argv[2] if len(sys.argv) > 2 else "2-14").split("-")
SPLITS = list(range(int(a), int(b) + 1))
MODEL_DIR = "/data/rba/models/01_CPA/main"

adata = sc.read("/data/rba/processed/01_CPA/Norman2019_prep_new.h5ad")
X = adata.X.tocsr() if sp.issparse(adata.X) else sp.csr_matrix(adata.X)
cond = adata.obs["condition"].astype(str).values
var = np.asarray(adata.var_names, dtype=str)
degs = adata.uns["rank_genes_groups_cov"]

rows = []
for split in SPLITS:
    t0 = time.time()
    s = adata.obs[f"split{split}"].values
    ood = s == "ood"
    ood_conds = list(pd.unique(cond[ood]))
    api = cpa.api.API(adata, pretrained=f"{MODEL_DIR}/model_split{split}.pt", device="cpu")
    genes_control = api.datasets["test"].subset_condition(control=True).genes
    for c in ood_conds:
        pert_category = f"A549_{c}_1+1"
        mean_predict, _, _ = api.predict(genes_control, cov={"cell_type": ["A549"]}, pert=[c],
                                         dose=["1+1"], return_anndata=False, sample=False)
        yp_m = np.asarray(mean_predict).mean(0)
        m = ood & (cond == c)
        yt_m = np.asarray(X[m].mean(0)).ravel()
        de_idx = np.where(np.isin(var, np.array(degs[pert_category])))[0]
        rows.append({"split": split, "condition": c, "n_cells": int(m.sum()),
                     "pred": yp_m.astype(np.float32), "truth": yt_m.astype(np.float32),
                     "de_idx": de_idx.astype(np.int64),
                     "R2_mean": r2_score(yt_m, yp_m), "R2_mean_DE": r2_score(yt_m[de_idx], yp_m[de_idx])})
    del api
    print(f"split{split} {len(ood_conds)} conds {time.time()-t0:.0f}s", flush=True)

df = pd.DataFrame([{k: v for k, v in r.items() if k not in ("pred", "truth", "de_idx")} for r in rows])
np.savez_compressed(f"{OUT}/cpa_pred_means.npz",
                    conditions=np.array([r["condition"] for r in rows]),
                    split=np.array([r["split"] for r in rows]),
                    n_cells=np.array([r["n_cells"] for r in rows]),
                    pred=np.stack([r["pred"] for r in rows]),
                    truth=np.stack([r["truth"] for r in rows]),
                    de_idx=np.stack([r["de_idx"] for r in rows]),
                    genes=var)
df.to_csv(f"{OUT}/cpa_pred_means_r2.tsv", sep="\t", index=False)
print(json.dumps({"n_conditions": len(rows), "splits": SPLITS}))
