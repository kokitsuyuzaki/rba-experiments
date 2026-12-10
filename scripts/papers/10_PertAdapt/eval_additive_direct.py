"""Sensitivity variant (副): additive predictions evaluated as pseudobulk directly (pred mean = ŷ(P)),
truth = mean of all cells of the condition (= PertAdapt's y), DE = official top-20 from uns['rank_genes_groups_cov_all'].
No-Change(direct) = training control mean. Metric = PertAdapt compute_metrics formulas (sklearn MSE, scipy pearsonr, NaN->0).
Runs for seeds 1-5 using split_precheck pkl (official DataSplitter, same inputs). env: rba-additive.
"""
import sys, pickle, numpy as np, pandas as pd, anndata as ad
sys.path.insert(0, '/home/ubuntu/rba-experiments/scripts'); import rba_additive as ra
from scipy.stats import pearsonr
a = ad.read_h5ad('/data/rba/raw/pertadapt_onedrive/norman/perturb_processed.h5ad')
g2g = pickle.load(open('/data/rba/raw/gears/gene2go_all.pkl', 'rb')); pn = set(g2g)
def f(c):
    if c == 'ctrl': return True
    x, y = c.split('+'); return (x == 'ctrl') + (y == 'ctrl') + (x in pn) + (y in pn) == 2
a = a[a.obs.condition.astype(str).apply(f).values].copy()
cond = a.obs.condition.astype(str).values; genes = list(a.var_names)
c2n = dict(zip(a.obs.condition.astype(str), a.obs.condition_name.astype(str)))
allm = ra.pseudobulk(a.X, cond, genes=genes, mode='positional')  # positional just to keep labels distinct for truth
def truth(p): return allm.loc[[ra.canonical_condition(p, mode='positional')]].iloc[0].to_numpy()
def de_idx(p): return np.where(a.var_names.isin(np.array(a.uns['rank_genes_groups_cov_all'][c2n[p]][:20])))[0]
def met(pred, t, de):
    r = {'mse': np.mean((pred - t) ** 2), 'pearson': pearsonr(pred, t)[0],
         'mse_de': np.mean((pred[de] - t[de]) ** 2), 'pearson_de': pearsonr(pred[de], t[de])[0]}
    return {k: (0 if np.isnan(v) else v) for k, v in r.items()}
rows = []
for s in range(1, 6):
    d = pickle.load(open(f'/data/rba/processed/10_PertAdapt/split_precheck/seed{s}.pkl', 'rb'))
    sc = d['set2conditions']; sg = {p: k for k, v in d['subgroup']['test_subgroup'].items() for p in v}; test = sc['test']
    for scope, tr in [('train', sc['train']), ('train+val', sc['train'] + sc['val'])]:
        m = np.isin(cond, tr); tm = ra.pseudobulk(a.X[m], cond[m], genes=genes, mode='set')
        ctrl = tm.loc[[()]].iloc[0].to_numpy()
        ps, oks = ra.predict_additive_single(ra.fit_additive_single(tm), test)
        mr = ra.fit_additive_regression(tm, seed=0); pr, okr = ra.predict_additive_regression(mr, test)
        for name, P, ok in [('Additive-Single', ps, oks), ('Additive-Regression', pr, okr)]:
            for i, p in enumerate(test):
                if ok.iloc[i]:
                    rows.append({'seed': s, 'method': name + '(direct)', 'scope': scope, 'pert': p, 'subgroup': sg[p], 'lambda': mr['lambda'] if 'Reg' in name else np.nan, **met(P.iloc[i].to_numpy(), truth(p), de_idx(p))})
        if scope == 'train':
            for p in test:
                rows.append({'seed': s, 'method': 'No-Change(direct, train ctrl mean)', 'scope': scope, 'pert': p, 'subgroup': sg[p], **met(ctrl, truth(p), de_idx(p))})
    print(s, flush=True)
pd.DataFrame(rows).to_csv('/home/ubuntu/rba-experiments/results/10_PertAdapt/per_condition_metrics_direct_seeds1-5.tsv', sep='\t', index=False)
