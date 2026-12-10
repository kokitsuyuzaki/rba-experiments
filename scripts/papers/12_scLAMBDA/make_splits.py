"""Regenerate scLAMBDA simulation splits with the ORIGINAL code (sclambda.utils.data_split @ 1916031).
Only the 'condition' column is used; data_split is called exactly as in demos/Norman_tutorial.ipynb cell 4.
Output: /data/rba/processed/12_scLAMBDA/splits/split_seed{s}.json
"""
import sys, json, hashlib, subprocess
import numpy as np, pandas as pd, anndata as ad
REPO_CODE = "/data/rba/raw/sclambda/repo"
sys.path.insert(0, REPO_CODE)
import sclambda  # noqa
H5AD = "/data/rba/raw/sclambda/drive/adata_norman_preprocessed.h5ad"
OUT = "/data/rba/processed/12_scLAMBDA/splits"
commit = subprocess.check_output(["git", "-C", REPO_CODE, "rev-parse", "HEAD"], text=True).strip()
a = ad.read_h5ad(H5AD, backed="r")
obs = a.obs[["condition"]].copy()
obs["condition"] = obs["condition"].astype(str)
seeds = [int(x) for x in sys.argv[1:]] or list(range(10))
for s in seeds:
    # data_split only touches adata.obs['condition'] -> pass a light AnnData with the same obs order
    light = ad.AnnData(obs=obs.copy())
    light.obs["condition"] = a.obs["condition"].values  # keep original dtype (categorical) as in tutorial
    light, split = sclambda.utils.data_split(light, seed=s)
    cond2set = light.obs.groupby("condition")["split"].first().to_dict()
    res = {"seed": s, "code_commit": commit, "h5ad_md5": "e4a5a42e443f0f3c61d78a16e17d18bb",
           "call": "sclambda.utils.data_split(adata, seed=s) defaults: simulation, train_gene_set_size=0.75, combo_seen2_train_frac=0.75; val = get_simulation_split(train, 0.9, 0.9)",
           "cond2set": {str(k): str(v) for k, v in cond2set.items()},
           "train": [str(x) for x in split["train"]],
           "test_subgroup": {k: [str(x) for x in v] for k, v in split["test_subgroup"].items()},
           "val_subgroup": {k: [str(x) for x in v] for k, v in split["val_subgroup"].items()},
           "n_cells": light.obs["split"].value_counts().to_dict()}
    json.dump(res, open(f"{OUT}/split_seed{s}.json", "w"), indent=1)
    print(s, {k: len(v) for k, v in res["test_subgroup"].items()}, {k: len(v) for k, v in res["val_subgroup"].items()}, res["n_cells"])
