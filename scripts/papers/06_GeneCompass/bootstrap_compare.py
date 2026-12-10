"""06 GeneCompass: paired comparison (per-perturbation bootstrap, 10,000 draws; gene-cluster bootstrap as sensitivity)
between the reproduced GEARS comparator and each additive model on the same conditions (experiment_plan v0.3 §7.2-3).
Metrics oriented as in the paper (lower is better for mse_de / dev / wrong_dir); delta = M(GEARS) - M(Additive) in the
'larger is better' orientation, i.e. delta = -(GEARS - Additive) for loss-type metrics.
"""
import os
import numpy as np, pandas as pd

RES = '/home/ubuntu/rba-experiments/results/06_GeneCompass'
pp = pd.read_csv(os.path.join(RES, 'metrics_per_perturbation.tsv'), sep='\t')
rng = np.random.default_rng(0)
B = 10000
rows = []
G = 'GEARS(reproduced)'
for es in ['E1_test_all_combos', 'E2_all_128_combos']:
    sub = pp[pp.eval_set == es]
    g = sub[(sub.method == G)].set_index('condition')
    if g.empty:
        continue
    for meth in ['Additive-Single', 'Additive-Regression']:
        for scope in ['train', 'train+val']:
            a = sub[(sub.method == meth) & (sub.scope == scope)].set_index('condition')
            common = sorted(set(a.index) & set(g.index))
            if not common:
                continue
            conds = np.array(common)
            genes_of = [frozenset(c.split('+')) - {'ctrl'} for c in conds]
            allg = sorted(set().union(*genes_of))
            for m in ['mse_de', 'dev_median', 'dev_mean', 'wrong_dir']:
                d = -(g.loc[conds, m].to_numpy() - a.loc[conds, m].to_numpy())  # >0: GEARS better
                stat = d.sum() if m == 'wrong_dir' else d.mean()
                bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(B)])
                # gene-cluster bootstrap: resample genes, keep conditions whose genes were all drawn (with multiplicity)
                gc = []
                for _ in range(2000):
                    draw = rng.choice(len(allg), len(allg), replace=True)
                    cnt = np.bincount(draw, minlength=len(allg))
                    gi = {x: i for i, x in enumerate(allg)}
                    w = np.array([np.prod([cnt[gi[x]] for x in s]) for s in genes_of], dtype=float)
                    if w.sum() > 0:
                        gc.append((w * d).sum() / w.sum())
                lo, hi = np.percentile(bs, [2.5, 97.5])
                glo, ghi = np.percentile(gc, [2.5, 97.5])
                scale = len(d) if m == 'wrong_dir' else 1
                rows.append({'eval_set': es, 'additive_model': meth, 'scope': scope, 'metric': m, 'n': len(d),
                             'delta(GEARS-better>0)': stat, 'ci_low': lo * scale, 'ci_high': hi * scale,
                             'gene_cluster_ci_low': glo * scale, 'gene_cluster_ci_high': ghi * scale,
                             'GEARS': g.loc[conds, m].sum() if m == 'wrong_dir' else g.loc[conds, m].mean(),
                             'Additive': a.loc[conds, m].sum() if m == 'wrong_dir' else a.loc[conds, m].mean()})
out = pd.DataFrame(rows)
out.to_csv(os.path.join(RES, 'paired_bootstrap_gears_vs_additive.tsv'), sep='\t', index=False)
print(out.round(4).to_string())
