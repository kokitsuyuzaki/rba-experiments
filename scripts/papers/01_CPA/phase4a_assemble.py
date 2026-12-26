"""Phase 4A — assemble results/phase4/metric_audit/preds/01_CPA.{npz,json} for 01 CPA (Fig. 5D, 131 OOD combos).

Inputs (read-only):
  <cpa_dir>/cpa_pred_means.npz           produced by scripts/papers/01_CPA/phase4a_export.py (CPU re-run of the
                                         Phase 2 CPA evaluation; its R2 matched /data/rba/runs/01_CPA/eval/cpa_eval.tsv
                                         to < 1e-7)
  /data/rba/processed/01_CPA/Norman2019_prep_new.h5ad
  results/01_CPA/baselines.tsv           Phase 3 per-condition R2 of the baselines and additive models (for the check)
The baselines (linear_code / linear_paper / random) and the additive models are recomputed exactly as in
scripts/papers/01_CPA/eval_baselines.py and checked against that table.

Usage: python phase4a_assemble.py CPA_DIR OUT_NPZ OUT_JSON
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc
import scipy.sparse as sp
from sklearn.metrics import r2_score

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra  # noqa: E402

CPA_DIR, OUT_NPZ, OUT_JSON = sys.argv[1], sys.argv[2], sys.argv[3]
REF_SPLIT = 2

z = np.load(f"{CPA_DIR}/cpa_pred_means.npz", allow_pickle=False)
conditions = [str(c) for c in z["conditions"]]
split_of = np.asarray(z["split"], dtype=np.int64)
genes = np.asarray(z["genes"], dtype=str)

adata = sc.read("/data/rba/processed/01_CPA/Norman2019_prep_new.h5ad")
X = adata.X.tocsr() if sp.issparse(adata.X) else sp.csr_matrix(adata.X)
cond = adata.obs["condition"].astype(str).values
var = adata.var_names
assert list(np.asarray(var, dtype=str)) == list(genes)
single_genes = sorted({g for c in set(cond) if "ctrl" in c and c != "ctrl"
                       for g in c.split("+") if g != "ctrl"})

n_c, n_g = len(conditions), len(genes)
pred = {k: np.full((n_c, n_g), np.nan, np.float32)
        for k in ("linear_code", "linear_paper", "random", "AdditiveSingle", "AdditiveRegression")}
ctrl_by_cond = np.full((n_c, n_g), np.nan, np.float32)
train_rows, train_labels, train_splits = [], [], []
ok_s = np.zeros(n_c, bool)
ok_r = np.zeros(n_c, bool)
lam = {}
rows = []

for s in sorted(set(split_of.tolist())):
    col = adata.obs[f"split{s}"].values
    tr = col == "train"
    pos = [i for i in range(n_c) if split_of[i] == s]
    cs = pd.Series(cond[tr])
    Xtr = X[tr]
    gmean = {g: np.asarray(Xtr[cs.str.contains(g).values].mean(0)).ravel() for g in single_genes}
    ctrl_tr = np.asarray(Xtr[(cs == "ctrl").values].mean(0)).ravel()
    pb = ra.pseudobulk(Xtr, cond[tr], genes=list(var), mode="set")
    ra.assert_disjoint(pb.index, [conditions[i] for i in pos], mode="set")
    ms = ra.fit_additive_single(pb)
    mr = ra.fit_additive_regression(pb)
    lam[f"split{s}"] = {"lambda": mr["lambda"], "rank": mr["rank"], "n_params": mr["n_params"],
                        "n_train_conditions": int(len(pb))}
    p1, o1 = ra.predict_additive_single(ms, [conditions[i] for i in pos])
    p2, o2 = ra.predict_additive_regression(mr, [conditions[i] for i in pos])
    rnd = np.asarray(sc.pp.subsample(adata[tr], n_obs=1000, copy=True).X.toarray().mean(0)).ravel()
    for j, i in enumerate(pos):
        c = conditions[i]
        a, b = c.split("+")
        pred["linear_code"][i] = (gmean[a] + gmean[b]) / 2
        ma = np.asarray(Xtr[np.isin(cs.values, [f"{a}+ctrl", f"ctrl+{a}"])].mean(0)).ravel()
        mb = np.asarray(Xtr[np.isin(cs.values, [f"{b}+ctrl", f"ctrl+{b}"])].mean(0)).ravel()
        pred["linear_paper"][i] = (ma + mb) / 2
        pred["random"][i] = rnd
        pred["AdditiveSingle"][i] = p1.iloc[j].to_numpy()
        pred["AdditiveRegression"][i] = p2.iloc[j].to_numpy()
        ok_s[i] = bool(o1.iloc[j])
        ok_r[i] = bool(o2.iloc[j])
        ctrl_by_cond[i] = ctrl_tr
    for k, lab in zip(pb.index, pb.index):
        train_labels.append("ctrl" if lab == () else ("+".join(lab) if len(lab) > 1 else lab[0] + "+ctrl"))
        train_splits.append(s)
    train_rows.append(pb.to_numpy(np.float32))
    if s == REF_SPLIT:
        ctrl_ref = ctrl_tr.astype(np.float32)

y_true = np.asarray(z["truth"], dtype=np.float32)
de20 = np.asarray(z["de_idx"], dtype=np.int64)

# cross-check the recomputed baselines / additive models against the Phase 3 per-condition R2 table
ph3 = pd.read_csv(REPO / "results/01_CPA/baselines.tsv", sep="\t")
name_map = {"linear_code": "linear_code", "linear_paper": "linear_paper", "random": "random",
            "AdditiveSingle": "additive_single_train", "AdditiveRegression": "additive_regression_train"}
checks = {}
for k, ref_name in name_map.items():
    ref = ph3[ph3.model == ref_name].set_index("condition")
    d1 = d2 = 0.0
    for i, c in enumerate(conditions):
        yp = pred[k][i].astype(float)
        r = r2_score(y_true[i].astype(float), yp)
        rd = r2_score(y_true[i].astype(float)[de20[i]], yp[de20[i]])
        d1 = max(d1, abs(r - ref.loc[c, "R2_mean"]))
        d2 = max(d2, abs(rd - ref.loc[c, "R2_mean_DE"]))
    checks[k] = {"phase3_model": ref_name, "n_conditions": n_c,
                 "max_abs_diff_R2_mean": float(d1), "max_abs_diff_R2_mean_DE": float(d2)}
cpa_pred = np.asarray(z["pred"], dtype=np.float32)
r2tsv = pd.read_csv(f"{CPA_DIR}/cpa_pred_means_r2.tsv", sep="\t").set_index("condition")
ref = pd.read_csv("/data/rba/runs/01_CPA/eval/cpa_eval.tsv", sep="\t")
ref = ref[ref.model == "cpa"].set_index("condition")
checks["CPA"] = {"phase2_source": "/data/rba/runs/01_CPA/eval/cpa_eval.tsv (GPU run)", "n_conditions": n_c,
                 "max_abs_diff_R2_mean": float((r2tsv["R2_mean"] - ref.loc[r2tsv.index, "R2_mean"]).abs().max()),
                 "max_abs_diff_R2_mean_DE": float((r2tsv["R2_mean_DE"] - ref.loc[r2tsv.index, "R2_mean_DE"]).abs().max())}
assert ok_s.all() and ok_r.all(), "Phase 3 reported 131/131 applicability"

ctrl_all = np.asarray(X[cond == "ctrl"].mean(0)).ravel().astype(np.float32)
out = {
    "genes": genes, "conditions": np.array(conditions),
    "subgroup": np.array(["n/a"] * n_c),
    "y_true": y_true,
    "ctrl_train": ctrl_ref, "ctrl_eval": ctrl_all,
    "pred__CPA": cpa_pred,
    "pred__linear": pred["linear_code"],
    "pred__linear_paper_wording": pred["linear_paper"],
    "pred__random": pred["random"],
    "pred__AdditiveSingle": pred["AdditiveSingle"],
    "pred__AdditiveRegression": pred["AdditiveRegression"],
    "applicable_single": ok_s, "applicable_regression": ok_r,
    "n_cells": np.asarray(z["n_cells"], dtype=np.int64),
    "de20_idx": de20,
    "train_means": np.vstack(train_rows), "train_conditions": np.array(train_labels),
    # paper-specific extra keys (Fig. 5D pools 13 splits; each OOD combo occurs in exactly one split)
    "split": split_of, "train_split": np.array(train_splits, dtype=np.int64),
    "ctrl_train_bysplit": ctrl_by_cond,
}
np.savez_compressed(OUT_NPZ, **out)

dmax = float(np.abs(ctrl_by_cond - ctrl_ref).max())
json.dump({
 "paper_id": "01", "method": "CPA",
 "dataset": "Norman2019 K562 CRISPRa, CPA preprocessing (Norman2019_prep_new.h5ad, 5,000 HVG, 108,497 cells)",
 "expression_space": "log1p of total-count normalised counts (scanpy normalize_total default -> log1p -> 5,000 HVG; max 8.87); not re-normalised",
 "split": "Fig. 5D splits 2-14 of the published h5ad (obs columns split2..split14); ALL 13 are exported because each of the 131 OOD combinations occurs in exactly one split and the Phase 3 main analysis used all of them",
 "seed_used": "n/a - one model per split, one training run each (the paper reports no seed repeats); the exported CPA predictions come from /data/rba/models/01_CPA/main/model_split{2..14}.pt",
 "n_test_conditions": int(n_c),
 "primary_metric": "R2 of the per-gene mean expression, all 5,000 genes and the 20 DE genes (Fig. 5D)",
 "primary_metric_direction": "higher_is_better",
 "pred_sources": {
   "CPA": "regenerated on CPU with scripts/papers/01_CPA/phase4a_export.py = cpa.api.API.predict on the test-split control cells, mean over cells (exactly cpa/api.py evaluate_r2); R2 matches the Phase 2 GPU run to < 1e-7",
   "linear": "the paper's 'linear' baseline as implemented in Fig4d.ipynb cell 3 ((mean_A + mean_B)/2 over train cells matched by str.contains)",
   "linear_paper_wording": "the Methods wording of the same baseline (average of the two single-perturbation pseudobulks only)",
   "random": "the paper's 'baseline' = mean of 1,000 subsampled train cells (sc.pp.subsample, scanpy default random_state=0)",
   "AdditiveSingle": "recomputed with scripts/rba_additive.py (per split, train cells only, mode='set')",
   "AdditiveRegression": f"recomputed likewise; lambda per split: {sorted({v['lambda'] for v in lam.values()})}"},
 "additive_recompute_check": checks,
 "ctrl_note": ("The Fig. 5D metric uses NO control at all (r2_score on absolute expression). ctrl_eval = mean of all "
               "8,907 control cells, provided only so that delta-based secondary metrics can be computed in Phase 4A. "
               f"ctrl_train = mean of the train control cells of split {REF_SPLIT}; the per-split train control means "
               f"differ from it by at most {dmax:.2e} per gene, and the exact per-condition value used by "
               "Additive-Single is in the extra key ctrl_train_bysplit."),
 "de20_note": ("de20_idx = positions of uns['rank_genes_groups_cov']['A549_<cond>_1+1'] in `genes` (exactly the de_idx "
               "that cpa/api.py evaluate_r2 builds). The published h5ad stores 20 genes per condition although the "
               "Fig. 5D caption says 'top 100 DEGs' (unresolved; the 20-gene version reproduces the figure)."),
 "extra_keys": {
   "split": "(C,) which of the splits 2-14 each test condition belongs to",
   "train_split": "(T,) the split each row of train_means belongs to; train_means holds the train-scope condition means of all 13 splits stacked (the train cell sets differ per split, so the rows are NOT duplicates)",
   "ctrl_train_bysplit": "(C,G) the train control mean of each condition's own split",
   "pred__linear_paper_wording": "the second reading of the paper's linear baseline; pred__linear is the code version that produced Fig. 5D"},
 "deviations": [
   "The CPA predictions were regenerated on CPU from the Phase 2 checkpoints because Phase 2 stored only R2 values, not condition means; the regenerated R2 agrees with the Phase 2 GPU values to < 1e-7 (checks['CPA']).",
   "train_means is the primary (train-only) information scope; the Phase 3 sensitivity scope train+test is not exported.",
   "No subgroups exist for this benchmark; `subgroup` is 'n/a' for every condition."],
 "unconfirmed": [
   "Whether the published Fig. 5D image matches the notebook output image the reported values were read from (the published figure could not be downloaded).",
   "The 'top 100 DEGs' of the Fig. 5D caption vs the 20 genes in the published h5ad.",
   "The CPA version used by cpa-reproducibility (environment cpa_2) vs facebookresearch/CPA@50e283a."],
}, open(OUT_JSON, "w"), indent=1)
print(json.dumps({"lambda": lam, "checks": checks, "ctrl_train_max_dev": dmax}, indent=1))
