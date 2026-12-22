"""Phase 4A Metric Audit export for 17 SAMS-VAE (read-only on Phase 2/3 outputs).

Writes results/phase4/metric_audit/preds/17_SAMS-VAE.npz (+ .json).

The original evaluation (Fig. 4 left, norman-ood) is on AVERAGE TREATMENT EFFECTS (ATE), not on
absolute condition means: ATE-Pearson = Pearson of the flattened (33 test perturbations x 5,000 HVG)
matrices of data ATE vs model ATE. Because the generative models only define an ATE, this export
stores
      y_true      = observed condition mean  = data ATE + ctrl_eval
      pred__<m>   = model/additive ATE       + ctrl_eval
so that `pred - ctrl_eval` reproduces exactly the quantity the official metric consumes
(eval.get_ate_metrics). ctrl_eval is the observed non-targeting mean in the 'perturbseq' space.
The paper's other primary metric (relative test IWELBO) is NOT defined for a deterministic additive
prediction (Phase 3 judgement) and is not in this file.

Rows cover frac_combinations_train f in {0, 0.25, 0.5, 0.75} (the out-of-distribution cells of
Fig. 4 left; f = 1.0 is in-distribution and is skipped) x split_seed 0-4, i.e. 20 x 33 = 660 rows,
identified by the `frac` and `split_seed` arrays. `train_means` holds one block per (split_seed, f),
identified by `train_split_seed` / `train_frac`.

Usage: PYTHONPATH=/data/rba/raw/sams_vae_repo/sams-vae \
       /data/conda/envs/rba-sams-vae/bin/python phase4a_export.py
"""
import json
import sys
from pathlib import Path

import anndata
import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import pearsonr

sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
import rba_additive as ra  # noqa: E402
from sams_vae.data.norman.data_module import NormanOODCombinationDataModule, get_guide_one_hot_cols  # noqa: E402

REPO = Path("/home/ubuntu/rba-experiments")
OUT = REPO / "results/phase4/metric_audit/preds"
RUN = Path("/data/rba/runs/17_SAMS-VAE")
H5AD = "/data/rba/processed/17_SAMS-VAE/datasets/norman.h5ad"
MODELS = {"SAMS-VAE": "sams_vae_correlated", "CPA-VAE": "cpa_vae",
          "ConditionalVAE": "conditional_vae", "SVAE+": "svaeplus"}
FRACS, SEEDS = [0, 0.25, 0.5, 0.75], [0, 1, 2, 3, 4]
OUT.mkdir(parents=True, exist_ok=True)

# ---- data exactly as BaseNormanDataModule (HVG only, X = counts) ----
adata = anndata.read_h5ad(H5AD)
adata = adata[:, adata.var["highly_variable"].to_numpy()]
adata.X = adata.layers["counts"]
del adata.layers
adata = adata.copy()
gcols = get_guide_one_hot_cols(adata.obs)
adata.obs["num_guides"] = adata.obs[gcols].sum(1)
tl = adata.obs["guide_identity"].astype(str)
tl[adata.obs[gcols].sum(1) == 0] = "non-targeting"
adata.obs["treatment"] = tl
genes = np.asarray(adata.var_names, dtype=str)
X = sp.csr_matrix(adata.X)
onehot = adata.obs[gcols].to_numpy() > 0
gnames = np.array([c[len("guide_"):] for c in gcols])
cell_key = [tuple(sorted(gnames[r])) for r in onehot]
treat_key = pd.Series(cell_key, index=adata.obs_names).groupby(adata.obs["treatment"].values).first()

# ---- evaluation space: log2(1e4 * x / sum(HVG counts) + 1) ----
lib = np.asarray(X.sum(1)).ravel()
L = sp.diags(1e4 / lib) @ X
L.data = np.log2(L.data + 1)
L = L.tocsr()
treat = adata.obs["treatment"].to_numpy()
ctrl_eval = np.asarray(L[treat == "non-targeting"].mean(axis=0)).ravel()

data_ate = anndata.read_h5ad(RUN / "additive/data_ate_perturbseq.h5ad")
assert list(data_ate.var_names) == list(genes)
ate_true = pd.DataFrame(np.asarray(data_ate.X), index=data_ate.obs_names.astype(str), columns=list(genes))
# sanity: observed condition mean == data ATE + control mean
_chk_ate = max(float(np.abs(np.asarray(L[treat == _t].mean(axis=0)).ravel()
                           - (ate_true.loc[_t].to_numpy() + ctrl_eval)).max())
               for _t in ate_true.index[:10])

rows, y_true, preds = [], [], {k: [] for k in list(MODELS) + ["AdditiveSingle", "AdditiveRegression"]}
tm_blocks, tm_cond, tm_seed, tm_frac = [], [], [], []
ate_cache = {}
dups, set_overlap = [], []
for s in SEEDS:
    for f in FRACS:
        split = NormanOODCombinationDataModule._get_split_labels(
            adata.obs, split_seed=s, frac_combinations_train=f, frac_combinations_test=0.25).reindex(adata.obs_names)
        test_treat = sorted(set(adata.obs["treatment"][split == "test"]))
        keys = [treat_key[t] for t in test_treat]
        labels = ["+".join(k) if len(k) > 1 else f"{k[0]}+ctrl" for k in keys]
        if len(set(labels)) != len(labels):
            dups.append({"split_seed": s, "frac": f, "labels": labels})
        y_true.append(ate_true.loc[test_treat].to_numpy() + ctrl_eval)
        for i, t in enumerate(test_treat):
            rows.append({"condition": labels[i], "treatment": t, "split_seed": s, "frac": f,
                         "n_cells": int((treat == t).sum())})
        for name, d in MODELS.items():
            p = RUN / f"ate/{d}_f{f}_s{s}.model_ate.h5ad"
            if p not in ate_cache:
                a = anndata.read_h5ad(p)
                ate_cache = {p: pd.DataFrame(np.asarray(a.X), index=a.obs_names.astype(str), columns=list(genes))}
            preds[name].append(ate_cache[p].loc[test_treat].to_numpy() + ctrl_eval)
        for name, fn in (("AdditiveSingle", "Additive-Single"), ("AdditiveRegression", "Additive-Regression")):
            preds[name].append(np.load(RUN / f"additive/pred_{fn}_train_f{f}_s{s}.npy") + ctrl_eval)
        # training-scope condition means (main analysis scope = 'train')
        m = (split == "train").to_numpy()
        tm = ra.pseudobulk(L[m], [cell_key[i] for i in np.flatnonzero(m)], genes=list(genes))
        # Label-level leakage is excluded by the official split; the SAME GENE SET can still be in train
        # under another guide_identity (TGFBR2_IGDCC3 _1/_2). That is a property of the original split
        # (the models see the identical input D), recorded here, not removed - as in Phase 3.
        same_set = sorted({"+".join(k) for k in set(tm.index) & set(keys)})
        assert not (set(adata.obs["treatment"][split == "test"]) & set(adata.obs["treatment"][m]))
        if same_set:
            set_overlap.append({"split_seed": s, "frac": f, "gene_sets_also_in_train": same_set})
        tm_blocks.append(tm.to_numpy())
        tm_cond += ["+".join(k) if len(k) > 1 else (f"{k[0]}+ctrl" if k else "ctrl") for k in tm.index]
        tm_seed += [s] * len(tm)
        tm_frac += [f] * len(tm)
        print(s, f, len(test_treat), len(tm), flush=True)

meta = pd.DataFrame(rows)
y_true = np.vstack(y_true)
preds = {k: np.vstack(v) for k, v in preds.items()}
C = len(meta)

# ---- check: recompute ATE_pearsonr from the exported arrays, compare with Phase 2/3 tables ----
rep = pd.read_csv(REPO / "results/17_SAMS-VAE/reproduced_per_split.tsv", sep="\t")
add = pd.read_csv(REPO / "results/17_SAMS-VAE/additive_metrics_per_split.tsv", sep="\t")
add = add[add.info_scope == "train"]
chk = []
for s in SEEDS:
    for f in FRACS:
        sel = ((meta.split_seed == s) & (meta.frac == f)).to_numpy()
        yt = (y_true[sel] - ctrl_eval).ravel()
        for name in preds:
            got = float(pearsonr(yt, (preds[name][sel] - ctrl_eval).ravel())[0])
            if name in MODELS:
                rm = {"svaeplus": "svae+"}.get(MODELS[name], MODELS[name])
                r = rep[(rep.model == rm) & (rep.frac_combinations_train == float(f))
                        & (rep.split_seed == s)]
                ref = float(r["ATE_pearsonr-test"].iloc[0])
            else:
                nm = "Additive-Single" if name == "AdditiveSingle" else "Additive-Regression"
                r = add[(add.model == nm) & (add.frac_combinations_train == float(f)) & (add.split_seed == s)]
                ref = float(r["ATE_pearsonr-test"].iloc[0])
            chk.append({"method": name, "split_seed": s, "frac": f, "recomputed": got, "phase3": ref})
chk = pd.DataFrame(chk)
chk["abs_diff"] = (chk.recomputed - chk.phase3).abs()
check_summary = {"n_compared": int(len(chk)), "max_abs_diff": float(chk.abs_diff.max()),
                 "max_abs_diff_row": chk.loc[chk.abs_diff.idxmax()].to_dict(),
                 "max_abs_diff_by_method": {k: float(v) for k, v in chk.groupby("method").abs_diff.max().items()}}

np.savez_compressed(
    OUT / "17_SAMS-VAE.npz",
    genes=genes, conditions=meta.condition.to_numpy().astype(str),
    treatment=meta.treatment.to_numpy().astype(str),
    subgroup=np.asarray(["ood_combination"] * C, dtype=str),
    split_seed=meta.split_seed.to_numpy(), frac=meta.frac.to_numpy(dtype=float),
    y_true=y_true.astype(np.float32), ctrl_train=ctrl_eval.astype(np.float32),
    ctrl_eval=ctrl_eval.astype(np.float32),
    applicable_single=np.ones(C, dtype=bool), applicable_regression=np.ones(C, dtype=bool),
    n_cells=meta.n_cells.to_numpy(),
    train_means=np.vstack(tm_blocks).astype(np.float32),
    train_conditions=np.asarray(tm_cond, dtype=str),
    train_split_seed=np.asarray(tm_seed), train_frac=np.asarray(tm_frac, dtype=float),
    **{f"pred__{k}": v.astype(np.float32) for k, v in preds.items()})

info = {
    "paper_id": "17", "method": "SAMS-VAE",
    "dataset": "Norman2019 as distributed by sc-pert/figshare 34027562 (111,255 cells x 19,018 genes; "
               "evaluation uses the 5,000 highly_variable genes and layers['counts'])",
    "expression_space": "'perturbseq': per cell 1e4 * counts / sum(HVG counts), then log2(x+1). "
                        "NOTE the library size is the sum over the 5,000 HVG only.",
    "split": "official NormanOODCombinationDataModule._get_split_labels(frac_combinations_test=0.25), "
             "split_seed 0-4 x frac_combinations_train 0/0.25/0.5/0.75 (f = 1.0 skipped: in-distribution); "
             "33 test combinations per cell",
    "seed_used": "training seed 0 for every run (the paper's setting); the 5 split seeds are the "
                 "uncertainty unit of Phase 3",
    "n_test_conditions": C, "n_test_conditions_per_cell": 33,
    "primary_metric": "ATE-Pearson (test): Pearson of the flattened (33 x 5000) ATE matrices "
                      "(eval.get_ate_metrics['ATE_pearsonr'])",
    "primary_metric_direction": "higher_is_better",
    "ate_convention": "y_true and pred__* are condition means = ATE + ctrl_eval; subtract ctrl_eval to get the "
                      "ATE matrices the official metric consumes. The generative models predict only an ATE, "
                      "so their absolute level here is the observed control level by construction.",
    "ate_identity_check_max_abs_diff": _chk_ate,
    "iwelbo_note": "the paper's other primary metric (relative test IWELBO) cannot be defined for a "
                   "deterministic additive prediction (no likelihood; the IWELBO also encodes the test cells' "
                   "expression). Phase 3 judged it '判定不能（評価尺度が加法モデルに定義不能）'. Not in this file.",
    "pred_sources": {k: str(RUN / f"ate/{d}_f<frac>_s<split>.model_ate.h5ad") for k, d in MODELS.items()} | {
        "AdditiveSingle": str(RUN / "additive/pred_Additive-Single_train_f<frac>_s<split>.npy"),
        "AdditiveRegression": str(RUN / "additive/pred_Additive-Regression_train_f<frac>_s<split>.npy")},
    "additive_recompute_check": check_summary,
    "additive_note": "the additive ATE files were produced in Phase 3 by scripts/papers/17_SAMS-VAE/"
                     "additive_eval.py (train scope). Additive-Single ATE = sum_g (ybar_g - ybar_ctrl); "
                     "Additive-Regression ATE = sum_g beta_g (model's own control). Applicability 100%.",
    "duplicate_gene_set_labels": dups,
    "test_gene_set_also_in_train": set_overlap,
    "train_means": "one block per (split_seed, frac): condition means of the train scope in the evaluation "
                   "space, canonical set labels, 'ctrl' row included",
    "de20_idx": "absent: the figure's metric uses all 5,000 genes. The secondary ATE_pearsonr_top20 picks the "
                "20 genes with the largest |observed ATE| per perturbation (post-hoc from the test observation), "
                "which is reproducible from y_true - ctrl_eval and is therefore not stored.",
    "deviations": ["f = 1.0 (in-distribution) runs exist on disk but are not exported.",
                   "The published checkpoints (f = 0.75 only) were re-evaluated in Phase 2; this npz holds the "
                   "RBA retraining (100 runs), which is the Phase 2/3 main analysis."],
    "unconfirmed": ["The definition of the 'naive linear model' in the paper's Fig. 9 (no code released).",
                    "Training-seed variability (one run per split, seed 0)."]}
(OUT / "17_SAMS-VAE.json").write_text(json.dumps(info, indent=1, default=float))
print(json.dumps(check_summary, indent=1, default=float))
print("duplicates:", dups)
print("npz written", (OUT / "17_SAMS-VAE.npz").stat().st_size / 1e6, "MB")
