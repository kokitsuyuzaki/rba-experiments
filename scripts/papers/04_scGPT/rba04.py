"""04 scGPT helpers (notebook-only): split loading, additive fits, evaluation with the ORIGINAL scGPT metric function.

The metric is scgpt.utils.compute_perturbation_metrics from the Zenodo 10466117 snapshot (imported, not copied).
Per-condition values are obtained by calling it with return_raw=True on one condition at a time; because the function
first averages cells per condition, passing per-condition means is numerically identical to passing cells.
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
sys.path.insert(1, "/data/rba/runs/04_scGPT/code")
import rba_additive as ra  # noqa: E402

DATA_DIR = Path("/data/rba/processed/04_scGPT/norman")
SPLIT_PKL = DATA_DIR / "splits" / "norman_simulation_1_0.75.pkl"
SUBGROUP_PKL = DATA_DIR / "splits" / "norman_simulation_1_0.75_subgroup.pkl"
METRICS = ("pearson", "pearson_de", "pearson_delta", "pearson_de_delta")


def load_split():
    s2c = pickle.load(open(SPLIT_PKL, "rb"))
    sub = pickle.load(open(SUBGROUP_PKL, "rb"))
    return s2c, sub


def subgroup_of(sub):
    return {c: g for g, cs in sub["test_subgroup"].items() for c in cs}


def train_means(adata, conditions):
    """Pseudobulk (set mode) over cells whose GEARS condition label is in `conditions` (training scope only)."""
    m = adata.obs["condition"].isin(list(conditions)).to_numpy()
    return ra.pseudobulk(adata.X[m], adata.obs["condition"].to_numpy()[m], genes=list(adata.var_names))


def condition_means(adata, conditions):
    """Observed mean per ORIGINAL GEARS label (not canonicalised) - used only as evaluation truth."""
    out = {}
    for c in conditions:
        x = adata.X[(adata.obs["condition"] == c).to_numpy()]
        out[c] = np.asarray(x.mean(0)).ravel()
    return pd.DataFrame(out).T.set_axis(list(adata.var_names), axis=1)


def per_condition_metrics(pred_mean: pd.DataFrame, truth_mean: pd.DataFrame, ctrl_adata):
    """Original scGPT metric per condition. pred/truth indexed by GEARS labels, columns = adata.var_names order."""
    from scgpt.utils import compute_perturbation_metrics
    rows = []
    for c in pred_mean.index:
        p = pred_mean.loc[[c]].to_numpy(dtype=float)
        if not np.isfinite(p).all():
            continue
        res = {"pert_cat": np.array([c]), "pred": p, "truth": truth_mean.loc[[c]].to_numpy(dtype=float)}
        m = compute_perturbation_metrics(res, ctrl_adata, return_raw=True)
        rows.append({"condition": c, **{k: (m[k][0] if len(m[k]) else np.nan) for k in METRICS}})
    return pd.DataFrame(rows).set_index("condition")


def load_npz_means(path, var_names):
    z = np.load(path, allow_pickle=True)
    idx = [str(c) for c in z["conditions"]]
    pred = pd.DataFrame(z["pred_mean"], index=idx, columns=var_names)
    truth = pd.DataFrame(z["truth_mean"], index=idx, columns=var_names)
    return pred, truth, pd.Series(z["n_cells"], index=idx)


def additive_predictions(tmeans: pd.DataFrame, test_labels, lambdas, n_folds=5, seed=0):
    """Fit both additive models on training-scope means; return predictions indexed by ORIGINAL GEARS labels."""
    ms = ra.fit_additive_single(tmeans)
    mr = ra.fit_additive_regression(tmeans, lambdas=lambdas, n_folds=n_folds, seed=seed)
    ps, oks = ra.predict_additive_single(ms, list(test_labels))
    pr, okr = ra.predict_additive_regression(mr, list(test_labels))
    for df in (ps, pr):
        df.index = list(test_labels)
    oks.index = list(test_labels); okr.index = list(test_labels)
    return {"single": (ps, oks, ms), "regression": (pr, okr, mr)}


def paired_bootstrap(a: pd.Series, b: pd.Series, n=10000, seed=0):
    """Mean difference a-b over conditions; percentile 95% CI resampling conditions (paired)."""
    d = (a - b).dropna().to_numpy()
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), size=(n, len(d)))].mean(1)
    return float(d.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), len(d)


def gene_cluster_bootstrap(a: pd.Series, b: pd.Series, n=10000, seed=0):
    """Resample perturbed genes with replacement; a condition enters with multiplicity = product of its genes' counts
    (only if all its genes were drawn). experiment_plan v0.3 §7.2(3) sensitivity analysis."""
    d = (a - b).dropna()
    genes_of = {c: [g for g in c.split("+") if g != "ctrl"] for c in d.index}
    genes = sorted({g for gs in genes_of.values() for g in gs})
    gi = {g: i for i, g in enumerate(genes)}
    rng = np.random.default_rng(seed)
    vals = d.to_numpy(); out = []
    for _ in range(n):
        cnt = np.bincount(rng.integers(0, len(genes), len(genes)), minlength=len(genes))
        w = np.array([np.prod([cnt[gi[g]] for g in genes_of[c]]) for c in d.index], dtype=float)
        if w.sum() > 0:
            out.append((w * vals).sum() / w.sum())
    return float(vals.mean()), float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)), len(vals)
