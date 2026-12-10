"""Evaluate trained CPA split models on the OOD combos exactly as cpa-reproducibility Fig4d.ipynb cell 14
(cpa_api.evaluate_r2(datasets['ood'], test-split control cells, random-baseline cells)).
Usage: python eval_cpa.py MODEL_DIR OUT_TSV [splits e.g. 2-14] [device]"""
import sys, time
import numpy as np, pandas as pd, scanpy as sc, scipy.sparse as sp
import cpa
model_dir, out = sys.argv[1].rstrip("/"), sys.argv[2]
a, b = (sys.argv[3] if len(sys.argv) > 3 else "2-14").split("-")
device = sys.argv[4] if len(sys.argv) > 4 else "cuda"
adata = sc.read("/data/rba/processed/01_CPA/Norman2019_prep_new.h5ad")
dfs = []
for split in range(int(a), int(b) + 1):
    t0 = time.time()
    adata_random = sc.pp.subsample(adata[adata.obs[f'split{split}'] == 'train'], n_obs=1000, copy=True)
    cpa_api = cpa.api.API(adata, pretrained=f'{model_dir}/model_split{split}.pt', device=device)
    genes_control = cpa_api.datasets['test'].subset_condition(control=True).genes
    df = cpa_api.evaluate_r2(cpa_api.datasets['ood'], genes_control, adata_random.X.A)
    df['model_split'] = split
    df['n_epochs'] = len(cpa_api.model.history['epoch'])
    dfs.append(df)
    print(f"split{split} {time.time()-t0:.0f}s epochs={df['n_epochs'].iloc[0]}", flush=True)
pd.concat(dfs).to_csv(out, sep="\t", index=False)
