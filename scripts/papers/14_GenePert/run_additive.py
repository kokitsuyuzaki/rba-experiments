"""RBA 14 GenePert: Additive-Single / Additive-Regression under the original 5-fold CV (Table 3 setting).

Training information per fold = the original train-fold conditions only (no validation exists in GenePert).
Main analysis: training means exactly as GenePert's populate_dicts builds them (A+ctrl / ctrl+A collapsed to key 'A'
by dict overwrite: the later label in adata order wins). Sensitivity: cells of both labels pooled (rba pseudobulk).
Control: only the training-fold 'ctrl' condition; in the fold where 'ctrl' is a test condition, Additive-Single is
not applicable (no_control_in_training). The all-ctrl mean is used ONLY inside the original evaluation function
(centring), as for every other method. Lambda for Additive-Regression: train-internal 5-fold CV (rba_additive).

Usage: python -I run_additive.py <dataset_h5ad> <run_dir> <results_dir>
"""
import sys, json
import numpy as np
import pandas as pd

REPO = "/data/rba/processed/14_GenePert/src/GenePert"
sys.path.insert(0, REPO)
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
from GenePertExperiment import GenePertExperiment, populate_dicts  # noqa: E402
import rba_additive as ra  # noqa: E402

data_path, run_dir, res = sys.argv[1:4]
exp = GenePertExperiment(embeddings=None)
exp.load_dataset(data_path)
folds = pd.read_csv(f"{run_dir}/folds.tsv", sep='\t')
obs = exp.adata.obs['condition'].astype(str)
genes = list(exp.adata.var_names)


def to_df(md):
    idx = [ra.canonical_condition(k) for k in md]
    df = pd.DataFrame(np.vstack([np.asarray(v).ravel() for v in md.values()]).astype(float),
                      index=pd.Index(idx, tupleize_cols=False), columns=genes)
    assert not df.index.has_duplicates
    df.attrs['mode'] = 'set'
    return df


rows, app_rows, lam_rows = [], [], []
for variant in ['main_original_dict', 'sens_pooled_cells']:
    for fi in sorted(folds.fold.unique()):
        te_c = folds.loc[folds.fold == fi, 'condition'].tolist()
        tr_c = folds.loc[folds.fold != fi, 'condition'].tolist()
        md_tr, md_te = {}, {}
        populate_dicts(exp.adata[obs.isin(tr_c)], md_tr)
        populate_dicts(exp.adata[obs.isin(te_c)], md_te)
        if variant == 'main_original_dict':
            tr = to_df(md_tr)
        else:
            m = obs.isin(tr_c).to_numpy()
            tr = ra.pseudobulk(exp.adata.X[m], obs[m].tolist(), genes=genes, mode='set')
        dkeys = [k for k in md_te if '+' in k]  # Table-3 subset: names containing '+'
        ra.assert_disjoint(list(tr.index), dkeys)
        y_true = np.vstack([np.asarray(md_te[k]).ravel() for k in dkeys]).astype(float)
        ms = ra.fit_additive_single(tr)
        ps, oks = ra.predict_additive_single(ms, dkeys)
        mr = ra.fit_additive_regression(tr, seed=0)
        pr, okr = ra.predict_additive_regression(mr, dkeys)
        app = ra.applicability_table(list(tr.index), dkeys)
        app['fold'], app['variant'] = fi, variant
        app_rows.append(app)
        lam_rows.append({'variant': variant, 'fold': fi, 'lambda': mr['lambda'], 'selection': mr['lambda_selection'],
                         'cv_loss': json.dumps({str(k): v for k, v in mr['cv_loss'].items()}),
                         'rank': mr['rank'], 'n_params': mr['n_params'], 'n_train_conditions': len(tr),
                         'ctrl_in_train': () in set(tr.index), 'ctrl_source_single': ms['ctrl_source']})
        for nm, P, ok in [('Additive-Single', ps, oks), ('Additive-Regression', pr, okr)]:
            ok = ok.to_numpy()
            if ok.any():
                rm, _, co = exp.evaluate_performance_rowwise(y_true[ok], P.to_numpy()[ok])
            j = 0
            for i, k in enumerate(dkeys):
                if ok[i]:
                    rows.append({'variant': variant, 'fold': fi, 'condition': k, 'method': nm, 'rmse': rm[j], 'corr': co[j]})
                    j += 1
                else:
                    rows.append({'variant': variant, 'fold': fi, 'condition': k, 'method': nm, 'rmse': np.nan, 'corr': np.nan})
        print(variant, fi, len(dkeys), int(oks.sum()), int(okr.sum()), mr['lambda'], flush=True)

pd.DataFrame(rows).to_csv(f"{res}/additive_per_condition.tsv", sep='\t', index=False)
pd.concat(app_rows).to_csv(f"{res}/additive_applicability.tsv", sep='\t', index=False)
pd.DataFrame(lam_rows).to_csv(f"{res}/additive_regression_lambda.tsv", sep='\t', index=False)
