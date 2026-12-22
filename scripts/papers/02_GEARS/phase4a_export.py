"""Phase 4A — export 02 GEARS (Norman, simulation split seed 1) condition means to the common npz format.

Reads only Phase 2/3 outputs:
  /data/rba/runs/02_GEARS/{gears_seed1,no_perturb_seed1}/test_means.npz   (GEARS 0.1.1 predictions)
  /data/rba/processed/02_GEARS/data/norman/{perturb_processed.h5ad,splits/*.pkl}
  results/02_GEARS/additive/seed1_train_*.tsv                            (Phase 3 additive metrics, for the check)
Additive-Single / Additive-Regression are recomputed with scripts/rba_additive.py using exactly the
Phase 3 primary setting (train conditions only, mode="set") and checked against the Phase 3 metrics.

Usage: python phase4a_export.py OUT_NPZ OUT_JSON [seed]
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "scripts/papers/02_GEARS"))
import rba_additive as ra  # noqa: E402
import gears_eval as ge  # noqa: E402

OUT_NPZ, OUT_JSON = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
DATA = "/data/rba/processed/02_GEARS/data/norman"

g = np.load(f"/data/rba/runs/02_GEARS/gears_seed{SEED}/test_means.npz", allow_pickle=True)
nop = np.load(f"/data/rba/runs/02_GEARS/no_perturb_seed{SEED}/test_means.npz", allow_pickle=True)
conditions = np.asarray(g["perts"], dtype=str)
genes = np.asarray(g["genes"], dtype=str)
assert list(np.asarray(nop["perts"], dtype=str)) == list(conditions)

adata = sc.read_h5ad(f"{DATA}/perturb_processed.h5ad")
split = pickle.load(open(f"{DATA}/splits/norman_simulation_{SEED}_0.75.pkl", "rb"))
subg = pickle.load(open(f"{DATA}/splits/norman_simulation_{SEED}_0.75_subgroup.pkl", "rb"))
sub = {p: k for k, v in subg["test_subgroup"].items() for p in v}
keep = set(split["train"]) | set(split["val"]) | set(split["test"])
ad = adata[adata.obs.condition.isin(keep)]
assert ad.n_obs == 89357, ad.n_obs
assert list(np.asarray(ad.var["gene_name"].values, dtype=str)) == list(genes)
ctx = ge.eval_context(ad)
cond = ad.obs.condition.to_numpy()

# truth means over all cells of each test condition (identical to the GEARS run output)
truth = ge.truth_means(ad, list(conditions))
y_true = truth.loc[list(conditions)].to_numpy(np.float32)
assert np.abs(y_true - np.asarray(g["truth_mean"])).max() < 1e-5

# control: the GEARS 'ctrl' condition is always in the train split -> train scope == evaluation control
assert "ctrl" in set(split["train"])
ctrl = ctx["ctrl"].astype(np.float32)

# train-scope condition means (primary Phase 3 information scope) and the additive models
m = np.isin(cond, list(split["train"]))
means = ra.pseudobulk(ad.X[m], cond[m], genes=genes, mode="set")
ra.assert_disjoint(means.index, [ra.canonical_condition(c) for c in conditions])
ms = ra.fit_additive_single(means)
mr = ra.fit_additive_regression(means)
pred_s, ok_s = ra.predict_additive_single(ms, list(conditions))
pred_r, ok_r = ra.predict_additive_regression(mr, list(conditions))

# check against the Phase 3 metrics file
ph3 = pd.read_csv(REPO / f"results/02_GEARS/additive/seed{SEED}_train_metrics.tsv", sep="\t")
checks = {}
for name, pred in [("Additive-Single", pred_s), ("Additive-Regression", pred_r)]:
    p = pred.copy()
    p.index = list(conditions)
    ev = ge.evaluate_means(p, truth, ctx, sub)
    ref = ph3[ph3.method == name].set_index("condition")
    com = ev.set_index("condition")
    assert set(com.index) == set(ref.index), (name, len(com), len(ref))
    cols = [c for c in com.columns if c not in ("subgroup",)]
    d = (com[cols] - ref.loc[com.index, cols]).abs().max().max()
    checks[name] = {"n_conditions": int(len(com)), "max_abs_diff_all_metrics": float(d)}

# Top-20 DE genes actually used by Fig. 2f (non-dropout list, computed by the GEARS authors on the full data)
gid2idx, de_nd, p2f = ctx["gid2idx"], ctx["de_nd"], ctx["pert2full"]
de20 = np.full((len(conditions), 20), -1, dtype=np.int64)
for i, c in enumerate(conditions):
    idx = [gid2idx[x] for x in de_nd[p2f[c]]]
    de20[i, :len(idx)] = idx[:20]

tr_labels = ["ctrl" if k == () else ("+".join(k) if len(k) > 1 else k[0] + "+ctrl") for k in means.index]
out = {
    "genes": genes, "conditions": conditions,
    "subgroup": np.array([sub.get(c, "n/a") for c in conditions]),
    "y_true": y_true,
    "ctrl_train": ctrl, "ctrl_eval": ctrl,
    "pred__GEARS": np.asarray(g["pred_mean"], dtype=np.float32),
    "pred__NoPerturb": np.asarray(nop["pred_mean"], dtype=np.float32),
    "pred__AdditiveSingle": pred_s.to_numpy(np.float32),
    "pred__AdditiveRegression": pred_r.to_numpy(np.float32),
    "applicable_single": ok_s.to_numpy(bool), "applicable_regression": ok_r.to_numpy(bool),
    "n_cells": np.asarray(g["n_cells"], dtype=np.int64),
    "de20_idx": de20,
    "train_means": means.to_numpy(np.float32), "train_conditions": np.array(tr_labels),
}
np.savez_compressed(OUT_NPZ, **out)

app = pd.read_csv(REPO / f"results/02_GEARS/additive/seed{SEED}_train_applicability.tsv", sep="\t")
app = app.set_index("gears_condition").loc[list(conditions)]
assert (app["additive_single_applicable"].to_numpy(bool) == out["applicable_single"]).all()
assert (app["additive_regression_estimable"].to_numpy(bool) == out["applicable_regression"]).all()

json.dump({
    "paper_id": "02", "method": "GEARS",
    "dataset": "Norman2019, GEARS preprocessing (perturb_processed.h5ad, 5,045 genes, GO-filtered to 277 conditions / 89,357 cells)",
    "expression_space": "log-normalised values distributed by the GEARS authors (not re-normalised; max 8.90). Target sum unconfirmed.",
    "split": "GEARS simulation split, seed 1 (cell-gears 0.1.1, train_gene_set_size=0.75, combo_seen2_train_frac=0.75)",
    "seed_used": str(SEED),
    "n_test_conditions": int(len(conditions)),
    "primary_metric": "mse_top20_de_non_dropout normalised by No-Perturb (Fig. 2f)",
    "primary_metric_direction": "lower_is_better",
    "pred_sources": {
        "GEARS": f"/data/rba/runs/02_GEARS/gears_seed{SEED}/test_means.npz (pred_mean)",
        "NoPerturb": f"/data/rba/runs/02_GEARS/no_perturb_seed{SEED}/test_means.npz (pred_mean)",
        "AdditiveSingle": "recomputed with scripts/rba_additive.py (train scope, mode='set')",
        "AdditiveRegression": f"recomputed with scripts/rba_additive.py (train scope, mode='set', lambda={mr['lambda']})"},
    "additive_recompute_check": checks,
    "ctrl_note": "ctrl_train == ctrl_eval: the 'ctrl' condition is assigned to the train split, and GEARS's metrics use the mean of all control cells of the GO-filtered AnnData (gears/inference.py deeper_analysis / non_dropout_analysis).",
    "de20_note": "de20_idx = adata.uns['top_non_dropout_de_20'] (the Fig. 2f evaluation genes), mapped to positions in `genes`. Computed by the GEARS authors on the full data set (test included) and used only to select evaluation genes, identically for every method. The other GEARS metric mse_de uses adata.uns['rank_genes_groups_cov_all'][:20] instead (no dropout filter) - not exported here.",
    "deviations": [
        "Only seed 1 of the 5 simulation splits is exported (Phase 3 used seeds 1-5; the main analysis averages over them).",
        "train_means is the primary (train-only) information scope; the Phase 3 sensitivity scope train+val is not exported."],
    "unconfirmed": [
        "Which code version produced the published Fig. 2f (private wandb runs) - see docs/audits/02_GEARS.md section 2.",
        "Normalisation target sum of the distributed expression matrix."],
}, open(OUT_JSON, "w"), indent=1)
print(json.dumps(checks, indent=1))
