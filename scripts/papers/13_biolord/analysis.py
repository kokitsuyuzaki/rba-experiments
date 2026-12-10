"""13 biolord: Baseline Audit helpers (CPU). Called from notebooks/13_biolord.ipynb.

Original evaluation (biolord_reproducibility scripts/biolord/norman/base_experiment_norman.py L183-237):
  per test condition: sklearn MSE between predicted and true condition mean on the top-20 non-zero DE genes
  (adata.uns["top_non_zero_de_20"][condition_name]); mean within GEARS test subgroup; divided by the GEARS
  no-perturbation model's subgroup mean MSE (no_perturb_subgroup_analysis.pkl) -> "normalized MSE".
Additive predictions are plugged into exactly this computation.
"""
from __future__ import annotations

import io
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_squared_error as sk_mse

sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
import rba_additive as ra  # noqa: E402

SUBGROUPS = ["combo_seen0", "combo_seen1", "combo_seen2", "unseen_single"]
COMBOS = ["combo_seen0", "combo_seen1", "combo_seen2"]


class _SafeUnpickler(pickle.Unpickler):
    """Only numpy scalars/dtypes/arrays and builtins (for the repo's no_perturb pickle and our own outputs)."""
    ALLOWED = {("numpy.core.multiarray", "scalar"), ("numpy", "dtype"), ("numpy.core.multiarray", "_reconstruct"),
               ("numpy", "ndarray")}

    def find_class(self, module, name):
        if (module, name) in self.ALLOWED:
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"blocked {module}.{name}")


def safe_load(path):
    with open(path, "rb") as f:
        return _SafeUnpickler(f).load()


# ---------------------------------------------------------------------------
def load_data(path="/data/rba/raw/biolord/norman2019_biolord.h5ad"):
    import anndata as ad
    a = ad.read_h5ad(path)
    cond = a.obs["condition"].astype(str).values
    name_map = dict(a.obs[["condition", "condition_name"]].astype(str).drop_duplicates().values)
    return a, cond, name_map


def condition_means(X, labels):
    """Raw-label (not canonicalised) means: the truth used by the original evaluation (all cells of the condition)."""
    import scipy.sparse as sp
    codes, uniq = pd.factorize(pd.Series(labels))
    ind = sp.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(len(uniq), len(codes)))
    n = np.asarray(ind.sum(1)).ravel()
    s = ind @ X
    s = s.toarray() if sp.issparse(s) else np.asarray(s)
    return pd.DataFrame(s / n[:, None], index=list(uniq))


def de_index(adata, name_map, cond):
    return np.where(adata.var_names.isin(np.array(adata.uns["top_non_zero_de_20"][name_map[cond]])))[0]


def mse_de(pred, truth, idx):
    return float(sk_mse(np.asarray(pred)[idx], np.asarray(truth)[idx]))


# ---------------------------------------------------------------------------
def split_sets(adata, seed):
    """biolord naming: train / test (= GEARS val) / ood (= GEARS test); subgroups of ood conditions."""
    o = adata.obs[["condition", f"split{seed}", f"subgroup{seed}"]].astype(str).drop_duplicates()
    assert not o["condition"].duplicated().any()
    sets = {k: sorted(o.loc[o[f"split{seed}"] == k, "condition"]) for k in ["train", "test", "ood"]}
    sub = {g: sorted(o.loc[o[f"subgroup{seed}"] == g, "condition"]) for g in SUBGROUPS}
    return sets, sub


def additive_predictions(X, cond, genes, train_conds, test_conds, lam_grid=(0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0)):
    """Fit Additive-Single and Additive-Regression on the training-scope cells only (set mode)."""
    mask = np.isin(cond, list(train_conds))
    tm = ra.pseudobulk(X[mask], cond[mask], genes=genes, mode="set")
    ra.assert_disjoint(tm.index, test_conds, mode="set")
    ms = ra.fit_additive_single(tm)
    ps, oks = ra.predict_additive_single(ms, test_conds)
    mr = ra.fit_additive_regression(tm, lambdas=lam_grid, n_folds=5, seed=0)
    pr, okr = ra.predict_additive_regression(mr, test_conds)
    ps.index = oks.index = pr.index = okr.index = list(test_conds)
    info = {"lambda": mr["lambda"], "lambda_selection": mr["lambda_selection"], "rank": mr["rank"],
            "n_params": mr["n_params"], "n_train_conditions": len(tm), "cv_loss": mr["cv_loss"],
            "cv_skipped": mr["cv_skipped_not_estimable"], "ctrl_source": ms["ctrl_source"]}
    appl = ra.applicability_table(list(train_conds), list(test_conds), mode="set")
    appl.index = list(test_conds)
    return ps, oks, pr, okr, info, appl


# ---------------------------------------------------------------------------
def biolord_run_preds(run_dir, seed, subgroup):
    """{condition_name: (truth, pred, idx_de)} saved by the patched original script."""
    p = Path(run_dir) / f"pred_split{seed}_{subgroup}.pkl"
    return safe_load(p) if p.exists() else None


def gears_per_condition(run_dir, tag, seed):
    p = Path(run_dir) / tag / f"seed{seed}" / "per_condition_metrics.tsv"
    return pd.read_csv(p, sep="\t").set_index("condition") if p.exists() else None


def per_condition_table(adata, cond, name_map, biolord_runs: dict, gears_dir, seeds=range(1, 6)):
    """One row per (seed, test condition) with top-20 DE MSE of every method (original metric, unnormalised).

    biolord_runs: {label: run_dir}. Additive models fitted per seed on train (primary) and train+val (sensitivity).
    """
    X, genes = adata.X, list(adata.var_names)
    truth_all = condition_means(X, cond)
    rows, fitinfo, appl_rows = [], [], []
    for s in seeds:
        sets, sub = split_sets(adata, s)
        test = [c for g in SUBGROUPS for c in sub[g]]
        grp = {c: g for g in SUBGROUPS for c in sub[g]}
        add = {}
        for scope, tr in [("train", sets["train"]), ("train+val", sets["train"] + sets["test"])]:
            ps, oks, pr, okr, info, appl = additive_predictions(X, cond, genes, tr, test)
            add[scope] = (ps, oks, pr, okr)
            fitinfo.append({"seed": s, "scope": scope, **{k: v for k, v in info.items() if k not in ("cv_loss", "cv_skipped")},
                            "cv_loss": info["cv_loss"], "cv_skipped": info["cv_skipped"]})
            appl = appl.assign(seed=s, scope=scope, subgroup=[grp[c] for c in appl.index])
            appl_rows.append(appl.reset_index().rename(columns={"index": "label"}))
        bl = {lab: {g: biolord_run_preds(d, s, g) for g in SUBGROUPS} for lab, d in biolord_runs.items()}
        gm = {t: gears_per_condition(gears_dir, t, s) for t in ["gears", "no_perturb"]}
        for c in test:
            g = grp[c]
            t = truth_all.loc[c].to_numpy()
            idx = de_index(adata, name_map, c)
            r = {"seed": s, "condition": c, "subgroup": g, "n_genes": len(ra.canonical_condition(c))}
            for scope, (ps, oks, pr, okr) in add.items():
                r[f"AS_applicable[{scope}]"] = bool(oks.loc[c])
                r[f"AR_applicable[{scope}]"] = bool(okr.loc[c])
                r[f"Additive-Single[{scope}]"] = mse_de(ps.loc[c].to_numpy(), t, idx) if oks.loc[c] else np.nan
                r[f"Additive-Regression[{scope}]"] = mse_de(pr.loc[c].to_numpy(), t, idx) if okr.loc[c] else np.nan
            for lab, d in bl.items():
                pp = d[g]
                if pp is not None and name_map[c] in pp:
                    tr_, pr_, idx_ = pp[name_map[c]]
                    assert np.array_equal(np.sort(idx_), np.sort(idx)), c
                    r[lab] = mse_de(pr_, tr_, idx_)
                    r[f"{lab}__truth_maxdiff"] = float(np.abs(tr_ - t).max())
                else:
                    r[lab] = np.nan
            for tag, df in gm.items():
                key = "GEARS" if tag == "gears" else "NoPerturb(rerun)"
                r[key] = float(df.loc[c, "mse_de"]) if df is not None and c in df.index else np.nan
            rows.append(r)
    return pd.DataFrame(rows), pd.DataFrame(fitinfo), pd.concat(appl_rows, ignore_index=True)


def normalized(per_cond, methods, nopert_pkl, subset_col=None, normaliser="original"):
    """Subgroup mean MSE / no-perturbation subgroup mean MSE (original definition: ratio of means).

    normaliser="original": repo pickle value (only valid on the full subgroup, subset_col None).
    normaliser="rerun": mean of our GEARS no_perturb rerun over the same condition set (needed for subsets).
    """
    rows = []
    for (s, g), d in per_cond.groupby(["seed", "subgroup"]):
        if subset_col is not None:
            d = d[d[subset_col]]
        if len(d) == 0:
            continue
        den = nopert_pkl[s][g]["mse_de"] if normaliser == "original" else d["NoPerturb(rerun)"].mean()
        for m in methods:
            v = d[m]
            rows.append({"seed": s, "subgroup": g, "method": m, "n": int(v.notna().sum()), "n_set": len(d),
                         "mean_mse_de": v.mean() if v.notna().all() else np.nan, "normaliser": den,
                         "nmse": v.mean() / den if v.notna().all() else np.nan})
    return pd.DataFrame(rows)


def t_interval(x, conf=0.95):
    from scipy import stats
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2:
        return np.nan, np.nan, n
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(n)
    h = stats.t.ppf(0.5 + conf / 2, n - 1) * se
    return m - h, m + h, n
