"""Aggregation, figures and provisional Claim Audit for 12 scLAMBDA (called from notebooks/12_scLAMBDA.ipynb).
Inputs: /data/rba/runs/12_scLAMBDA/eval_main/{metrics,gi,info,applicability}_seed*.tsv/json (evaluate.py).
Uncertainty (experiment_plan v0.3 §7.2-2): 10 splits (1 model run per split) -> per-split paired difference
of subset means, t-interval across splits (df=9). Test conditions recur across splits (recorded).
"""
import glob, json
import numpy as np, pandas as pd
from scipy import stats

EV = "/data/rba/runs/12_scLAMBDA/eval_main"
HIGHER = {"pcc_hvg": True, "pcc_deg": True, "w2_hvg": False, "w2_deg": False, "mse_hvg": False,
          "rmse_magnitude": False, "rmse_model_fit": False, "rmse_similarity": False}
SUBS = ["unseen_single", "combo_seen0", "combo_seen1", "combo_seen2"]
PAPER_SUB = {"all": "Fig5b", "unseen_single": "Fig5c (0/1 seen)", "combo_seen0": "Fig5d (0/2 seen)",
             "combo_seen1": "Fig5e (1/2 seen)", "combo_seen2": "Fig5f (2/2 seen)"}
ADD = ["Additive-Single", "Additive-Regression"]


def load():
    m = pd.concat([pd.read_csv(f, sep="\t") for f in sorted(glob.glob(f"{EV}/metrics_seed*.tsv"))])
    g = pd.concat([pd.read_csv(f, sep="\t") for f in sorted(glob.glob(f"{EV}/gi_seed*.tsv"))])
    a = pd.concat([pd.read_csv(f, sep="\t") for f in sorted(glob.glob(f"{EV}/applicability_seed*.tsv"))])
    info = [json.load(open(f)) for f in sorted(glob.glob(f"{EV}/info_seed*.json"))]
    return m, g, a, info


def per_split_means(m, metrics=("pcc_hvg", "w2_hvg", "pcc_deg", "w2_deg")):
    """mean over test conditions per (seed, method, subgroup) + 'all' (all test perturbations)."""
    s = m.groupby(["seed", "method", "subgroup"])[list(metrics)].mean().reset_index()
    al = m.groupby(["seed", "method"])[list(metrics)].mean().reset_index().assign(subgroup="all")
    return pd.concat([s, al], ignore_index=True)


def repro_table(m, reported):
    """scLAMBDA (generate) reproduced: mean/SD/median over 10 splits vs reported (text mean or figure median)."""
    ps = per_split_means(m)
    rows = []
    for _, r in reported.iterrows():
        meth = {"scLAMBDA": "scLAMBDA", "GenePert": "GenePert(reimpl)"}.get(r["method"])
        sub = r["subgroup"]
        if meth is None:
            rows.append({**r.to_dict(), "reproduced": np.nan, "reproduced_sd": np.nan, "n_rep_reproduced": 0,
                         "implementation": "not_run"})
            continue
        if r["metric"].startswith("rmse_"):
            continue
        v = ps[(ps.method == meth) & (ps.subgroup == sub)][r["metric"]]
        rep = v.mean() if r["stat"] == "mean" else v.median()
        rows.append({**r.to_dict(), "reproduced": rep, "reproduced_sd": v.std(ddof=1), "n_rep_reproduced": len(v),
                     "implementation": "official model + reimplemented evaluation" if meth == "scLAMBDA"
                     else "reimplementation (model and evaluation)"})
    df = pd.DataFrame(rows)
    df["abs_diff"] = df["reproduced"] - df["reported"]
    df["rel_diff"] = df["abs_diff"] / df["reported"].abs()
    for t in (5, 10, 20):
        df[f"within_{t}pct"] = df["rel_diff"].abs() <= t / 100
    return df


def gi_rmse(g, methods, scope_methods_for_subset=None):
    """Per seed RMSE(pred score - truth score) over combos where all `scope_methods_for_subset` have predictions."""
    t = g[g.method == "truth"].set_index(["seed", "condition"])
    rows = []
    for seed, gs in g.groupby("seed"):
        conds = set(gs[gs.method == "truth"].condition)
        for sm in (scope_methods_for_subset or []):
            conds &= set(gs[gs.method == sm].condition)
        for meth in methods:
            p = gs[(gs.method == meth) & gs.condition.isin(conds)].set_index(["seed", "condition"])
            if len(p) == 0:
                continue
            row = {"seed": seed, "method": meth, "n": len(p)}
            for sc in ("magnitude", "model_fit", "similarity", "magnitude_ols", "model_fit_ols"):
                if sc in p:
                    row[f"rmse_{sc}"] = float(np.sqrt(np.mean((p[sc] - t.loc[p.index, sc]) ** 2)))
            rows.append(row)
    return pd.DataFrame(rows)


def subset_split_means(m, add_method, scope, methods, metrics=("pcc_hvg", "w2_hvg", "pcc_deg", "w2_deg")):
    """Per seed: restrict every method to the test conditions where `add_method|scope` is applicable."""
    key = f"{add_method}|{scope}"
    ok = m[m.method == key][["seed", "condition"]]
    sub = m.merge(ok, on=["seed", "condition"])
    sub = sub[sub.method.isin(methods + [key])]
    out = sub.groupby(["seed", "method"])[list(metrics)].mean().reset_index()
    n = ok.groupby("seed").size().rename("n_applicable").reset_index()
    return out.merge(n, on="seed")


def paired_ci(a, d, higher):
    """Delta = M(A) - M(D) in 'higher is better' orientation; t-interval across splits."""
    a, d = np.asarray(a, float), np.asarray(d, float)
    delta = (a - d) if higher else (d - a)
    n = len(delta); mu = delta.mean(); se = delta.std(ddof=1) / np.sqrt(n)
    tq = stats.t.ppf(0.975, n - 1)
    return mu, mu - tq * se, mu + tq * se, n


def verdict(lo, hi, mD, mB, higher):
    if lo > 0:
        better_than_B = (mD > mB) if higher else (mD < mB)
        return "優位性縮小" if better_than_B else "優位性維持"
    if hi < 0:
        return "逆転"
    return "明確な差なし"
