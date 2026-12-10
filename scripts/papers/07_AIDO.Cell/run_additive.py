"""CPU: Additive-Single / Additive-Regression on the seed-1 split, evaluated with the fork's compute_metrics."""
import os, sys, json, pickle, numpy as np, pandas as pd
sys.path.insert(0, '/home/ubuntu/rba-experiments/scripts/papers/07_AIDO.Cell')
import baseline_audit as ba
OUT = '/home/ubuntu/rba-experiments/results/07_AIDO.Cell'
adata, set2, sub = ba.load_data(1)
test = list(set2['test'])
truth = ba.truth_and_de(adata, test)
grp = {p: g for g, ps in sub['test_subgroup'].items() for p in ps}
rows, appl_all, infos = [], [], []
for scope in ['train', 'train+val']:
    single, reg, info, appl = ba.additive_predictions(adata, set2, scope=scope)
    infos.append(info)
    appl['subgroup'] = [grp[c] for c in appl.condition_raw]; appl['scope'] = scope; appl_all.append(appl)
    for name, pred in [('Additive-Single', single), ('Additive-Regression', reg)]:
        for p, v in ba.fork_mse_de(pred, truth).items():
            rows.append({'condition': p, 'subgroup': grp[p], 'method': name, 'scope': scope, 'mse_de': v})
    pickle.dump({'single': single, 'reg': reg}, open(f'/data/rba/runs/07_AIDO.Cell/additive_preds_{scope.replace("+","_")}.pkl', 'wb'))
pd.DataFrame(rows).to_csv(f'{OUT}/additive_per_condition.tsv', sep='\t', index=False)
appl = pd.concat(appl_all); appl.to_csv(f'{OUT}/applicability_per_condition.tsv', sep='\t', index=False)
summ = appl.groupby(['scope', 'subgroup']).agg(n_test=('condition', 'size'), n_single_applicable=('additive_single_applicable', 'sum'),
                                               n_regression_estimable=('additive_regression_estimable', 'sum')).reset_index()
summ['rate_single'] = summ.n_single_applicable / summ.n_test; summ['rate_regression'] = summ.n_regression_estimable / summ.n_test
summ.to_csv(f'{OUT}/applicability_summary.tsv', sep='\t', index=False); print(summ.to_string())
obs = ba.observed_status(set2, sub); obs.to_csv(f'{OUT}/observed_status.tsv', sep='\t', index=False)
print(obs[obs.subgroup == 'combo_seen2'].to_string())
json.dump(infos, open(f'{OUT}/additive_fit_info.json', 'w'), indent=1, default=str)
for i in infos: print({k: i[k] for k in ['scope', 'n_train_conditions', 'lambda', 'lambda_selection', 'rank', 'n_params']}, i['cv_loss'])
print(pd.DataFrame(rows).groupby(['scope', 'method', 'subgroup']).mse_de.agg(['mean', 'size']).to_string())
