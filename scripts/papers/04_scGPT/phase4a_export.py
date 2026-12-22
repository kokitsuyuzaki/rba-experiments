"""Phase 4A — export 04 scGPT (Norman, GEARS simulation split seed 1) condition means to the common npz format.

Run in env rba-scgpt (needs scgpt.utils.compute_perturbation_metrics for the Phase 3 cross-check).
Reads only Phase 2/3 outputs:
  /data/rba/runs/04_scGPT/{scgpt_seed0,gears_seed0}/test_condition_means.npz
  /data/rba/processed/04_scGPT/norman/{perturb_processed.h5ad,splits/*.pkl}
  results/04_scGPT/per_condition_metrics.tsv, applicability_by_condition.tsv  (for the check)

Usage: python phase4a_export.py OUT_NPZ OUT_JSON [scgpt_seed]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts/papers/04_scGPT"))
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra  # noqa: E402
import rba04  # noqa: E402

OUT_NPZ, OUT_JSON = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 0
cfg = json.load(open(REPO / "results/04_scGPT/config.json"))

adata = sc.read_h5ad(rba04.DATA_DIR / "perturb_processed.h5ad")
var_names = list(adata.var_names)                       # gene_id (ENSG...), the order of every saved matrix
gene_names = np.asarray(adata.var["gene_name"].values, dtype=str)
s2c, sub_raw = rba04.load_split()
sub = rba04.subgroup_of(sub_raw)
assert "ctrl" in set(s2c["train"]), "control condition is expected in the train split"

pred_sc, truth, ncell = rba04.load_npz_means(
    f"/data/rba/runs/04_scGPT/scgpt_seed{SEED}/test_condition_means.npz", var_names)
pred_ge, truth_ge, _ = rba04.load_npz_means(
    f"/data/rba/runs/04_scGPT/gears_seed{SEED}/test_condition_means.npz", var_names)
conditions = list(pred_sc.index)
assert list(pred_ge.index) == conditions
# the two runs save the same truth up to float32 summation order (max abs diff 4.3e-6); the scGPT run's copy is used
assert np.abs(truth.to_numpy() - truth_ge.to_numpy()).max() < 1e-5

ctrl_adata = adata[adata.obs["condition"] == "ctrl"]
ctrl = np.asarray(ctrl_adata.X.mean(0)).ravel().astype(np.float32)

tmeans = rba04.train_means(adata, s2c["train"])
ra.assert_disjoint(tmeans.index, [ra.canonical_condition(c) for c in conditions])
fits = rba04.additive_predictions(tmeans, conditions, cfg["regression_lambdas"],
                                  n_folds=cfg["regression_cv_folds"], seed=0)
pred_s, ok_s, _ = fits["single"]
pred_r, ok_r, mr = fits["regression"]

# cross-check against the Phase 3 per-condition metrics (same official scGPT metric function)
ph3 = pd.read_csv(REPO / "results/04_scGPT/per_condition_metrics.tsv", sep="\t", index_col=0)
checks = {}
for name, pred in [("Additive-Single[train]|0", pred_s), ("Additive-Regression[train]|0", pred_r)]:
    ev = rba04.per_condition_metrics(pred, truth, ctrl_adata)
    ref = ph3.loc[[name]].set_index("condition")
    assert set(ev.index) == set(ref.index), (name, len(ev), len(ref))
    d = (ev - ref.loc[ev.index, ev.columns]).abs().max().max()
    checks[name] = {"n_conditions": int(len(ev)), "max_abs_diff_all_metrics": float(d)}
for name, pred in [("scGPT|%d" % SEED, pred_sc), ("GEARS|%d" % SEED, pred_ge)]:
    ev = rba04.per_condition_metrics(pred, truth, ctrl_adata)
    ref = ph3.loc[[name]].set_index("condition")
    d = (ev - ref.loc[ev.index, ev.columns]).abs().max().max()
    checks[name] = {"n_conditions": int(len(ev)), "max_abs_diff_all_metrics": float(d)}

# Top-20 DE genes used by scGPT's pearson_de / pearson_de_delta: uns['rank_genes_groups_cov_all'][:20]
# (NOT the non-dropout list that GEARS Fig. 2f uses), kept in the original rank order.
gid2idx = {g: i for i, g in enumerate(var_names)}
keyc = next(iter(adata.uns["rank_genes_groups_cov_all"].keys())).split("_")
de20 = np.full((len(conditions), 20), -1, dtype=np.int64)
for i, c in enumerate(conditions):
    idx = [gid2idx[x] for x in adata.uns["rank_genes_groups_cov_all"]["_".join([keyc[0], c, keyc[2]])][:20]]
    de20[i, :len(idx)] = idx[:20]

tr_labels = ["ctrl" if k == () else ("+".join(k) if len(k) > 1 else k[0] + "+ctrl") for k in tmeans.index]
out = {
    "genes": gene_names, "conditions": np.array(conditions),
    "subgroup": np.array([sub.get(c, "n/a") for c in conditions]),
    "y_true": truth.to_numpy(np.float32),
    "ctrl_train": ctrl, "ctrl_eval": ctrl,
    "pred__scGPT": pred_sc.to_numpy(np.float32),
    "pred__GEARS": pred_ge.to_numpy(np.float32),
    "pred__AdditiveSingle": pred_s.to_numpy(np.float32),
    "pred__AdditiveRegression": pred_r.to_numpy(np.float32),
    "applicable_single": ok_s.to_numpy(bool), "applicable_regression": ok_r.to_numpy(bool),
    "n_cells": ncell.to_numpy(np.int64),
    "de20_idx": de20,
    "train_means": tmeans.to_numpy(np.float32), "train_conditions": np.array(tr_labels),
}
np.savez_compressed(OUT_NPZ, **out)

app = pd.read_csv(REPO / "results/04_scGPT/applicability_by_condition.tsv", sep="\t", index_col=0)
app = app.loc[["train"]].set_index("condition_label").loc[conditions]
assert (app["additive_single_applicable"].to_numpy(bool) == out["applicable_single"]).all()
assert (app["additive_regression_estimable"].to_numpy(bool) == out["applicable_regression"]).all()

json.dump({
    "paper_id": "04", "method": "scGPT",
    "dataset": "Norman2019, GEARS preprocessing (perturb_processed.h5ad, 5,045 genes, 91,205 cells, no GO filter in cell-gears 0.0.2)",
    "expression_space": "log1p-normalised values distributed by the GEARS authors (max 8.90); not re-normalised",
    "split": "GEARS simulation split, seed 1 (cell-gears 0.0.2); test 116 conditions = combo_seen0 9 / combo_seen1 52 / combo_seen2 18 / unseen_single 37",
    "seed_used": f"scGPT and GEARS training seed {SEED} of 0,1,2 (Phase 2/3 averaged the three)",
    "seed_choice_note": f"seed {SEED} is exported; for scGPT it is the most favourable of the three training seeds (pooled Pearson_delta 0.587 vs mean 0.575), so the choice does not favour the additive models.",
    "n_test_conditions": int(len(conditions)),
    "primary_metric": "Pearson_delta (and Pearson_delta+de) from scgpt.utils.compute_perturbation_metrics (Supp Table 6)",
    "primary_metric_direction": "higher_is_better",
    "pred_sources": {
        "scGPT": f"/data/rba/runs/04_scGPT/scgpt_seed{SEED}/test_condition_means.npz (pred_mean)",
        "GEARS": f"/data/rba/runs/04_scGPT/gears_seed{SEED}/test_condition_means.npz (pred_mean)",
        "AdditiveSingle": "recomputed with scripts/rba_additive.py via scripts/papers/04_scGPT/rba04.py (train scope, mode='set')",
        "AdditiveRegression": f"recomputed likewise (lambda={mr['lambda']}, 5-fold CV)"},
    "additive_recompute_check": checks,
    "ctrl_note": "ctrl_train == ctrl_eval = mean of ALL cells with condition=='ctrl' (what Fig3_AB_PerturbPred.py passes to compute_perturbation_metrics, L662-664). The 'ctrl' condition belongs to the train split, so it is inside the training information scope; scGPT removes it from the train dataloader but uses control cells as model input.",
    "de20_note": "de20_idx = uns['rank_genes_groups_cov_all'][key][:20] in rank order (scGPT calls compute_perturbation_metrics with non_zero_genes=False), mapped to positions in `genes`. This differs from the non-dropout top-20 list used by GEARS Fig. 2f.",
    "gene_order_note": "`genes` holds var['gene_name']; the column order of every matrix is adata.var order (index = Ensembl gene_id).",
    "deviations": [
        "One of the three training seeds is exported (see seed_choice_note). The LR baseline of Supp Table 6 could not be reproduced (definition unconfirmed) and is absent.",
        "train_means is the primary (train-only) information scope; the Phase 3 sensitivity scope train+val is not exported."],
    "unconfirmed": [
        "Definition of the paper's LR baseline; number of runs/seeds behind Supp Table 6; GEARS version and settings used by the paper.",
        "Byte identity of the public checkpoint with the weights used in the paper."],
}, open(OUT_JSON, "w"), indent=1)
print(json.dumps(checks, indent=1))
