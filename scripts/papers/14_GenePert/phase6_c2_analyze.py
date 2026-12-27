"""RBA Phase 6 C2 (14 GenePert): re-aggregation of the 2x2 factorial (condition labels x model selection),
the interaction-feature ablation, and the re-comparison with the additive baselines on identical sets.

Reads  : /data/rba/runs/14_GenePert/phase6_c2/<ds>/{per_row_metrics,outer_fold_means,inner_cv_means}.tsv
         results/14_GenePert/<ds>/additive_per_condition.tsv   (Phase 3, read-only)
         results/14_GenePert/<ds>/table3_published_procedure.tsv (Phase 2, read-only; verification of cell a)
Writes : results/phase6/14_GenePert/*.tsv   (new files only)

Usage: python -I phase6_c2_analyze.py <ds_label> <run_dir> <phase3_results_dir> <out_dir>
"""
import sys
import numpy as np
import pandas as pd

ds, run, p3, out = sys.argv[1:5]
B = 10000
rng = np.random.default_rng(2024)

rowm = pd.read_csv(f"{run}/per_row_metrics.tsv", sep='\t')
outer = pd.read_csv(f"{run}/outer_fold_means.tsv", sep='\t')
inner = pd.read_csv(f"{run}/inner_cv_means.tsv", sep='\t')
rowm['shifted_label'] = rowm['shifted_label'].astype(object)
VARIANTS = list(dict.fromkeys(rowm.variant))
EMBS = list(dict.fromkeys(rowm.embedding))

# ---------------------------------------------------------------- model selection
POOL_ALL = None                       # GenePert rows: all candidates (as get_best_overall_mse_corr does)
POOL_MEAN = ['train_condition']       # the "Train mean" row of Table 1/3


def selections(emb, variant, pool):
    """Return dict scheme -> {fold: (family, params)}; schemes: test_corr, test_rmse, nested_corr, nested_rmse."""
    o = outer[(outer.embedding == emb) & (outer.variant == variant)]
    i = inner[(inner.embedding == emb) & (inner.variant == variant)]
    if pool is not None:
        o, i = o[o.family.isin(pool)], i[i.family.isin(pool)]
    folds = sorted(o.fold.unique())
    g = o.groupby(['family', 'params'], sort=False)[['rmse', 'corr']].mean()
    tc = g['corr'].idxmax()
    tm = g['rmse'].idxmin()
    res = {'test_corr': {f: tc for f in folds}, 'test_rmse': {f: tm for f in folds},
           'nested_corr': {}, 'nested_rmse': {}}
    for f in folds:
        s = i[i.outer_fold == f].set_index(['family', 'params'])
        res['nested_corr'][f] = s['inner_corr'].idxmax()
        res['nested_rmse'][f] = s['inner_rmse'].idxmin()
    return res


def picked_rows(emb, variant, sel):
    """Per-row metrics of the selected candidate of each fold."""
    parts = []
    for f, (fam, par) in sel.items():
        parts.append(rowm[(rowm.embedding == emb) & (rowm.variant == variant) & (rowm.fold == f)
                          & (rowm.family == fam) & (rowm.params == str(par))])
    return pd.concat(parts)


def doubles(df, labels):
    """Table-3 'double' subset. labels='correct' -> keyed by the true condition;
    labels='shifted' -> keyed by the original (shifted) label with the original dict-overwrite
    semantics (a label seen in a later fold overwrites an earlier one)."""
    if labels == 'correct':
        d = df[df.condition.str.contains(r'\+', na=False)]
        assert d.condition.is_unique
        return d.set_index('condition')[['rmse', 'corr']]
    d = df[df.shifted_label.notna()].sort_values('fold')
    d = d.drop_duplicates(subset='shifted_label', keep='last')
    d = d[d.shifted_label.str.contains(r'\+', na=False)]
    return d.set_index('shifted_label')[['rmse', 'corr']]


# ---------------------------------------------------------------- selection table
sel_rows = []
for emb in EMBS:
    for variant in VARIANTS:
        for pool_name, pool in [('genepert_all_candidates', POOL_ALL), ('train_condition_only', POOL_MEAN)]:
            S = selections(emb, variant, pool)
            for scheme, mp in S.items():
                for f, (fam, par) in mp.items():
                    r = {'dataset': ds, 'embedding': emb, 'variant': variant, 'pool': pool_name,
                         'scheme': scheme, 'fold': f, 'selected_family': fam, 'selected_params': par}
                    if scheme.startswith('nested'):
                        q = inner[(inner.embedding == emb) & (inner.variant == variant)
                                  & (inner.outer_fold == f) & (inner.family == fam) & (inner.params == str(par))]
                        r['inner_rmse'] = float(q.inner_rmse.iloc[0])
                        r['inner_corr'] = float(q.inner_corr.iloc[0])
                    sel_rows.append(r)
pd.DataFrame(sel_rows).to_csv(f"{out}/selection_by_cell_{ds}.tsv", sep='\t', index=False)

# ---------------------------------------------------------------- 2x2 factorial + interaction ablation
ARMS = {}   # (embedding/row, variant, labels, scheme) -> DataFrame indexed by key with rmse/corr
cells = []
for emb in EMBS:
    for variant in VARIANTS:
        S = selections(emb, variant, POOL_ALL)
        for scheme, mp in S.items():
            pr = picked_rows(emb, variant, mp)
            for labels in ['shifted', 'correct']:
                d = doubles(pr, labels)
                ARMS[(f'GenePert ({emb})', variant, labels, scheme)] = d
                cells.append({'dataset': ds, 'row': f'GenePert ({emb})', 'variant': variant,
                              'labels': labels, 'scheme': scheme, 'n': len(d),
                              'rmse_x100': 100 * d.rmse.mean(), 'corr': d['corr'].mean()})
for variant in VARIANTS:
    S = selections(EMBS[0], variant, POOL_MEAN)
    for scheme, mp in S.items():
        pr = picked_rows(EMBS[0], variant, mp)
        for labels in ['shifted', 'correct']:
            d = doubles(pr, labels)
            ARMS[('Train mean', variant, labels, scheme)] = d
            cells.append({'dataset': ds, 'row': 'Train mean', 'variant': variant, 'labels': labels,
                          'scheme': scheme, 'n': len(d), 'rmse_x100': 100 * d.rmse.mean(),
                          'corr': d['corr'].mean()})
cells = pd.DataFrame(cells)
cells.to_csv(f"{out}/factorial_cells_{ds}.tsv", sep='\t', index=False)


def ci_mean(x, paired_with=None):
    x = np.asarray(x, dtype=float)
    idx = rng.integers(0, len(x), (B, len(x)))
    return x[idx].mean(axis=1)


fac = []
for row in cells.row.unique():
    for variant in VARIANTS:
        for sc_test, sc_nested in [('test_corr', 'nested_corr'), ('test_rmse', 'nested_rmse')]:
            A = ARMS[(row, variant, 'shifted', sc_test)]
            Bc = ARMS[(row, variant, 'correct', sc_test)]
            C = ARMS[(row, variant, 'shifted', sc_nested)]
            D = ARMS[(row, variant, 'correct', sc_nested)]
            for met, scale in [('rmse', 100), ('corr', 1)]:
                a, b, c, d = (scale * X[met].mean() for X in (A, Bc, C, D))
                # S effect: paired (same rows), computed on both label settings
                eff = {}
                for nm, (X, Y) in {'S_on_shifted': (A, C), 'S_on_correct': (Bc, D)}.items():
                    common = X.index.intersection(Y.index)
                    delta = scale * (Y.loc[common, met].to_numpy() - X.loc[common, met].to_numpy())
                    bs = rng.integers(0, len(common), (B, len(common)))
                    lo, hi = np.percentile(delta[bs].mean(axis=1), [2.5, 97.5])
                    eff[nm] = (delta.mean(), lo, hi, len(common))
                # L effect: NOT paired (the double-subset membership itself changes)
                for nm, (X, Y) in {'L_on_test': (A, Bc), 'L_on_nested': (C, D)}.items():
                    dx = ci_mean(scale * X[met]); dy = ci_mean(scale * Y[met])
                    lo, hi = np.percentile(dy - dx, [2.5, 97.5])
                    eff[nm] = (scale * (Y[met].mean() - X[met].mean()), lo, hi, np.nan)
                fac.append({'dataset': ds, 'row': row, 'variant': variant, 'selection_criterion': sc_test.split('_')[1],
                            'metric': met,
                            'a_shifted_test': a, 'b_correct_test': b, 'c_shifted_nested': c, 'd_correct_nested': d,
                            'S_effect_on_shifted': eff['S_on_shifted'][0], 'S_shifted_ci_lo': eff['S_on_shifted'][1],
                            'S_shifted_ci_hi': eff['S_on_shifted'][2], 'S_shifted_n_paired': eff['S_on_shifted'][3],
                            'S_effect_on_correct': eff['S_on_correct'][0], 'S_correct_ci_lo': eff['S_on_correct'][1],
                            'S_correct_ci_hi': eff['S_on_correct'][2], 'S_correct_n_paired': eff['S_on_correct'][3],
                            'L_effect_on_test_UNPAIRED': eff['L_on_test'][0], 'L_test_ci_lo': eff['L_on_test'][1],
                            'L_test_ci_hi': eff['L_on_test'][2],
                            'L_effect_on_nested_UNPAIRED': eff['L_on_nested'][0], 'L_nested_ci_lo': eff['L_on_nested'][1],
                            'L_nested_ci_hi': eff['L_on_nested'][2],
                            'interaction_LxS_point_only': d - b - c + a})
pd.DataFrame(fac).to_csv(f"{out}/factor_contributions_{ds}.tsv", sep='\t', index=False)

# ---------------------------------------------------------------- additive comparison, identical sets
add = pd.read_csv(f"{p3}/additive_per_condition.tsv", sep='\t')
add = add[add.variant == 'main_original_dict']
ADD = {m: add[add.method == m].set_index('condition')[['rmse', 'corr']] for m in
       ['Additive-Single', 'Additive-Regression']}

ref = ARMS[(f'GenePert ({EMBS[0]})', 'sum', 'correct', 'test_corr')]
allc = sorted(ref.index)
M = {}
for variant in VARIANTS:
    for scheme in ['test_corr', 'nested_corr', 'nested_rmse']:
        for emb in EMBS:
            M[f'GenePert ({emb}) [{variant}, {scheme}]'] = ARMS[(f'GenePert ({emb})', variant, 'correct', scheme)].reindex(allc)
        M[f'Train mean [{variant}, {scheme}]'] = ARMS[('Train mean', variant, 'correct', scheme)].reindex(allc)
for m, v in ADD.items():
    M[m] = v.reindex(allc)

subsets = {'all_doubles': allc,
           'single_applicable': [c for c in allc if np.isfinite(M['Additive-Single'].loc[c, 'rmse'])],
           'regression_estimable': [c for c in allc if np.isfinite(M['Additive-Regression'].loc[c, 'rmse'])]}
summ = []
for sn, cs in subsets.items():
    for k, v in M.items():
        vv = v.loc[cs]
        summ.append({'dataset': ds, 'subset': sn, 'n': len(cs), 'method': k,
                     'n_with_value': int(vv.rmse.notna().sum()),
                     'rmse_x100': 100 * vv.rmse.mean(), 'corr': vv['corr'].mean()})
summ = pd.DataFrame(summ)
for sn in subsets:
    for met, asc in [('rmse_x100', True), ('corr', False)]:
        s = summ[(summ.subset == sn) & (summ.n_with_value == summ.n)]
        summ.loc[s.index, f'rank_{met}'] = s[met].rank(ascending=asc)
summ.to_csv(f"{out}/additive_comparison_{ds}.tsv", sep='\t', index=False)


def gene_cluster_idx(conds):
    genes = sorted({g for c in conds for g in c.split('+')})
    gi = {g: i for i, g in enumerate(genes)}
    return len(genes), np.array([[gi[g] for g in c.split('+')] for c in conds])


diff_rows = []
arms_for_diff = [k for k in M if not k.startswith('Additive')]
for D in ['Additive-Single', 'Additive-Regression']:
    cs = subsets['single_applicable' if D == 'Additive-Single' else 'regression_estimable']
    nG, G = gene_cluster_idx(cs)
    bs = rng.integers(0, len(cs), (B, len(cs)))
    gw = []
    for _ in range(B):
        cnt = np.bincount(rng.integers(0, nG, nG), minlength=nG)
        w = cnt[G].prod(axis=1)
        if w.sum() > 0:
            gw.append(w)
    gw = np.array(gw, dtype=float)
    for A in arms_for_diff:
        for met in ['rmse', 'corr']:
            a, d = M[A].loc[cs, met].to_numpy(), M[D].loc[cs, met].to_numpy()
            delta = (d - a) if met == 'rmse' else (a - d)   # >0 : the original method is better
            sc = 100 if met == 'rmse' else 1
            lo, hi = np.percentile(sc * delta[bs].mean(axis=1), [2.5, 97.5])
            gc = sc * (gw @ delta) / gw.sum(axis=1)
            glo, ghi = np.percentile(gc, [2.5, 97.5])
            diff_rows.append({'dataset': ds, 'A': A, 'D': D, 'metric': met, 'n': len(cs),
                              'delta_A_minus_D_oriented': sc * delta.mean(),
                              'ci_cond_lo': lo, 'ci_cond_hi': hi,
                              'sig_cond_bootstrap': 'original_better' if lo > 0 else
                              ('additive_better' if hi < 0 else 'no_clear_difference'),
                              'ci_genecluster_lo': glo, 'ci_genecluster_hi': ghi,
                              'sig_genecluster_bootstrap': 'original_better' if glo > 0 else
                              ('additive_better' if ghi < 0 else 'no_clear_difference')})
pd.DataFrame(diff_rows).to_csv(f"{out}/paired_differences_{ds}.tsv", sep='\t', index=False)
print(cells.to_string())
print(summ.to_string())
