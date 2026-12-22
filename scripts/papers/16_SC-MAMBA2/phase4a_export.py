"""Phase 4A Metric Audit export for 16 SC-MAMBA2 (read-only on Phase 2/3 outputs).

Writes results/phase4/metric_audit/preds/16_SC-MAMBA2.npz (+ .json).
Phase 2/3 main analysis = official implementation with 13 minimal fixes, '[PS]' setting (epochs=1),
training seeds 0/1/2, split = cell-gears 0.0.2 simulation seed 1 (identical to 15 scGenePT).
NOTE: the reported values of Fig. 4a were NOT reproduced (3-seed means are 18-68% below the
reported values); see docs/audits/16_SC-MAMBA2.md 5.4.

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
DATA = Path("/data/rba/processed/16_SC-MAMBA2/data/norman")
RUNS = Path("/data/rba/runs/16_SC-MAMBA2")
SEEDS = [0, 1, 2]
SG = {"combo_seen0": "Seen0", "combo_seen1": "Seen1", "combo_seen2": "Seen2", "unseen_single": "Single Unseen"}
OUT.mkdir(parents=True, exist_ok=True)

adata = sc.read_h5ad(DATA / "perturb_processed.h5ad")
X = adata.X.tocsr() if sp.issparse(adata.X) else sp.csr_matrix(adata.X)
genes = np.asarray(adata.var["gene_name"].values, dtype=str)
cond = adata.obs["condition"].astype(str).to_numpy()
s2c = pickle.load(open(DATA / "splits/norman_simulation_1_0.75.pkl", "rb"))
sub = pickle.load(open(DATA / "splits/norman_simulation_1_0.75_subgroup.pkl", "rb"))["test_subgroup"]
cond2sg = {c: k for k, v in sub.items() for c in v}
conditions = sorted(set(s2c["test"]))
assert set(cond2sg) == set(conditions)
assert "ctrl" in set(s2c["train"])
C, G = len(conditions), len(genes)

y_true = np.zeros((C, G), dtype=np.float64)
n_cells = np.zeros(C, dtype=np.int64)
for i, c in enumerate(conditions):
    idx = np.flatnonzero(cond == c)
    y_true[i] = np.asarray(X[idx].mean(axis=0)).ravel()
    n_cells[i] = len(idx)
ctrl = np.asarray(X[cond == "ctrl"].mean(axis=0)).ravel()

# ---- SC-MAMBA2 predictions: per-condition means of the cell-level test_res.npz, one file per seed ----
preds, checks = {}, {}
for s in SEEDS:
    z = np.load(RUNS / f"full_ps_seed{s}/test_res.npz", allow_pickle=True)
    pc = np.asarray([str(x) for x in z["pert_cat"]])
    P, T = z["pred"], z["truth"]
    assert P.shape[1] == G
    pm = np.zeros((C, G), dtype=np.float64)
    tmax = 0.0
    for i, c in enumerate(conditions):
        m = pc == c
        assert m.sum() == n_cells[i], (c, m.sum(), n_cells[i])
        pm[i] = P[m].mean(0)
        tmax = max(tmax, float(np.abs(T[m].mean(0) - y_true[i]).max()))
    checks[f"seed{s}_truth_max_abs_diff_vs_data"] = tmax
    preds[f"SC-MAMBA2_seed{s}" if s != SEEDS[0] else "SC-MAMBA2"] = pm.astype(np.float32)
    del z, P, T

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

ph3 = pd.read_csv(REPO / "results/16_SC-MAMBA2/additive/additive_per_condition.tsv", sep="\t")
ph3 = ph3[ph3.info_scope == "train"].set_index(["method", "condition"])
chk = []
for nm, ph3nm, ok in (("AdditiveSingle", "Additive-Single", app_single),
                      ("AdditiveRegression", "Additive-Regression", app_reg)):
    for i, c in enumerate(conditions):
        if not ok[i]:
            continue
        p = preds[nm][i].astype(np.float64)
        d = de20[i]
        got = {"pearson_delta": float(pearsonr(p - ctrl, y_true[i] - ctrl)[0]),
               "pearson_delta_de": float(pearsonr(p[d] - ctrl[d], y_true[i][d] - ctrl[d])[0])}
        for k, v in got.items():
            chk.append({"method": nm, "condition": c, "metric": k, "recomputed": v,
                        "phase3": float(ph3.loc[(ph3nm, c), k])})
chk = pd.DataFrame(chk)
chk["abs_diff"] = (chk.recomputed - chk.phase3).abs()
check_summary = {"n_compared": int(len(chk)), "max_abs_diff": float(chk.abs_diff.max()),
                 "max_abs_diff_row": chk.loc[chk.abs_diff.idxmax()].to_dict()}

train_conditions = ["+".join(k) if k else "ctrl" for k in tm.index]

np.savez_compressed(
    OUT / "16_SC-MAMBA2.npz",
    genes=genes, conditions=np.asarray(conditions, dtype=str),
    subgroup=np.asarray([SG[cond2sg[c]] for c in conditions], dtype=str),
    subgroup_gears_key=np.asarray([cond2sg[c] for c in conditions], dtype=str),
    y_true=y_true.astype(np.float32), ctrl_train=ctrl.astype(np.float32), ctrl_eval=ctrl.astype(np.float32),
    applicable_single=app_single, applicable_regression=app_reg, n_cells=n_cells, de20_idx=de20,
    train_means=tm.to_numpy().astype(np.float32),
    train_conditions=np.asarray(train_conditions, dtype=str),
    **{f"pred__{k}": v for k, v in preds.items()})

info = {
    "paper_id": "16", "method": "SC-MAMBA2",
    "dataset": "Norman2019 (GEARS/cell-gears 0.0.2 preprocessing, 91,205 cells x 5,045 genes) - the same "
               "h5ad and the same split as 15 scGenePT / 04 scGPT / 09 scLong",
    "expression_space": "as distributed in perturb_processed.h5ad (log-normalised); no transform applied",
    "split": "cell-gears 0.0.2 simulation, split seed 1 (test 116 conditions: Seen0 9 / Seen1 52 / Seen2 18 / "
             "Single Unseen 37)",
    "seed_used": "training seeds 0, 1, 2 ('[PS]' setting, epochs=1); pred__SC-MAMBA2 == seed 0 (the setting's "
                 "own default); Phase 3 averaged per-condition values over the 3 seeds",
    "n_test_conditions": C,
    "primary_metric": "pearson_delta and pearson_delta_de (Fig. 4a), subgroup means",
    "primary_metric_direction": "higher_is_better",
    "reproduction_status": "NOT reproduced: the 3-seed means are 18-68% below the values read off Fig. 4a and "
                           "the reported values lie outside the 3-seed range for Seen0/Seen1/Seen2/Average. "
                           "Comparison methods (GEARS / scGPT / scFoundation) were never run, so no B* exists. "
                           "See docs/audits/16_SC-MAMBA2.md 5.4.",
    "pred_sources": {("SC-MAMBA2" if s == SEEDS[0] else f"SC-MAMBA2_seed{s}"):
                     f"{RUNS}/full_ps_seed{s}/test_res.npz (cell-level pred averaged per condition)"
                     for s in SEEDS} | {
        "AdditiveSingle": "recomputed with scripts/rba_additive.py (train scope, mode=set)",
        "AdditiveRegression": f"recomputed with scripts/rba_additive.py (train scope, mode=set, "
                              f"lambda={mr['lambda']} via {mr['lambda_selection']})"},
    "additive_recompute_check": check_summary,
    "additive_regression_fit": {k: mr[k] for k in ("lambda", "lambda_selection", "rank", "n_params")},
    "truth_check_vs_saved_runs": checks,
    "ctrl_definition": "mean of all 'ctrl' cells of the h5ad = the ctrl used by gears.inference.deeper_analysis; "
                       "'ctrl' is a train condition, so training scope and evaluation control coincide",
    "de20_source": "adata.uns['rank_genes_groups_cov_all'][condition_name][:20] (precomputed by the GEARS "
                   "preprocessing over the whole dataset, test cells included)",
    "subgroup_naming": "Fig. 4a panel names; subgroup_gears_key holds the cell-gears keys (combo_seen0 etc.)",
    "deviations": ["Reported values of the comparison methods were read off the PDF vector figure "
                   "(results/16_SC-MAMBA2/fig4a_reported_values.tsv) and are not in this npz.",
                   "4 of the 18 Seen2 conditions (ETS2/UBASH3A containing) have no single perturbation inside "
                   "the train scope, hence applicable_single is False for them (main analysis)."],
    "unconfirmed": ["Why the reproduction is far below the reported values (candidates: the '[DDP]' 30-epoch "
                    "setting with unreleased 36-layer weights, the layer count, or an error in the figure).",
                    "Whether the reported figure used the same split seed."]}
(OUT / "16_SC-MAMBA2.json").write_text(json.dumps(info, indent=1, default=float))
print(json.dumps(check_summary, indent=1, default=float))
print("applicable single/regression:", int(app_single.sum()), int(app_reg.sum()), "of", C)
print("npz written", (OUT / "16_SC-MAMBA2.npz").stat().st_size / 1e6, "MB")
