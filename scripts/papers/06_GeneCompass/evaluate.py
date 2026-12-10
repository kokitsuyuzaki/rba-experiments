"""06 GeneCompass: evaluation of Additive-Single / Additive-Regression (and the reproduced GEARS comparator, if its
predictions exist) with the metrics used in GeneCompass Fig. 5b-e / Supp. Fig. S9b,f.

Metric definitions (sources):
  mse_de      : GEARS compute_metrics 'mse_de' (geares/inference.py L63-): MSE between the mean prediction and the
                mean truth over the top-20 DE genes (adata.uns['rank_genes_groups_cov_all'][condition_name][:20]),
                averaged over perturbations. (Fig. 5b "Top 20 DE MSE")
  deviation   : per perturbation, sum over the 20 genes of adata.uns['top_non_dropout_de_20'] of |P_i - T_i|,
                P_i = predicted change over control mean, T_i = true change. T_i = MEDIAN of cell-level truth minus
                control mean in the authors' code (geares/gears.py plot_perturbation, distance=abs(median-y));
                bioRxiv Methods says "average expression change" -> both computed ('dev_median' primary = code,
                'dev_mean' sensitivity). Averaged over perturbations (Fig. 5e axis ~5.5-7.5 is consistent with a
                per-perturbation sum averaged over perturbations; aggregation not stated -> unconfirmed).
  wrong_dir   : number of (perturbation, top-20 non-dropout DEG) pairs whose predicted change has the opposite sign
                of the true MEAN change (Fig. 5d / S9f). Summed over perturbations.
  spearman    : Spearman rho over pooled points (perturbation x top-20 non-dropout DEG) of predicted vs true mean
                change (Fig. 5c / S9a,b). Gene set for the scatter is not stated (assumption: same 20 genes).
Usage: python evaluate.py  (CPU; OMP threads <= 4)
"""
import os, sys, json, pickle
import numpy as np, pandas as pd, scanpy as sc, scipy.sparse as sp
from scipy.stats import spearmanr

sys.path.insert(0, '/home/ubuntu/rba-experiments/scripts')
import rba_additive as ra  # noqa: E402

DS = '/data/rba/processed/06_GeneCompass/data/norman_by_new_propress'
RES = '/home/ubuntu/rba-experiments/results/06_GeneCompass'
RUNS = '/data/rba/runs/06_GeneCompass'
GO_DROP = None  # GO filter applied below exactly as geares load(): conditions present in split files

ad = sc.read_h5ad(os.path.join(DS, 'perturb_processed.h5ad'))
sets = pd.read_csv(os.path.join(RES, 'split_sets_seed1.tsv'), sep='\t')
ad = ad[ad.obs.condition.isin(sets.condition)].copy()  # = GO-filtered cells (all split conditions)
genes = list(ad.var.gene_name)
X = ad.X.toarray() if sp.issparse(ad.X) else np.asarray(ad.X)
cond = ad.obs.condition.astype(str).to_numpy()
cname = dict(zip(ad.obs.condition.astype(str), ad.obs.condition_name.astype(str)))
var_names = np.array(ad.var_names)
v2i = {v: i for i, v in enumerate(var_names)}

# per original label truth
labels = sorted(set(cond))
lab_idx = {l: np.where(cond == l)[0] for l in labels}
truth_mean = {l: X[i].mean(0) for l, i in lab_idx.items()}
truth_median = {l: np.median(X[i], axis=0) for l, i in lab_idx.items()}
ctrl_mean = truth_mean['ctrl']
de_all = {l: np.where(np.isin(var_names, np.array(ad.uns['rank_genes_groups_cov_all'][cname[l]][:20])))[0]
          for l in labels if l != 'ctrl'}
de_nd = {l: np.array([v2i[g] for g in ad.uns['top_non_dropout_de_20'][cname[l]]]) for l in labels if l != 'ctrl'}

set_of = dict(zip(sets.condition, sets.set))
sub_of = dict(zip(sets.condition, sets.test_subgroup.fillna('')))
ngenes = {l: len([g for g in l.split('+') if g != 'ctrl']) for l in labels}
combos = [l for l in labels if ngenes[l] == 2]


def per_pert(pred, l):
    t, m = truth_mean[l], truth_median[l]
    nd, da = de_nd[l], de_all[l]
    pc, tc, mc = pred - ctrl_mean, t - ctrl_mean, m - ctrl_mean
    return {'condition': l, 'mse_de': float(((pred[da] - t[da]) ** 2).mean()), 'mse': float(((pred - t) ** 2).mean()),
            'dev_median': float(np.abs(pc[nd] - mc[nd]).sum()), 'dev_mean': float(np.abs(pc[nd] - tc[nd]).sum()),
            'wrong_dir': int((np.sign(pc[nd]) != np.sign(tc[nd])).sum()),
            '_x': tc[nd], '_y': pc[nd]}


def summarize(rows):
    if not rows:
        return {'n': 0}
    df = pd.DataFrame(rows)
    x = np.concatenate(df._x.to_list()); y = np.concatenate(df._y.to_list())
    return {'n': len(df), 'mse_de': df.mse_de.mean(), 'mse': df.mse.mean(), 'dev_median': df.dev_median.mean(),
            'dev_mean': df.dev_mean.mean(), 'wrong_dir_sum': int(df.wrong_dir.sum()),
            'spearman_pooled': float(spearmanr(x, y)[0])}


# ---------------- additive models -----------------
def scope_labels(scope):
    keep = {'train'} if scope == 'train' else {'train', 'val'}
    return [l for l in labels if set_of[l] in keep]


preds = {}  # (method, scope) -> {label: vector}
appl = []
for scope in ['train', 'train+val']:
    tl = scope_labels(scope)
    msk = np.isin(cond, tl)
    pb = ra.pseudobulk(X[msk], cond[msk], genes=genes, mode='set')
    ms = ra.fit_additive_single(pb)
    mr = ra.fit_additive_regression(pb)
    ps, oks = ra.predict_additive_single(ms, combos)
    pr, okr = ra.predict_additive_regression(mr, combos)
    keys = list(ps.index)
    preds[('Additive-Single', scope)] = {l: ps.iloc[i].to_numpy() for i, l in enumerate(combos) if oks.iloc[i]}
    preds[('Additive-Regression', scope)] = {l: pr.iloc[i].to_numpy() for i, l in enumerate(combos) if okr.iloc[i]}
    at = ra.applicability_table(list(pb.index), combos, mode='set')
    at['condition'] = combos
    at['scope'] = scope
    at['set'] = [set_of[l] for l in combos]
    at['test_subgroup'] = [sub_of[l] for l in combos]
    appl.append(at)
    json.dump({'scope': scope, 'lambda': mr['lambda'], 'lambda_selection': mr['lambda_selection'],
               'cv_loss': {str(k): v for k, v in mr['cv_loss'].items()}, 'rank': mr['rank'], 'n_params': mr['n_params'],
               'n_train_conditions_canonical': len(pb.index), 'ctrl_source': ms['ctrl_source']},
              open(os.path.join(RES, f'additive_regression_fit_{scope.replace("+", "_")}.json'), 'w'), indent=1)
appl = pd.concat(appl)
appl.to_csv(os.path.join(RES, 'additive_applicability.tsv'), sep='\t', index=False)

# ---------------- GEARS comparator predictions (if available) -----------------
gp = os.path.join(RUNS, 'gears003_seed1', 'pred_all_perts.pkl')
if os.path.exists(gp) and os.path.exists(os.path.join(RUNS, 'gears003_seed1', 'run_info_ep10.json')):  # main run only
    g = pickle.load(open(gp, 'rb'))  # {label: mean prediction vector (genes order = adata)}
    preds[('GEARS(reproduced)', 'train')] = {l: np.asarray(v) for l, v in g.items() if l in combos}
    gt = os.path.join(RUNS, 'gears003_seed1', 'pred_test_loader.pkl')
    if os.path.exists(gt):
        g2 = pickle.load(open(gt, 'rb'))
        preds[('GEARS(reproduced,test_loader)', 'train')] = {l: np.asarray(v) for l, v in g2.items() if l in combos}

# ---------------- evaluation sets -----------------
evalsets = {
    'E1_test_all_combos': [l for l in combos if set_of[l] == 'test'],
    **{f'E1_test_{s}': [l for l in combos if set_of[l] == 'test' and sub_of[l] == s]
       for s in ['combo_seen0', 'combo_seen1', 'combo_seen2']},
    'E2_all_128_combos': combos,
    'E2_train_combos': [l for l in combos if set_of[l] == 'train'],
    'E2_val_combos': [l for l in combos if set_of[l] == 'val'],
}
out_rows, pp_rows = [], []
for es, ls in evalsets.items():
    for (meth, scope), P in preds.items():
        # all-conditions value for this method
        av = [per_pert(P[l], l) for l in ls if l in P]
        s = summarize(av)
        out_rows.append({'eval_set': es, 'subset': 'method_applicable', 'method': meth, 'scope': scope,
                         'n_total': len(ls), **s})
        for r in av:
            pp_rows.append({'eval_set': es, 'method': meth, 'scope': scope,
                            **{k: v for k, v in r.items() if not k.startswith('_')}})
        # common subset: conditions where BOTH additive models (same scope) are applicable -> all methods re-aggregated
        for sc_ in ['train', 'train+val']:
            common = [l for l in ls if l in preds[('Additive-Single', sc_)] and l in preds[('Additive-Regression', sc_)]
                      and all(l in Q for (m2, s2), Q in preds.items() if m2.startswith('GEARS'))]
            s2 = summarize([per_pert(P[l], l) for l in common if l in P])
            out_rows.append({'eval_set': es, 'subset': f'common_additive_applicable[{sc_}]', 'method': meth,
                             'scope': scope, 'n_total': len(ls), **s2})
res = pd.DataFrame(out_rows)
res.to_csv(os.path.join(RES, 'metrics_summary.tsv'), sep='\t', index=False)
pd.DataFrame(pp_rows).drop_duplicates(['eval_set', 'method', 'scope', 'condition']).to_csv(
    os.path.join(RES, 'metrics_per_perturbation.tsv'), sep='\t', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 20); pd.set_option('display.max_rows', 300)
print(res[res.subset == 'method_applicable'].round(4).to_string())
