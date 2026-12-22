"""Phase 4A (Metric Audit) export for paper 07 AIDO.Cell.

Reads Phase 2/3 outputs only and writes
  results/phase4/metric_audit/preds/07_AIDO.Cell.npz (+ .json)

Run: OMP_NUM_THREADS=4 /data/conda/envs/rba-additive/bin/python scripts/papers/07_AIDO.Cell/phase4a_export.py
"""
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, '/home/ubuntu/rba-experiments/scripts')
import rba_additive as ra  # noqa: E402

REPO = Path('/home/ubuntu/rba-experiments')
RUN = Path('/data/rba/runs/07_AIDO.Cell')
DATA_NAME = 'gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
DDIR = Path('/data/rba/processed/07_AIDO.Cell/data') / DATA_NAME
RES = REPO / 'results/07_AIDO.Cell'
OUT = REPO / 'results/phase4/metric_audit/preds'
OUT.mkdir(parents=True, exist_ok=True)

RUNS = {'AIDO.Cell': RUN / 'aido_bs30_lr1e-2_seed1', 'GEARS': RUN / 'gears_baseline_seed1'}

# ---------------------------------------------------------------- split
spf = DDIR / 'splits' / f'{DATA_NAME}_simulation_1_0.75.pkl'
set2c = pickle.load(open(spf, 'rb'))
subgroup = pickle.load(open(str(spf)[:-4] + '_subgroup.pkl', 'rb'))
TEST_SG = subgroup['test_subgroup']
cond2sg = {c: k for k, v in TEST_SG.items() for c in v}
test_conds = list(set2c['test'])
train_conds = list(set2c['train'])
print('split: train', len(train_conds), 'val', len(set2c['val']), 'test', len(test_conds))

# ---------------------------------------------------------------- data
import anndata as ad  # noqa: E402
import scipy.sparse as sp  # noqa: E402

adata = ad.read_h5ad(DDIR / 'perturb_processed.h5ad')
all_split = set(train_conds) | set(set2c['val']) | set(test_conds)
adata = adata[adata.obs.condition.astype(str).isin(all_split).values].copy()
X = sp.csr_matrix(adata.X)
cond = adata.obs.condition.astype(str).to_numpy()
var_names = np.asarray(adata.var_names).astype(str)
gene_name = np.asarray(adata.var.gene_name).astype(str)
G = len(gene_name)
print('adata', adata.shape, 'conditions', len(set(cond)))

means = {c: np.asarray(X[cond == c].mean(0)).ravel().astype(np.float32) for c in sorted(set(cond))}
ctrl_mean = means['ctrl']
y_true = np.stack([means[c] for c in test_conds]).astype(np.float32)
n_cells = np.array([int((cond == c).sum()) for c in test_conds], dtype=np.int64)
sg = np.array([cond2sg.get(c, 'n/a') for c in test_conds])

cname = dict(zip(adata.obs.condition.astype(str), adata.obs.condition_name.astype(str)))
de20 = np.full((len(test_conds), 20), -1, dtype=np.int64)
for i, c in enumerate(test_conds):
    de = np.array(adata.uns['rank_genes_groups_cov_all'][cname[c]][:20])
    idx = np.where(np.isin(var_names, de))[0]
    de20[i, :len(idx)] = idx[:20]
print('de20 complete rows:', int((de20 >= 0).all(1).sum()), '/', len(test_conds))

# ---------------------------------------------------------------- model predictions
preds, truth_chk = {}, {}
for name, d in RUNS.items():
    f = d / 'rba_test_results.pkl'
    if not f.exists():
        print('missing', f)
        continue
    r = pickle.load(open(f, 'rb'))
    mp, mt = r['mean_pred'], r['mean_truth']
    assert set(mp) == set(test_conds)
    preds[name] = np.stack([np.asarray(mp[c], dtype=np.float32) for c in test_conds])
    stored_truth = np.stack([np.asarray(mt[c], dtype=np.float32) for c in test_conds])
    truth_chk[name] = float(np.abs(stored_truth - y_true).max())
print('max |stored mean_truth - recomputed y_true|:', truth_chk)

# ---------------------------------------------------------------- additive models (Phase 3 primary: train scope, mode='set')
msk = np.isin(cond, train_conds)
train_pb = ra.pseudobulk(X[msk], cond[msk], genes=list(var_names), mode='set')
ra.assert_disjoint(train_conds, test_conds, mode='set')
ms = ra.fit_additive_single(train_pb)
mr = ra.fit_additive_regression(train_pb, lambdas=(0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0), n_folds=5, seed=0)
ps, oks = ra.predict_additive_single(ms, test_conds)
pr, okr = ra.predict_additive_regression(mr, test_conds)
print('lambda', mr['lambda'], 'rank', mr['rank'], '/', mr['n_params'],
      '| single', int(oks.sum()), '| reg', int(okr.sum()))

app_s = np.array([bool(oks.iloc[i]) for i in range(len(test_conds))])
app_r = np.array([bool(okr.iloc[i]) for i in range(len(test_conds))])
pred_as = np.full((len(test_conds), G), np.nan, dtype=np.float32)
pred_ar = np.full((len(test_conds), G), np.nan, dtype=np.float32)
for i in range(len(test_conds)):
    if app_s[i]:
        pred_as[i] = ps.iloc[i].to_numpy(dtype=np.float32)
    if app_r[i]:
        pred_ar[i] = pr.iloc[i].to_numpy(dtype=np.float32)
preds['AdditiveSingle'] = pred_as
preds['AdditiveRegression'] = pred_ar

# compare with the Phase 3 stored additive predictions
stored = pickle.load(open(RUN / 'additive_preds_train.pkl', 'rb'))
store_chk = {}
for key, arr, sk in [('AdditiveSingle', pred_as, 'single'), ('AdditiveRegression', pred_ar, 'reg')]:
    dd = []
    for c, v in stored[sk].items():
        i = test_conds.index(c)
        dd.append(float(np.abs(np.asarray(v, dtype=np.float32) - arr[i]).max()))
    store_chk[key] = {'n': len(dd), 'max_abs_diff_prediction': max(dd) if dd else None}
print('vs stored additive_preds_train.pkl:', store_chk)

a3 = pd.read_csv(RES / 'applicability_per_condition.tsv', sep='\t')
a3 = a3[a3.scope == 'train'] if 'scope' in a3.columns else a3
chk = {'n_single_phase3': int(a3.additive_single_applicable.sum()) if 'additive_single_applicable' in a3 else None,
       'n_single_now': int(app_s.sum()),
       'n_regression_phase3': int(a3.additive_regression_estimable.sum()) if 'additive_regression_estimable' in a3 else None,
       'n_regression_now': int(app_r.sum())}
print('applicability counts:', chk)

# metric check: recompute mse_de from the exported arrays and compare with Phase 3 per_condition_all.tsv
per = pd.read_csv(RES / 'per_condition_all.tsv', sep='\t')
metric_chk = {}
for meth, key, scope in [('AIDO.Cell(100M)+GEARS', 'AIDO.Cell', 'original'), ('GEARS', 'GEARS', 'original'),
                         ('Additive-Single', 'AdditiveSingle', 'train'), ('Additive-Regression', 'AdditiveRegression', 'train')]:
    ref = per[(per.method == meth) & (per.scope == scope)].set_index('condition').mse_de
    d = []
    for i, c in enumerate(test_conds):
        if c not in ref.index or not np.isfinite(preds[key][i]).all():
            continue
        idx = de20[i][de20[i] >= 0]
        v = float(((preds[key][i, idx] - y_true[i, idx]) ** 2).mean())
        d.append(abs(v - float(ref.loc[c])) / max(abs(float(ref.loc[c])), 1e-12))
    metric_chk[f'{meth} (scope={scope})'] = {'n': len(d), 'max_rel_diff_mse_de': float(np.max(d)) if d else None}
print('mse_de check vs per_condition_all.tsv:', metric_chk)

train_means = np.stack([means[c] for c in train_conds]).astype(np.float32)

npz = {
    'genes': gene_name, 'gene_ids': var_names,
    'conditions': np.array(test_conds), 'subgroup': sg,
    'y_true': y_true, 'ctrl_train': ctrl_mean, 'ctrl_eval': ctrl_mean,
    'applicable_single': app_s, 'applicable_regression': app_r,
    'n_cells': n_cells, 'de20_idx': de20,
    'train_means': train_means, 'train_conditions': np.array(train_conds),
}
for k, v in preds.items():
    npz['pred__' + k] = v
np.savez_compressed(OUT / '07_AIDO.Cell.npz', **npz)
print('wrote', OUT / '07_AIDO.Cell.npz', os.path.getsize(OUT / '07_AIDO.Cell.npz'))

side = {
    'paper_id': '07', 'method': 'AIDO.Cell',
    'dataset': 'Norman2019, scFoundation-processed h5ad (figshare 24049200 file 44477939), 19,264 genes, GO-filtered 84,143 cells / 225 conditions',
    'expression_space': 'log1p-normalised values as stored in the scFoundation fork perturb_processed.h5ad. No transformation applied.',
    'split': "scFoundation GEARS fork DataSplitter 'simulation', seed=1, train_gene_set_size=0.75, load() (GO-filtered) path (AIDO.Cell paper does not state its split; assumption recorded in docs/audits/07_AIDO.Cell.md §4)",
    'seed_used': '1', 'n_test_conditions': len(test_conds),
    'primary_metric': 'MSE on top-20 DE genes (fork inference.compute_metrics mse_de), mean over conditions per Table 4 column',
    'primary_metric_direction': 'lower_is_better',
    'subgroup_definition': "fork DataSplitter subgroup['test_subgroup']; Table 4 column map = {1 Unseen: unseen_single, 0/2 Unseen: combo_seen2, 1/2 Unseen: combo_seen1, 2/2 Unseen: combo_seen0} (RBA interpretation, unconfirmed)",
    'de20_idx_definition': "np.where(var_names.isin(uns['rank_genes_groups_cov_all'][condition_name][:20]))[0] -- positional (var order), as in gears/pertdata.py L341. DE recomputed on ALL data incl. test.",
    'pred_names': {'AIDO.Cell': 'AIDO.Cell(100M)+GEARS, RBA re-implementation (frozen GB.Cell-100M hidden states as GEARS gene embeddings), batch 30 / lr 1e-2 / 15 epochs / seed 1, best epoch 7',
                   'GEARS': 'GEARS baseline (scFoundation fork run_singlecell_norman.sh settings: epochs 20, batch 10, hidden 128, lr 1e-3, seed 1)'},
    'pred_sources': {
        'AIDO.Cell': str(RUN / 'aido_bs30_lr1e-2_seed1/rba_test_results.pkl') + " key mean_pred",
        'GEARS': str(RUN / 'gears_baseline_seed1/rba_test_results.pkl') + " key mean_pred",
        'AdditiveSingle': 'recomputed with scripts/rba_additive.py (train scope, mode="set")',
        'AdditiveRegression': 'recomputed with scripts/rba_additive.py (train scope, mode="set", lambda=%s)' % mr['lambda'],
    },
    'not_included': {
        'scFoundation(100M)+GEARS': 'reported values only; never run inside paper 07 (statistical decision recorded in docs/audits/07_AIDO.Cell.md §1/§5.1). 05 scFoundation predictions were deliberately NOT reused (different environment and control-cell assignment).',
        'gears_baseline_seed1_torch1': 'second GEARS run made only for the training-RNG check (docs/audits/07_AIDO.Cell.md); not part of the main comparison.',
    },
    'ctrl_note': 'ctrl_train == ctrl_eval: all 7,275 control cells belong to train.',
    'additive_recompute_check': {
        'vs_stored_predictions_/data/rba/runs/07_AIDO.Cell/additive_preds_train.pkl': store_chk,
        'applicability_counts': chk,
        'stored_mean_truth_vs_recomputed_y_true_max_abs': truth_chk,
    },
    'metric_check': {'mse_de_recomputed_from_this_npz_vs_results/07_AIDO.Cell/per_condition_all.tsv': metric_chk},
    'regression_fit': {'lambda': mr['lambda'], 'rank': mr['rank'], 'n_params': mr['n_params'],
                       'n_train_conditions_canonical': len(train_pb)},
    'deviations': ['Only the train-scope additive models (Phase 3 primary analysis) are exported.',
                   'Additive predictions are NaN on non-applicable conditions.'],
    'unconfirmed': ['Table 4 column <-> subgroup mapping.',
                    'AIDO.Cell embedding extraction layer / injection point / epochs (original integration code is not public).'],
}
json.dump(side, open(OUT / '07_AIDO.Cell.json', 'w'), indent=1, ensure_ascii=False)
print('wrote', OUT / '07_AIDO.Cell.json')
