"""Helper functions for notebooks/15_scGenePT.ipynb (kernel rba-scgenept; GEARS = cell-gears 0.0.2).

Additive predictions are evaluated with the SAME cell-gears 0.0.2 functions that scGenePT's
utils/evaluation.py:compute_test_metrics uses (gears.inference.compute_metrics / deeper_analysis):
a pseudo `test_res` in the cell-level layout (truth = observed test cells, pred = additive
condition-level prediction repeated per cell; see gears_eval).
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra

PROC = Path("/data/rba/processed/15_scGenePT")
RES = REPO / "results" / "15_scGenePT"
RUNS = Path("/data/rba/runs/15_scGenePT")
SUBGROUP_ORDER = ["unseen_single", "combo_seen0", "combo_seen1", "combo_seen2"]
SUBGROUP_LABEL = {"unseen_single": "single", "combo_seen0": "seen 0/2", "combo_seen1": "seen 1/2", "combo_seen2": "seen 2/2"}


def load_split():
    s2c = pd.read_csv(RES / "split" / "set2conditions.tsv", sep="\t")
    sub = pd.read_csv(RES / "split" / "subgroups.tsv", sep="\t")
    sets = {k: v["condition"].tolist() for k, v in s2c.groupby("set")}
    test_sub = sub[sub.group == "test_subgroup"].set_index("condition")["subgroup"]
    return sets, test_sub


def load_adata():
    import scanpy as sc
    return sc.read_h5ad(PROC / "data" / "norman" / "perturb_processed.h5ad")


def condition_means(adata, conditions):
    X = adata.X
    out = {}
    for c in conditions:
        m = (adata.obs["condition"] == c).to_numpy()
        out[c] = np.asarray(X[m].mean(0)).ravel()
    return pd.DataFrame(out, index=adata.var["gene_name"].values).T


def train_pseudobulk(adata, train_conditions, mode="set"):
    m = adata.obs["condition"].isin(train_conditions).to_numpy()
    return ra.pseudobulk(adata.X[m], adata.obs["condition"].to_numpy()[m], genes=list(adata.var["gene_name"]), mode=mode)


def de_idx_cellgraph(adata, cond):
    """de_idx exactly as gears 0.0.2 PertData.create_cell_graph_dataset (sorted positions of the top-20 DE genes)."""
    de_genes = adata.uns["rank_genes_groups_cov_all"]
    name = adata.obs.loc[adata.obs["condition"] == cond, "condition_name"].iloc[0]
    return np.where(adata.var_names.isin(np.array(de_genes[name][:20])))[0]


def gears_eval(adata, pred_means: pd.DataFrame):
    """Per-condition GEARS-0.0.2 metrics for condition-level predictions (rows = original condition labels).

    Cell-level layout as in eval_perturb: truth = every observed test cell of the condition, pred = the
    condition-level prediction repeated for each of those cells (deeper_analysis needs >1 truth row per
    condition; all metrics used depend only on per-condition means of pred, so this equals one prediction
    per condition).
    """
    from gears.inference import compute_metrics, deeper_analysis
    conds = list(pred_means.index)
    obs_c = adata.obs["condition"].to_numpy()
    pc, P, T, PD, TD = [], [], [], [], []
    for c in conds:
        m = obs_c == c
        Xc = adata.X[m]
        Xc = Xc.toarray() if hasattr(Xc, "toarray") else np.asarray(Xc)
        p = np.tile(pred_means.loc[c].to_numpy(dtype=np.float64), (Xc.shape[0], 1))
        d = de_idx_cellgraph(adata, c)
        pc += [c] * Xc.shape[0]; P.append(p); T.append(Xc.astype(np.float64)); PD.append(p[:, d]); TD.append(Xc[:, d].astype(np.float64))
    res = {"pert_cat": np.array(pc), "pred": np.concatenate(P), "truth": np.concatenate(T),
           "pred_de": np.concatenate(PD), "truth_de": np.concatenate(TD)}
    _, mp = compute_metrics(res)
    d = deeper_analysis(adata, res)
    rows = [{"condition": c, "mse": float(mp[c]["mse"]), "mse_de": float(mp[c]["mse_de"]),
             "pearson_delta": float(d[c]["pearson_delta"]), "pearson_delta_de": float(d[c]["pearson_delta_de"])} for c in conds]
    return pd.DataFrame(rows).set_index("condition")


METRICS = {"pearson_delta_de": "Pearson ΔTop20", "pearson_delta": "Pearson Δall", "mse_de": "MSE_Top20", "mse": "MSE_all"}
HIGHER_BETTER = {"pearson_delta_de": True, "pearson_delta": True, "mse_de": False, "mse": False}


def paired_bootstrap(a: pd.Series, d: pd.Series, n=10000, seed=0):
    """Delta = mean(a) - mean(d) over common conditions; percentile 95% CI over test conditions."""
    idx = a.index.intersection(d.index)
    x = (a.loc[idx] - d.loc[idx]).to_numpy()
    rng = np.random.default_rng(seed)
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return float(x.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)), len(x)


def gene_cluster_bootstrap(a: pd.Series, d: pd.Series, n=10000, seed=0):
    """Resample perturbed genes with replacement; a condition enters with multiplicity prod(count of its genes)
    when all its genes are drawn (experiment_plan §7.2-3)."""
    idx = a.index.intersection(d.index)
    x = (a.loc[idx] - d.loc[idx]).to_numpy()
    genes_of = [[g for g in c.split("+") if g != "ctrl"] for c in idx]
    genes = sorted({g for gs in genes_of for g in gs})
    gpos = {g: i for i, g in enumerate(genes)}
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        cnt = np.bincount(rng.integers(0, len(genes), len(genes)), minlength=len(genes))
        w = np.array([np.prod([cnt[gpos[g]] for g in gs]) for gs in genes_of], dtype=float)
        if w.sum() > 0:
            out.append((w * x).sum() / w.sum())
    return float(x.mean()), float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)), len(x)
