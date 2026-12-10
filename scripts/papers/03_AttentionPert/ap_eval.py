"""03 AttentionPert: evaluate condition-level (mean) predictions with the OFFICIAL AttentionPert metric code.

The official metrics used for Table 1 / Supp Table 3 are
  * MSE(DE)  = `mse_top20_de_non_dropout`  from attnpert/inference.py::non_dropout_analysis (issue #2, author reply)
  * rho_Delta(all) = `pearson_delta`       from attnpert/inference.py::deeper_analysis
both computed per test condition on the condition-mean of the cell-level predictions, then averaged
(np.mean) within each test subgroup (attnpert/attnpert.py ATTNPERT_RECORD_TRAIN.train, subgroup analysis).

To plug in a method that outputs one mean vector per condition (Ctrl / Additive-Single / Additive-Regression),
we build the same `test_res` dict that attnpert.inference.evaluate() returns: one row per test cell, `truth` = the
cell's measured expression (= batch.y, see pertdata.create_cell_graph_dataset), `pred` = the condition's predicted
mean broadcast to its cells, `pred_de`/`truth_de` = the same rows restricted to the per-cell `de_idx`
(rank_genes_groups_cov_all top 20 in var order, as in pertdata.create_cell_graph_dataset).
Since every official metric used here only depends on the per-condition mean of `pred`, this is exactly equivalent.

inference.py is loaded by file path (it has no package-relative imports) so the metric code is the unmodified file.
"""
from __future__ import annotations

import importlib.util
import os

import numpy as np
import pandas as pd
import scipy.sparse as sp

PRIMARY = {"mse_de": ("non_dropout", "mse_top20_de_non_dropout"),
           "pearson_delta_all": ("deeper", "pearson_delta")}
SECONDARY = {"frac_opposite_direction_top20_non_dropout": "non_dropout",
             "frac_sigma_below_1_non_dropout": "non_dropout",
             "pearson_delta_de": "deeper"}


def load_official_inference(repo):
    spec = importlib.util.spec_from_file_location("attnpert_inference_official", os.path.join(repo, "attnpert", "inference.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _dense(X):
    return X.toarray() if sp.issparse(X) else np.asarray(X)


def build_test_res(adata, conditions, pred_means: dict):
    """pred_means: condition label -> 1-D array over adata.var (real genes)."""
    obs_c = adata.obs["condition"].values
    de_genes = adata.uns["rank_genes_groups_cov_all"]
    c2full = dict(adata.obs[["condition", "condition_name"]].values)
    pert_cat, pred, truth, pred_de, truth_de = [], [], [], [], []
    for c in conditions:
        idx = np.where(obs_c == c)[0]
        T = _dense(adata.X[idx]).astype(np.float32)
        P = np.broadcast_to(np.asarray(pred_means[c], dtype=np.float32), T.shape)
        de_idx = np.where(adata.var_names.isin(np.array(de_genes[c2full[c]][:20])))[0]
        pert_cat.extend([c] * len(idx)); truth.append(T); pred.append(P)
        truth_de.append(T[:, de_idx]); pred_de.append(P[:, de_idx])
    return {"pert_cat": np.array(pert_cat), "pred": np.vstack(pred), "truth": np.vstack(truth),
            "pred_de": np.vstack(pred_de), "truth_de": np.vstack(truth_de)}


def per_condition_metrics(inf, adata, test_res):
    nd = inf.non_dropout_analysis(adata, test_res)
    dp = inf.deeper_analysis(adata, test_res)
    rows = []
    for c in nd:
        r = {"condition": c,
             "mse_de": nd[c]["mse_top20_de_non_dropout"],
             "pearson_delta_all": dp[c]["pearson_delta"],
             "pearson_delta_de": dp[c].get("pearson_delta_de", np.nan),
             "frac_opposite_direction_top20_non_dropout": nd[c].get("frac_opposite_direction_top20_non_dropout", np.nan),
             "frac_sigma_below_1_non_dropout": nd[c].get("frac_sigma_below_1_non_dropout", np.nan)}
        rows.append(r)
    return pd.DataFrame(rows).set_index("condition")


def evaluate_means(inf, adata, conditions, pred_means: dict):
    return per_condition_metrics(inf, adata, build_test_res(adata, conditions, pred_means))


def condition_means(adata, conditions):
    obs_c = adata.obs["condition"].values
    out = {}
    for c in conditions:
        idx = np.where(obs_c == c)[0]
        out[c] = np.asarray(adata.X[idx].mean(axis=0)).ravel()
    return out


def subgroup_summary(per_cond: pd.DataFrame, subgroups: dict, metrics=("mse_de", "pearson_delta_all")):
    """Official aggregation: np.mean over conditions of each test subgroup."""
    rows = []
    for name, conds in subgroups.items():
        sub = per_cond.loc[[c for c in conds if c in per_cond.index]]
        r = {"subgroup": name, "n": len(sub)}
        for m in metrics:
            r[m] = float(np.mean(sub[m])) if len(sub) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)
