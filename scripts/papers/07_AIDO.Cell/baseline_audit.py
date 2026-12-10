"""RBA 07 AIDO.Cell — Baseline Audit helpers (Table 4: Norman, MSE on top-20 DE genes per subgroup).

All evaluation goes through the scFoundation GEARS fork's own `compute_metrics` (gears/inference.py), with
additive predictions inserted as per-condition mean predictions (the fork's metric is computed on the mean over cells
of predictions vs. the mean over cells of truths, on the top-20 DE genes of `rank_genes_groups_cov_all`).
"""
import os, sys, pickle
import numpy as np, pandas as pd

REPO = '/home/ubuntu/rba-experiments'
FORK = '/data/rba/cache/07_AIDO.Cell/work/GEARS'
DATA_DIR = '/data/rba/processed/07_AIDO.Cell/data'
DATA_NAME = 'gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
sys.path.insert(0, os.path.join(REPO, 'scripts'))
sys.path.insert(0, FORK)
import rba_additive as ra  # noqa: E402

# Table 4 column -> GEARS subgroup (mapping reasoning: docs/audits/07_AIDO.Cell.md §4)
COLMAP = {'1 Unseen': 'unseen_single', '0/2 Unseen': 'combo_seen2', '1/2 Unseen': 'combo_seen1', '2/2 Unseen': 'combo_seen0'}
REPORTED = {  # Ho et al. 2024, Table 4
    'AIDO.Cell(100M)+GEARS': {'1 Unseen': 0.187, '0/2 Unseen': 0.118, '1/2 Unseen': 0.201, '2/2 Unseen': 0.232},
    'scFoundation(100M)+GEARS': {'1 Unseen': 0.189, '0/2 Unseen': 0.129, '1/2 Unseen': 0.192, '2/2 Unseen': 0.216},
    'GEARS': {'1 Unseen': 0.222, '0/2 Unseen': 0.158, '1/2 Unseen': 0.245, '2/2 Unseen': 0.24},
}


def load_data(seed=1):
    """adata exactly as PertData.load() sees it (perturb_processed.h5ad + GO filter) and the seed's split."""
    import scanpy as sc
    from gears.utils import filter_pert_in_go
    g2g = pickle.load(open(os.path.join(DATA_DIR, 'gene2go.pkl'), 'rb'))
    pert_names = np.unique(list(g2g.keys()))
    adata = sc.read_h5ad(os.path.join(DATA_DIR, DATA_NAME, 'perturb_processed.h5ad'))
    keep = adata.obs.condition.astype(str).apply(lambda x: filter_pert_in_go(x, pert_names)).values
    adata = adata[keep].copy()
    sp = os.path.join(DATA_DIR, DATA_NAME, 'splits', f'{DATA_NAME}_simulation_{seed}_0.75')
    set2 = pickle.load(open(sp + '.pkl', 'rb'))
    sub = pickle.load(open(sp + '_subgroup.pkl', 'rb'))
    return adata, set2, sub


def condition_means(adata, conditions):
    cond = adata.obs.condition.astype(str).values
    m = np.isin(cond, list(conditions))
    pb = ra.pseudobulk(adata.X[m], cond[m], genes=list(adata.var_names), mode='set')
    return pb


def truth_and_de(adata, test_conditions):
    """Per test condition: mean truth (raw label kept) and de_idx exactly as PertData.create_cell_graph_dataset."""
    cond = adata.obs.condition.astype(str).values
    de_genes = adata.uns['rank_genes_groups_cov_all']
    out = {}
    for p in test_conditions:
        m = cond == p
        X = adata.X[m]
        mean = np.asarray(X.mean(0)).ravel()
        cname = adata.obs.condition_name[m].iloc[0]
        de_idx = np.where(adata.var_names.isin(np.array(de_genes[cname][:20])))[0]
        out[p] = (mean, de_idx)
    return out


def fork_mse_de(pred_rows, truth_de_map):
    """Run the fork's compute_metrics on one mean-prediction row per condition. Returns {cond: mse_de}."""
    from gears.inference import compute_metrics
    perts = [p for p in pred_rows if p in truth_de_map]
    res = {'pert_cat': np.array(perts),
           'pred': np.stack([pred_rows[p] for p in perts]),
           'truth': np.stack([truth_de_map[p][0] for p in perts])}
    res['pred_de'] = np.stack([pred_rows[p][truth_de_map[p][1]] for p in perts])
    res['truth_de'] = np.stack([truth_de_map[p][0][truth_de_map[p][1]] for p in perts])
    _, per = compute_metrics(res)
    return {p: per[p]['mse_de'] for p in perts}


def additive_predictions(adata, set2, scope='train', lam_seed=0):
    """Fit both additive models on the scope's condition means; predict all test conditions (NaN = not applicable)."""
    conds = list(set2['train']) + (list(set2['val']) if scope == 'train+val' else [])
    tm = condition_means(adata, conds)
    test = list(set2['test'])
    ra.assert_disjoint(tm.index, test, allow_control=False)
    ms = ra.fit_additive_single(tm)
    ps, oks = ra.predict_additive_single(ms, test)
    mr = ra.fit_additive_regression(tm, seed=lam_seed)
    pr, okr = ra.predict_additive_regression(mr, test)
    single = {t: ps.iloc[i].to_numpy() for i, t in enumerate(test) if oks.iloc[i]}
    reg = {t: pr.iloc[i].to_numpy() for i, t in enumerate(test) if okr.iloc[i]}
    info = {'scope': scope, 'n_train_conditions': len(tm), 'lambda': mr['lambda'], 'lambda_selection': mr['lambda_selection'],
            'rank': mr['rank'], 'n_params': mr['n_params'], 'cv_loss': mr['cv_loss'],
            'cv_skipped': mr['cv_skipped_not_estimable']}
    appl = ra.applicability_table(conds, test)
    appl['condition_raw'] = test
    return single, reg, info, appl


def observed_status(set2, sub):
    """For each test combo: are both constituent singles in TRAIN (vs. only in train+val)? (GEARS definition vs observed)."""
    tr = {ra.canonical_condition(c) for c in set2['train']}
    va = {ra.canonical_condition(c) for c in set2['val']}
    rows = []
    for g, ps in sub['test_subgroup'].items():
        for p in ps:
            k = ra.canonical_condition(p)
            rows.append({'condition': p, 'subgroup': g, 'n_genes': len(k),
                         'singles_in_train': sum((x,) in tr for x in k),
                         'singles_in_val': sum((x,) in va for x in k)})
    return pd.DataFrame(rows)


def paired_bootstrap(d, n=10000, seed=0):
    d = np.asarray(d, float); rng = np.random.default_rng(seed)
    if len(d) < 2:
        return np.nan, np.nan
    b = d[rng.integers(0, len(d), (n, len(d)))].mean(1)
    return float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def gene_cluster_bootstrap(conds, d, n=10000, seed=0):
    """Resample perturbed genes with replacement; a condition enters with multiplicity prod(count of its genes)."""
    d = np.asarray(d, float); rng = np.random.default_rng(seed)
    keys = [ra.canonical_condition(c) for c in conds]
    genes = sorted({g for k in keys for g in k}); gi = {g: i for i, g in enumerate(genes)}
    out = []
    for _ in range(n):
        cnt = np.bincount(rng.integers(0, len(genes), len(genes)), minlength=len(genes))
        w = np.array([np.prod([cnt[gi[g]] for g in k]) for k in keys], float)
        if w.sum() > 0:
            out.append((w * d).sum() / w.sum())
    if len(out) < 100:
        return np.nan, np.nan
    return float(np.quantile(out, 0.025)), float(np.quantile(out, 0.975))
