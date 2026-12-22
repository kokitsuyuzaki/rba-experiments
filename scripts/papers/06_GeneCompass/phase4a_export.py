"""Phase 4A (Metric Audit) export for paper 06 GeneCompass.

The original method (GEARS + GeneCompass embedding) is NOT runnable (embeddings / generation procedure
are not public; 2026-12-11 user decision: no independent re-implementation). Therefore this npz contains
NO prediction of the original method -- only the reproduced comparator GEARS (cell-gears 0.0.3) and the
two additive models.

Run: OMP_NUM_THREADS=4 /data/conda/envs/rba-additive/bin/python scripts/papers/06_GeneCompass/phase4a_export.py
"""
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

sys.path.insert(0, '/home/ubuntu/rba-experiments/scripts')
import rba_additive as ra  # noqa: E402

REPO = Path('/home/ubuntu/rba-experiments')
DS = Path('/data/rba/processed/06_GeneCompass/data/norman_by_new_propress')
RUN = Path('/data/rba/runs/06_GeneCompass/gears003_seed1')
RES = REPO / 'results/06_GeneCompass'
OUT = REPO / 'results/phase4/metric_audit/preds'
OUT.mkdir(parents=True, exist_ok=True)

import anndata as ad  # noqa: E402

sets = pd.read_csv(RES / 'split_sets_seed1.tsv', sep='\t')
set_of = dict(zip(sets.condition, sets['set']))
sub_of = dict(zip(sets.condition, sets.test_subgroup.fillna('n/a')))
test_conds = [c for c in sets.condition if set_of[c] == 'test']
train_conds = [c for c in sets.condition if set_of[c] == 'train']
print('train', len(train_conds), 'val', int((sets['set'] == 'val').sum()), 'test', len(test_conds))

adata = ad.read_h5ad(DS / 'perturb_processed.h5ad')
adata = adata[adata.obs.condition.astype(str).isin(set(sets.condition)).values].copy()
X = sp.csr_matrix(adata.X)
cond = adata.obs.condition.astype(str).to_numpy()
var_names = np.asarray(adata.var_names).astype(str)
gene_name = np.asarray(adata.var.gene_name).astype(str)
G = len(gene_name)
v2i = {v: i for i, v in enumerate(var_names)}
print('adata', adata.shape)

means = {c: np.asarray(X[cond == c].mean(0)).ravel().astype(np.float32) for c in sorted(set(cond))}
ctrl_mean = means['ctrl']
y_true = np.stack([means[c] for c in test_conds]).astype(np.float32)
n_cells = np.array([int((cond == c).sum()) for c in test_conds], dtype=np.int64)
sg = np.array([sub_of[c] for c in test_conds])

cname = dict(zip(adata.obs.condition.astype(str), adata.obs.condition_name.astype(str)))
de20 = np.full((len(test_conds), 20), -1, dtype=np.int64)       # rank_genes_groups_cov_all top-20, positional
de20_nd = np.full((len(test_conds), 20), -1, dtype=np.int64)    # top_non_dropout_de_20, DE-list order
for i, c in enumerate(test_conds):
    de = np.array(adata.uns['rank_genes_groups_cov_all'][cname[c]][:20])
    idx = np.where(np.isin(var_names, de))[0]
    de20[i, :len(idx)] = idx[:20]
    nd = [v2i[g] for g in adata.uns['top_non_dropout_de_20'][cname[c]]]
    de20_nd[i, :len(nd)] = nd[:20]
print('de20 complete:', int((de20 >= 0).all(1).sum()), 'de20_nd complete:', int((de20_nd >= 0).all(1).sum()))

# ---------------------------------------------------------------- comparator GEARS predictions
preds = {}
g = pickle.load(open(RUN / 'pred_all_perts.pkl', 'rb'))
preds['GEARS'] = np.stack([np.asarray(g[c], dtype=np.float32) if c in g else np.full(G, np.nan, np.float32)
                           for c in test_conds])
g2 = pickle.load(open(RUN / 'pred_test_loader.pkl', 'rb'))
preds['GEARS_test_loader'] = np.stack([np.asarray(g2[c], dtype=np.float32) if c in g2 else np.full(G, np.nan, np.float32)
                                       for c in test_conds])
print('GEARS predict() covered', int(np.isfinite(preds['GEARS']).all(1).sum()), '/', len(test_conds),
      '| test_loader covered', int(np.isfinite(preds['GEARS_test_loader']).all(1).sum()))

# ---------------------------------------------------------------- additive models (train scope, mode='set')
msk = np.isin(cond, train_conds)
train_pb = ra.pseudobulk(X[msk], cond[msk], genes=list(var_names), mode='set')
ra.assert_disjoint(train_conds, test_conds, mode='set')
ms = ra.fit_additive_single(train_pb)
mr = ra.fit_additive_regression(train_pb, lambdas=(0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0), n_folds=5, seed=0)
ps, oks = ra.predict_additive_single(ms, test_conds)
pr, okr = ra.predict_additive_regression(mr, test_conds)
print('lambda', mr['lambda'], 'rank', mr['rank'], '/', mr['n_params'], '| single', int(oks.sum()), '| reg', int(okr.sum()))

app_s = np.array([bool(oks.iloc[i]) for i in range(len(test_conds))])
app_r = np.array([bool(okr.iloc[i]) for i in range(len(test_conds))])
# additive models are only defined for 2-gene combinations in this audit (single labels are out of scope)
is_combo = np.array([len([x for x in c.split('+') if x != 'ctrl']) == 2 for c in test_conds])
app_s &= is_combo
app_r &= is_combo
pred_as = np.full((len(test_conds), G), np.nan, dtype=np.float32)
pred_ar = np.full((len(test_conds), G), np.nan, dtype=np.float32)
for i in range(len(test_conds)):
    if app_s[i]:
        pred_as[i] = ps.iloc[i].to_numpy(dtype=np.float32)
    if app_r[i]:
        pred_ar[i] = pr.iloc[i].to_numpy(dtype=np.float32)
preds['AdditiveSingle'] = pred_as
preds['AdditiveRegression'] = pred_ar

a3 = pd.read_csv(RES / 'additive_applicability.tsv', sep='\t')
a3t = a3[(a3.scope == 'train') & (a3['set'] == 'test')]
cnt = {'phase3_single': int(a3t.additive_single_applicable.sum()), 'now_single': int(app_s.sum()),
       'phase3_regression': int(a3t.additive_regression_estimable.sum()), 'now_regression': int(app_r.sum())}
print('applicability (test combos, train scope):', cnt)

# ---------------------------------------------------------------- check against Phase 3 metrics
per = pd.read_csv(RES / 'metrics_per_perturbation.tsv', sep='\t')
chk = {}
for meth, key in [('Additive-Single', 'AdditiveSingle'), ('Additive-Regression', 'AdditiveRegression'),
                  ('GEARS(reproduced)', 'GEARS')]:
    ref = per[(per.method == meth) & (per.eval_set == 'E1_test_all_combos')]
    ref = ref[ref.scope.isin(['train'])].set_index('condition').mse_de
    d = []
    for i, c in enumerate(test_conds):
        if c not in ref.index or not np.isfinite(preds[key][i]).all():
            continue
        idx = de20[i][de20[i] >= 0]
        v = float(((preds[key][i, idx] - y_true[i, idx]) ** 2).mean())
        d.append(abs(v - float(ref.loc[c])) / max(abs(float(ref.loc[c])), 1e-12))
    chk[meth] = {'n': len(d), 'max_rel_diff_mse_de': float(np.max(d)) if d else None}
print('metric check vs metrics_per_perturbation.tsv:', chk)

train_means = np.stack([means[c] for c in train_conds]).astype(np.float32)

npz = {
    'genes': gene_name, 'gene_ids': var_names,
    'conditions': np.array(test_conds), 'subgroup': sg,
    'y_true': y_true, 'ctrl_train': ctrl_mean, 'ctrl_eval': ctrl_mean,
    'applicable_single': app_s, 'applicable_regression': app_r,
    'n_cells': n_cells, 'de20_idx': de20, 'de20_nondropout_idx': de20_nd,
    'train_means': train_means, 'train_conditions': np.array(train_conds),
}
for k, v in preds.items():
    npz['pred__' + k] = v
np.savez_compressed(OUT / '06_GeneCompass.npz', **npz)
print('wrote', OUT / '06_GeneCompass.npz', os.path.getsize(OUT / '06_GeneCompass.npz'))

side = {
    'paper_id': '06', 'method': 'GeneCompass',
    'ORIGINAL_METHOD_PREDICTIONS_ABSENT': (
        'This npz contains NO prediction of the original method (GEARS + GeneCompass embedding). '
        'The GEARS embeddings, the 768->64 transformation, the checkpoint (id_only) and the re-processed Norman data '
        'are not public (docs/audits/06_GeneCompass.md §3.1); the user decided on 2026-12-11 not to re-implement them. '
        'Only the reproduced comparator GEARS (cell-gears 0.0.3) and the two additive models are present.'),
    'dataset': 'GEARS Norman (Dataverse 6154020) restricted to the GeneCompass token vocabulary = 3,040 genes (author config gene_list, order identical); RBA-reconstructed, cell selection unconfirmed',
    'expression_space': 'GEARS-preprocessed log-normalised values, column subset to 3,040 genes, NOT re-normalised (assumption, docs/audits/06_GeneCompass.md §3.3)',
    'split': "geares (GEARS 0.0.3) PertData.prepare_split('simulation', seed=1, train_gene_set_size=0.75)",
    'seed_used': '1', 'n_test_conditions': len(test_conds),
    'eval_set': 'E1 = simulation seed-1 test labels (107: 36 single labels + 71 combos). The paper evaluation set is unconfirmed (hypothesis E2 = all 128 combos, docs/audits/06_GeneCompass.md §4).',
    'primary_metric': 'Top-20 DE MSE (GEARS compute_metrics mse_de), Fig. 5b',
    'primary_metric_direction': 'lower_is_better',
    'subgroup_definition': 'GEARS simulation test_subgroup (combo_seen0/1/2, unseen_single); "n/a" for train/val labels (none here)',
    'de20_idx_definition': "np.where(var_names.isin(uns['rank_genes_groups_cov_all'][condition_name][:20]))[0] (positional). Extra key de20_nondropout_idx = [v2i[g] for g in uns['top_non_dropout_de_20'][...]] in DE-list order -- used by the deviation / wrong-direction / Spearman metrics.",
    'pred_names': {'GEARS': 'reproduced comparator, cell-gears 0.0.3, hidden 64, 10 epochs, best epoch 2, via model.predict() (as used for the E1 row of docs/audits/06_GeneCompass.md §5.3)',
                   'GEARS_test_loader': 'same model, predictions through the GEARS test loader (random control-cell pairing); secondary'},
    'pred_sources': {'GEARS': str(RUN / 'pred_all_perts.pkl'),
                     'GEARS_test_loader': str(RUN / 'pred_test_loader.pkl'),
                     'AdditiveSingle': 'recomputed with scripts/rba_additive.py (train scope, mode="set")',
                     'AdditiveRegression': 'recomputed with scripts/rba_additive.py (train scope, mode="set", lambda=%s)' % mr['lambda']},
    'ctrl_note': 'ctrl_train == ctrl_eval: all control cells belong to train.',
    'applicability_note': 'applicable_* is forced to False on single-gene test labels (the additive models are only compared on 2-gene combinations in this audit).',
    'additive_recompute_check': {'applicability_counts_test_combos_train_scope': cnt,
                                 'mse_de_vs_results/06_GeneCompass/metrics_per_perturbation.tsv': chk},
    'regression_fit': {'lambda': mr['lambda'], 'rank': mr['rank'], 'n_params': mr['n_params'],
                       'n_train_conditions_canonical': len(train_pb)},
    'deviations': ['Only the train-scope additive models (Phase 3 primary) are exported.',
                   'Only eval set E1 (seed-1 test) is exported; E2 (all 128 combos) is not.'],
    'unconfirmed': ['Which evaluation set produced the published figures (E1 / E2 / per-perturbation leave-out).',
                    'GeneCompass cell selection and whether the 3,040-gene matrix was re-normalised.',
                    'GEARS comparator settings used by the authors (version, gene set, epochs, hidden size).'],
}
json.dump(side, open(OUT / '06_GeneCompass.json', 'w'), indent=1, ensure_ascii=False)
print('wrote', OUT / '06_GeneCompass.json')
