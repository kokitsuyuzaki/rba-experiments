"""Analysis helpers for 01 CPA (Fig. 5D reproduction + Baseline Audit). Called from notebooks/01_CPA.ipynb."""
import numpy as np, pandas as pd
from scipy import stats

LABEL = {"cpa": "CPA", "linear_code": "linear (原著コード)", "random": "baseline (random)",
         "additive_single_train": "Additive-Single", "additive_regression_train": "Additive-Regression",
         "linear_paper": "linear (論文記述: 単独のみ平均)",
         "additive_single_train_test": "Additive-Single (train+test)", "additive_regression_train_test": "Additive-Regression (train+test)"}

def load_long(baselines_tsv, cpa_tsv=None):
    b = pd.read_csv(baselines_tsv, sep="\t")
    b = b[b.applicable]
    parts = [b[["split", "condition", "model", "R2_mean", "R2_mean_DE", "n_cells"]]]
    if cpa_tsv is not None:
        c = pd.read_csv(cpa_tsv, sep="\t")
        c = c.rename(columns={"model_split": "split", "num_cells": "n_cells"})
        cc = c[c.model == "cpa"].assign(model="cpa")
        cr = c[c.model == "baseline"].assign(model="random_cpa_api")
        parts += [cc[["split", "condition", "model", "R2_mean", "R2_mean_DE", "n_cells"]],
                  cr[["split", "condition", "model", "R2_mean", "R2_mean_DE", "n_cells"]]]
    d = pd.concat(parts, ignore_index=True)
    return d

def box_stats(x):
    x = np.sort(np.asarray(x, float)); q1, med, q3 = np.percentile(x, [25, 50, 75]); iqr = q3 - q1
    lo = x[x >= q1 - 1.5 * iqr].min(); hi = x[x <= q3 + 1.5 * iqr].max()
    return dict(n=len(x), whisker_low=lo, Q1=q1, median=med, Q3=q3, whisker_high=hi, min=x.min(), max=x.max(), mean=x.mean())

def paired_split_ci(d, A, D, metric, agg="median"):
    """Delta_s = agg_s(A) - agg_s(D) over splits (same conditions); 95% t-interval across splits."""
    w = d[d.model.isin([A, D])].pivot_table(index=["split", "condition"], columns="model", values=metric).dropna()
    per = w.groupby(level="split").agg(agg)
    delta = per[A] - per[D]; n = len(delta); m = delta.mean(); se = delta.std(ddof=1) / np.sqrt(n)
    tq = stats.t.ppf(0.975, n - 1)
    wil = stats.wilcoxon(w[A], w[D]) if len(w) > 0 else None
    return dict(A=A, D=D, metric=metric, agg=agg, n_splits=n, n_conditions=len(w),
                M_A=per[A].mean(), M_D=per[D].mean(), delta=m, ci_low=m - tq * se, ci_high=m + tq * se,
                splits_A_better=int((delta > 0).sum()), cond_wilcoxon_p=None if wil is None else wil.pvalue,
                cond_frac_A_better=float((w[A] > w[D]).mean()))

def verdict(r, M_Bstar):
    if r["ci_low"] > 0:
        return "優位性維持" if r["M_D"] <= M_Bstar else "優位性縮小"
    if r["ci_high"] < 0:
        return "逆転"
    return "明確な差なし"
