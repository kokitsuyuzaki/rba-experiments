"""Per-condition R^2 (Fig. 5D metric) for the non-CPA predictors on Norman splits 2-14.
Metric = sklearn r2_score(true per-gene mean, predicted per-gene mean) on log-normalised expression,
all 5,000 HVG and the DEG list uns['rank_genes_groups_cov'][f'A549_{cond}_1+1'] -- identical to
fbCPA cpa/api.py evaluate_r2 and cpa-reproducibility Fig4d.ipynb cell 10.
Predictors:
  linear_code   : Fig4d.ipynb cell 3 verbatim logic ((mean_A+mean_B)/2 over TRAIN cells whose condition
                  str.contains(gene); single_perturb_ids = the 105 single-perturbed gene names [assumption]).
  linear_paper  : paper Methods wording: average of the two single-perturbation pseudobulks (train singles only).
  random        : sc.pp.subsample(train cells, n_obs=1000) (scanpy default random_state=0), mean of cells
                  (Fig4d.ipynb cell 14 + api.evaluate_r2).
  additive_single / additive_regression (scripts/rba_additive.py, mode='set'):
                  scope 'train' (primary) = split==train cells; scope 'train_test' (sensitivity) = train+test cells
                  ('test' = in-distribution held-out cells used by CPA for early stopping/LR schedule).
Usage: python eval_baselines.py OUT_TSV"""
import sys, json, time
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
import numpy as np, pandas as pd, scanpy as sc, scipy.sparse as sp
from sklearn.metrics import r2_score
import rba_additive as ra

OUT = sys.argv[1]
adata = sc.read("/data/rba/processed/01_CPA/Norman2019_prep_new.h5ad")
X = adata.X.tocsr() if sp.issparse(adata.X) else sp.csr_matrix(adata.X)
obs = adata.obs; cond = obs["condition"].astype(str).values
var = adata.var_names; degs = adata.uns["rank_genes_groups_cov"]
single_genes = sorted({g for c in set(cond) if "ctrl" in c and c != "ctrl" for g in c.split("+") if g != "ctrl"})
rows, meta = [], {}

def r2s(yt, yp, c):
    de_idx = np.where(var.isin(np.array(degs[f"A549_{c}_1+1"])))[0]
    return r2_score(yt, yp), r2_score(yt[de_idx], yp[de_idx]), len(de_idx)

for split in range(2, 15):
    t0 = time.time(); s = obs[f"split{split}"].values
    tr = s == "train"; trte = (s == "train") | (s == "test"); ood = s == "ood"
    ood_conds = list(pd.unique(cond[ood]))
    # true means
    truth = {c: np.asarray(X[ood & (cond == c)].mean(0)).ravel() for c in ood_conds}
    ncell = {c: int((ood & (cond == c)).sum()) for c in ood_conds}
    preds = {}
    # linear_code: Fig4d cell 3 (+ cell 10 matching of 'A+B' or 'B+A')
    cs = pd.Series(cond[tr]); Xtr = X[tr]
    gmean = {g: np.asarray(Xtr[cs.str.contains(g).values].mean(0)).ravel() for g in single_genes}
    gcont = {g: sorted(set(cs[cs.str.contains(g)])) for g in single_genes}
    for c in ood_conds:
        a, b = c.split("+")
        preds.setdefault("linear_code", {})[c] = (gmean[a] + gmean[b]) / 2
    # linear_paper: singles only (both orientations pooled)
    for c in ood_conds:
        a, b = c.split("+")
        ma = np.asarray(Xtr[np.isin(cs.values, [f"{a}+ctrl", f"ctrl+{a}"])].mean(0)).ravel()
        mb = np.asarray(Xtr[np.isin(cs.values, [f"{b}+ctrl", f"ctrl+{b}"])].mean(0)).ravel()
        preds.setdefault("linear_paper", {})[c] = (ma + mb) / 2
    # random baseline (scanpy 1.8.2 subsample default random_state=0)
    ar = sc.pp.subsample(adata[tr], n_obs=1000, copy=True)
    rnd = np.asarray(ar.X.toarray() if sp.issparse(ar.X) else ar.X).mean(0)
    for c in ood_conds: preds.setdefault("random", {})[c] = rnd
    # additive models
    for scope, mask in [("train", tr), ("train_test", trte)]:
        pb = ra.pseudobulk(X[mask], cond[mask], genes=list(var), mode="set")
        ra.assert_disjoint(pb.index, ood_conds, mode="set")
        m1 = ra.fit_additive_single(pb)
        p1, ok1 = ra.predict_additive_single(m1, ood_conds)
        m2 = ra.fit_additive_regression(pb)
        p2, ok2 = ra.predict_additive_regression(m2, ood_conds)
        meta[f"split{split}_{scope}"] = {"n_train_conditions": len(pb), "lambda": m2["lambda"], "lambda_selection": m2["lambda_selection"],
                                         "cv_loss": m2["cv_loss"], "rank": m2["rank"], "n_params": m2["n_params"],
                                         "single_applicable": int(ok1.sum()), "regression_estimable": int(ok2.sum()), "n_ood": len(ood_conds)}
        for i, c in enumerate(ood_conds):
            preds.setdefault(f"additive_single_{scope}", {})[c] = p1.iloc[i].to_numpy() if ok1.iloc[i] else None
            preds.setdefault(f"additive_regression_{scope}", {})[c] = p2.iloc[i].to_numpy() if ok2.iloc[i] else None
    for model, d in preds.items():
        for c in ood_conds:
            yp = d[c]
            if yp is None:
                rows.append(dict(split=split, condition=c, model=model, applicable=False, n_cells=ncell[c])); continue
            r, rd, nde = r2s(truth[c], yp, c)
            rows.append(dict(split=split, condition=c, model=model, applicable=True, R2_mean=r, R2_mean_DE=rd, n_deg=nde, n_cells=ncell[c]))
    meta[f"split{split}_linear_code_matched_conditions"] = {g: gcont[g] for g in single_genes if any(x not in (f"{g}+ctrl", f"ctrl+{g}") and g not in x.split("+") for x in gcont[g])}
    print(f"split{split} done {time.time()-t0:.0f}s", flush=True)
pd.DataFrame(rows).to_csv(OUT, sep="\t", index=False)
json.dump(meta, open(OUT.replace(".tsv", "_meta.json"), "w"), indent=1, default=str)
