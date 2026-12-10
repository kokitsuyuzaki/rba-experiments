"""Metric Audit (secondary): W2 (paper definition, n=100) of reference 'predictions' built from the TRUE test cells
(oracle references, not models): (a) 100 copies of the true mean, (b) 100 other true cells (disjoint sample),
(c) 100 control cells + true mean shift. Shows how W2 at n=100 in 5,044 dims rewards under-dispersed predictions.
Split seed 0, combo_seen2 test conditions."""
import json, numpy as np, anndata as ad, ot, pandas as pd
a = ad.read_h5ad("/data/rba/raw/sclambda/drive/adata_norman_preprocessed.h5ad")
X = np.asarray(a.X); cond = a.obs["condition"].astype(str).values
sp = json.load(open("/data/rba/processed/12_scLAMBDA/splits/split_seed0.json"))
ctrl = np.where(cond == "ctrl")[0]; cm = X[ctrl].mean(0)
rng = np.random.default_rng(0)
def w2(x, y): return float(np.sqrt(ot.emd2(np.full(len(x), 1/len(x)), np.full(len(y), 1/len(y)), ot.dist(x.astype(float), y.astype(float)), numItermax=10**6)))
rows = []
for c in sp["test_subgroup"]["combo_seen2"]:
    idx = rng.permutation(np.where(cond == c)[0]); t = X[idx[:100]]; o = X[idx[100:200]]; mu = X[idx].mean(0)
    rows.append({"condition": c, "n_cells": len(idx), "mean_point_mass": w2(np.tile(mu, (100, 1)), t),
                 "other_true_cells": w2(o, t) if len(o) == 100 else np.nan,
                 "ctrl_plus_true_shift": w2(X[rng.choice(ctrl, 100, replace=False)] + (mu - cm), t)})
df = pd.DataFrame(rows); df.to_csv("/home/ubuntu/rba-experiments/results/12_scLAMBDA/w2_reference_check.tsv", sep="\t", index=False)
print(df.describe().round(3))
