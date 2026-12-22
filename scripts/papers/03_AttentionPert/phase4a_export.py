"""Phase 4A — export 03 AttentionPert (Norman, AttentionPert simulation Split 1) condition means to npz.

Run in env rba-attentionpert (python 3.7) so the official attnpert/inference.py can be used for the
Phase 3 cross-check, exactly as scripts/papers/03_AttentionPert/{ap_eval,baseline}.py do.
Reads only Phase 2/3 outputs:
  /data/rba/runs/03_AttentionPert/preds/split1_rep{0..4}.npz       (AttentionPert predictions)
  /data/rba/processed/03_AttentionPert/data/norman/{perturb_processed.h5ad,splits/*.pkl}
  results/03_AttentionPert/per_condition_additive.tsv              (for the check)

Usage: python phase4a_export.py OUT_NPZ OUT_JSON [split] [rep]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "scripts/papers/03_AttentionPert"))
import ap_eval as E  # noqa: E402
import baseline as B  # noqa: E402
import rba_additive as ra  # noqa: E402

OUT_NPZ, OUT_JSON = sys.argv[1], sys.argv[2]
SPLIT = int(sys.argv[3]) if len(sys.argv) > 3 else 1
REP = int(sys.argv[4]) if len(sys.argv) > 4 else 0
AP_REPO = "/data/rba/models/03_AttentionPert/src/AttentionPert"
PROC = Path("/data/rba/processed/03_AttentionPert/data/norman")
cfg = json.load(open(REPO / "results/03_AttentionPert/config.json"))

adata = sc.read_h5ad(str(PROC / "perturb_processed.h5ad"))
genes = np.asarray(adata.var["gene_name"].values, dtype=str)
s2c, sub_raw = B.load_split(str(PROC / "splits"), SPLIT)
sub = {c: k for k in B.SUBGROUPS for c in sub_raw["test_subgroup"][k]}

z = np.load(f"/data/rba/runs/03_AttentionPert/preds/split{SPLIT}_rep{REP}.npz", allow_pickle=True)
conditions = [str(c) for c in z["conditions"]]
pred_ap = np.asarray(z["pred_mean"], dtype=np.float32)
n_cells = np.asarray(z["n_cells"], dtype=np.int64)
assert set(conditions) == set(sub), (len(conditions), len(sub))

# observed condition means (evaluation truth; the official metrics average cells per condition first)
obs_c = adata.obs["condition"].values
X = adata.X


def cmean(c):
    return np.asarray(X[obs_c == c].mean(axis=0)).ravel()


y_true = np.stack([cmean(c) for c in conditions]).astype(np.float32)
ctrl = cmean("ctrl").astype(np.float32)
assert "ctrl" in set(s2c["train"])

# additive models, primary Phase 3 setting (train scope only, mode='set')
preds, app, reg = B.fit_and_predict(adata, s2c, sub_raw, "train", cfg["regression_lambdas"],
                                    cfg["regression_cv_folds"], cfg["regression_cv_seed"])
app = app.set_index("condition_label")
pred_s = np.full_like(y_true, np.nan)
pred_r = np.full_like(y_true, np.nan)
for i, c in enumerate(conditions):
    if c in preds["Additive-Single"]:
        pred_s[i] = preds["Additive-Single"][c]
    if c in preds["Additive-Regression"]:
        pred_r[i] = preds["Additive-Regression"][c]
ok_s = app.loc[conditions, "additive_single_applicable"].to_numpy(bool)
ok_r = app.loc[conditions, "additive_regression_estimable"].to_numpy(bool)
assert (ok_s == np.isfinite(pred_s).all(1)).all() and (ok_r == np.isfinite(pred_r).all(1)).all()

# cross-check with the official metric code against the Phase 3 table
inf = E.load_official_inference(AP_REPO)
ph3 = pd.read_csv(REPO / "results/03_AttentionPert/per_condition_additive.tsv", sep="\t")
ph3 = ph3[(ph3.split == SPLIT) & (ph3.scope == "train")]
checks = {}
ev = B.evaluate_methods(inf, adata, {"AttentionPert": {c: pred_ap[i] for i, c in enumerate(conditions)}, **preds})
for name in ("Additive-Single", "Additive-Regression"):
    a = ev[ev.method == name].set_index("condition")
    b = ph3[ph3.method == name].set_index("condition")
    cols = [c for c in a.columns if c in b.columns and a[c].dtype.kind == "f"]
    assert set(a.index) == set(b.index), (name, len(a), len(b))
    checks[name] = {"n_conditions": int(len(a)),
                    "max_abs_diff_all_metrics": float((a[cols] - b.loc[a.index, cols]).abs().max().max()),
                    "metrics": cols}
a = ev[ev.method == "AttentionPert"].set_index("condition")
runs = pd.read_csv(REPO / "results/03_AttentionPert/runs_subgroup_metrics.tsv", sep="\t")
checks["AttentionPert_subgroup_vs_run_log"] = {}
for k in B.SUBGROUPS:
    cs = [c for c in conditions if sub[c] == k]
    r = runs[(runs.method == "AttentionPert") & (runs.split == SPLIT) & (runs.rep == REP) & (runs.subgroup == k)]
    if len(r) == 1 and "mse_de" in r.columns:
        checks["AttentionPert_subgroup_vs_run_log"][k] = {
            "recomputed_mse_de": float(a.loc[cs, "mse_de"].mean()), "phase2_mse_de": float(r.mse_de.iloc[0])}

# Top-20 DE genes of the primary metric MSE(DE) = mse_top20_de_non_dropout
gid2idx = {g: i for i, g in enumerate(adata.var_names)}
c2full = dict(adata.obs[["condition", "condition_name"]].values)
nd = adata.uns["top_non_dropout_de_20"]
de20 = np.full((len(conditions), 20), -1, dtype=np.int64)
for i, c in enumerate(conditions):
    idx = [gid2idx[x] for x in nd[c2full[c]]]
    de20[i, :len(idx)] = idx[:20]

tm = B.train_means(adata, B.scope_conditions(s2c, "train"))
tr_labels = ["ctrl" if k == () else ("+".join(k) if len(k) > 1 else k[0] + "+ctrl") for k in tm.index]
out = {
    "genes": genes, "conditions": np.array(conditions),
    "subgroup": np.array([sub[c] for c in conditions]),
    "y_true": y_true, "ctrl_train": ctrl, "ctrl_eval": ctrl,
    "pred__AttentionPert": pred_ap,
    "pred__Ctrl": np.tile(ctrl, (len(conditions), 1)),
    "pred__AdditiveSingle": pred_s.astype(np.float32),
    "pred__AdditiveRegression": pred_r.astype(np.float32),
    "applicable_single": ok_s, "applicable_regression": ok_r,
    "n_cells": n_cells, "de20_idx": de20,
    "train_means": tm.to_numpy(np.float32), "train_conditions": np.array(tr_labels),
}
np.savez_compressed(OUT_NPZ, **out)

json.dump({
    "paper_id": "03", "method": "AttentionPert",
    "dataset": "Norman2019, GEARS preprocessing (perturb_processed.h5ad, 5,045 genes, 91,205 cells, 284 conditions; AttentionPert applies no GO filter)",
    "expression_space": "log-normalised values distributed by the GEARS authors (max 8.90); not re-normalised",
    "split": f"AttentionPert DataSplitter simulation, Split {SPLIT} (= main Table 1); test 116 conditions = combo_seen0 9 / combo_seen1 52 / combo_seen2 18 / unseen_single 37",
    "seed_used": f"Split {SPLIT}, training repeat {REP} of 5",
    "seed_choice_note": "Phase 2/3 averaged 5 training repeats per split; repeat 0 is exported. Repeat-to-repeat SD of MSE(DE) on Split 1 was 0.009-0.023 (docs/audits/03_AttentionPert.md section 5.2 / 6.2).",
    "n_test_conditions": int(len(conditions)),
    "primary_metric": "MSE(DE) = mse_top20_de_non_dropout (Table 1 / Supp Table 3); secondary rho_delta(all) = pearson_delta",
    "primary_metric_direction": "lower_is_better",
    "pred_sources": {
        "AttentionPert": f"/data/rba/runs/03_AttentionPert/preds/split{SPLIT}_rep{REP}.npz (pred_mean)",
        "Ctrl": "mean of all cells with condition=='ctrl' (the paper's Ctrl baseline, Table 1)",
        "AdditiveSingle": "recomputed with scripts/rba_additive.py via scripts/papers/03_AttentionPert/baseline.py (train scope, mode='set')",
        "AdditiveRegression": f"recomputed likewise (lambda={reg['lambda']}, 5-fold CV, rank {reg['rank']}/{reg['n_params']})"},
    "additive_recompute_check": checks,
    "ctrl_note": "ctrl_train == ctrl_eval = mean of all cells with condition=='ctrl'. The 'ctrl' condition is in the train split, and the official deeper_analysis / non_dropout_analysis use the mean of all control cells.",
    "de20_note": "de20_idx = uns['top_non_dropout_de_20'] (the genes of the primary metric mse_top20_de_non_dropout), mapped to positions in `genes`. The secondary pearson_delta_de instead uses rank_genes_groups_cov_all[:20] (not exported).",
    "deviations": [
        "One of 5 splits and one of 5 training repeats is exported; Phase 2/3 used all 25 runs.",
        "train_means is the primary (train-only) information scope; the train+val sensitivity scope is not exported.",
        "CPA / GEARS (the paper's comparison methods) were never run in Phase 2 (no runnable code / settings in the official repo), so no prediction arrays exist for them."],
    "unconfirmed": [
        "Identity of the authors' reduced GO graph and gene2vec.npy with the regenerated ones (SharePoint requires login).",
        "Correct value of the Supp Table 3 Split 4 seen0/2 Ctrl rho_delta (-5.609, out of range; judged a typo)."],
}, open(OUT_JSON, "w"), indent=1)
print(json.dumps(checks, indent=1))
