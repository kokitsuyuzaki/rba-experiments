"""RBA 14 GenePert: Table 3 (double perturbations) reproduction driver + additive baselines.

The official repo (zou-group/GenePert @ 31c0034) has no Norman/Wessels/Table-3 script, so this driver
(独自再実装 of the *driver only*) calls the released functions unchanged:
  GenePertExperiment.load_dataset / run_kfold_experiments / evaluate_performance_rowwise / populate_X_y,
  utils.get_best_overall_mse_corr / get_ranked_genes_by_correlation / get_subset_by_perturbation_type.
In addition, the fold loop of run_kfold_experiments is replayed with the same RNG state to keep
per-condition results with the *correct* condition labels (the original name map skips conditions without
embeddings, e.g. 'ctrl', which shifts labels; see audit). Aggregates of both runs are asserted identical.

Usage: python -I run_genepert.py <dataset_h5ad> <out_dir> <emb_name=path> [<emb_name=path> ...]
"""
import sys, os, json, pickle, hashlib
import numpy as np
import pandas as pd

REPO = "/data/rba/processed/14_GenePert/src/GenePert"
RBA = "/home/ubuntu/rba-experiments/scripts"
sys.path.insert(0, REPO)
sys.path.insert(0, RBA)
from GenePertExperiment import GenePertExperiment, populate_dicts, TrainConditionModel  # noqa: E402
import utils as gp_utils  # noqa: E402
import rba_additive as ra  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402
from sklearn.neighbors import KNeighborsRegressor  # noqa: E402
from sklearn.model_selection import KFold  # noqa: E402

SEED_RNG = 2024  # np.random seed for the unseeded random vectors in populate_X_y (original has no seed)
K = 5
RIDGE = [{'alpha': 0.1}, {'alpha': 1.0}, {'alpha': 10.0}]
KNN = [{'n_neighbors': 1}, {'n_neighbors': 5}, {'n_neighbors': 10}]


def folds_of(exp):
    uc = exp.adata.obs['condition'].unique()
    kf = KFold(n_splits=K, shuffle=True, random_state=2024)
    return uc, [(uc[tr], uc[te]) for tr, te in kf.split(uc)]


def replay_fold(exp, train_conditions, test_conditions):
    """Same computations as run_experiment_with_conditions (ridge/knn/mean/median; MLP off), correct labels."""
    emb_size = len(next(iter(exp.embeddings.values())))
    obs = exp.adata.obs['condition']
    a_tr, a_te = exp.adata[obs.isin(train_conditions)], exp.adata[obs.isin(test_conditions)]
    md_tr, md_te = {}, {}
    populate_dicts(a_tr, md_tr)
    populate_dicts(a_te, md_te)
    Xtr, ytr, Xte, yte = [], [], [], []
    map_tr = exp.populate_X_y(md_tr, Xtr, ytr, emb_size)
    map_te = exp.populate_X_y(md_te, Xte, yte, emb_size)
    Xtr, ytr, Xte, yte = map(np.array, (Xtr, ytr, Xte, yte))
    keys_te = list(md_te.keys())
    # label the original code would attach to row i (shifted when a key is skipped)
    orig_label = [map_te[i] if i < len(map_te) else None for i in range(len(keys_te))]
    rows, preds, agg = [], {}, {}
    models = [('train_condition', s, TrainConditionModel(strategy=s)) for s in ['mean', 'median']]
    models += [('ridge', tuple(p.items()), Ridge(**p)) for p in RIDGE]
    models += [('knn', tuple(p.items()), KNeighborsRegressor(**p)) for p in KNN]
    for fam, par, m in models:
        m.fit(Xtr, ytr)
        yp = m.predict(Xte)
        rm, ma, co = exp.evaluate_performance_rowwise(yte, yp)
        agg[(fam, par)] = {'mse': np.mean(rm), 'mae': np.mean(ma), 'corr': np.mean(co)}
        preds[(fam, str(par))] = yp
        for i, k in enumerate(keys_te):
            rows.append({'condition': k, 'orig_label': orig_label[i], 'family': fam, 'params': str(par),
                         'rmse': rm[i], 'corr': co[i]})
    return {'md_tr': md_tr, 'md_te': md_te, 'rows': rows, 'agg': agg, 'preds': preds, 'yte': yte,
            'keys_te': keys_te, 'n_skipped_test': len(keys_te) - len(map_te), 'n_skipped_train': len(md_tr) - len(map_tr),
            'skipped_test': [k for k in keys_te if k not in set(map_te)], 'train_keys': list(md_tr.keys())}


def main():
    data_path, out = sys.argv[1], sys.argv[2]
    embs = [a.split('=', 1) for a in sys.argv[3:]]
    os.makedirs(out, exist_ok=True)
    exp = GenePertExperiment(embeddings=None)
    exp.load_dataset(data_path)
    uc, folds = folds_of(exp)
    with open(data_path, 'rb') as f:
        md5 = hashlib.md5(f.read()).hexdigest()
    fold_tab = pd.DataFrame([(c, i) for i, (_, te) in enumerate(folds) for c in te], columns=['condition', 'fold'])
    fold_tab.to_csv(f"{out}/folds.tsv", sep='\t', index=False)
    json.dump({'data': data_path, 'md5': md5, 'n_conditions': len(uc), 'k': K, 'kfold_random_state': 2024,
               'np_random_seed_for_random_vectors': SEED_RNG, 'repo_commit': '31c0034211010696ba76dc62cb875af51bfe6f4a',
               'condition_order': 'adata.obs[condition].unique()'}, open(f"{out}/split_meta.json", 'w'), indent=1)

    published, all_rows, fold_info = {}, [], []
    for name, path in embs:
        with open(path, 'rb') as fp:
            exp.embeddings = pickle.load(fp)
        # (1) official run, exactly as utils.run_experiments_with_embeddings (k=5, MLP off, mean/median baseline)
        np.random.seed(SEED_RNG)
        stats, acc = exp.run_kfold_experiments(k=K, mlp_epochs=55, use_mlp=False,
                                               condition_strategy_list=['mean', 'median'],
                                               output_dir=f"{out}/_unused_idx", mean_baseline=True)
        best_mse, best_corr = gp_utils.get_best_overall_mse_corr(stats)
        ranked = gp_utils.get_ranked_genes_by_correlation(acc, best_corr)
        published[name] = {'best_model_mse': best_mse, 'best_model_corr': best_corr, 'ranked_genes': ranked}
        if 'train_condition' not in published:
            bm, bc = gp_utils.get_best_overall_mse_corr({'train_condition': stats['train_condition']})
            published['train_condition'] = {'best_model_mse': bm, 'best_model_corr': bc,
                                            'ranked_genes': gp_utils.get_ranked_genes_by_correlation(acc, bc)}
        # (2) replay with correct labels (same RNG sequence)
        np.random.seed(SEED_RNG)
        for fi, (tr, te) in enumerate(folds):
            r = replay_fold(exp, tr, te)
            for row in r['rows']:
                row.update(embedding=name, fold=fi)
            all_rows += r['rows']
            fold_info.append({'embedding': name, 'fold': fi, 'n_test_keys': len(r['keys_te']),
                              'n_skipped_test': r['n_skipped_test'], 'n_skipped_train': r['n_skipped_train'],
                              'skipped_test': ';'.join(r['skipped_test']),
                              'ctrl_in_test': 'ctrl' in r['keys_te'],
                              'n_train_keys': len(r['train_keys'])})
            if name == embs[0][0]:
                np.save(f"{out}/_fold{fi}_yte.npy", r['yte'])
            for (fam, par), yp in r['preds'].items():
                np.save(f"{out}/_pred_{name}_fold{fi}_{fam}_{par.replace(' ', '').replace(',', '_').replace('(', '').replace(')', '').replace(chr(39), '')}.npy", yp)
            json.dump(r['keys_te'], open(f"{out}/_fold{fi}_keys.json", 'w'))
        # consistency: replayed fold means == official
        df = pd.DataFrame([x for x in all_rows if x['embedding'] == name])
        for fam in ['ridge', 'knn', 'train_condition']:
            for par, o in stats[fam].items():
                sub = df[(df.family == fam) & (df.params == str(par))]
                rep = sub.groupby('fold')['corr'].mean().mean()
                assert np.isclose(rep, o['mean']['corr'], equal_nan=True), (name, fam, par, rep, o['mean']['corr'])
                rep = sub.groupby('fold')['rmse'].mean().mean()
                assert np.isclose(rep, o['mean']['mse']), (name, fam, par)
        pd.DataFrame([{'embedding': name, 'family': f, 'params': str(p), 'corr_mean': v['mean']['corr'],
                       'corr_std': v['std']['corr'], 'rmse_mean': v['mean']['mse'], 'rmse_std': v['std']['mse']}
                      for f in ['ridge', 'knn', 'train_condition'] for p, v in stats[f].items()]
                     ).to_csv(f"{out}/table1_all_models_{name}.tsv", sep='\t', index=False)
        print('done', name, best_mse[:3], best_corr[:3], flush=True)

    pd.DataFrame(all_rows).to_csv(f"{out}/per_condition_metrics.tsv", sep='\t', index=False)
    pd.DataFrame(fold_info).to_csv(f"{out}/fold_info.tsv", sep='\t', index=False)
    # Table 1 (all perturbations) and Table 3 (double subset) as produced by the released utils
    t1 = [{'row': k, 'mse_model': str(v['best_model_mse'][:2]), 'rmse': v['best_model_mse'][2], 'rmse_sd': v['best_model_mse'][3],
           'corr_model': str(v['best_model_corr'][:2]), 'corr': v['best_model_corr'][2], 'corr_sd': v['best_model_corr'][3]}
          for k, v in published.items()]
    pd.DataFrame(t1).to_csv(f"{out}/table1_published_procedure.tsv", sep='\t', index=False)
    dbl = gp_utils.get_subset_by_perturbation_type(published, 'double')
    t3 = [{'row': k, 'model(corr-selected)': str(v['best_model_corr'][:2]), 'n': len(v['ranked_genes']),
           'rmse': v['best_model_mse'][2], 'rmse_se': v['best_model_mse'][3],
           'corr': v['best_model_corr'][2], 'corr_se': v['best_model_corr'][3]} for k, v in dbl.items()]
    pd.DataFrame(t3).to_csv(f"{out}/table3_published_procedure.tsv", sep='\t', index=False)
    pickle.dump({k: {'best_model_mse': v['best_model_mse'], 'best_model_corr': v['best_model_corr'],
                     'ranked_genes': v['ranked_genes']} for k, v in published.items()}, open(f"{out}/published.pkl", 'wb'))
    print(pd.DataFrame(t3).to_string())


if __name__ == '__main__':
    main()
