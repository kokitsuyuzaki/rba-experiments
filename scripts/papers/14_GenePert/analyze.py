"""RBA 14 GenePert: Table 3 reproduction table, Baseline Audit (paired, same condition subsets), bootstrap CIs, figure.

Usage: python -I analyze.py <run_dir> <results_dir> <dataset_label> <reported_json>
reported_json: {"GPT-4": [rmse_x100, rmse_pm, corr, corr_pm], ...}
"""
import sys, json, pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

run, res, label, rep_json = sys.argv[1:5]
reported = json.load(open(rep_json))
rng = np.random.default_rng(2024)
B = 10000

pub = pickle.load(open(f"{run}/published.pkl", 'rb'))
pc = pd.read_csv(f"{run}/per_condition_metrics.tsv", sep='\t')
add = pd.read_csv(f"{res}/additive_per_condition.tsv", sep='\t')
add = add[add.variant == 'main_original_dict']

# ---- Table 3 as produced by the released procedure (original labels incl. any shift) ----
t3 = pd.read_csv(f"{run}/table3_published_procedure.tsv", sep='\t')
rows = []
for _, r in t3.iterrows():
    rp = reported.get(r['row'])
    rows.append({'dataset': label, 'row': r['row'], 'selected_model(corr, test-fold selection)': r['model(corr-selected)'],
                 'n_double': r['n'],
                 'reported_rmse_x100': rp[0] if rp else np.nan, 'reported_rmse_pm': rp[1] if rp else np.nan,
                 'reproduced_rmse_x100': 100 * r['rmse'], 'reproduced_rmse_se_x100': 100 * r['rmse_se'],
                 'reported_corr': rp[2] if rp else np.nan, 'reported_corr_pm': rp[3] if rp else np.nan,
                 'reproduced_corr': r['corr'], 'reproduced_corr_se': r['corr_se']})
t3r = pd.DataFrame(rows)
for m in ['rmse_x100', 'corr']:
    t3r[f'{m}_abs_diff'] = t3r[f'reproduced_{m}'] - t3r[f'reported_{m}']
    t3r[f'{m}_rel_diff'] = t3r[f'{m}_abs_diff'] / t3r[f'reported_{m}'].abs()
t3r.to_csv(f"{res}/table3_reproduction.tsv", sep='\t', index=False)

# ---- per-condition values with CORRECT labels for the selected model of each original row ----
def sel_rows(emb, fam_par):
    fam, par = fam_par
    d = pc[(pc.embedding == emb) & (pc.family == fam) & (pc.params == str(par))]
    d = d[d.condition.str.contains(r'\+')]
    assert d.condition.is_unique
    return d.set_index('condition')[['rmse', 'corr']]

methods = {}
embs = [k for k in pub if k != 'train_condition']
for e in embs:
    methods[f'GenePert ({e})'] = sel_rows(e, pub[e]['best_model_corr'][:2])
methods['Train mean'] = sel_rows(embs[0], pub['train_condition']['best_model_corr'][:2])
for m in ['Additive-Single', 'Additive-Regression']:
    methods[m] = add[add.method == m].set_index('condition')[['rmse', 'corr']]
allc = sorted(methods[f'GenePert ({embs[0]})'].index)
M = {k: v.reindex(allc) for k, v in methods.items()}
subsets = {'all_doubles': allc,
           'single_applicable': [c for c in allc if np.isfinite(M['Additive-Single'].loc[c, 'rmse'])],
           'regression_estimable': [c for c in allc if np.isfinite(M['Additive-Regression'].loc[c, 'rmse'])]}
summ = []
for sn, cs in subsets.items():
    for k, v in M.items():
        vv = v.loc[cs]
        summ.append({'dataset': label, 'subset': sn, 'n': len(cs), 'method': k,
                     'n_with_value': int(vv.rmse.notna().sum()),
                     'rmse_x100': 100 * vv.rmse.mean(), 'corr': vv['corr'].mean()})
summ = pd.DataFrame(summ)
for sn in subsets:
    for met, asc in [('rmse_x100', True), ('corr', False)]:
        s = summ[(summ.subset == sn) & (summ.n_with_value == summ.n)]
        summ.loc[s.index, f'rank_{met}_with_additive'] = s[met].rank(ascending=asc)
        s2 = s[~s.method.str.startswith('Additive')]
        summ.loc[s2.index, f'rank_{met}_original_only'] = s2[met].rank(ascending=asc)
summ.to_csv(f"{res}/baseline_audit_summary.tsv", sep='\t', index=False)

# ---- paired differences A - D (bigger-is-better orientation), condition bootstrap + gene-cluster bootstrap ----
def gene_cluster_idx(conds):
    genes = sorted({g for c in conds for g in c.split('+')})
    gi = {g: i for i, g in enumerate(genes)}
    G = np.array([[gi[g] for g in c.split('+')] for c in conds])
    return len(genes), G

orig_methods = [k for k in M if not k.startswith('Additive')]
diff_rows = []
for D in ['Additive-Single', 'Additive-Regression']:
    cs = subsets['single_applicable' if D == 'Additive-Single' else 'regression_estimable']
    nG, G = gene_cluster_idx(cs)
    for A in orig_methods:
        for met in ['rmse', 'corr']:
            a, d = M[A].loc[cs, met].to_numpy(), M[D].loc[cs, met].to_numpy()
            delta = (d - a) if met == 'rmse' else (a - d)  # >0: original method better
            point = delta.mean()
            bs = rng.integers(0, len(cs), (B, len(cs)))
            cb = delta[bs].mean(axis=1)
            gc = []
            for _ in range(B):
                cnt = np.bincount(rng.integers(0, nG, nG), minlength=nG)
                w = cnt[G].prod(axis=1)
                if w.sum() > 0:
                    gc.append((w * delta).sum() / w.sum())
            gc = np.array(gc)
            lo, hi = np.percentile(cb, [2.5, 97.5])
            glo, ghi = np.percentile(gc, [2.5, 97.5])
            sig = 'original_better' if lo > 0 else ('additive_better' if hi < 0 else 'no_clear_difference')
            gsig = 'original_better' if glo > 0 else ('additive_better' if ghi < 0 else 'no_clear_difference')
            diff_rows.append({'dataset': label, 'A': A, 'D': D, 'metric': met, 'n': len(cs),
                              'delta_A_minus_D_oriented': point * (100 if met == 'rmse' else 1),
                              'ci_cond_lo': lo * (100 if met == 'rmse' else 1), 'ci_cond_hi': hi * (100 if met == 'rmse' else 1),
                              'sig_cond_bootstrap': sig,
                              'ci_genecluster_lo': glo * (100 if met == 'rmse' else 1), 'ci_genecluster_hi': ghi * (100 if met == 'rmse' else 1),
                              'sig_genecluster_bootstrap': gsig, 'n_genecluster_valid': len(gc)})
pd.DataFrame(diff_rows).to_csv(f"{res}/paired_differences.tsv", sep='\t', index=False)

# ---- figure: Table 3 style bars (reproduced) with additive models, on each subset ----
fig, axes = plt.subplots(2, 3, figsize=(13, 6.5))
for j, sn in enumerate(subsets):
    s = summ[summ.subset == sn]
    for i, met in enumerate(['rmse_x100', 'corr']):
        ax = axes[i, j]
        cols = ['#888' if not m.startswith('Additive') else ('#d95f02' if 'Single' in m else '#1b9e77') for m in s.method]
        vals = s[met].where(s.n_with_value == s.n)
        ax.bar(range(len(s)), vals, color=cols)
        ax.set_xticks(range(len(s)))
        ax.set_xticklabels([m.replace('GenePert ', 'GP ') for m in s.method], rotation=40, ha='right', fontsize=8)
        ax.set_title(f"{sn} (n={s.n.iloc[0]})", fontsize=9)
        ax.set_ylabel('RMSE x1e-2 (lower better)' if met == 'rmse_x100' else 'Pearson delta (higher better)', fontsize=8)
        for x, v in enumerate(vals):
            if np.isfinite(v):
                ax.text(x, v, f"{v:.2f}", ha='center', va='bottom', fontsize=7)
fig.suptitle(f"GenePert Table 3 ({label}, double perturbations, 5-fold CV) + additive baselines [RBA reproduction]", fontsize=10)
fig.tight_layout()
for ext in ['png', 'svg']:
    fig.savefig(f"{res}/../figures/table3_{label}_with_additive.{ext}", dpi=110)
print(t3r.to_string())
print(summ.to_string())
print(pd.DataFrame(diff_rows).to_string())
