"""Additive-Single / Additive-Regression / No-Change on PertAdapt's Norman benchmark, evaluated with the
official PertAdapt evaluation function (gears/inference.py compute_metrics) and the official subgroup averaging.

Cell-level construction (experiment_plan v0.3 §5.0): for every test cell, the same paired control cell that the
PertAdapt model receives (cell_graphs.pkl, x[:-1]) + predicted shift (ŷ(P) − ȳ_ctrl_train).
compute_metrics only uses the per-condition mean over cells, so one pseudo-row per condition holding the cell
mean is passed (mathematically identical).
Usage (env rba-pertadapt, cwd = code/scFoundation/PertAdapter):
  python eval_additive.py <seed> <out_dir> [pertadapt_result_dir]
"""
import sys, os, pickle, json
sys.path.insert(0, os.getcwd())
sys.path.insert(0, '/home/ubuntu/rba-experiments/scripts')
import numpy as np, pandas as pd, scanpy as sc
from gears.inference import compute_metrics
import rba_additive as ra

DATA = '/data/rba/processed/10_PertAdapt/data/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
seed = int(sys.argv[1]); out = sys.argv[2]; pa_dir = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(out, exist_ok=True)
split = pickle.load(open(f'{DATA}/splits/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount_simulation_{seed}_0.75.pkl', 'rb'))
subgroup = pickle.load(open(f'{DATA}/splits/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount_simulation_{seed}_0.75_subgroup.pkl', 'rb'))
ad = sc.read_h5ad(f'{DATA}/perturb_processed.h5ad')
# official GO filter (pertdata.load): conditions with genes not in gene2go are dropped
from gears.utils import filter_pert_in_go
g2g = pickle.load(open('/data/rba/processed/10_PertAdapt/data/gene2go.pkl', 'rb'))
pert_names = np.unique(list(g2g.keys()))
keep = ad.obs.condition.apply(lambda x: filter_pert_in_go(x, pert_names)).values
ad = ad[keep].copy()
genes = ad.var_names.values
cond = ad.obs.condition.astype(str).values
test = list(split['test']); train = list(split['train']); val = list(split['val'])

# --- paired control means + DE idx from the cell graphs actually used by PertAdapt
cache = f'/data/rba/cache/10_PertAdapt/paired_ctrl_means.pkl'
if os.path.exists(cache):
    pc = pickle.load(open(cache, 'rb'))
else:
    cg = pickle.load(open(f'{DATA}/data_pyg/cell_graphs.pkl', 'rb'))
    pc = {}
    for p, lst in cg.items():
        if p == 'ctrl':
            continue
        X = np.stack([d.x.numpy().ravel()[:-1] for d in lst])
        Y = np.stack([np.asarray(d.y).ravel() for d in lst])
        pc[p] = {'x_mean': X.mean(0), 'y_mean': Y.mean(0), 'n': len(lst), 'de_idx': np.asarray(lst[0].de_idx)}
    del cg
    pickle.dump(pc, open(cache, 'wb'))

# --- training pseudobulks (set mode: model input is a gene set; A+ctrl == ctrl+A)
import scipy.sparse as sp
def means(conds_scope):
    m = np.isin(cond, conds_scope)
    return ra.pseudobulk(ad.X[m], cond[m], genes=list(genes), mode='set')

res_rows, per_cond, appl_all = [], [], []
for scope_name, scope in [('train', train), ('train+val', train + val)]:
    ra.assert_disjoint(scope, test)
    tm = means(scope)
    ctrl_mean = tm.loc[[()]].iloc[0].to_numpy()
    m_s = ra.fit_additive_single(tm)
    m_r = ra.fit_additive_regression(tm, seed=0)
    ps, oks = ra.predict_additive_single(m_s, test)
    pr, okr = ra.predict_additive_regression(m_r, test)
    appl = ra.applicability_table(scope, test); appl['scope'] = scope_name
    appl_all.append(appl)
    meta = {'scope': scope_name, 'lambda': m_r['lambda'], 'lambda_selection': m_r['lambda_selection'],
            'cv_loss': {str(k): v for k, v in m_r['cv_loss'].items()}, 'rank': m_r['rank'], 'n_params': m_r['n_params'],
            'n_train_conditions': len(tm)}
    json.dump(meta, open(f'{out}/regression_fit_{scope_name.replace("+","_")}.json', 'w'), indent=1)
    preds = {'Additive-Single': (ps, oks), 'Additive-Regression': (pr, okr)}
    for mname, (P, ok) in preds.items():
        for i, p in enumerate(test):
            if not ok.iloc[i]:
                continue
            shift = P.iloc[i].to_numpy() - ctrl_mean
            per_cond.append({'method': mname, 'scope': scope_name, 'pert': p, 'pred_mean': pc[p]['x_mean'] + shift})
# No-Change (pred = paired control cells, as PertAdapt's §2.4.2 definition), independent of scope
for p in test:
    per_cond.append({'method': 'No-Change', 'scope': 'none', 'pert': p, 'pred_mean': pc[p]['x_mean']})
# PertAdapt (official run output), re-evaluated through the same function for subset analyses
if pa_dir and os.path.exists(f'{pa_dir}/rba_test_results.pkl'):
    r = pickle.load(open(f'{pa_dir}/rba_test_results.pkl', 'rb'))
    for p in test:
        per_cond.append({'method': 'PertAdapt(scFoundation)', 'scope': 'train(+val for model selection)', 'pert': p,
                         'pred_mean': r['pred_mean'][p], 'truth_check': r['truth_mean'][p]})

pd.concat(appl_all).to_csv(f'{out}/applicability.tsv', sep='\t', index=False)
sg = {p: k for k, v in subgroup['test_subgroup'].items() for p in v}
rows = []
for d in per_cond:
    p = d['pert']
    if 'truth_check' in d:
        assert np.allclose(d['truth_check'], pc[p]['y_mean'], atol=1e-4)
    de = pc[p]['de_idx']
    res = {'pert_cat': np.array([p]), 'pred': d['pred_mean'][None], 'truth': pc[p]['y_mean'][None],
           'pred_de': d['pred_mean'][de][None], 'truth_de': pc[p]['y_mean'][de][None]}
    _, mp = compute_metrics(res)
    rows.append({'method': d['method'], 'scope': d['scope'], 'pert': p, 'subgroup': sg[p], 'seed': seed, **mp[p]})
pd.DataFrame(rows).to_csv(f'{out}/per_condition_metrics.tsv', sep='\t', index=False)
print('done', len(rows))
