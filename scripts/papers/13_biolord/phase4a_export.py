"""Phase 4A (Metric Audit) export for 13 biolord.

Writes results/phase4/metric_audit/preds/13_biolord.npz (+ .json) in the ORIGINAL expression space
(GEARS-preprocessed Norman as shipped on figshare, 5,045 genes, log-normalised).

13 biolord is the special case of experiment_plan §5.5: the original method's two-gene prediction IS additive
in output space (sum of single-perturbation terms - ctrl), so BOTH biolord's prediction and Additive-Single
are exported, together with GEARS (the paper's comparison method) and the GEARS no-perturbation model that
supplies the normalising denominator.

Env: /data/conda/envs/rba-additive/bin/python -I   CPU only.
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import anndata as ad
import scipy.sparse as sp

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra  # noqa: E402

SPLIT = 1
H5AD = "/data/rba/raw/biolord/norman2019_biolord.h5ad"
BIO_CPU = f"/data/rba/runs/13_biolord/biolord/cpu_lr0.1_seed42"
BIO_GPU = f"/data/rba/runs/13_biolord/biolord/gpu_lr0.1_seed42"
GEARS_DIR = "/data/rba/runs/13_biolord/gears"
OUT = REPO / "results/phase4/metric_audit/preds"
OUT.mkdir(parents=True, exist_ok=True)
SUBGROUPS = ["combo_seen0", "combo_seen1", "combo_seen2", "unseen_single"]


class _SafeUnpickler(pickle.Unpickler):
    ALLOWED = {("numpy.core.multiarray", "scalar"), ("numpy", "dtype"),
               ("numpy.core.multiarray", "_reconstruct"), ("numpy", "ndarray")}

    def find_class(self, module, name):
        if (module, name) in self.ALLOWED:
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"blocked {module}.{name}")


def safe_load(p):
    with open(p, "rb") as f:
        return _SafeUnpickler(f).load()


a = ad.read_h5ad(H5AD)
genes = np.array(a.var_names, dtype=object)
G = len(genes)
cond = a.obs["condition"].astype(str).to_numpy()
name_map = dict(a.obs[["condition", "condition_name"]].astype(str).drop_duplicates().values)

codes, uniq = pd.factorize(pd.Series(cond))
ind = sp.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(len(uniq), len(codes)))
ncell = pd.Series(np.asarray(ind.sum(1)).ravel(), index=list(uniq))
s = ind @ a.X
s = s.toarray() if sp.issparse(s) else np.asarray(s)
means = pd.DataFrame(s / ncell.to_numpy()[:, None], index=list(uniq))
ctrl_all = means.loc["ctrl"].to_numpy(dtype=np.float64)

o = a.obs[["condition", f"split{SPLIT}", f"subgroup{SPLIT}"]].astype(str).drop_duplicates()
sets = {k: sorted(o.loc[o[f"split{SPLIT}"] == k, "condition"]) for k in ["train", "test", "ood"]}
sub = {g: sorted(o.loc[o[f"subgroup{SPLIT}"] == g, "condition"]) for g in SUBGROUPS}
grp = {c: g for g in SUBGROUPS for c in sub[g]}
test = [c for g in SUBGROUPS for c in sub[g]]          # = GEARS test = biolord "ood"
C = len(test)
y_true = means.loc[test].to_numpy(dtype=np.float64)

de20 = np.full((C, 20), -1, dtype=np.int64)         # biolord's evaluation gene set
de20_rg = np.full((C, 20), -1, dtype=np.int64)      # GEARS' own compute_metrics gene set
for i, c in enumerate(test):
    idx = np.where(a.var_names.isin(np.array(a.uns["top_non_zero_de_20"][name_map[c]])))[0]
    de20[i, :len(idx)] = idx[:20]
    idx = np.where(a.var_names.isin(np.array(a.uns["rank_genes_groups_cov_all"][name_map[c]][:20])))[0]
    de20_rg[i, :len(idx)] = idx[:20]

# ---- biolord (official implementation, minimally patched) ----
pred = {}
for label, d in (("biolord", BIO_CPU), ("biolord_gpu", BIO_GPU)):
    M = np.full((C, G), np.nan)
    for g in SUBGROUPS:
        p = Path(d) / f"pred_split{SPLIT}_{g}.pkl"
        if not p.exists():
            continue
        dd = safe_load(p)
        for i, c in enumerate(test):
            if grp[c] == g and name_map[c] in dd:
                M[i] = np.asarray(dd[name_map[c]][1], dtype=np.float64)
    pred[label] = M

# ---- GEARS and the no-perturbation normaliser ----
for label, tag in (("GEARS", "gears"), ("NoPerturb", "no_perturb")):
    z = np.load(f"{GEARS_DIR}/{tag}/seed{SPLIT}/pred_means.npz", allow_pickle=False)
    idx = {str(c): i for i, c in enumerate(z["conditions"])}
    M = np.full((C, G), np.nan)
    for i, c in enumerate(test):
        if c in idx:
            M[i] = z["pred"][idx[c]]
    pred[label] = M

# ---- additive models (train scope = primary) ----
mask = np.isin(cond, sets["train"])
tm = ra.pseudobulk(a.X[mask], cond[mask], genes=list(genes), mode="set")
ra.assert_disjoint(tm.index, test, mode="set")
ctrl_train = tm.loc[[()]].iloc[0].to_numpy(dtype=np.float64)
ms = ra.fit_additive_single(tm)
P_s, ok_s = ra.predict_additive_single(ms, test)
mr = ra.fit_additive_regression(tm, seed=0)
P_r, ok_r = ra.predict_additive_regression(mr, test)
pred["AdditiveSingle"] = P_s.to_numpy(dtype=np.float64)
pred["AdditiveRegression"] = P_r.to_numpy(dtype=np.float64)

# ---- check vs Phase 3 per-condition top-20 DE MSE ----------------------------------------
ph3 = pd.read_csv(REPO / "results/13_biolord/per_condition_mse_de.tsv", sep="\t")
ph3 = ph3[ph3["seed"] == SPLIT].set_index("condition")
checks = {}
for nm, col, DE in (("biolord", "biolord", de20), ("biolord_gpu", "biolord[GPU]", de20),
                    ("GEARS", "GEARS", de20_rg), ("NoPerturb", "NoPerturb(rerun)", de20_rg),
                    ("AdditiveSingle", "Additive-Single[train]", de20),
                    ("AdditiveRegression", "Additive-Regression[train]", de20)):
    d = []
    for i, c in enumerate(test):
        if c not in ph3.index or not np.isfinite(ph3.loc[c, col]) or not np.isfinite(pred[nm][i]).all():
            continue
        k = DE[i][DE[i] >= 0]
        d.append(abs(float(np.mean((pred[nm][i][k] - y_true[i][k]) ** 2)) - float(ph3.loc[c, col])))
    checks[nm] = {"n_compared": len(d), "max_abs_diff_mse_de": max(d) if d else None,
                  "de_set": "top_non_zero_de_20" if DE is de20 else "rank_genes_groups_cov_all[:20]"}
print(json.dumps(checks, indent=1))

np.savez_compressed(
    OUT / "13_biolord.npz",
    genes=genes.astype(str),
    conditions=np.array(test, dtype=str),
    subgroup=np.array([grp[c] for c in test], dtype=str),
    y_true=y_true.astype(np.float32),
    ctrl_train=ctrl_train.astype(np.float32),
    ctrl_eval=ctrl_all.astype(np.float32),
    pred__biolord=pred["biolord"].astype(np.float32),
    pred__biolord_gpu=pred["biolord_gpu"].astype(np.float32),
    pred__GEARS=pred["GEARS"].astype(np.float32),
    pred__NoPerturb=pred["NoPerturb"].astype(np.float32),
    pred__AdditiveSingle=pred["AdditiveSingle"].astype(np.float32),
    pred__AdditiveRegression=pred["AdditiveRegression"].astype(np.float32),
    applicable_single=ok_s.to_numpy().astype(bool),
    applicable_regression=ok_r.to_numpy().astype(bool),
    n_cells=ncell.loc[test].to_numpy().astype(np.int64),
    de20_idx=de20,
    de20_idx_rank_genes_cov_all=de20_rg,
    train_means=tm.to_numpy().astype(np.float32),
    train_conditions=np.array(["+".join(k) if k else "ctrl" for k in tm.index], dtype=str),
)

meta = {
    "paper_id": "13", "method": "biolord",
    "dataset": "Norman2019, figshare 22344253 norman2019_biolord.h5ad (md5 2f41a297...): 89,357 cells x 5,045 "
               "genes after the GEARS GO filter; X identical to GEARS Dataverse perturb_processed.h5ad",
    "expression_space": "GEARS log-normalised values, used as given (the exact normalisation is unconfirmed: "
                        "log1p(CP10k) from `counts` does not reproduce X)",
    "split": "GEARS git aa1e003 simulation split, seed 1 (identical to the figshare split1/subgroup1 columns and "
             "to the cell-gears 0.1.2 split). biolord naming: train / test(=GEARS val) / ood(=GEARS test).",
    "seed_used": "1",
    "seed_choice_note": "Phase 3 ran all 5 splits; split 1 is exported.",
    "n_test_conditions": C,
    "primary_metric": "normalized MSE on the top-20 non-zero DE genes = (subgroup mean MSE) / (GEARS "
                      "no-perturbation subgroup mean MSE) - Extended Data Fig. 2b. RATIO OF MEANS, not mean of "
                      "ratios. pred__NoPerturb is exported so the denominator can be recomputed on any subset.",
    "primary_metric_direction": "lower_is_better",
    "pred_sources": {
        "biolord": f"{BIO_CPU}/pred_split1_<subgroup>.pkl - official implementation, minimally patched "
                   "(scripts/papers/13_biolord/biolord_reproducibility_16bfefc.diff), CPU, lr 0.1, model seed 42 "
                   "= the PRE-SPECIFIED primary run",
        "biolord_gpu": f"{BIO_GPU}/... - same settings on GPU (the original authors' device); reproduces the "
                       "reported split 2/3 values to ~1e-6",
        "GEARS": f"{GEARS_DIR}/gears/seed1/pred_means.npz - the paper's comparison method, retrained in Phase 2 "
                 "(GEARS aa1e003, 15 epochs)",
        "NoPerturb": f"{GEARS_DIR}/no_perturb/seed1/pred_means.npz - GEARS no-perturbation model (epochs=0), the "
                     "normalising denominator",
        "AdditiveSingle": "recomputed with scripts/rba_additive.py (mode=set, train scope)",
        "AdditiveRegression": "same; lambda from train-internal CV = 0.1, rank 69/69",
    },
    "ctrl_definitions": {
        "ctrl_train": "mean of all 'ctrl' cells (control is a train condition); biolord uses this as the `ctrl` "
                      "term of its additive sum",
        "ctrl_eval": "same value; the original metric (utils_perturbations.py compute_metrics, mse branch) does "
                     "NOT use a control - MSE is on absolute expression. The pearson branch of the same function "
                     "subtracts ctrl, but Pearson is not reported by the paper.",
    },
    "de20_idx_source": "adata.uns['top_non_zero_de_20'][condition_name] (GEARS preprocessing) - the gene set "
                       "biolord's own evaluation uses (base_experiment_norman.py L189-192).",
    "de20_idx_rank_genes_cov_all_source":
        "adata.uns['rank_genes_groups_cov_all'][condition_name][:20] - the gene set GEARS' own compute_metrics "
        "uses (pertdata.py L557-576 writes it into cell_graph.de_idx). "
        "FINDING (Phase 4A): biolord's normalized MSE and GEARS' reported mse_de are computed on DIFFERENT "
        "top-20 DE gene sets. Phase 3 (results/13_biolord/per_condition_mse_de.tsv) inherited this: the "
        "'biolord', 'Additive-*' and 'NoPerturb' columns that come from analysis.py use top_non_zero_de_20, "
        "while the 'GEARS' and 'NoPerturb(rerun)' columns come from GEARS' per_condition_metrics.tsv and use "
        "rank_genes_groups_cov_all[:20]. Verified: recomputing pred__GEARS / pred__NoPerturb on "
        "rank_genes_groups_cov_all matches GEARS' stored mse_de to <=7.3e-7, while on top_non_zero_de_20 the "
        "difference reaches 0.71 / 1.88. Both gene sets are exported so the parent agent can put every method "
        "on the same set.",
    "additivity_note": "biolord's two-gene prediction is structurally additive in output space "
                       "(base_experiment_norman.py L225: test_preds_add[0] + test_preds_add[1] - ctrl). It differs "
                       "from Additive-Single in two ways: (a) for a gene with both guide orientations it uses only "
                       "the FIRST label in adata.obs['condition'].cat.categories, whereas Additive-Single "
                       "(mode=set) pools both; (b) for a single not in train it substitutes the decoder's "
                       "predicted expression. See docs/audits/13_biolord.md §6.3.",
    "additive_recompute_check": checks,
    "additive_recompute_check_note": "top-20 DE MSE recomputed from the exported pseudobulks vs "
                                     "results/13_biolord/per_condition_mse_de.tsv (seed 1).",
    "deviations": [
        "GEARS cell_graphs.pkl control pairing fixed with np.random.seed(0) (the original leaves it unseeded).",
        "biolord primary run is CPU (pre-specified because the GPU queue was long); the GPU run is exported too "
        "because the two differ for conditions that use the decoder.",
    ],
    "unconfirmed": [
        "Origin of the paper's GEARS numbers (they match neither the repo's own GEARS run nor ours).",
        "Cause of the biolord seen2 split-4 gap (reported 0.302 vs CPU 0.108 / GPU 0.236).",
        "Exact normalisation of the expression matrix.",
        "Whether the authors' hyperparameter sweep used test metrics.",
    ],
}
json.dump(meta, open(OUT / "13_biolord.json", "w"), indent=1)
print("written", (OUT / "13_biolord.npz").stat().st_size)
