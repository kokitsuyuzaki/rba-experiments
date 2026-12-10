"""03 AttentionPert: Ctrl / Additive-Single / Additive-Regression on the AttentionPert simulation splits,
evaluated with the official AttentionPert metric code (ap_eval). Called from notebooks/03_AttentionPert.ipynb.

Information scopes: "train" (primary) and "train+val" (sensitivity), experiment_plan v0.3 §5.0.
Mode "set": AttentionPert's input is a 0/1 perturbation indicator over genes (pertdata.create_cell_graph), so
A+ctrl / ctrl+A and A+B / B+A are the same model input.
"""
from __future__ import annotations

import pickle

import numpy as np
import pandas as pd

import ap_eval as E
import rba_additive as ra

SUBGROUPS = ("combo_seen0", "combo_seen1", "combo_seen2", "unseen_single")


def load_split(split_dir, seed):
    base = f"{split_dir}/norman_simulation_{seed}_0.75"
    s2c = pickle.load(open(base + ".pkl", "rb"))
    sub = pickle.load(open(base + "_subgroup.pkl", "rb"))
    return s2c, sub


def scope_conditions(s2c, scope):
    return list(s2c["train"]) + (list(s2c["val"]) if scope == "train+val" else [])


def train_means(adata, conds):
    m = adata.obs["condition"].isin(conds).values
    return ra.pseudobulk(adata.X[m], adata.obs["condition"].values[m], genes=list(adata.var["gene_name"]), mode="set")


def fit_and_predict(adata, s2c, sub, scope, lambdas, n_folds, cv_seed=0):
    conds = scope_conditions(s2c, scope)
    tm = train_means(adata, conds)
    test = [c for k in SUBGROUPS for c in sub["test_subgroup"][k]]
    ra.assert_disjoint(tm.index, test)  # no test condition in the training information scope
    ms = ra.fit_additive_single(tm)
    ps, oks = ra.predict_additive_single(ms, test)
    mr = ra.fit_additive_regression(tm, lambdas=lambdas, n_folds=n_folds, seed=cv_seed)
    pr, okr = ra.predict_additive_regression(mr, test)
    app = ra.applicability_table(list(tm.index), test)
    app["condition_label"] = test
    app["subgroup"] = [k for k in SUBGROUPS for _ in sub["test_subgroup"][k]]
    preds = {"Additive-Single": {c: ps.iloc[i].to_numpy() for i, c in enumerate(test) if oks.iloc[i]},
             "Additive-Regression": {c: pr.iloc[i].to_numpy() for i, c in enumerate(test) if okr.iloc[i]}}
    reg_info = {k: mr[k] for k in ("lambda", "lambda_selection", "cv_loss", "cv_skipped_not_estimable", "rank", "n_params")}
    reg_info["n_train_conditions"] = len(tm)
    return preds, app, reg_info


def evaluate_methods(inf, adata, preds_by_method: dict):
    """preds_by_method: method -> {condition: mean vector}. Returns long per-condition metric table."""
    out = []
    for meth, pm in preds_by_method.items():
        if not pm:
            continue
        pc = E.evaluate_means(inf, adata, list(pm), pm)
        pc = pc.reset_index().assign(method=meth)
        out.append(pc)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def ctrl_prediction(adata, conds):
    ctrl = np.asarray(adata.X[(adata.obs["condition"] == "ctrl").values].mean(axis=0)).ravel()
    return {c: ctrl for c in conds}


def load_attnpert_preds(run_dir, seed, n_rep, real_genes):
    out = {}
    for j in range(n_rep):
        f = f"{run_dir}/split{seed}_rep{j}.npz"
        try:
            z = np.load(f, allow_pickle=True)
        except FileNotFoundError:
            continue
        assert z["pred_mean"].shape[1] == real_genes
        out[j] = {c: z["pred_mean"][i] for i, c in enumerate(z["conditions"])}
    return out
