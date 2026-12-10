"""03 AttentionPert: regenerate the simulation split with the OFFICIAL attnpert DataSplitter
(attnpert/data_utils.py, repo commit 8746d1a) exactly as PertData.prepare_split(split='simulation', seed=s)
calls it (train_gene_set_size=0.75, combo_seen2_train_frac=0.75), WITHOUT building cell_graphs.pkl.
AttentionPert's PertData.load() applies no GO filter (exclude_pert=set()), so all 91,205 cells are used.
Writes set2conditions + subgroup pickles (same format/names as prepare_split) and a summary TSV.
Usage: python -I make_split.py --repo <AttentionPert dir> --h5ad <perturb_processed.h5ad> --out <dir> [--seeds 1,2,3,4,5]
"""
import argparse, hashlib, json, os, pickle, sys
import numpy as np, pandas as pd, scanpy as sc

ap = argparse.ArgumentParser()
ap.add_argument("--repo", required=True); ap.add_argument("--h5ad", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--seeds", default="1,2,3,4,5")
a = ap.parse_args()
sys.path.insert(0, a.repo)
from attnpert.data_utils import DataSplitter  # official code

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

os.makedirs(a.out, exist_ok=True)
adata0 = sc.read_h5ad(a.h5ad)
rows = []
for s in [int(x) for x in a.seeds.split(",")]:
    adata = adata0.copy()
    DS = DataSplitter(adata, split_type="simulation")
    adata, subgroup = DS.split_data(train_gene_set_size=0.75, combo_seen2_train_frac=0.75, seed=s,
                                    test_perts=None, only_test_set_perts=False)
    set2conditions = dict(adata.obs.groupby("split").agg({"condition": lambda x: x}).condition)
    set2conditions = {i: j.unique().tolist() for i, j in set2conditions.items()}
    base = os.path.join(a.out, f"norman_simulation_{s}_0.75")
    pickle.dump(set2conditions, open(base + ".pkl", "wb"))
    pickle.dump(subgroup, open(base + "_subgroup.pkl", "wb"))
    r = {"seed": s}
    for k in ("train", "val", "test"):
        cs = set2conditions[k]
        r[f"{k}_conditions"] = len(cs)
        r[f"{k}_single"] = sum(1 for c in cs if c != "ctrl" and "ctrl" in c.split("+"))
        r[f"{k}_combo"] = sum(1 for c in cs if "ctrl" not in c.split("+"))
        r[f"{k}_cells"] = int((adata.obs.split == k).sum())
    for k, v in subgroup["test_subgroup"].items(): r[f"test_{k}"] = len(v)
    for k, v in subgroup["val_subgroup"].items(): r[f"val_{k}"] = len(v)
    genes = set(g for c in adata.obs.condition.unique() for g in c.split("+") if g != "ctrl")
    trval = set(g for c in set2conditions["train"] + set2conditions["val"] for g in c.split("+") if g != "ctrl")
    r["n_pert_genes"] = len(genes); r["n_trainval_genes"] = len(trval)
    rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(os.path.join(a.out, "split_summary.tsv"), sep="\t", index=False)
meta = {"h5ad": a.h5ad, "h5ad_md5": md5(a.h5ad), "n_cells": int(adata0.n_obs), "n_genes": int(adata0.n_vars),
        "code": "attnpert/data_utils.py DataSplitter (AttentionPert commit 8746d1a)", "numpy": np.__version__,
        "python": sys.version.split()[0], "params": {"split": "simulation", "train_gene_set_size": 0.75,
        "combo_seen2_train_frac": 0.75, "val": "get_simulation_split(train, 0.9, 0.9, seed)"}}
json.dump(meta, open(os.path.join(a.out, "split_meta.json"), "w"), indent=1)
print(df.T.to_string())
