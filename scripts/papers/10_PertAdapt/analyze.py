"""Table 1 reproduction + Baseline Audit summary for 10 PertAdapt (seed 1, official evaluation function).
Input: per_condition_metrics.tsv from eval_additive.py. env: rba-additive (pandas/numpy/matplotlib).
Outputs to results/10_PertAdapt/: table1_seed1.tsv, subset_comparison_seed1.tsv, bootstrap_seed1.tsv, figures/*.png|svg
"""
import sys, numpy as np, pandas as pd
R = '/home/ubuntu/rba-experiments/results/10_PertAdapt'
d = pd.read_csv(f'{R}/seed1/per_condition_metrics.tsv', sep='\t')
rep = pd.read_csv(f'{R}/reported_table1.tsv', sep='\t')
SG = {'combo_seen0': 'seen0', 'combo_seen1': 'seen1', 'combo_seen2': 'seen2'}
PA = 'PertAdapt(scFoundation)'
# 1. Table 1 on all test conditions (methods that cover all conditions: PertAdapt, No-Change)
rows = []
for m in [PA, 'No-Change']:
    x = d[d.method == m]
    if x.empty: continue
    for sub, xs in [('overall', x)] + [(SG[k], x[x.subgroup == k]) for k in SG]:
        for met, col in [('mse', 'mse_de'), ('pearson', 'pearson_de')]:
            rr = rep.loc[rep.model == ('scFoundation+Ours' if m == PA else 'No-Change'), f'{sub}_{met}'].iloc[0]
            rows.append({'method': m, 'subgroup': sub, 'metric': met + '_top20DE', 'n_conditions': len(xs),
                         'reproduced_seed1': xs[col].mean(), 'reported_5split_mean': rr})
t1 = pd.DataFrame(rows); t1['abs_diff'] = t1.reproduced_seed1 - t1.reported_5split_mean
t1['rel_diff'] = t1.abs_diff / t1.reported_5split_mean.abs()
for tol in (5, 10, 20): t1[f'within_{tol}pct'] = t1.rel_diff.abs() <= tol / 100
t1.to_csv(f'{R}/table1_seed1.tsv', sep='\t', index=False)
print(t1.round(4).to_string())

# 2. applicable-subset comparisons + bootstrap (paired over test conditions; gene-cluster bootstrap)
rng = np.random.default_rng(0)
def boot(delta_by_pert, perts, B=10000):
    v = np.array([delta_by_pert[p] for p in perts]); n = len(v)
    bs = v[rng.integers(0, n, (B, n))].mean(1)
    return np.percentile(bs, [2.5, 97.5])
def gene_cluster_boot(delta_by_pert, perts, B=10000):
    genes = sorted({g for p in perts for g in p.split('+') if g != 'ctrl'})
    out = []
    for _ in range(B):
        cnt = pd.Series(rng.choice(genes, len(genes))).value_counts()
        w = np.array([np.prod([cnt.get(g, 0) for g in p.split('+') if g != 'ctrl']) for p in perts], float)
        if w.sum() == 0: continue
        out.append((w * np.array([delta_by_pert[p] for p in perts])).sum() / w.sum())
    return np.percentile(out, [2.5, 97.5]), len(out)
rows, brows = [], []
for scope in ['train', 'train+val']:
    for D in ['Additive-Single', 'Additive-Regression']:
        dd = d[(d.method == D) & (d.scope == scope)]
        perts = list(dd.pert)
        for sub, sel in [('overall(applicable)', perts), ('seen2(applicable)', [p for p in perts if dd.set_index('pert').subgroup[p] == 'combo_seen2'])]:
            if not sel: continue
            for m in [PA, 'No-Change', D]:
                x = d[(d.method == m) & (d.pert.isin(sel))]
                if m == D: x = x[x.scope == scope]
                rows.append({'scope': scope, 'additive_model': D, 'subset': sub, 'n': len(sel), 'method': m,
                             'mse_top20DE': x.mse_de.mean(), 'pearson_top20DE': x.pearson_de.mean()})
            if (d.method == PA).any():
                a = d[d.method == PA].set_index('pert'); b = dd.set_index('pert')
                for met, sign in [('mse_de', -1), ('pearson_de', 1)]:
                    delta = {p: sign * (a.loc[p, met] - b.loc[p, met]) for p in sel}   # M(A)-M(D), larger-better orientation
                    ci = boot(delta, sel); gci, nb = gene_cluster_boot(delta, sel)
                    md = np.mean(list(delta.values()))
                    brows.append({'scope': scope, 'additive_model': D, 'subset': sub, 'metric': met, 'n': len(sel),
                                  'delta_MA_minus_MD_oriented': md, 'ci_low': ci[0], 'ci_high': ci[1],
                                  'gene_cluster_ci_low': gci[0], 'gene_cluster_ci_high': gci[1], 'gene_cluster_valid_B': nb,
                                  'sig': 'original_better' if ci[0] > 0 else ('additive_better' if ci[1] < 0 else 'no_clear_difference'),
                                  'sig_gene_cluster': 'original_better' if gci[0] > 0 else ('additive_better' if gci[1] < 0 else 'no_clear_difference')})
sub = pd.DataFrame(rows); sub.to_csv(f'{R}/subset_comparison_seed1.tsv', sep='\t', index=False)
print(sub.round(4).to_string())
if brows:
    bt = pd.DataFrame(brows); bt.to_csv(f'{R}/bootstrap_seed1.tsv', sep='\t', index=False); print(bt.round(4).to_string())

# 3. figure: Table 1 seen2 (reported) + reproduced seed1 + additive (applicable subset)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
s = sub[(sub.scope == 'train') & (sub.subset == 'seen2(applicable)')]
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
for ax, met, lab in [(axes[0], 'mse_top20DE', 'MSE (top-20 DE) ↓'), (axes[1], 'pearson_top20DE', 'Pearson (top-20 DE) ↑')]:
    names, vals, cols = [], [], []
    k = 'seen2_mse' if 'mse' in met else 'seen2_pearson'
    for _, r in rep.iterrows():
        names.append(r.model + ' [reported, all seen2, 5 splits]'); vals.append(r[k]); cols.append('#bbbbbb')
    for D in ['Additive-Single', 'Additive-Regression']:
        ss = s[s.additive_model == D]
        for _, r in ss.iterrows():
            if r.method == D or D == 'Additive-Single':
                names.append(f'{r.method} [seed1, applicable n={r.n}]'); vals.append(r[met])
                cols.append('#d62728' if r.method.startswith('Additive') else ('#1f77b4' if r.method == PA else '#7f7f7f'))
    ax.barh(range(len(vals)), vals, color=cols); ax.set_yticks(range(len(vals))); ax.set_yticklabels(names, fontsize=6)
    ax.invert_yaxis(); ax.set_xlabel(lab, fontsize=8); ax.tick_params(axis='x', labelsize=7)
axes[1].set_yticklabels([])
fig.suptitle('Norman seen 2/2 (PertAdapt Table 1) + additive baselines (train-only scope)', fontsize=9)
fig.tight_layout(); fig.savefig(f'{R}/figures/table1_seen2_with_additive.png', dpi=110); fig.savefig(f'{R}/figures/table1_seen2_with_additive.svg')
