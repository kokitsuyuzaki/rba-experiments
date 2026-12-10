"""16 SC-MAMBA2: regenerate the GEARS simulation split (seed 1) with cell-gears 0.0.2 (no GO filter), as used by
reproduce/Fig4_PerturbPred.py L135-139 (`PertData("./data"); load(data_name="norman"); prepare_split("simulation", seed=1)`).

Data dir: /data/rba/processed/16_SC-MAMBA2/data/norman/ with symlinks to the shared raw (read-only).
Only the split is created here (PertData.load's cell_graphs.pkl is not needed for the split; the same
attributes that load() sets for the split are set identically). Usage: python make_split.py
"""
import hashlib, json, os, pickle, sys
import numpy as np, pandas as pd, scanpy as sc
import gears
from gears import PertData

RAW = "/data/rba/raw/gears/norman"
DATA = "/data/rba/processed/16_SC-MAMBA2/data"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/ubuntu/rba-experiments/results/16_SC-MAMBA2/split"
os.makedirs(os.path.join(DATA, "norman"), exist_ok=True)
os.makedirs(OUT, exist_ok=True)
for f in ("perturb_processed.h5ad", "go.csv"):
    dst = os.path.join(DATA, "norman", f)
    if not os.path.exists(dst):
        os.symlink(os.path.join(RAW, f), dst)

h5 = os.path.join(DATA, "norman", "perturb_processed.h5ad")
md5 = hashlib.md5(open(h5, "rb").read()).hexdigest()

pd_ = PertData(DATA)
# same as PertData.load(data_name="norman") minus the pyg cell-graph creation (cell-gears 0.0.2 pertdata.py L27-68)
pd_.dataset_name = "norman"; pd_.dataset_path = os.path.join(DATA, "norman")
pd_.adata = sc.read_h5ad(h5)
pd_.prepare_split(split="simulation", seed=1)  # defaults train_gene_set_size=0.75, combo_seen2_train_frac=0.75
s2c, sub = pd_.set2conditions, pd_.subgroup
adata = pd_.adata

rows = []
for k, conds in s2c.items():
    for c in conds:
        rows.append({"set": k, "condition": c, "n_cells": int((adata.obs.condition == c).sum())})
sets = pd.DataFrame(rows)
sg = []
for k, conds in sub["test_subgroup"].items():
    for c in conds:
        sg.append({"subgroup": k, "condition": c})
sg = pd.DataFrame(sg)
sets.to_csv(os.path.join(OUT, "split_sets.tsv"), sep="\t", index=False)
sg.to_csv(os.path.join(OUT, "test_subgroups.tsv"), sep="\t", index=False)
summ = {}
for k in ("train", "val", "test"):
    d = sets[sets.set == k]
    summ[k] = {"n_conditions": len(d), "n_ctrl": int((d.condition == "ctrl").sum()),
               "n_single_labels": int(d.condition.str.contains("ctrl").sum() - (d.condition == "ctrl").sum()),
               "n_combo": int((~d.condition.str.contains("ctrl")).sum()), "n_cells": int(d.n_cells.sum())}
meta = {"cell_gears_version": __import__("gears.version").version.__version__, "gears_file": gears.__file__, "h5ad_md5": md5,
        "n_cells": int(adata.n_obs), "n_genes": int(adata.n_vars), "n_conditions": int(adata.obs.condition.nunique()),
        "split": "simulation", "seed": 1, "train_gene_set_size": 0.75, "combo_seen2_train_frac": 0.75,
        "split_file": os.path.join(DATA, "norman", "splits", "norman_simulation_1_0.75.pkl"),
        "split_file_md5": hashlib.md5(open(os.path.join(DATA, "norman", "splits", "norman_simulation_1_0.75.pkl"), "rb").read()).hexdigest(),
        "subgroup_counts": {k: len(v) for k, v in sub["test_subgroup"].items()},
        "val_subgroup_counts": {k: len(v) for k, v in sub.get("val_subgroup", {}).items()},
        "sets": summ, "X_max": float(adata.X.max()), "X_dtype": str(adata.X.dtype)}
json.dump(meta, open(os.path.join(OUT, "split_meta.json"), "w"), indent=1)
print(json.dumps(meta, indent=1))
