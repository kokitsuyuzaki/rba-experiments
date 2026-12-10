"""Baseline Audit for 17 SAMS-VAE, Fig. 4 left (norman-ood): Additive-Single / Additive-Regression evaluated with
the OFFICIAL split function and OFFICIAL ATE metric code (insitro/sams-vae@10d781c).

* data / HVG / counts exactly as BaseNormanDataModule (highly_variable_genes_only=True; X = layers['counts']).
* splits: NormanOODCombinationDataModule._get_split_labels(obs, split_seed, frac_combinations_train, 0.25).
* evaluation target: official estimate_data_average_treatment_effects(adata, 'treatment', 'non-targeting',
  'perturbseq') on ALL cells (as eval.py / data_module.get_estimated_average_treatment_effects(split=None));
  test perturbations = treatments with >=1 cell in the 'test' split (get_unique_observed_intervention_info);
  metrics = eval.get_ate_metrics (ATE_pearsonr = flattened Pearson; r2, top20 = secondary).
* additive models: fitted ONLY on cells of the training information scope (main: 'train'; sensitivity:
  'train'+'val'), in the evaluation space (per cell: 1e4 * counts / sum(HVG counts), log2(x+1); same as 'perturbseq').
  Condition = SET of active guide one-hot columns (the model input D of SAMS-VAE is the sum of one-hots, so order /
  guide variant is not distinguished; mode='set'). Predicted ATE:
    Additive-Single     : sum_g (ybar_g - ybar_ctrl)                       (= yhat(P) - ybar_ctrl)
    Additive-Regression : yhat(P) - yhat(ctrl) = sum_g beta_g              (model's own control, like model ATE)
Usage: python additive_eval.py <h5ad> <out_dir>"""
import json, sys, time
from pathlib import Path

import anndata
import numpy as np
import pandas as pd
import scipy.sparse as sp

sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
import rba_additive as ra
from sams_vae.analysis.average_treatment_effects import estimate_data_average_treatment_effects
from sams_vae.data.norman.data_module import NormanOODCombinationDataModule, get_guide_one_hot_cols
from eval import get_ate_metrics

h5ad, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
FRACS, SEEDS = [0, 0.25, 0.5, 0.75, 1], [0, 1, 2, 3, 4]

# ---- data exactly as BaseNormanDataModule.__init__ (HVG only, X = counts) ----
adata = anndata.read_h5ad(h5ad)
adata = adata[:, adata.var["highly_variable"].to_numpy()]
adata.X = adata.layers["counts"]
del adata.layers
adata = adata.copy()
gcols = get_guide_one_hot_cols(adata.obs)
adata.obs["num_guides"] = adata.obs[gcols].sum(1)
tl = adata.obs["guide_identity"].astype(str)
tl[adata.obs[gcols].sum(1) == 0] = "non-targeting"
adata.obs["treatment"] = tl
genes = list(adata.var_names)
X = sp.csr_matrix(adata.X)
onehot = adata.obs[gcols].to_numpy() > 0
gnames = np.array([c[len("guide_"):] for c in gcols])
cell_key = [tuple(sorted(gnames[r])) for r in onehot]          # canonical set key, () = control
treat_key = pd.Series(cell_key, index=adata.obs_names).groupby(adata.obs["treatment"].values).first()
assert all(pd.Series(cell_key).groupby(adata.obs["treatment"].values).nunique() == 1)

# ---- evaluation target (official) ----
t0 = time.time()
data_ate = estimate_data_average_treatment_effects(adata, label_col="treatment", control_label="non-targeting",
                                                   method="perturbseq")
info = {"n_cells": adata.n_obs, "n_genes": adata.n_vars, "n_treatments_ate": data_ate.n_obs,
        "data_ate_sec": time.time() - t0, "n_guide_cols": len(gcols)}
data_ate.write_h5ad(out / "data_ate_perturbseq.h5ad")

# ---- evaluation space per cell: log2(1e4 * x / sum(x) + 1) over the HVG counts (official 'perturbseq') ----
lib = np.asarray(X.sum(1)).ravel()
L = sp.diags(1e4 / lib) @ X
L.data = np.log2(L.data + 1)
L = L.tocsr()

metrics, applic, lam_rows, overlap_rows = [], [], [], []
for s in SEEDS:
    for f in FRACS:
        split = NormanOODCombinationDataModule._get_split_labels(
            adata.obs, split_seed=s, frac_combinations_train=f, frac_combinations_test=0.25)
        split = split.reindex(adata.obs_names)
        tr_treat = set(adata.obs["treatment"][split == "train"])
        trv_treat = set(adata.obs["treatment"][split.isin(["train", "val"])])
        test_treat = sorted(set(adata.obs["treatment"][split == "test"]))
        # official leakage property: test treatments vs train/val treatments (guide_identity level)
        lab_overlap = sorted(set(test_treat) & trv_treat)
        if f < 1:
            assert not lab_overlap, (s, f, lab_overlap[:3])
        # same SET of guides in train/val under another guide_identity (TGFBR2_IGDCC3 _1/_2): recorded, not removed
        trv_keys = {treat_key[t] for t in trv_treat}
        set_overlap = [t for t in test_treat if treat_key[t] in trv_keys]
        overlap_rows.append({"split_seed": s, "frac": f, "n_test_treatments": len(test_treat),
                             "n_test_label_in_trainval": len(lab_overlap),
                             "n_test_guideset_in_trainval": len(set_overlap), "guideset_overlap": ";".join(set_overlap),
                             "n_train_cells": int((split == "train").sum()), "n_val_cells": int((split == "val").sum()),
                             "n_test_cells": int((split == "test").sum()),
                             "n_train_combo_labels": sum(len(treat_key[t]) == 2 for t in tr_treat),
                             "n_trainval_combo_labels": sum(len(treat_key[t]) == 2 for t in trv_treat)})
        test_keys = [treat_key[t] for t in test_treat]
        d_test = data_ate[data_ate.obs_names.isin(test_treat)]
        d_test = d_test[test_treat]
        for scope, mask in (("train", split == "train"), ("train+val", split.isin(["train", "val"]))):
            m = mask.to_numpy()
            keys_m = [cell_key[i] for i in np.flatnonzero(m)]
            tm = ra.pseudobulk(L[m], keys_m, genes=genes)
            tab = ra.applicability_table(list(tm.index), test_keys)
            applic.append({"split_seed": s, "frac": f, "info_scope": scope, "n_test": len(test_keys),
                           "n_single_applicable": int(tab.additive_single_applicable.sum()),
                           "n_regression_estimable": int(tab.additive_regression_estimable.sum()),
                           "n_train_conditions": len(tm), "n_train_multi": sum(len(k) >= 2 for k in tm.index)})
            # Additive-Single
            ms = ra.fit_additive_single(tm)
            ps, oks = ra.predict_additive_single(ms, test_keys)
            ate_s = ps.to_numpy() - ms["ctrl"][None, :]
            # Additive-Regression
            mr = ra.fit_additive_regression(tm, n_folds=5, seed=0)
            pr, okr = ra.predict_additive_regression(mr, test_keys + [()])
            ate_r = pr.to_numpy()[:-1] - pr.to_numpy()[-1][None, :]
            lam_rows.append({"split_seed": s, "frac": f, "info_scope": scope, "lambda": mr["lambda"],
                             "lambda_selection": mr["lambda_selection"], "rank": mr["rank"], "n_params": mr["n_params"],
                             "cv_loss": json.dumps({str(k): v for k, v in mr["cv_loss"].items()}),
                             "cv_skipped": json.dumps({str(k): v for k, v in mr["cv_skipped_not_estimable"].items()})})
            for name, ate, ok in (("Additive-Single", ate_s, oks.to_numpy()), ("Additive-Regression", ate_r, okr.to_numpy()[:-1])):
                assert ok.all(), (name, s, f, scope)
                pred = anndata.AnnData(X=ate.astype(np.float32), obs=pd.DataFrame(index=test_treat), var=d_test.var.copy())
                met = get_ate_metrics(d_test, pred)
                metrics.append({"method": name, "split_seed": s, "frac": f, "info_scope": scope,
                                "n_test_treatments": len(test_treat), **{k: float(v) for k, v in met.items()}})
                np.save(out / f"pred_{name}_{scope}_f{f}_s{s}.npy", ate.astype(np.float32))
        print(s, f, "done", flush=True)

pd.DataFrame(metrics).to_csv(out / "additive_metrics_per_split.tsv", sep="\t", index=False)
pd.DataFrame(applic).to_csv(out / "applicability.tsv", sep="\t", index=False)
pd.DataFrame(lam_rows).to_csv(out / "regression_lambda.tsv", sep="\t", index=False)
pd.DataFrame(overlap_rows).to_csv(out / "split_summary.tsv", sep="\t", index=False)
(out / "additive_info.json").write_text(json.dumps(info, indent=1))
print("all done")
