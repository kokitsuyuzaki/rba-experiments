"""Phase 4A (Metric Audit) export for paper 05 scFoundation.

Reads Phase 2/3 outputs only (never writes into them) and produces
  results/phase4/metric_audit/preds/05_scFoundation.npz  (+ .json sidecar)
Expression space, evaluation genes, split and subgroups are exactly the originals
(scFoundation GEARS fork, 19,264 genes, log1p-normalised, simulation seed 1, GO-filtered load() path).

Run: OMP_NUM_THREADS=4 /data/conda/envs/rba-additive/bin/python scripts/papers/05_scFoundation/phase4a_export.py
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
RUN = Path('/data/rba/runs/05_scFoundation')
DATA_NAME = 'gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
DDIR = Path('/data/rba/processed/05_scFoundation/data') / DATA_NAME
RES = REPO / 'results/05_scFoundation'
OUT = REPO / 'results/phase4/metric_audit/preds'
OUT.mkdir(parents=True, exist_ok=True)

MODEL_RUNS = {'scFoundation': RUN / 'scfoundation_seed1', 'GEARS': RUN / 'gears_baseline_seed1'}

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
keep = adata.obs.condition.astype(str).isin(all_split).values   # == PertData.load() GO filter
adata = adata[keep].copy()
X = sp.csr_matrix(adata.X)
cond = adata.obs.condition.astype(str).to_numpy()
var_names = np.asarray(adata.var_names).astype(str)
gene_name = np.asarray(adata.var.gene_name).astype(str)
G = len(gene_name)
print('adata', adata.shape, 'conditions', len(set(cond)))


def cond_mean(c):
    m = cond == c
    return np.asarray(X[m].mean(0)).ravel().astype(np.float32)


means = {c: cond_mean(c) for c in sorted(set(cond))}
ctrl_mean = means['ctrl'].astype(np.float32)   # all ctrl cells; ctrl belongs to train (DataSplitter)

y_true = np.stack([means[c] for c in test_conds]).astype(np.float32)
n_cells = np.array([int((cond == c).sum()) for c in test_conds], dtype=np.int64)
sg = np.array([cond2sg.get(c, 'n/a') for c in test_conds])

# ---------------------------------------------------------------- top-20 DE indices (exactly as PertData.create_cell_graph_dataset)
cname = dict(zip(adata.obs.condition.astype(str), adata.obs.condition_name.astype(str)))
de20 = np.full((len(test_conds), 20), -1, dtype=np.int64)
for i, c in enumerate(test_conds):
    de = np.array(adata.uns['rank_genes_groups_cov_all'][cname[c]][:20])
    idx = np.where(np.isin(var_names, de))[0]
    de20[i, :len(idx)] = idx[:20]
print('de20 complete rows:', int((de20 >= 0).all(1).sum()), '/', len(test_conds))

# ---------------------------------------------------------------- model predictions
preds = {}
for name, d in MODEL_RUNS.items():
    f = d / 'test_res_best/pred_mean_by_pert.npy'
    if not f.exists():
        print('missing', f)
        continue
    pm = np.load(f, mmap_mode='r')
    labels = np.load(d / 'test_res_best/pred_mean_perts.npy', allow_pickle=True)
    pos = {str(l): i for i, l in enumerate(labels)}
    assert set(pos) == set(test_conds), (name, len(pos))
    preds[name] = np.stack([np.asarray(pm[pos[c]], dtype=np.float32) for c in test_conds])

# ---------------------------------------------------------------- additive models (Phase 3 settings: train scope, mode='set')
msk = np.isin(cond, train_conds)
train_pb = ra.pseudobulk(X[msk], cond[msk], genes=list(var_names), mode='set')
ra.assert_disjoint(train_conds, test_conds, mode='set')
ms = ra.fit_additive_single(train_pb)
mr = ra.fit_additive_regression(train_pb, lambdas=(0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0), n_folds=5, seed=0)
ps, oks = ra.predict_additive_single(ms, test_conds)
pr, okr = ra.predict_additive_regression(mr, test_conds)
print('lambda', mr['lambda'], mr['lambda_selection'], 'rank', mr['rank'], '/', mr['n_params'],
      '| single applicable', int(oks.sum()), '| reg estimable', int(okr.sum()))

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

# cross-check applicability against Phase 3 table
a3 = pd.read_csv(RES / 'applicability_per_condition_train.tsv', sep='\t').set_index('condition_label')
chk_s = bool((a3.loc[test_conds, 'additive_single_applicable'].to_numpy() == app_s).all())
chk_r = bool((a3.loc[test_conds, 'additive_regression_estimable'].to_numpy() == app_r).all())
print('applicability matches Phase 3:', chk_s, chk_r)

# ---------------------------------------------------------------- verify recomputed additive predictions against Phase 3 metrics
per = pd.read_csv(RES / 'per_condition_metrics.tsv', sep='\t')
diffs = {}
for mname, key, arr in [('Additive-Single|train', 'AdditiveSingle', pred_as),
                        ('Additive-Regression|train', 'AdditiveRegression', pred_ar)]:
    ref = per[per.method_scope == mname].set_index('condition')
    d = []
    for i, c in enumerate(test_conds):
        if c not in ref.index or not np.isfinite(arr[i]).all():
            continue
        idx = de20[i][de20[i] >= 0]
        mse_de = float(((arr[i, idx] - y_true[i, idx]) ** 2).mean())
        d.append(abs(mse_de - float(ref.loc[c, 'mse_de'])) / max(abs(float(ref.loc[c, 'mse_de'])), 1e-12))
    diffs[key] = {'n': len(d), 'max_rel_diff_mse_de': float(np.max(d)) if d else None}
print('additive recompute check:', diffs)

# also verify the stored model predictions reproduce Phase 3 mse_de
model_chk = {}
for name in ['scFoundation', 'GEARS']:
    if name not in preds:
        continue
    ref = per[per.method_scope == ('scFoundation|model' if name == 'scFoundation' else 'GEARS (baseline)|model')].set_index('condition')
    d = []
    for i, c in enumerate(test_conds):
        idx = de20[i][de20[i] >= 0]
        mse_de = float(((preds[name][i, idx] - y_true[i, idx]) ** 2).mean())
        d.append(abs(mse_de - float(ref.loc[c, 'mse_de'])) / max(abs(float(ref.loc[c, 'mse_de'])), 1e-12))
    model_chk[name] = {'n': len(d), 'max_rel_diff_mse_de': float(np.max(d))}
print('model prediction check:', model_chk)

# ---------------------------------------------------------------- train means
train_means = np.stack([means[c] for c in train_conds]).astype(np.float32)

npz = {
    'genes': gene_name,
    'gene_ids': var_names,
    'conditions': np.array(test_conds),
    'subgroup': sg,
    'y_true': y_true,
    'ctrl_train': ctrl_mean,
    'ctrl_eval': ctrl_mean,
    'applicable_single': app_s,
    'applicable_regression': app_r,
    'n_cells': n_cells,
    'de20_idx': de20,
    'train_means': train_means,
    'train_conditions': np.array(train_conds),
}
for k, v in preds.items():
    npz['pred__' + k] = v
np.savez_compressed(OUT / '05_scFoundation.npz', **npz)
print('wrote', OUT / '05_scFoundation.npz', os.path.getsize(OUT / '05_scFoundation.npz'))

side = {
    'paper_id': '05', 'method': 'scFoundation',
    'dataset': 'Norman2019, scFoundation re-processed h5ad (figshare 24049200 file 44477939), 19,264 genes, GO-filtered 84,143 cells / 225 conditions',
    'expression_space': 'log1p-normalised values as stored in the fork perturb_processed.h5ad (expm1 row sums ~9,300; normalisation constant unconfirmed). No transformation applied.',
    'split': "scFoundation GEARS fork DataSplitter 'simulation', seed=1, train_gene_set_size=0.75, combo_seen2_train_frac=0.75, created through the load() (GO-filtered) path",
    'seed_used': '1',
    'n_test_conditions': len(test_conds),
    'primary_metric': 'MSE on top-20 DE genes (fork inference.compute_metrics mse_de), simple mean within subgroup (Fig. 5b)',
    'primary_metric_direction': 'lower_is_better',
    'subgroup_definition': "fork DataSplitter subgroup['test_subgroup'] (combo_seen0/1/2, unseen_single)",
    'de20_idx_definition': "np.where(var_names.isin(uns['rank_genes_groups_cov_all'][condition_name][:20]))[0] -- positional (var order), NOT DE rank order; identical to PertData.create_cell_graph_dataset (gears/pertdata.py L341). DE genes were recomputed by the fork on ALL data incl. test.",
    'pred_sources': {
        'scFoundation': str(RUN / 'scfoundation_seed1/test_res_best/pred_mean_by_pert.npy') + ' (per-condition mean over test cells of the best-epoch model prediction)',
        'GEARS': str(RUN / 'gears_baseline_seed1/test_res_best/pred_mean_by_pert.npy'),
        'AdditiveSingle': 'recomputed with scripts/rba_additive.py (train scope, mode="set")',
        'AdditiveRegression': 'recomputed with scripts/rba_additive.py (train scope, mode="set", lambda=%s by 5-fold CV inside train)' % mr['lambda'],
    },
    'ctrl_note': 'ctrl_train == ctrl_eval: all control cells belong to train (DataSplitter maps ctrl to train); fork deeper_analysis also uses the adata-wide control mean.',
    'additive_recompute_check': {
        'applicability_matches_phase3_train': {'single': chk_s, 'regression': chk_r},
        'mse_de_vs_results/05_scFoundation/per_condition_metrics.tsv': diffs,
    },
    'model_prediction_check': {'mse_de_vs_per_condition_metrics.tsv': model_chk},
    'regression_fit': {'lambda': mr['lambda'], 'rank': mr['rank'], 'n_params': mr['n_params'],
                       'n_train_conditions_canonical': len(train_pb)},
    'deviations': [
        'Only the train-scope additive models are exported (Phase 3 primary analysis). The train+val sensitivity analysis is not in this npz.',
        'pred__* for the additive models are NaN on conditions where the model is not applicable.',
    ],
    'unconfirmed': [
        'Normalisation constant of the fork expression values (expm1 row sums ~9,300, not exactly 1e4).',
        'The original control-cell assignment (the fork calls np.random.randint without a seed); RBA used np.random.seed(0).',
    ],
}
json.dump(side, open(OUT / '05_scFoundation.json', 'w'), indent=1, ensure_ascii=False)
print('wrote', OUT / '05_scFoundation.json')
