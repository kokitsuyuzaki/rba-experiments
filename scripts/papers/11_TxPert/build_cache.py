"""11 TxPert: build TxPert-format caches (de_adata_test.h5ad + splits/*.pkl) from GEARS-Norman.
Follows data/onboard_dataset.ipynb obs schema: condition, batch, control, cell_line, condition_name.
- Expression: GEARS X as is (log-normalised by GEARS; TxPert's Norman preprocessing is not published -> 未確認).
  No filter_cells_by_pert_effect (onboarding example for CRISPRi; Norman is CRISPRa; not stated for Norman).
- Conditions: GEARS GO-filtered set (same 7 conditions removed as cell-gears 0.1.2; these 3 genes are also absent
  from TxPert data/gears_gene_set.csv so TxPert would drop them anyway).
- cell_line = 'K562' (needed to pass TxPert's PUBLIC_CELL_TYPES check; GEARS h5ad labels it 'A549').
- batch: variant 'gem' = 10x GEM group from the barcode suffix (-1..-8); variant 'nobatch' = single batch.
- splits: GEARS set2conditions / subgroup dicts (cell-gears 0.1.2 simulation split, seed s) copied unchanged.
Usage: python -I build_cache.py --gears /data/rba/processed/11_TxPert/gears_data --cache /data/rba/processed/11_TxPert/txpert_cache
"""
import argparse, os, pickle, shutil
from pathlib import Path
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument("--gears", required=True); ap.add_argument("--cache", required=True)
ap.add_argument("--seeds", default="1,2,3,4,5"); a = ap.parse_args()
src = Path(a.gears) / "norman"
g = ad.read_h5ad(src / "perturb_processed.h5ad")
allowed = set()
s1 = pickle.load(open(src / "splits" / "norman_simulation_1_0.75.pkl", "rb"))
for v in s1.values(): allowed |= set(v)
keep = g.obs["condition"].isin(allowed).values
g = g[keep].copy()
print("cells kept", g.n_obs, "conditions", g.obs.condition.nunique())
X = sp.csr_matrix(g.X, dtype=np.float32)
var = pd.DataFrame(index=pd.Index(g.var["gene_name"].astype(str).values, name="gene_name"))
var["gene_id"] = g.var.index.values
assert var.index.is_unique
for variant in ["gem", "nobatch"]:
    obs = pd.DataFrame(index=g.obs_names.copy())
    obs["condition"] = g.obs["condition"].astype(str).values
    obs["control"] = (obs["condition"] == "ctrl").astype(int)
    obs["cell_line"] = "K562"
    obs["batch"] = [s.split("-")[-1] for s in obs.index] if variant == "gem" else "1"
    obs["condition_name"] = ["K562_" + c + "_1+1" for c in obs["condition"]]
    base = Path(a.cache) / f"_base_{variant}"; base.mkdir(parents=True, exist_ok=True)
    f = base / "de_adata_test.h5ad"
    ad.AnnData(X=X, obs=obs, var=var).write_h5ad(f)
    for s in [int(x) for x in a.seeds.split(",")]:
        d = Path(a.cache) / f"norman_{variant}_s{s}"; (d / "splits").mkdir(parents=True, exist_ok=True)
        if not (d / "de_adata_test.h5ad").exists(): os.symlink(f, d / "de_adata_test.h5ad")
        shutil.copy(src / "splits" / f"norman_simulation_{s}_0.75.pkl", d / "splits" / "train_test_split.pkl")
        shutil.copy(src / "splits" / f"norman_simulation_{s}_0.75_subgroup.pkl", d / "splits" / "subgroup.pkl")
    print(variant, obs["batch"].value_counts().to_dict())
