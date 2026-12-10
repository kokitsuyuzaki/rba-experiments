"""Paper-05 (scFoundation) helpers called from notebooks/05_scFoundation.ipynb.

Only glue code: builds GEARS-fork-style `test_res` dicts from per-condition mean predictions so the
fork's own evaluation functions (gears/inference.py compute_metrics, deeper_analysis) can be applied
unchanged, and loads the fork's saved model outputs written by run_fork.py.
"""
import os
import numpy as np
import pandas as pd


def de_idx_for(adata, cond):
    """Exactly as PertData.create_cell_graph_dataset: positions of the top-20 DE genes
    (adata.uns['rank_genes_groups_cov_all'][condition_name][:20]) in var order."""
    cname = adata.obs.loc[adata.obs.condition == cond, 'condition_name'].iloc[0]
    de = np.array(adata.uns['rank_genes_groups_cov_all'][cname][:20])
    return np.where(adata.var_names.isin(de))[0]


def build_test_res(adata, conds, mean_pred: dict, Xdense_by_cond: dict):
    """Per-cell test_res in the fork's format. Prediction rows = the method's per-condition mean
    prediction repeated for every test cell of that condition (all fork metrics used here depend on
    the prediction only through its mean over cells). truth = observed test cells (evaluation only)."""
    pert_cat, pred, truth, pred_de, truth_de = [], [], [], [], []
    for c in conds:
        T = Xdense_by_cond[c]
        n = T.shape[0]
        p = np.repeat(np.asarray(mean_pred[c], dtype=np.float32)[None, :], n, axis=0)
        d = de_idx_for(adata, c)
        pert_cat += [c] * n
        pred.append(p); truth.append(T); pred_de.append(p[:, d]); truth_de.append(T[:, d])
    return {'pert_cat': np.array(pert_cat), 'pred': np.concatenate(pred), 'truth': np.concatenate(truth),
            'pred_de': np.concatenate(pred_de), 'truth_de': np.concatenate(truth_de)}


def load_model_test_res(run_dir, tag='best'):
    d = os.path.join(run_dir, f'test_res_{tag}')
    if not os.path.exists(os.path.join(d, 'pred.npy')):
        return None
    r = {k: np.load(os.path.join(d, k + '.npy'), mmap_mode='r') for k in ['pred', 'truth', 'pred_de', 'truth_de']}
    r['pert_cat'] = np.load(os.path.join(d, 'pert_cat.npy'), allow_pickle=True)
    return r


def subset_test_res(r, conds):
    idx = np.where(np.isin(r['pert_cat'], list(conds)))[0]
    return {k: (np.asarray(v[idx]) if k != 'pert_cat' else v[idx]) for k, v in r.items()}


def paired_bootstrap(a: pd.Series, b: pd.Series, n=10000, seed=0):
    """Mean of (a - b) over conditions with percentile 95% CI (conditions resampled)."""
    d = (a - b).dropna().to_numpy()
    if len(d) == 0:
        return np.nan, np.nan, np.nan, 0
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), (n, len(d)))].mean(1)
    return d.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(d)


def gene_cluster_bootstrap(a: pd.Series, b: pd.Series, n=10000, seed=0):
    """Sensitivity: resample perturbed genes with replacement; a condition enters with multiplicity
    prod(count of its genes) if all its genes were drawn (experiment_plan §7.2-3)."""
    d = (a - b).dropna()
    if len(d) == 0:
        return np.nan, np.nan, np.nan, 0
    conds = list(d.index)
    genes = sorted({g for c in conds for g in c.split('+') if g != 'ctrl'})
    gi = {g: i for i, g in enumerate(genes)}
    M = [[gi[g] for g in c.split('+') if g != 'ctrl'] for c in conds]
    vals = d.to_numpy()
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        cnt = np.bincount(rng.integers(0, len(genes), len(genes)), minlength=len(genes))
        w = np.array([np.prod(cnt[m]) for m in M], dtype=float)
        if w.sum() > 0:
            out.append((w * vals).sum() / w.sum())
    out = np.array(out)
    return vals.mean(), np.percentile(out, 2.5), np.percentile(out, 97.5), len(vals)
