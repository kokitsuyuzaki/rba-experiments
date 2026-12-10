"""Aggregate Table 4 reproduction + Baseline Audit for 07 AIDO.Cell.

Reads per-run `rba_test_results.pkl` (written by the patched fork) given as name=path pairs, plus the additive
per-condition table (run_additive.py). Writes results/07_AIDO.Cell/{repro.tsv, baseline_audit.tsv, claims.tsv,
per_condition_all.tsv} and figures/table4_additive.{png,svg}.
Usage: final_audit.py 'GEARS=/path/rba_test_results.pkl' 'scFoundation(100M)+GEARS=...' 'AIDO.Cell(100M)+GEARS=...'
"""
import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0, '/home/ubuntu/rba-experiments/scripts/papers/07_AIDO.Cell')
import baseline_audit as ba
OUT = '/home/ubuntu/rba-experiments/results/07_AIDO.Cell'
A_NAME = 'AIDO.Cell(100M)+GEARS'

runs = dict(a.split('=', 1) for a in sys.argv[1:])
rows = []
for name, path in runs.items():
    r = pickle.load(open(path, 'rb'))
    grp = {p: g for g, ps in r['subgroup']['test_subgroup'].items() for p in ps}
    for p, res in r['test_pert_res'].items():
        rows.append({'condition': p, 'subgroup': grp.get(p), 'method': name, 'scope': 'original', 'mse_de': res['mse_de']})
add = pd.read_csv(f'{OUT}/additive_per_condition.tsv', sep='\t')
allc = pd.concat([pd.DataFrame(rows), add], ignore_index=True)
allc.to_csv(f'{OUT}/per_condition_all.tsv', sep='\t', index=False)

# --- reproduction table (all test conditions per subgroup) ---
inv = {v: k for k, v in ba.COLMAP.items()}
rep = []
for name in runs:
    d = allc[allc.method == name]
    for g, v in d.groupby('subgroup').mse_de:
        col = inv[g]
        rv = ba.REPORTED.get(name, {}).get(col, np.nan)
        rep.append({'figure_table': 'Table 4', 'metric': 'MSE top20 DE', 'column': col, 'subgroup': g, 'split_or_seed': 'simulation seed1',
                    'method': name, 'reported': rv, 'reproduced': v.mean(), 'n_conditions': len(v)})
rep = pd.DataFrame(rep)
rep['abs_diff'] = rep.reproduced - rep.reported
rep['rel_diff'] = rep.abs_diff / rep.reported.abs()
for t in (5, 10, 20):
    rep[f'within_{t}pct'] = rep.rel_diff.abs() <= t / 100
rep.to_csv(f'{OUT}/repro.tsv', sep='\t', index=False)
print(rep.to_string())

# --- Baseline audit on applicable subsets ---
ba_rows, claims = [], []
appl = pd.read_csv(f'{OUT}/applicability_per_condition.tsv', sep='\t')
for scope in ['train', 'train+val']:
    for addm, col in [('Additive-Single', 'additive_single_applicable'), ('Additive-Regression', 'additive_regression_estimable')]:
        for g in ['combo_seen2', 'combo_seen1', 'combo_seen0', 'unseen_single']:
            ap = appl[(appl.scope == scope) & (appl.subgroup == g)]
            ok = list(ap.condition_raw[ap[col].astype(bool)])
            base = {'scope': scope, 'additive_model': addm, 'subgroup': g, 'column': inv[g], 'n_total': len(ap), 'n_applicable': len(ok)}
            if not ok:
                ba_rows.append({**base, 'method': '-', 'value_applicable': np.nan})
                if scope == 'train' and A_NAME in runs:
                    claims.append({**base, 'claim_id': 'C1', 'verdict': '判定不能（加法比較不能）'})
                continue
            vals = {}
            for m in list(runs) + [addm]:
                sel = allc[(allc.method == m) & (allc.condition.isin(ok)) & ((allc.scope == scope) if m == addm else (allc.scope == 'original'))]
                sel = sel.set_index('condition').mse_de.reindex(ok)
                vals[m] = sel
                full = allc[(allc.method == m) & (allc.subgroup == g) & (allc.scope == 'original')].mse_de.mean() if m != addm else np.nan
                ba_rows.append({**base, 'method': m, 'value_applicable': sel.mean(), 'value_all_conditions': full})
            # ranks on the applicable subset (lower MSE = better)
            means = {m: v.mean() for m, v in vals.items()}
            r_orig = pd.Series({m: means[m] for m in runs}).rank().to_dict()
            r_all = pd.Series(means).rank().to_dict()
            for x in ba_rows:
                if x['scope'] == scope and x['additive_model'] == addm and x['subgroup'] == g and x['method'] in means:
                    x['rank_original_only'] = r_orig.get(x['method'], np.nan); x['rank_with_additive'] = r_all[x['method']]
            if A_NAME in runs:
                # Delta in "larger is better" orientation: M = -MSE -> Delta = M(A) - M(D) = MSE(D) - MSE(A)
                d = (vals[addm] - vals[A_NAME]).to_numpy()
                lo, hi = ba.paired_bootstrap(d)
                glo, ghi = ba.gene_cluster_bootstrap(ok, d)
                bstar = min((m for m in runs if m != A_NAME), key=lambda m: means[m]) if len(runs) > 1 else None
                sig = 'original_better' if lo > 0 else ('additive_better' if hi < 0 else 'no_clear_difference')
                if sig == 'original_better':
                    verdict = '優位性維持' if (bstar is None or means[addm] >= means[bstar]) else '優位性縮小'
                elif sig == 'additive_better':
                    verdict = '逆転'
                else:
                    verdict = '明確な差なし'
                claims.append({**base, 'claim_id': 'C1', 'mse_A': means[A_NAME], 'mse_D': means[addm],
                               'best_comparator': bstar, 'mse_Bstar': means.get(bstar, np.nan),
                               'delta_M(A)-M(D)': float(d.mean()), 'ci_low': lo, 'ci_high': hi, 'ci_method': 'paired bootstrap over test conditions (10,000)',
                               'gene_cluster_ci_low': glo, 'gene_cluster_ci_high': ghi, 'sig_direction': sig,
                               'rank_reversal_point_estimate': bool(means[addm] < means[A_NAME]),
                               'rel_diff_delta/|M(D)|': float(d.mean() / means[addm]), 'verdict': verdict if scope == 'train' else f'(感度解析) {verdict}'})
pd.DataFrame(ba_rows).to_csv(f'{OUT}/baseline_audit.tsv', sep='\t', index=False)
cl = pd.DataFrame(claims); cl.to_csv(f'{OUT}/claims.tsv', sep='\t', index=False)
print(pd.DataFrame(ba_rows).to_string()); print(cl.to_string())

# --- figure: Table 4 bars + additive on applicable subset ---
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
cols = list(ba.COLMAP)
meth = list(runs)
ax = axes[0]; w = 0.8 / (len(meth) + 1)
for i, m in enumerate(meth):
    rv = [rep[(rep.method == m) & (rep.column == c)].reproduced.mean() for c in cols]
    ax.bar(np.arange(4) + i * w, rv, w, label=f'{m} (reproduced)')
    rr = [ba.REPORTED.get(m, {}).get(c, np.nan) for c in cols]
    ax.scatter(np.arange(4) + i * w, rr, marker='_', s=200, color='k', zorder=3)
ax.set_xticks(np.arange(4) + w * (len(meth) - 1) / 2); ax.set_xticklabels(cols); ax.set_ylabel('MSE (top-20 DE)')
ax.set_title('Table 4: all test conditions (black = reported)'); ax.legend(fontsize=7)
ax = axes[1]
sub = pd.DataFrame(ba_rows); sub = sub[(sub.subgroup == 'combo_seen2') & (sub.additive_model == 'Additive-Single') & (sub.method != '-')]
labels, vals = [], []
for scope in ['train', 'train+val']:
    s = sub[sub.scope == scope]
    for m in meth + ['Additive-Single']:
        v = s[s.method == m].value_applicable
        if len(v): labels.append(f'{m}\n[{scope}, n={int(s.n_applicable.iloc[0])}]'); vals.append(v.iloc[0])
    r = pd.DataFrame(ba_rows); r = r[(r.scope == scope) & (r.subgroup == 'combo_seen2') & (r.method == 'Additive-Regression')]
    if len(r): labels.append(f'Additive-Regression\n[{scope}, n={int(r.n_applicable.iloc[0])}]'); vals.append(r.value_applicable.iloc[0])
ax.barh(range(len(vals)), vals, color=['C0' if 'Additive' not in l else 'C3' for l in labels])
ax.set_yticks(range(len(vals))); ax.set_yticklabels(labels, fontsize=6); ax.invert_yaxis()
ax.set_xlabel('MSE (top-20 DE)'); ax.set_title('0/2 Unseen (combo_seen2), additive-applicable subset')
plt.tight_layout()
import os; os.makedirs(f'{OUT}/figures', exist_ok=True)
fig.savefig(f'{OUT}/figures/table4_additive.png', dpi=110); fig.savefig(f'{OUT}/figures/table4_additive.svg')
