"""02 GEARS — readable re-implementation of the GEARS Fig. 2 test metrics from per-condition MEANS.

Reference implementation: cell-gears 0.1.1 `gears/inference.py`
  * compute_metrics()        -> mse, pearson (all genes), mse_de, pearson_de (top-20 DE from
                                adata.uns['rank_genes_groups_cov_all'][:20], i.e. WITHOUT dropout filtering)
  * deeper_analysis()        -> pearson_delta (all genes), pearson_delta_de (top-20 DE, rank_genes_groups_cov_all)
  * non_dropout_analysis()   -> mse_top20_de_non_dropout (Fig. 2f), pearson_delta_top20_de_non_dropout,
                                frac_opposite_direction_top20_non_dropout (Fig. 2d)
All of these depend on the cells only through the per-condition mean of the predictions and of the truth
(GEARS averages predictions over the test cells of a condition first), so they can be computed from means.
The DE gene lists in adata.uns were computed by the GEARS authors on the full data set (test included); they are
used ONLY to choose evaluation genes, identically for every method (experiment_plan §5.0).
`ctrl` = mean of all control cells of the GO-filtered adata (as in deeper_analysis / non_dropout_analysis).
NaN Pearson values are set to 0 (as GEARS does).

Validated against GEARS's own per-condition output (run_gears.py -> test_metrics_per_condition.tsv) in the
02_GEARS notebook. Other papers may consult this file, but must regenerate predictions under their own conditions.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

FIG2F_SUBGROUPS = {  # GEARS code name -> paper Fig. 2f label (number of UNSEEN genes in the pair)
    "combo_seen2": "0/2 unseen", "combo_seen1": "1/2 unseen", "combo_seen0": "2/2 unseen",
    "unseen_single": "1/1 unseen (single)"}


def eval_context(adata) -> dict:
    """Everything the metrics need from the GEARS-loaded (GO-filtered) AnnData."""
    X = adata.X
    is_ctrl = (adata.obs["condition"] == "ctrl").to_numpy()
    ctrl = np.asarray(X[is_ctrl].mean(axis=0)).ravel()
    gid2idx = {g: i for i, g in enumerate(adata.var.index.values)}
    pert2full = dict(adata.obs[["condition", "condition_name"]].values)
    return {"ctrl": ctrl, "gid2idx": gid2idx, "pert2full": pert2full,
            "de_all": adata.uns["rank_genes_groups_cov_all"],
            "de_nd": adata.uns["top_non_dropout_de_20"], "genes": adata.var["gene_name"].values}


def _pr(a, b):
    v = pearsonr(a, b)[0]
    return 0.0 if np.isnan(v) else float(v)


def condition_metrics(cond: str, pred_mean: np.ndarray, truth_mean: np.ndarray, ctx: dict) -> dict:
    full = ctx["pert2full"][cond]
    de20 = np.sort([ctx["gid2idx"][g] for g in ctx["de_all"][full][:20]])  # compute_metrics uses var order
    de20_rank = [ctx["gid2idx"][g] for g in ctx["de_all"][full][:20]]
    nd = [ctx["gid2idx"][g] for g in ctx["de_nd"][full]]
    c = ctx["ctrl"]
    dp, dt = pred_mean - c, truth_mean - c
    sign_diff = np.abs(np.sign(dp[nd]) - np.sign(dt[nd]))
    return {
        "mse": float(np.mean((pred_mean - truth_mean) ** 2)),
        "pearson": _pr(pred_mean, truth_mean),
        "mse_de": float(np.mean((pred_mean[de20] - truth_mean[de20]) ** 2)),
        "pearson_de": _pr(pred_mean[de20], truth_mean[de20]),
        "pearson_delta": _pr(dp, dt),
        "pearson_delta_de": _pr(dp[de20_rank], dt[de20_rank]),
        "mse_top20_de_non_dropout": float(np.mean((dp[nd] - dt[nd]) ** 2)),
        "pearson_delta_top20_de_non_dropout": _pr(dp[nd], dt[nd]),
        "frac_opposite_direction_top20_non_dropout": float(np.mean(sign_diff == 2)),
    }


def evaluate_means(pred: pd.DataFrame, truth: pd.DataFrame, ctx: dict, subgroup: dict | None = None) -> pd.DataFrame:
    """pred/truth: rows = GEARS condition labels, columns = genes in adata order. Rows of `pred` that are all-NaN
    (additive model not applicable) are skipped (reported as not applicable by the caller)."""
    rows = []
    for cond in truth.index:
        if cond not in pred.index or not np.isfinite(pred.loc[cond].to_numpy()).all():
            continue
        r = {"condition": cond, "subgroup": (subgroup or {}).get(cond, "")}
        r.update(condition_metrics(cond, pred.loc[cond].to_numpy(float), truth.loc[cond].to_numpy(float), ctx))
        rows.append(r)
    return pd.DataFrame(rows)


def truth_means(adata, conditions) -> pd.DataFrame:
    """Mean expression over ALL cells of each condition (= GEARS test truth mean; for evaluation only)."""
    out = {}
    cond = adata.obs["condition"].to_numpy()
    for c in conditions:
        out[c] = np.asarray(adata.X[cond == c].mean(axis=0)).ravel()
    return pd.DataFrame(out, index=adata.var["gene_name"].values).T


def normalized_by_noperturb(df: pd.DataFrame, metric: str = "mse_top20_de_non_dropout") -> pd.DataFrame:
    """Fig. 2f normalisation (GEARS_misc/paper/Fig2f.ipynb): per-run subgroup mean, divided by the mean over the
    5 No-Perturb runs of the same subgroup. df columns: method, seed, subgroup, <metric> (per-condition rows)."""
    agg = df.groupby(["method", "seed", "subgroup"], as_index=False)[metric].mean()
    norm = agg[agg.method == "No-Perturb"].groupby("subgroup")[metric].mean()
    agg["normalized"] = agg[metric] / agg["subgroup"].map(norm)
    return agg
