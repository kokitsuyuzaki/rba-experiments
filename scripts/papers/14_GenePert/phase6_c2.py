"""RBA Phase 6 C2 (14 GenePert): outer-fold predictions for every candidate model, inner-CV model
selection (leakage-free), and the `interaction=True` feature ablation.

Design (specified in advance in docs/phase6/ablation_c2_genepert.md §1):
  * The outer 5-fold CV is exactly the original one (KFold(5, shuffle=True, random_state=2024) on
    adata.obs['condition'].unique()), and the features/targets are built the same way as
    GenePertExperiment.populate_X_y (replicated here so that both the ORIGINAL (shifted) and the CORRECT
    condition label of every prediction row can be stored).
  * Every candidate (ridge alpha in {0.1,1,10}, kNN k in {1,5,10}, train-mean, train-median) is fitted on
    every outer fold, so the four cells of the 2x2 design (labels x selection) are re-aggregations of the
    SAME per-row metrics.
  * Inner CV: KFold(5, shuffle=True, random_state=2024) on the outer-TRAIN conditions only. Candidate
    metrics are inner-fold means of evaluate_performance_rowwise -> selection never touches the test fold.
  * Feature variants: 'sum' (original), 'interaction' (original interaction=True branch, minimally fixed so
    that single perturbations also get 2d features), 'interaction_l2' (interaction block L2-normalised).

Usage: python -I phase6_c2.py <dataset_h5ad> <out_dir> <emb_name=path> [<emb_name=path> ...]
"""
import sys, os, json, pickle
import numpy as np
import pandas as pd

REPO = "/data/rba/processed/14_GenePert/src/GenePert"
sys.path.insert(0, REPO)
from GenePertExperiment import GenePertExperiment, populate_dicts, TrainConditionModel, clean_condition  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402
from sklearn.neighbors import KNeighborsRegressor  # noqa: E402
from sklearn.model_selection import KFold  # noqa: E402

K = 5
SEED_OUTER = 2024          # identical to Phase 2 (run_genepert.py) -> outer features reproduce exactly
SEED_INNER = 20242         # separate stream so the outer stream is untouched
RIDGE = [{'alpha': 0.1}, {'alpha': 1.0}, {'alpha': 10.0}]
KNN = [{'n_neighbors': 1}, {'n_neighbors': 5}, {'n_neighbors': 10}]
# selection order == iteration order of utils.get_best_overall_mse_corr (ridge, knn, mlp, train_condition)
CANDIDATES = ([('ridge', str(tuple(p.items())), p) for p in RIDGE]
              + [('knn', str(tuple(p.items())), p) for p in KNN]
              + [('train_condition', s, {'strategy': s}) for s in ['mean', 'median']])


def make_model(family, params):
    if family == 'ridge':
        return Ridge(**params)
    if family == 'knn':
        return KNeighborsRegressor(**params)
    return TrainConditionModel(**params)


# ---------------------------------------------------------------- features (mirrors populate_X_y)
def featurize(mean_dict, embeddings, emb_size, variant):
    """Return X, y, gene_name_X_map, keys. Mirrors GenePertExperiment.populate_X_y row for row.

    variant 'sum'            : identical to populate_X_y(interaction=False)
    variant 'interaction'    : populate_X_y(interaction=True) for multi-gene conditions; single-gene
                               conditions get [e/||e||, e] (the interaction branch's prod() over one
                               element is e), missing-embedding conditions get a 2d random vector.
    variant 'interaction_l2' : as 'interaction' but the interaction block is L2-normalised per row.
    """
    X, y, name_map, keys = [], [], [], []
    inter = variant != 'sum'
    for gene_name, mean_value in mean_dict.items():
        keys.append(gene_name)
        genes = gene_name.split('+')
        if len(genes) == 1:
            g = genes[0]
            if g in embeddings:
                e = np.asarray(embeddings[g], dtype=float)
                base = e / np.linalg.norm(e)
                if inter:
                    blk = e.copy()
                    if variant == 'interaction_l2':
                        blk = blk / np.linalg.norm(blk)
                    X.append(np.concatenate([base, blk]))
                else:
                    X.append(base)
                name_map.append(g)
            else:
                rv = np.random.randn(emb_size * 2 if inter else emb_size)
                X.append(rv / np.linalg.norm(rv))
        else:
            valid = [g for g in genes if g in embeddings]
            if len(valid) == len(genes):
                embs = [np.asarray(embeddings[g], dtype=float) for g in valid]
                comb = np.sum(embs, axis=0)
                comb = comb / np.linalg.norm(comb)
                if inter:
                    blk = np.ones_like(embs[0])
                    for e in embs:
                        blk = blk * e
                    if variant == 'interaction_l2':
                        blk = blk / np.linalg.norm(blk)
                    X.append(np.concatenate([comb, blk]))
                else:
                    X.append(comb)
                name_map.append(gene_name)
            else:
                rv = np.random.randn(emb_size * 2 if inter else emb_size)
                X.append(rv / np.linalg.norm(rv))
        y.append(np.asarray(mean_value).flatten())
    return np.array(X), np.array(y), name_map, keys


# ---------------------------------------------------------------- per-condition means (exact, fast)
def build_mean_dict(cond_mean, appearance_order, subset):
    """Reproduce populate_dicts for a condition-defined subset.

    Subsets are defined by whole conditions, so the within-subset mean of a raw condition equals its
    global mean. populate_dicts iterates obs['condition'].unique() (= global appearance order restricted
    to the subset) and lets the LAST raw label of a collapsed key win.
    """
    md = {}
    sub = set(subset)
    for raw in appearance_order:
        if raw in sub:
            md[clean_condition(raw)] = cond_mean[raw]
    return md


def main():
    data_path, out = sys.argv[1], sys.argv[2]
    embs = [a.split('=', 1) for a in sys.argv[3:]]
    variants = os.environ.get('RBA_VARIANTS', 'sum,interaction,interaction_l2').split(',')
    os.makedirs(out, exist_ok=True)

    exp = GenePertExperiment(embeddings=None)
    exp.load_dataset(data_path)
    obs = exp.adata.obs['condition'].astype(str)
    uc = exp.adata.obs['condition'].unique()
    uc = np.asarray([str(c) for c in uc])
    appearance = list(pd.unique(obs))  # global first-appearance order of raw labels
    cond_mean = {}
    Xall = exp.adata.X
    for raw in appearance:
        m = (obs == raw).to_numpy()
        blk = Xall[m]
        cond_mean[raw] = np.asarray(np.mean(blk, axis=0)).ravel()
    kf = KFold(n_splits=K, shuffle=True, random_state=2024)
    folds = [(uc[tr], uc[te]) for tr, te in kf.split(uc)]

    # sanity: build_mean_dict == populate_dicts on each outer fold
    for tr, te in folds:
        for cs in (tr, te):
            ref = {}
            populate_dicts(exp.adata[obs.isin(list(cs))], ref)
            got = build_mean_dict(cond_mean, appearance, cs)
            assert list(ref.keys()) == list(got.keys()), 'mean_dict key order mismatch'
            for k in ref:
                assert np.allclose(np.asarray(ref[k]).ravel(), got[k]), f'mean_dict value mismatch {k}'
    print('build_mean_dict verified against populate_dicts', flush=True)

    rows, outer_agg, inner_agg, sel_rows = [], [], [], []
    for name, path in embs:
        with open(path, 'rb') as fp:
            embeddings = pickle.load(fp)
        emb_size = len(next(iter(embeddings.values())))
        exp.embeddings = embeddings
        for variant in variants:
            np.random.seed(SEED_OUTER)
            for fi, (tr, te) in enumerate(folds):
                md_tr = build_mean_dict(cond_mean, appearance, tr)
                md_te = build_mean_dict(cond_mean, appearance, te)
                Xtr, ytr, _, _ = featurize(md_tr, embeddings, emb_size, variant)
                Xte, yte, map_te, keys_te = featurize(md_te, embeddings, emb_size, variant)
                shifted = [map_te[i] if i < len(map_te) else None for i in range(len(keys_te))]
                for fam, par, p in CANDIDATES:
                    m = make_model(fam, p)
                    m.fit(Xtr, ytr)
                    yp = m.predict(Xte)
                    rm, _, co = exp.evaluate_performance_rowwise(yte, yp)
                    outer_agg.append({'embedding': name, 'variant': variant, 'fold': fi, 'family': fam,
                                      'params': par, 'rmse': float(np.mean(rm)), 'corr': float(np.mean(co))})
                    for i, k in enumerate(keys_te):
                        rows.append({'embedding': name, 'variant': variant, 'fold': fi, 'family': fam,
                                     'params': par, 'condition': k, 'shifted_label': shifted[i],
                                     'rmse': rm[i], 'corr': co[i]})
                # ---- inner CV on the outer-train conditions only (separate RNG stream) ----
                st = np.random.get_state()
                np.random.seed(SEED_INNER + 97 * fi)
                ikf = KFold(n_splits=K, shuffle=True, random_state=2024)
                acc = {}
                for ii, (itr, ite) in enumerate(ikf.split(tr)):
                    md_itr = build_mean_dict(cond_mean, appearance, tr[itr])
                    md_ite = build_mean_dict(cond_mean, appearance, tr[ite])
                    Xi, yi, _, _ = featurize(md_itr, embeddings, emb_size, variant)
                    Xj, yj, _, _ = featurize(md_ite, embeddings, emb_size, variant)
                    for fam, par, p in CANDIDATES:
                        m = make_model(fam, p)
                        m.fit(Xi, yi)
                        rm, _, co = exp.evaluate_performance_rowwise(yj, m.predict(Xj))
                        acc.setdefault((fam, par), {'rmse': [], 'corr': []})
                        acc[(fam, par)]['rmse'].append(np.mean(rm))
                        acc[(fam, par)]['corr'].append(np.mean(co))
                np.random.set_state(st)
                for (fam, par), v in acc.items():
                    inner_agg.append({'embedding': name, 'variant': variant, 'outer_fold': fi, 'family': fam,
                                      'params': par, 'inner_rmse': float(np.mean(v['rmse'])),
                                      'inner_corr': float(np.mean(v['corr']))})
                print('outer fold done', name, variant, fi, flush=True)

    pd.DataFrame(rows).to_csv(f"{out}/per_row_metrics.tsv", sep='\t', index=False)
    pd.DataFrame(outer_agg).to_csv(f"{out}/outer_fold_means.tsv", sep='\t', index=False)
    pd.DataFrame(inner_agg).to_csv(f"{out}/inner_cv_means.tsv", sep='\t', index=False)
    json.dump({'data': data_path, 'k': K, 'seed_outer': SEED_OUTER, 'seed_inner': SEED_INNER,
               'variants': variants, 'embeddings': dict(embs),
               'repo_commit': '31c0034211010696ba76dc62cb875af51bfe6f4a'},
              open(f"{out}/meta.json", 'w'), indent=1)
    print('written', out, flush=True)


if __name__ == '__main__':
    main()
