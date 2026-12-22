"""Phase 4A (Metric Audit) export for 10 PertAdapt.

Writes results/phase4/metric_audit/preds/10_PertAdapt.npz (+ .json) in the ORIGINAL expression space
(scFoundation-preprocessed Norman, 19,264 genes, log1p of normalize_total).

scFoundation+PertAdapt was never trained (user decision 2026-12-12), so there is NO pred__PertAdapt key.
Available: No-Change (original comparison method = the paired control cells the model receives) and the two
RBA additive models, reconstructed exactly as in Phase 3 (scripts/papers/10_PertAdapt/eval_additive.py).

Env: /data/conda/envs/rba-additive/bin/python   CPU only.
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import anndata as ad

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra  # noqa: E402

DATA = Path("/data/rba/processed/10_PertAdapt/data/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount")
PAIRED = "/data/rba/cache/10_PertAdapt/paired_ctrl_means.pkl"
G2G = "/data/rba/processed/10_PertAdapt/data/gene2go.pkl"
OUT = REPO / "results/phase4/metric_audit/preds"
SEED = 1
OUT.mkdir(parents=True, exist_ok=True)

stem = "gse133344_k562gi_oe_pert227_84986_19264_withtotalcount"
split = pickle.load(open(DATA / f"splits/{stem}_simulation_{SEED}_0.75.pkl", "rb"))
subgroup = pickle.load(open(DATA / f"splits/{stem}_simulation_{SEED}_0.75_subgroup.pkl", "rb"))
a = ad.read_h5ad(DATA / "perturb_processed.h5ad")

# official GO filter (gears/pertdata.py load): drop conditions with genes absent from gene2go
g2g = pickle.load(open(G2G, "rb"))
pert_names = set(np.unique(list(g2g.keys())))


def keep_cond(c):
    return all(g in pert_names for g in str(c).split("+") if g != "ctrl")


keep = np.array([keep_cond(c) for c in a.obs["condition"].astype(str)])
a = a[keep].copy()
genes = np.array(a.var_names, dtype=object)
cond = a.obs["condition"].astype(str).to_numpy()
test = list(split["test"])
train = list(split["train"])
val = list(split["val"])
sg = {p: k for k, v in subgroup["test_subgroup"].items() for p in v}

pc = pickle.load(open(PAIRED, "rb"))
test = [p for p in test if p in pc]
C = len(test)

y_true = np.stack([pc[p]["y_mean"] for p in test]).astype(np.float64)
base = np.stack([pc[p]["x_mean"] for p in test]).astype(np.float64)
n_cells = np.array([pc[p]["n"] for p in test], dtype=np.int64)
de20 = np.stack([np.asarray(pc[p]["de_idx"], dtype=np.int64) for p in test])

# ---- training-scope pseudobulk (set mode: PertAdapt's input is a gene set) ----
m = np.isin(cond, train)
tm = ra.pseudobulk(a.X[m], cond[m], genes=list(genes), mode="set")
ra.assert_disjoint(tm.index, test, allow_control=False)
ctrl_train = tm.loc[[()]].iloc[0].to_numpy(dtype=np.float64)
ms = ra.fit_additive_single(tm)
mr = ra.fit_additive_regression(tm, seed=0)
P_s, ok_s = ra.predict_additive_single(ms, test)
P_r, ok_r = ra.predict_additive_regression(mr, test)

pred = {"NoChange": base}
for nm, P in (("AdditiveSingle", P_s), ("AdditiveRegression", P_r)):
    pred[nm] = base + (P.to_numpy(dtype=np.float64) - ctrl_train)

# ---- check vs Phase 3 (official compute_metrics output) ---------------------------------
ph3 = pd.read_csv(REPO / f"results/10_PertAdapt/seed{SEED}/per_condition_metrics.tsv", sep="\t")
checks = {}
for nm, meth, scope in (("AdditiveSingle", "Additive-Single", "train"),
                        ("AdditiveRegression", "Additive-Regression", "train"),
                        ("NoChange", "No-Change", "none")):
    ref = ph3[(ph3["method"] == meth) & (ph3["scope"] == scope)].set_index("pert")
    dm, dp = [], []
    for i, p in enumerate(test):
        if p not in ref.index or not np.isfinite(pred[nm][i]).all():
            continue
        d = de20[i]
        dm.append(abs(float(np.mean((pred[nm][i][d] - y_true[i][d]) ** 2)) - float(ref.loc[p, "mse_de"])))
        pcc = float(np.corrcoef(pred[nm][i][d], y_true[i][d])[0, 1])
        pcc = 0.0 if not np.isfinite(pcc) else pcc
        dp.append(abs(pcc - float(ref.loc[p, "pearson_de"])))
    checks[nm] = {"n_compared": len(dm), "max_abs_diff_mse_de": max(dm) if dm else None,
                  "max_abs_diff_pearson_de": max(dp) if dp else None}
print(json.dumps(checks, indent=1))

np.savez_compressed(
    OUT / "10_PertAdapt.npz",
    genes=genes.astype(str),
    conditions=np.array(test, dtype=str),
    subgroup=np.array([sg[p] for p in test], dtype=str),
    y_true=y_true.astype(np.float32),
    ctrl_train=ctrl_train.astype(np.float32),
    ctrl_eval=ctrl_train.astype(np.float32),
    pred__NoChange=pred["NoChange"].astype(np.float32),
    pred__AdditiveSingle=pred["AdditiveSingle"].astype(np.float32),
    pred__AdditiveRegression=pred["AdditiveRegression"].astype(np.float32),
    applicable_single=ok_s.to_numpy().astype(bool),
    applicable_regression=ok_r.to_numpy().astype(bool),
    n_cells=n_cells,
    de20_idx=de20,
    train_means=tm.to_numpy().astype(np.float32),
    train_conditions=np.array(["+".join(k) if k else "ctrl" for k in tm.index], dtype=str),
)

meta = {
    "paper_id": "10", "method": "PertAdapt",
    "dataset": "Norman2019 (scFoundation preprocessing, 84,986 cells x 19,264 genes, 227 conditions; after the "
               "official GO filter 225 conditions / 84,143 cells; h5ad md5 c41783c1...)",
    "expression_space": "scanpy normalize_total (median total count) + log1p, used as given",
    "split": "official gears/data_utils.py DataSplitter simulation split, seed 1, train_gene_set_size=0.75",
    "seed_used": "1",
    "n_test_conditions": C,
    "primary_metric": "MSE (top-20 DE, condition pseudobulk, absolute expression) - Table 1",
    "primary_metric_direction": "lower_is_better",
    "secondary_metric": "Pearson (top-20 DE, absolute expression, NaN->0) - Table 1",
    "proposed_method_prediction": "NOT AVAILABLE - scFoundation+PertAdapt was never trained (user decision "
                                  "2026-12-12; 97 GPU h / seed, 485 GPU h for 5 seeds). No pred__PertAdapt key. "
                                  "AIDO.Cell+PertAdapt, Linear, GEARS, scGPT, GeneCompass and the native FMs were "
                                  "also not run (reported values only).",
    "pred_sources": {
        "NoChange": "/data/rba/cache/10_PertAdapt/paired_ctrl_means.pkl x_mean = mean of the control cells paired "
                    "in the official data_pyg/cell_graphs.pkl (= the paper's No-Change baseline, §2.4.2)",
        "AdditiveSingle": "recomputed with scripts/rba_additive.py (mode=set, train scope) as in Phase 3: "
                          "paired control mean + (additive pseudobulk - ctrl_train)",
        "AdditiveRegression": "same; lambda from train-internal CV = 0.1, rank 68/68",
    },
    "y_true_note": "y_mean of the same cell_graphs.pkl entries, i.e. the mean over the condition's cells that the "
                   "official evaluation sees (identical to the plain condition mean).",
    "ctrl_definitions": {
        "ctrl_train": "mean of all 'ctrl' cells in the train scope (control is a train condition)",
        "ctrl_eval": "the official compute_metrics (gears/inference.py L63-118) uses NO control at all - the "
                     "metrics are on absolute expression. ctrl_eval is set equal to ctrl_train only so the key "
                     "exists; it is not used by the original metric.",
    },
    "de20_idx_source": "cell_graphs.pkl de_idx = adata.uns['rank_genes_groups_cov_all'][condition_name][:20] "
                       "(scanpy rank_genes_groups t-test over ALL data, test conditions included)",
    "additive_recompute_check": checks,
    "additive_recompute_check_note": "max |diff| vs results/10_PertAdapt/seed1/per_condition_metrics.tsv "
                                     "(official compute_metrics, mse_de / pearson_de).",
    "deviations": [
        "pred__AdditiveSingle/Regression keep the Phase 3 construction (paired control cells + shift); subtract "
        "pred__NoChange to obtain the pure additive shift.",
        "Control-cell pairing in cell_graphs.pkl is unseeded in the original code, so it differs from the authors'.",
        "5-split seeds assumed to be 1-5 (not stated by the paper); seed 1 exported.",
    ],
    "unconfirmed": [
        "The seeds of the paper's five splits.",
        "Whether Table 1 was produced with lr 0.01 (shell script) or 1e-3 (paper text).",
        "How the paper's Linear Model handles double perturbations.",
    ],
}
json.dump(meta, open(OUT / "10_PertAdapt.json", "w"), indent=1)
print("written", (OUT / "10_PertAdapt.npz").stat().st_size)
