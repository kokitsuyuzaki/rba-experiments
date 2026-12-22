"""Phase 4A Metric Audit export for 15 scGenePT (read-only on Phase 2/3 outputs).

Writes results/phase4/metric_audit/preds/15_scGenePT.npz (+ .json).
Main analysis of Phase 2/3 = official train.py retraining, LAST-EPOCH evaluation path, 5 seeds
(42/23/89/30/12), split = cell-gears 0.0.2 simulation seed 1. Predictions are the per-condition
means already saved by scripts/papers/15_scGenePT/train_eval.py (rba_lastepoch_condmeans.npz).
Additive models are recomputed with scripts/rba_additive.py (train scope only, mode='set') and the
resulting GEARS metrics are checked against results/15_scGenePT/additive_*_train_percondition.tsv.

Usage: /data/conda/envs/rba-additive/bin/python -I phase4a_export.py
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc
import scipy.sparse as sp
from scipy.stats import pearsonr

sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
import rba_additive as ra  # noqa: E402

REPO = Path("/home/ubuntu/rba-experiments")
OUT = REPO / "results/phase4/metric_audit/preds"
DATA = Path("/data/rba/processed/15_scGenePT/data/norman")
RUNS = Path("/data/rba/runs/15_scGenePT/outputs/norman")
MODELS = {"scGPT": "scgpt", "scGenePT_GO-all": "scgenept_go_all_gpt_concat",
          "scGenePT_NCBI+UniProt": "scgenept_ncbi+uniprot_gpt"}
SEEDS = [42, 23, 89, 30, 12]          # 42 first = primary seed used for the plain pred__<model> key
OUT.mkdir(parents=True, exist_ok=True)

adata = sc.read_h5ad(DATA / "perturb_processed.h5ad")
X = adata.X.tocsr() if sp.issparse(adata.X) else sp.csr_matrix(adata.X)
genes = np.asarray(adata.var["gene_name"].values, dtype=str)
cond = adata.obs["condition"].astype(str).to_numpy()
s2c = pickle.load(open(DATA / "splits/norman_simulation_1_0.75.pkl", "rb"))
sub = pickle.load(open(DATA / "splits/norman_simulation_1_0.75_subgroup.pkl", "rb"))["test_subgroup"]
test_conds = list(s2c["test"])
cond2sg = {c: k for k, v in sub.items() for c in v}
assert set(cond2sg) == set(test_conds)
assert "ctrl" in set(s2c["train"]), "control must be inside the training scope"

# ---- reference condition order: the saved condmeans npz (np.unique of pert_cat) ----
ref = np.load(RUNS / "scgpt/seed_42/rba_lastepoch_condmeans.npz", allow_pickle=True)
conditions = [str(c) for c in ref["conditions"]]
assert sorted(conditions) == sorted(test_conds)
assert list(ref["genes"]) == list(genes)
C, G = len(conditions), len(genes)

# ---- truth / n_cells from the data (cross-checked against every saved run) ----
y_true = np.zeros((C, G), dtype=np.float64)
n_cells = np.zeros(C, dtype=np.int64)
for i, c in enumerate(conditions):
    idx = np.flatnonzero(cond == c)
    y_true[i] = np.asarray(X[idx].mean(axis=0)).ravel()
    n_cells[i] = len(idx)
ctrl = np.asarray(X[cond == "ctrl"].mean(axis=0)).ravel()   # == deeper_analysis' ctrl (all ctrl cells)

# ---- model predictions (last-epoch path) ----
preds, checks = {}, {}
for name, d in MODELS.items():
    for s in SEEDS:
        z = np.load(RUNS / d / f"seed_{s}/rba_lastepoch_condmeans.npz", allow_pickle=True)
        assert [str(c) for c in z["conditions"]] == conditions
        checks[f"{name}_seed{s}_truth_max_abs_diff_vs_data"] = float(np.abs(z["truth"] - y_true).max())
        assert (z["n_cells"] == n_cells).all()
        key = name if s == SEEDS[0] else f"{name}_seed{s}"
        preds[key] = z["pred"].astype(np.float32)
preds_alias = {name: f"{name} == {name}_seed42" for name in MODELS}

# ---- top-20 DE indices (precomputed rank_genes_groups_cov_all, as in deeper_analysis) ----
p2name = dict(adata.obs[["condition", "condition_name"]].values)
gid2idx = {g: i for i, g in enumerate(adata.var.index.values)}
de20 = np.full((C, 20), -1, dtype=np.int64)
for i, c in enumerate(conditions):
    de20[i] = [gid2idx[g] for g in adata.uns["rank_genes_groups_cov_all"][p2name[c]][:20]]

# ---- additive models (main analysis = train scope only, mode='set') ----
m = np.isin(cond, list(s2c["train"]))
tm = ra.pseudobulk(X[m], cond[m], genes=list(genes), mode="set")
ra.assert_disjoint(tm.index, conditions, mode="set")
ms = ra.fit_additive_single(tm)
mr = ra.fit_additive_regression(tm, seed=0)
ps, oks = ra.predict_additive_single(ms, conditions)
pr, okr = ra.predict_additive_regression(mr, conditions)
preds["AdditiveSingle"] = ps.to_numpy().astype(np.float32)
preds["AdditiveRegression"] = pr.to_numpy().astype(np.float32)
app_single, app_reg = oks.to_numpy(), okr.to_numpy()

# ---- check the recomputed additive predictions against the Phase 3 per-condition metrics ----
def gears_metrics(pred_row, i):
    d = de20[i]
    return {"mse": float(((pred_row - y_true[i]) ** 2).mean()),
            "mse_de": float(((pred_row[d] - y_true[i][d]) ** 2).mean()),
            "pearson_delta": float(pearsonr(pred_row - ctrl, y_true[i] - ctrl)[0]),
            "pearson_delta_de": float(pearsonr(pred_row[d] - ctrl[d], y_true[i][d] - ctrl[d])[0])}


chk = []
for nm, f, ok in (("AdditiveSingle", "additive_single_train_percondition.tsv", app_single),
                  ("AdditiveRegression", "additive_regression_train_percondition.tsv", app_reg)):
    ph3 = pd.read_csv(REPO / "results/15_scGenePT" / f, sep="\t").set_index("condition")
    for i, c in enumerate(conditions):
        if not ok[i]:
            continue
        got = gears_metrics(preds[nm][i].astype(np.float64), i)
        for k, v in got.items():
            chk.append({"method": nm, "condition": c, "metric": k, "recomputed": v, "phase3": float(ph3.loc[c, k])})
chk = pd.DataFrame(chk)
chk["abs_diff"] = (chk.recomputed - chk.phase3).abs()
check_summary = {"n_compared": int(len(chk)), "max_abs_diff": float(chk.abs_diff.max()),
                 "max_abs_diff_row": chk.loc[chk.abs_diff.idxmax()].to_dict()}

# ---- training-scope condition means ----
train_conditions = ["+".join(k) if k else "ctrl" for k in tm.index]
train_means = tm.to_numpy().astype(np.float32)

np.savez_compressed(
    OUT / "15_scGenePT.npz",
    genes=genes, conditions=np.asarray(conditions, dtype=str),
    subgroup=np.asarray([cond2sg[c] for c in conditions], dtype=str),
    y_true=y_true.astype(np.float32), ctrl_train=ctrl.astype(np.float32), ctrl_eval=ctrl.astype(np.float32),
    applicable_single=app_single, applicable_regression=app_reg, n_cells=n_cells, de20_idx=de20,
    train_means=train_means, train_conditions=np.asarray(train_conditions, dtype=str),
    **{f"pred__{k}": v for k, v in preds.items()})

info = {
    "paper_id": "15", "method": "scGenePT",
    "dataset": "Norman2019 (GEARS/cell-gears 0.0.2 preprocessing, 91,205 cells x 5,045 genes)",
    "expression_space": "as distributed in perturb_processed.h5ad (log-normalised, max 8.90); no transform applied",
    "split": "cell-gears 0.0.2 simulation, split seed 1 (train 138 / val 30 / test 116 conditions); "
             "byte-identical to the subgroup pickle shipped with the repo",
    "seed_used": "training seeds 42, 23, 89, 30, 12 (all five of the paper); pred__<model> == seed 42",
    "eval_path": "LAST EPOCH (train.py L262) = Phase 2/3 main analysis; best_model path not exported",
    "n_test_conditions": C,
    "primary_metric": "Pearson delta top-20 DE (pearson_delta_de), subgroup means",
    "primary_metric_direction": "higher_is_better",
    "pred_sources": {**{(k if s == SEEDS[0] else f"{k}_seed{s}"):
                        str(RUNS / d / f"seed_{s}/rba_lastepoch_condmeans.npz")
                        for k, d in MODELS.items() for s in SEEDS},
                     "AdditiveSingle": "recomputed with scripts/rba_additive.py (train scope, mode=set)",
                     "AdditiveRegression": f"recomputed with scripts/rba_additive.py (train scope, mode=set, "
                                           f"lambda={mr['lambda']} via {mr['lambda_selection']})"},
    "pred_aliases": preds_alias,
    "additive_recompute_check": check_summary,
    "additive_regression_fit": {k: mr[k] for k in ("lambda", "lambda_selection", "rank", "n_params")},
    "truth_check_vs_saved_runs": checks,
    "ctrl_definition": "mean of all 7,353 'ctrl' cells of the h5ad; this is both the training-scope control "
                       "(ctrl is a train condition) and the control used by gears.inference.deeper_analysis",
    "de20_source": "adata.uns['rank_genes_groups_cov_all'][condition_name][:20], precomputed by the GEARS "
                   "preprocessing over the whole dataset (test cells included)",
    "train_means": "condition means of the 107 canonical train conditions (set mode; 'ctrl' row present)",
    "deviations": ["Models scGenePT_NCBI / GO-C / GO-F / GO-P were not retrained in Phase 2/3 (only published "
                   "seed-42 checkpoints exist) and are NOT in this npz.",
                   "GEARS / random perturbation / non-ctrl-mean baselines of the paper were never run (code "
                   "not released), so they are absent."],
    "unconfirmed": ["Whether the published numbers come from the last-epoch or the best_model path.",
                    "Aggregation used for the paper's whole-test-set values (assumed unweighted mean over "
                    "the 116 conditions)."]}
(OUT / "15_scGenePT.json").write_text(json.dumps(info, indent=1, default=float))
print(json.dumps(check_summary, indent=1, default=float))
print("applicable single/regression:", int(app_single.sum()), int(app_reg.sum()), "of", C)
print("npz written", (OUT / "15_scGenePT.npz").stat().st_size / 1e6, "MB")
