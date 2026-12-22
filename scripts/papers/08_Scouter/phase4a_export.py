"""Phase 4A (Metric Audit) export for paper 08 Scouter.

Reads Phase 2/3 outputs only and writes
  results/phase4/metric_audit/preds/08_Scouter.npz (+ .json)

Scope of the export: the Scouter split, seed/split 1 (the primary analysis of Phase 3 pools splits 1-5;
per EXPORT_SPEC one split is exported). Comparator predictions (GEARS, biolord) published by the authors
were produced on the *GEARS* split, so they only exist for part of these conditions -- see the sidecar.

Run: OMP_NUM_THREADS=4 /data/conda/envs/rba-additive/bin/python scripts/papers/08_Scouter/phase4a_export.py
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
PROC = Path('/data/rba/processed/08_Scouter')
RUN_MAIN = Path('/data/rba/runs/08_Scouter/scouter_scelmo')
RUN_GP = Path('/data/rba/runs/08_Scouter/scouter_genept_v1')
RUN_GS = Path('/data/rba/runs/08_Scouter/scouter_scelmo_gears_split')
DEP = Path('/data/rba/raw/scouter_zenodo17239635/scouter_deposit')
RES = REPO / 'results/08_Scouter'
OUT = REPO / 'results/phase4/metric_audit/preds'
OUT.mkdir(parents=True, exist_ok=True)
SPLIT = 1
SUBS = ['seen0', 'seen1', 'seen2']

import anndata as ad  # noqa: E402

adata = ad.read_h5ad(PROC / 'gears_data/norman/perturb_processed.h5ad')
X = sp.csr_matrix(adata.X)
lab_raw = adata.obs.condition.astype(str).to_numpy()
gene_name = np.asarray(adata.var.gene_name).astype(str)
var_names = np.asarray(adata.var_names).astype(str)
G = len(gene_name)
print('adata', adata.shape)


def srt(label):
    return '+'.join(sorted(label.split('+')))


lab = np.array([srt(c) for c in lab_raw])          # Scouter condition_sort
means = {c: np.asarray(X[lab == c].mean(0)).ravel().astype(np.float32) for c in sorted(set(lab))}
ctrl_mean = means['ctrl']                           # all control cells == Scouter ctrl_adata (ctrl is in train)

# ---------------------------------------------------------------- split (Scouter subgroup(), seed 1)
t = pd.read_csv(PROC / f'scouter_split_table_{SPLIT}.tsv', sep='\t', index_col=0)
test_conds = [srt(c) for c in t[t.group == 'test'].index]
test_sg = list(t[t.group == 'test'].subgroup)
train_conds = [srt(c) for c in t[t.group == 'train'].index] + ['ctrl']
print('scouter split', SPLIT, ': train', len(train_conds), 'test', len(test_conds))

y_true = np.stack([means[c] for c in test_conds]).astype(np.float32)
n_cells = np.array([int((lab == c).sum()) for c in test_conds], dtype=np.int64)
sg = np.array(test_sg)

# ---------------------------------------------------------------- evaluation genes (published degs_all)
DEG = pickle.load(open(DEP / 'results/degs_all.pkl', 'rb'))['norman']
de20 = np.full((len(test_conds), 20), -1, dtype=np.int64)
ndeg = []
for i, c in enumerate(test_conds):
    d = np.asarray(DEG[c], dtype=int)
    de20[i, :len(d)] = d[:20]
    ndeg.append(len(d))
print('n_deg distribution:', pd.Series(ndeg).value_counts().to_dict())

# ---------------------------------------------------------------- predictions
preds = {}
pm = pd.read_pickle(RUN_MAIN / f'pred_means_{SPLIT}.pkl')
pm.index = [srt(c) for c in pm.index]
assert set(pm.index) == set(test_conds)
preds['Scouter'] = np.stack([pm.loc[c].to_numpy(dtype=np.float32) for c in test_conds])
if (RUN_GP / f'pred_means_{SPLIT}.pkl').exists():
    g = pd.read_pickle(RUN_GP / f'pred_means_{SPLIT}.pkl')
    g.index = [srt(c) for c in g.index]
    preds['Scouter_GenePTv1'] = np.stack([g.loc[c].to_numpy(dtype=np.float32) if c in g.index
                                          else np.full(G, np.nan, np.float32) for c in test_conds])

# published comparators (GEARS split!) -- full-gene mean vectors in the deposit pkls
EXCLUDE = ['GARS', 'WDR61', 'C12orf45', 'INTS2', 'POLR2B', 'ZNF720', 'PRELID3B', 'C5orf30', 'SPATA5L1']
ambiguous = {}
for meth in ['GEARS', 'biolord']:
    raw = {}
    for subdir in ['unseen_single', 'combo_seen0', 'combo_seen1', 'combo_seen2']:
        f = DEP / f'results/{meth}/{meth}_norman_{subdir}_{SPLIT}.pkl'
        if not f.exists():
            continue
        d = pickle.load(open(f, 'rb'))
        for k, v in d.items():
            if any(x in k for x in EXCLUDE):
                continue
            pk = k.split('_')[1] if meth == 'biolord' else k
            raw.setdefault(srt(pk), []).append(np.asarray(v['Pred'], dtype=np.float32))
    # 'A+ctrl' and 'ctrl+A' are separate raw labels in the GEARS split: the published prediction is per raw
    # label, so the canonical (Scouter) label is ambiguous for those -> leave them out instead of picking one.
    P = {k: v[0] for k, v in raw.items() if len(v) == 1}
    amb = sorted(k for k, v in raw.items() if len(v) > 1)
    ambiguous[meth] = amb
    preds[meth] = np.stack([P.get(c, np.full(G, np.nan, np.float32)) for c in test_conds])
    print(meth, 'published predictions available for', int(np.isfinite(preds[meth]).all(1).sum()), '/', len(test_conds),
          'of the Scouter-split test conditions (unambiguous canonical labels in GEARS split %d:' % SPLIT, len(P),
          '; ambiguous (two raw labels):', len(amb), ')')
in_gears_split_test = np.isfinite(preds['GEARS']).all(1)

# ---------------------------------------------------------------- additive models (train scope, mode='set')
tr_keys = sorted({ra.canonical_condition(c) for c in train_conds}, key=str)
MEANS = ra.pseudobulk(X, lab_raw, genes=list(var_names), mode='set')
POS = {k: i for i, k in enumerate(MEANS.index)}
tm = MEANS.iloc[[POS[k] for k in tr_keys]].copy()
tm.attrs['mode'] = 'set'
te_keys = [ra.canonical_condition(c) for c in test_conds]
ra.assert_disjoint(tm.index, te_keys)
ms = ra.fit_additive_single(tm)
mr = ra.fit_additive_regression(tm, lambdas=(0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0), n_folds=5, seed=0)
ps, oks = ra.predict_additive_single(ms, te_keys)
pr, okr = ra.predict_additive_regression(mr, te_keys)
print('lambda', mr['lambda'], 'rank', mr['rank'], '/', mr['n_params'])

is_combo = np.array([len([x for x in c.split('+') if x != 'ctrl']) == 2 for c in test_conds])
app_s = np.array([bool(oks.iloc[i]) for i in range(len(test_conds))]) & is_combo
app_r = np.array([bool(okr.iloc[i]) for i in range(len(test_conds))]) & is_combo
pred_as = np.full((len(test_conds), G), np.nan, dtype=np.float32)
pred_ar = np.full((len(test_conds), G), np.nan, dtype=np.float32)
for i in range(len(test_conds)):
    if app_s[i]:
        pred_as[i] = ps.iloc[i].to_numpy(dtype=np.float32)
    if app_r[i]:
        pred_ar[i] = pr.iloc[i].to_numpy(dtype=np.float32)
preds['AdditiveSingle'] = pred_as
preds['AdditiveRegression'] = pred_ar

a3 = pd.read_csv(RES / 'applicability.tsv', sep='\t')
a3 = a3[(a3.scheme == 'scouter_split') & (a3.split_or_seed == SPLIT) & (a3.info_scope == 'train')]
cnt = {'phase3_single': int(a3.n_single_applicable.sum()), 'now_single': int(app_s.sum()),
       'phase3_regression': int(a3.n_regression_estimable.sum()), 'now_regression': int(app_r.sum())}
print('applicability (scouter split 1, train scope, combos):', cnt)

# ---------------------------------------------------------------- metric check vs Phase 3 per-condition values
from sklearn.metrics import mean_squared_error as skmse  # noqa: E402
from scipy import stats  # noqa: E402


def normmse_pcc(i, p):
    de = de20[i][de20[i] >= 0]
    tr, ct, pp = y_true[i][de].astype(np.float64), ctrl_mean[de].astype(np.float64), p[de].astype(np.float64)
    return skmse(tr, pp) / skmse(tr, ct), 1 - stats.pearsonr(tr - ct, pp - ct)[0]


perf = pd.read_csv(RES / 'per_condition_metrics.tsv.gz', sep='\t')
chk = {}
for meth, key, sel in [('Additive-Single', 'AdditiveSingle', dict(scheme='scouter_split', scope='train')),
                       ('Additive-Regression', 'AdditiveRegression', dict(scheme='scouter_split', scope='train')),
                       ('Scouter (RBA re-run)', 'Scouter', dict(scheme='scouter_split')),
                       ('GEARS', 'GEARS', dict(scheme='gears_split')),
                       ('biolord', 'biolord', dict(scheme='gears_split'))]:
    sub = perf[(perf.Method == meth) & (perf.split == SPLIT)]
    for k, v in sel.items():
        if k in sub.columns:
            sub = sub[sub[k] == v]
    if len(sub) == 0:
        chk[meth] = 'no Phase 3 rows found'
        continue
    sub = sub.drop_duplicates('cond', keep=False)   # drop canonical labels with two raw-label rows
    ref = sub.set_index('cond')
    dn, dp = [], []
    for i, c in enumerate(test_conds):
        if c not in ref.index or not np.isfinite(preds[key][i]).all():
            continue
        r = ref.loc[c]
        nm, pc = normmse_pcc(i, preds[key][i])
        dn.append(abs(nm - float(r['NormMSE'])) / max(abs(float(r['NormMSE'])), 1e-12))
        dp.append(abs(pc - float(r['1-PCC'])) / max(abs(float(r['1-PCC'])), 1e-12))
    chk[meth] = {'n': len(dn), 'max_rel_diff_NormMSE': float(np.max(dn)) if dn else None,
                 'max_rel_diff_1-PCC': float(np.max(dp)) if dp else None}
print('metric check:', chk)

train_means = np.stack([means[c] for c in train_conds]).astype(np.float32)

npz = {
    'genes': gene_name, 'gene_ids': var_names,
    'conditions': np.array(test_conds), 'subgroup': sg,
    'y_true': y_true, 'ctrl_train': ctrl_mean, 'ctrl_eval': ctrl_mean,
    'applicable_single': app_s, 'applicable_regression': app_r,
    'n_cells': n_cells, 'de20_idx': de20,
    'in_gears_split_test': in_gears_split_test,
    'train_means': train_means, 'train_conditions': np.array(train_conds),
}
for k, v in preds.items():
    npz['pred__' + k] = v
np.savez_compressed(OUT / '08_Scouter.npz', **npz)
print('wrote', OUT / '08_Scouter.npz', os.path.getsize(OUT / '08_Scouter.npz'))

side = {
    'paper_id': '08', 'method': 'Scouter',
    'dataset': 'GEARS Norman perturb_processed.h5ad (Dataverse 6154020, md5 0b7f5cd2...), 91,205 cells x 5,045 genes',
    'expression_space': 'GEARS-preprocessed log-normalised values (expm1 row sums are not constant; normalisation details unconfirmed). No transformation applied.',
    'split': 'Scouter subgroup() split, seed/split %d (the paper pools splits 1-5; only split %d is exported per EXPORT_SPEC)' % (SPLIT, SPLIT),
    'seed_used': str(SPLIT), 'n_test_conditions': len(test_conds),
    'condition_labels': "Scouter condition_sort, i.e. '+'.join(sorted(label.split('+'))) -- 'ctrl+A' and 'A+ctrl' are the same condition.",
    'primary_metric': 'NormMSE = MSE(true,pred)/MSE(true,ctrl) and 1-PCC = 1 - pearson(true-ctrl, pred-ctrl) on the published top-20 non-dropout DEGs with the perturbed genes removed; pooled median over conditions of 5 splits (Fig. 2e,f)',
    'primary_metric_direction': 'lower_is_better',
    'subgroup_definition': "Scouter subgroup(): single / seen0 / seen1 / seen2 (number of constituent single perturbations in train_single). NOTE: Scouter's seen1/seen0 is not the same difficulty as GEARS seen1/seen0 (docs/audits/08_Scouter.md §4).",
    'de20_idx_definition': "published results/degs_all.pkl['norman'][condition] = top-20 non-dropout DEG indices (computed on ALL data) minus the perturbed genes -> 18-20 entries, padded with -1.",
    'pred_names': {
        'Scouter': 'RBA re-run with the official code (scELMo embeddings, split %d), mean of 300 predicted cells' % SPLIT,
        'Scouter_GenePTv1': 'sensitivity analysis with GenePT V1 embeddings (the Methods text names GenePT, the code uses scELMo)',
        'GEARS': 'authors-published prediction (Zenodo deposit), trained/evaluated on the GEARS simulation split -- NOT the Scouter split',
        'biolord': 'authors-published prediction (Zenodo deposit), GEARS simulation split',
    },
    'comparator_split_warning': (
        'pred__GEARS and pred__biolord come from the GEARS simulation split (seed %d), whose test set differs from '
        'the Scouter split. They are therefore NaN for most conditions in this file. The boolean key '
        'in_gears_split_test marks the %d/%d conditions that also belong to the GEARS-split test set and thus carry '
        'comparator predictions. Comparing Scouter with GEARS/biolord across these two test sets is NOT like-for-like '
        '(docs/audits/08_Scouter.md §4). In addition, the published comparator predictions are stored per RAW GEARS '
        'label, so a canonical (condition_sort) label that has both "A+ctrl" and "ctrl+A" in the GEARS-split test set '
        'is ambiguous; those canonical labels were left as NaN rather than picking one. Ambiguous labels: %s'
        % (SPLIT, int(in_gears_split_test.sum()), len(test_conds), ambiguous)),
    'pred_sources': {
        'Scouter': str(RUN_MAIN / f'pred_means_{SPLIT}.pkl'),
        'Scouter_GenePTv1': str(RUN_GP / f'pred_means_{SPLIT}.pkl'),
        'GEARS': str(DEP / f'results/GEARS/GEARS_norman_<subgroup>_{SPLIT}.pkl') + " key 'Pred'",
        'biolord': str(DEP / f'results/biolord/biolord_norman_<subgroup>_{SPLIT}.pkl') + " key 'Pred'",
        'AdditiveSingle': 'recomputed with scripts/rba_additive.py (train scope, mode="set")',
        'AdditiveRegression': 'recomputed with scripts/rba_additive.py (train scope, mode="set", lambda=%s)' % mr['lambda'],
    },
    'not_included': {
        'Scouter (published predictions)': 'deposit results/Scouter/Scouter_norman_%d.pkl stores predicted cells only on the DEG columns (key DE_idx), so no full-gene mean vector can be exported.' % SPLIT,
        'Scouter (GEARS split, additional analysis)': str(RUN_GS) + ' -- additional analysis (docs/audits/08_Scouter.md §7b), not part of the main comparison.',
        'splits 2-5': 'pred_means_{2..5}.pkl exist under the same run directories; the primary analysis pools all five splits.',
    },
    'ctrl_note': 'ctrl_train == ctrl_eval == mean over all 7,353 control cells (ctrl belongs to every split in Scouter; Scouter.evaluate uses ctrl_adata).',
    'applicability_note': 'applicable_* is forced to False on single-gene test labels (the additive models are only compared on 2-gene combinations).',
    'additive_recompute_check': {'applicability_counts_scouter_split_%d_train' % SPLIT: cnt,
                                 'NormMSE / 1-PCC vs results/08_Scouter/per_condition_metrics.tsv.gz': chk},
    'regression_fit': {'lambda': mr['lambda'], 'rank': mr['rank'], 'n_params': mr['n_params'],
                       'n_train_conditions_canonical': len(tm)},
    'deviations': ['Only split %d and only the train-scope additive models are exported.' % SPLIT,
                   'Additive predictions are NaN on non-applicable conditions.'],
    'unconfirmed': ['GEARS preprocessing normalisation details.',
                    'Version of the scELMo embedding file used by the authors (Google Drive, unversioned).',
                    'Why deposit Scouter_norman_5.pkl disagrees with norman.csv.'],
}
json.dump(side, open(OUT / '08_Scouter.json', 'w'), indent=1, ensure_ascii=False)
print('wrote', OUT / '08_Scouter.json')
