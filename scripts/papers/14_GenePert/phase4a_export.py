"""Phase 4A Metric Audit export for 14 GenePert (read-only on Phase 2/3 outputs).

Writes results/phase4/metric_audit/preds/14_GenePert.npz (+ .json) for Norman and, with
`wessels`, 14_GenePert_wessels.npz.

Design of the original benchmark (Table 3): 5-fold CV over conditions
(KFold(5, shuffle=True, random_state=2024) on adata.obs.condition.unique()), so every condition is
a test condition in exactly one fold. The npz therefore holds all 131 double-perturbation test
conditions at once, with a `fold` array; `train_means` holds the five per-fold training scopes
stacked, identified by `train_fold` (the training scope of a test condition with fold == k is the
block of rows with train_fold == k).
Predictions use the model family/hyper-parameter the original selection picked (ridge alpha=0.1 for
both embeddings, 'mean' for the Train-mean row), taken from the per-fold matrices saved by
run_genepert.py with the CORRECT condition labels (the official code shifts labels; see audit 5.2).

Usage: /data/conda/envs/rba-genepert/bin/python -I phase4a_export.py [norman|wessels]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc
from scipy.stats import pearsonr

REPO_SRC = "/data/rba/processed/14_GenePert/src/GenePert"
sys.path.insert(0, REPO_SRC)
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
from GenePertExperiment import populate_dicts  # noqa: E402
import rba_additive as ra  # noqa: E402

DS = sys.argv[1] if len(sys.argv) > 1 else "norman"
REPO = Path("/home/ubuntu/rba-experiments")
OUT = REPO / "results/phase4/metric_audit/preds"
RUN = Path(f"/data/rba/runs/14_GenePert/{DS}")
RES = REPO / f"results/14_GenePert/{DS}"
TAG = "14_GenePert" if DS == "norman" else "14_GenePert_wessels"
OUT.mkdir(parents=True, exist_ok=True)

meta = json.loads((RUN / "split_meta.json").read_text())
adata = sc.read_h5ad(meta["data"])
genes = np.asarray(adata.var["gene_name"].values if "gene_name" in adata.var else adata.var_names, dtype=str)
obs = adata.obs["condition"].astype(str)
folds = pd.read_csv(RUN / "folds.tsv", sep="\t")
K = int(meta["k"])
ctrl_all = np.asarray(adata[obs == "ctrl"].to_df().mean())      # == GenePertExperiment.get_mean_control()

rows, y_true, preds_raw, app_s, app_r = [], [], {}, [], []
train_means, train_conditions, train_fold = [], [], []
PRED_FILES = {"GenePert_GPT-4": "_pred_GPT-4_fold{k}_ridge_alpha_0.1_.npy",
              "GenePert_GPT-3.5": "_pred_GPT-3.5_fold{k}_ridge_alpha_0.1_.npy",
              "TrainMean": "_pred_GPT-4_fold{k}_train_condition_mean.npy"}
for name in PRED_FILES:
    preds_raw[name] = []
add_pred = {"AdditiveSingle": [], "AdditiveRegression": []}
reg_fits = {}

for k in range(K):
    keys = json.loads((RUN / f"_fold{k}_keys.json").read_text())
    yte = np.load(RUN / f"_fold{k}_yte.npy")
    assert yte.shape == (len(keys), len(genes))
    sel = [i for i, key in enumerate(keys) if "+" in key]           # Table-3 subset = doubles
    te_keys = [keys[i] for i in sel]
    # per-fold training means exactly as GenePert's populate_dicts (A+ctrl / ctrl+A collapse, later wins)
    tr_labels = folds.loc[folds.fold != k, "condition"].tolist()
    md_tr = {}
    populate_dicts(adata[obs.isin(tr_labels)], md_tr)
    tm = pd.DataFrame(np.vstack([np.asarray(v).ravel() for v in md_tr.values()]).astype(float),
                      index=pd.Index([ra.canonical_condition(key) for key in md_tr], tupleize_cols=False),
                      columns=list(genes))
    tm.attrs["mode"] = "set"
    assert not tm.index.has_duplicates
    ra.assert_disjoint(list(tm.index), te_keys)
    ms = ra.fit_additive_single(tm)
    mr = ra.fit_additive_regression(tm, seed=0)
    ps, oks = ra.predict_additive_single(ms, te_keys)
    pr, okr = ra.predict_additive_regression(mr, te_keys)
    reg_fits[f"fold{k}"] = {kk: mr[kk] for kk in ("lambda", "lambda_selection", "rank", "n_params")}
    reg_fits[f"fold{k}"]["ctrl_in_train_scope"] = () in set(tm.index)
    add_pred["AdditiveSingle"].append(ps.to_numpy())
    add_pred["AdditiveRegression"].append(pr.to_numpy())
    app_s.append(oks.to_numpy())
    app_r.append(okr.to_numpy())
    y_true.append(yte[sel])
    for name, pat in PRED_FILES.items():
        preds_raw[name].append(np.load(RUN / pat.format(k=k))[sel])
    rows += [{"condition": key, "fold": k, "n_cells": int((obs == key).sum())} for key in te_keys]
    train_means.append(tm.to_numpy())
    train_conditions += ["+".join(key) if key else "ctrl" for key in tm.index]
    train_fold += [k] * len(tm)

meta_rows = pd.DataFrame(rows)
conditions = meta_rows.condition.tolist()
y_true = np.vstack(y_true)
preds = {n: np.vstack(v).astype(np.float32) for n, v in preds_raw.items()}
preds.update({n: np.vstack(v).astype(np.float32) for n, v in add_pred.items()})
app_single, app_reg = np.concatenate(app_s), np.concatenate(app_r)

# ---- check the recomputed additive predictions against the Phase 3 per-condition metrics ----
ph3 = pd.read_csv(RES / "additive_per_condition.tsv", sep="\t")
ph3 = ph3[ph3.variant == "main_original_dict"].set_index(["method", "condition"])
chk = []
for nm, ph3nm, ok in (("AdditiveSingle", "Additive-Single", app_single),
                      ("AdditiveRegression", "Additive-Regression", app_reg)):
    for i, c in enumerate(conditions):
        if not ok[i]:
            continue
        p = preds[nm][i].astype(np.float64)
        got = {"rmse": float(np.sqrt(((p - y_true[i]) ** 2).mean())),
               "corr": float(pearsonr(p - ctrl_all, y_true[i] - ctrl_all)[0])}
        for key, v in got.items():
            chk.append({"method": nm, "condition": c, "metric": key, "recomputed": v,
                        "phase3": float(ph3.loc[(ph3nm, c), key])})
chk = pd.DataFrame(chk)
chk["abs_diff"] = (chk.recomputed - chk.phase3).abs()
check_summary = {"n_compared": int(len(chk)), "max_abs_diff": float(chk.abs_diff.max()),
                 "max_abs_diff_row": chk.loc[chk.abs_diff.idxmax()].to_dict()}

# ---- also check the reproduced GenePert values against the Phase 2 per-condition table ----
rep = pd.read_csv(RES / "genepert_per_condition_metrics.tsv", sep="\t")
rep_chk = {}
for name, label, fam, par in (("GenePert_GPT-4", "GPT-4", "ridge", "(('alpha', 0.1),)"),
                              ("GenePert_GPT-3.5", "GPT-3.5", "ridge", "(('alpha', 0.1),)"),
                              ("TrainMean", "GPT-4", "train_condition", "mean")):
    sub = rep[(rep.embedding == label) & (rep.family == fam) & (rep["params"].astype(str) == par)]
    sub = sub.set_index("condition")
    dr, dc = [], []
    for i, c in enumerate(conditions):
        if c in sub.index:
            p = preds[name][i].astype(np.float64)
            dr.append(abs(float(np.sqrt(((p - y_true[i]) ** 2).mean())) - float(sub.loc[c, "rmse"])))
            dc.append(abs(float(pearsonr(p - ctrl_all, y_true[i] - ctrl_all)[0]) - float(sub.loc[c, "corr"])))
    rep_chk[name] = {"n": len(dr), "max_abs_diff_rmse": float(max(dr)) if dr else None,
                     "max_abs_diff_corr": float(max(dc)) if dc else None}

np.savez_compressed(
    OUT / f"{TAG}.npz",
    genes=genes, conditions=np.asarray(conditions, dtype=str),
    subgroup=np.asarray(["n/a"] * len(conditions), dtype=str),
    fold=meta_rows.fold.to_numpy(), n_cells=meta_rows.n_cells.to_numpy(),
    y_true=y_true.astype(np.float32), ctrl_train=ctrl_all.astype(np.float32),
    ctrl_eval=ctrl_all.astype(np.float32),
    applicable_single=app_single, applicable_regression=app_reg,
    train_means=np.vstack(train_means).astype(np.float32),
    train_conditions=np.asarray(train_conditions, dtype=str),
    train_fold=np.asarray(train_fold, dtype=np.int64),
    **{f"pred__{k}": v for k, v in preds.items()})

info = {
    "paper_id": "14", "method": "GenePert",
    "dataset": ("Norman2019 (GEARS Dataverse perturb_processed.h5ad, 91,205 cells x 5,045 genes; GenePert reads "
                "the h5ad directly, no GO filter)" if DS == "norman" else
                "Wessels/CaRPool-seq THP-1, RBA reconstruction from scPerturb v1.4 (the authors' processed data "
                "is not public; the reproduction FAILED, RMSE ~1.5x the reported value)"),
    "expression_space": "condition means of adata.X as distributed (log-normalised); no transform applied",
    "split": f"{K}-fold CV over conditions, KFold(n_splits={K}, shuffle=True, random_state=2024) on "
             f"adata.obs['condition'].unique(); every condition is test in exactly one fold",
    "seed_used": "no training seed (ridge/kNN are deterministic); np.random.seed(2024) only for the random "
                 "vectors given to conditions without an embedding",
    "n_test_conditions": len(conditions),
    "primary_metric": "RMSE and Pearson r of control-centred condition means over all genes (Table 3, doubles)",
    "primary_metric_direction": "RMSE lower_is_better / Pearson higher_is_better",
    "pred_sources": {n: str(RUN / PRED_FILES[n].format(k="<fold>")) for n in PRED_FILES} | {
        "AdditiveSingle": "recomputed with scripts/rba_additive.py (per-fold train scope, mode=set, "
                          "training means built with the official populate_dicts)",
        "AdditiveRegression": "recomputed with scripts/rba_additive.py (per-fold train scope, mode=set)"},
    "model_selection_note": "ridge alpha=0.1 and 'mean' are the families/hyper-parameters the official "
                            "utils.get_best_overall_mse_corr selected ON THE TEST FOLDS (the original design); "
                            "the additive models used train-internal CV only",
    "label_shift_note": "the official code mislabels rows after a condition without an embedding (audit 5.2). "
                        "This npz uses the CORRECT labels (run_genepert.py replay); the published-procedure "
                        "numbers with the shifted labels are in results/14_GenePert/<ds>/table3_published_procedure.tsv",
    "additive_recompute_check": check_summary,
    "genepert_recompute_check": rep_chk,
    "additive_regression_fit": reg_fits,
    "ctrl_definition": "mean of ALL 'ctrl' cells of the h5ad, computed once in load_dataset and used by "
                       "evaluate_performance_rowwise for centring in every fold (control_source = all_ctrl_cells). "
                       "ctrl_train is the same vector, but note that 'ctrl' is a TEST condition of fold 0, so for "
                       "fold-0 conditions there is no control inside the training scope and applicable_single is False.",
    "train_means_semantics": "five per-fold training scopes stacked; row block train_fold == k is the training "
                             "scope for the test conditions with fold == k",
    "de20_idx": "absent: GenePert does not use a DE gene subset (all genes are evaluated)",
    "deviations": ["Comparison embeddings ESM2 / Geneformer / scGPT / GenePT+ESM2 could not be run (embeddings "
                   "not released) and are absent; only reported values exist for them.",
                   "Single-perturbation test conditions are excluded (Table 3 is the double subset); they are "
                   "present in train_means of the folds where they are training conditions."],
    "unconfirmed": ["Which Norman h5ad version the authors used (the reproduction matches norman.zip).",
                    "Whether the published Table 3 includes the label shift (inferred from the agreement)."]}
(OUT / f"{TAG}.json").write_text(json.dumps(info, indent=1, default=float))
print(json.dumps(check_summary, indent=1, default=float))
print("genepert check", json.dumps(rep_chk, default=float))
print("applicable single/regression:", int(app_single.sum()), int(app_reg.sum()), "of", len(conditions))
print("npz written", (OUT / f"{TAG}.npz").stat().st_size / 1e6, "MB")
