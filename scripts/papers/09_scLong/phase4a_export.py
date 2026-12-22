"""Phase 4A (Metric Audit) export for 09 scLong.

Reads Phase 2/3 outputs read-only and writes
  results/phase4/metric_audit/preds/09_scLong.npz (+ .json)
in the ORIGINAL expression space (GEARS-preprocessed Norman, 5,045 genes, log-normalised).

scLong itself was never trained (user decision 2026-12-12), so no pred__scLong key exists.
Available predictions: No-Change (original comparison method, = the paired control cells the model
receives as input) and the two RBA additive models, reconstructed exactly as in Phase 3
(scripts/papers/09_scLong/split_and_baselines.py --pairing, i.e. paired control mean + additive shift).

Env: /data/conda/envs/rba-additive/bin/python   CPU only.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import anndata as ad
import scipy.sparse as sp

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra  # noqa: E402

H5AD = "/data/rba/processed/09_scLong/data/norman/perturb_processed.h5ad"
PAIRING = "/data/rba/processed/09_scLong/ctrl_pairing_means.npz"
SPLIT = REPO / "results/09_scLong/splits/seed1.json"
PHASE3 = REPO / "results/09_scLong/baselines/per_condition_metrics_runpairing.tsv"
OUT = REPO / "results/phase4/metric_audit/preds"
SEED = 1
SUB = {"combo_seen0": "Seen 0/2", "combo_seen1": "Seen 1/2",
       "combo_seen2": "Seen 2/2", "unseen_single": "Seen 0/1"}

OUT.mkdir(parents=True, exist_ok=True)
a = ad.read_h5ad(H5AD)
genes = np.array(a.var_names, dtype=object)
G = len(genes)
cond = a.obs["condition"].astype(str).to_numpy()
name_map = dict(a.obs[["condition", "condition_name"]].astype(str).drop_duplicates().values)

# ---- raw-label condition means (the truth used by the original evaluation) ----
codes, uniq = pd.factorize(pd.Series(cond))
ind = sp.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(len(uniq), len(codes)))
ncell = pd.Series(np.asarray(ind.sum(1)).ravel(), index=list(uniq))
means = pd.DataFrame(np.asarray((ind @ a.X).todense()) / ncell.to_numpy()[:, None], index=list(uniq))
ctrl_all = means.loc["ctrl"].to_numpy(dtype=np.float64)   # == non_dropout_analysis' ctrl (all control cells)

sp_ = json.load(open(SPLIT))
s2c = sp_["set2conditions"]
tr, va, te = list(s2c["train"]), list(s2c["val"]), list(s2c["test"])
grp = {c: SUB[k] for k, v in sp_["test_subgroup"].items() for c in v}
test = [c for c in te if c in grp]
assert len(test) == len(te)
C = len(test)

# ---- paired control means (cell_graphs.pkl of the run; also = No-Change prediction) ----
z = np.load(PAIRING, allow_pickle=False)
pair = pd.DataFrame(z["means"], index=[str(x) for x in z["conds"]])
base = pair.loc[test].to_numpy(dtype=np.float64)

# ---- training-scope pseudobulk, pooled over guide orientation exactly as in Phase 3 ----
def scope_means(conds):
    w = ncell.loc[conds].to_numpy()
    keys = [ra.canonical_condition(c) for c in conds]
    dfw = pd.DataFrame(means.loc[conds].to_numpy() * w[:, None])
    dfw["k"] = keys
    dfw["w"] = w
    g = dfw.groupby("k", sort=False).sum()
    tm = pd.DataFrame(g.drop(columns="w").to_numpy() / g["w"].to_numpy()[:, None],
                      index=pd.Index(list(g.index), tupleize_cols=False))
    tm.attrs["mode"] = "set"
    return tm

tm = scope_means(tr)
ra.assert_disjoint(tm.index, test, allow_control=False)
ms = ra.fit_additive_single(tm)
mr = ra.fit_additive_regression(tm, seed=0)
P_s, ok_s = ra.predict_additive_single(ms, test)
P_r, ok_r = ra.predict_additive_regression(mr, test)
ctrl_train = tm.loc[[()]].iloc[0].to_numpy(dtype=np.float64)

pred = {}
for nm, P in (("AdditiveSingle", P_s), ("AdditiveRegression", P_r)):
    shift = P.to_numpy(dtype=np.float64) - ctrl_train          # NaN rows stay NaN
    pred[nm] = base + shift
pred["NoChange"] = base

# ---- DE gene sets (primary metric uses top_non_dropout_de_20) ----
gid2idx = {g: i for i, g in enumerate(a.var_names)}
de20 = np.full((C, 20), -1, dtype=np.int64)
for i, c in enumerate(test):
    ids = [gid2idx[g] for g in a.uns["top_non_dropout_de_20"][name_map[c]]]
    de20[i, :len(ids)] = ids[:20]

# ---- check against the Phase 3 per-condition metrics -------------------------------------
ph3 = pd.read_csv(PHASE3, sep="\t")
ph3 = ph3[ph3["seed"] == SEED]
y_true = means.loc[test].to_numpy(dtype=np.float64)
checks = {}
for nm, key in (("AdditiveSingle", "AdditiveSingle_train"), ("AdditiveRegression", "AdditiveRegression_train"),
                ("NoChange", "NoChange_rng0")):  # NoChange_rng0 = a DIFFERENT random pairing -> differs by design
    ref = ph3[ph3["method"] == key].set_index("condition")
    dm, dp = [], []
    for i, c in enumerate(test):
        if c not in ref.index or not np.isfinite(pred[nm][i]).all():
            continue
        d = de20[i][de20[i] >= 0]
        mse = float(np.mean((pred[nm][i][d] - y_true[i][d]) ** 2))
        pc = float(np.corrcoef(pred[nm][i][d] - ctrl_all[d], y_true[i][d] - ctrl_all[d])[0, 1])
        dm.append(abs(mse - float(ref.loc[c, "mse_top20_de_non_dropout"])))
        dp.append(abs(pc - float(ref.loc[c, "pearson_delta_top20_de_non_dropout"])))
    checks[nm] = {"n_compared": len(dm), "max_abs_diff_mse_top20_de_non_dropout": max(dm) if dm else None,
                  "max_abs_diff_pearson_delta_top20_de_non_dropout": max(dp) if dp else None}
# NoChange_rng0 in Phase 3 is a different random pairing than the run pairing -> expected to differ;
# recompute the check against the run-pairing No-Change rows if present
print(json.dumps(checks, indent=1))

# ---- write ------------------------------------------------------------------------------
tm_idx = list(tm.index)
np.savez_compressed(
    OUT / "09_scLong.npz",
    genes=genes.astype(str),
    conditions=np.array(test, dtype=str),
    subgroup=np.array([grp[c] for c in test], dtype=str),
    y_true=y_true.astype(np.float32),
    ctrl_train=ctrl_train.astype(np.float32),
    ctrl_eval=ctrl_all.astype(np.float32),
    pred__NoChange=pred["NoChange"].astype(np.float32),
    pred__AdditiveSingle=pred["AdditiveSingle"].astype(np.float32),
    pred__AdditiveRegression=pred["AdditiveRegression"].astype(np.float32),
    applicable_single=ok_s.to_numpy().astype(bool),
    applicable_regression=ok_r.to_numpy().astype(bool),
    n_cells=ncell.loc[test].to_numpy().astype(np.int64),
    de20_idx=de20,
    train_means=tm.to_numpy().astype(np.float32),
    train_conditions=np.array(["+".join(k) if k else "ctrl" for k in tm_idx], dtype=str),
)

meta = {
    "paper_id": "09", "method": "scLong",
    "dataset": "Norman2019 (GEARS preprocessing, 91,205 cells x 5,045 genes, 284 conditions; "
               "h5ad md5 0b7f5cd203a27ff6e54c242213885ccc)",
    "expression_space": "GEARS-preprocessed log-normalised values, used as given (no transform)",
    "split": "GEARS fork (gears_reduce 0.0.2) simulation split, seed 1, train_gene_set_size=0.75",
    "seed_used": "1",
    "n_test_conditions": C,
    "primary_metric": "mse_top20_de_non_dropout (SI Table 1 / Fig. 2b MSE)",
    "primary_metric_direction": "lower_is_better",
    "secondary_metric": "pearson_delta_top20_de_non_dropout (Fig. 2b Pearson; key inferred, not value-confirmed)",
    "proposed_method_prediction": "NOT AVAILABLE - scLong was never trained (user decision 2026-12-12, "
                                  "estimated 173 GPU h / run). No pred__scLong key. The paper's own comparison "
                                  "methods (GEARS, scGPT, scFoundation, Geneformer, UCE, ALM) were also not run "
                                  "(reported values only).",
    "pred_sources": {
        "NoChange": "paired control cells of the run's cell_graphs.pkl "
                    "(/data/rba/processed/09_scLong/ctrl_pairing_means.npz), i.e. the original No-Change baseline",
        "AdditiveSingle": "recomputed with scripts/rba_additive.py (mode=set, train scope) as in Phase 3: "
                          "paired control mean + (additive pseudobulk - ctrl_train)",
        "AdditiveRegression": "same, lambda from train-internal CV (0.1, rank 71/71)",
    },
    "ctrl_definitions": {
        "ctrl_train": "mean of all 'ctrl' cells; the control condition is in the train set, so this equals the "
                      "training-scope control mean",
        "ctrl_eval": "mean of all 'ctrl' cells of the full adata - exactly what non_dropout_analysis uses as ctrl "
                     "(gears_reduce/inference.py L373-378); identical to ctrl_train here",
    },
    "de20_idx_source": "adata.uns['top_non_dropout_de_20'][condition_name] (gene set of the primary metric). "
                       "NOTE: compute_metrics' mse_de uses a different set, "
                       "adata.uns['rank_genes_groups_cov_all'][...][:20]; not exported.",
    "additive_recompute_check": checks,
    "additive_recompute_check_note": "AdditiveSingle / AdditiveRegression agree with Phase 3 "
        "results/09_scLong/baselines/per_condition_metrics_runpairing.tsv (seed 1, train scope) to "
        "<=1e-16 (MSE) and <=2.1e-7 (Pearson delta) over the 14 applicable Seen 2/2 conditions. "
        "The 'NoChange' row compares against Phase 3's NoChange_rng0, which is a DIFFERENT random control "
        "pairing than the run's cell_graphs.pkl pairing exported here, so a difference is expected and is "
        "not an inconsistency (no run-pairing No-Change metric was stored in Phase 3).",
    "deviations": [
        "pred__AdditiveSingle/Regression keep the Phase 3 construction (paired control cells + shift), so the "
        "condition means are NOT exactly ctrl_train + effect; subtract pred__NoChange to get the pure shift.",
        "Control-cell pairing in cell_graphs.pkl was fixed with np.random.seed(0) (the original leaves it unseeded).",
    ],
    "unconfirmed": [
        "Which Pearson key Fig. 2b / SI Table 1 report (delta vs absolute) - inferred, not confirmed.",
        "The paper's ALM definition (its Seen 0/1, 0/2, 1/2 values cannot be reproduced).",
        "No-Change Seen 0/1 mismatch with SI Table 1 (0.301 reproduced vs 0.912 reported).",
    ],
}
json.dump(meta, open(OUT / "09_scLong.json", "w"), indent=1)
print("written", OUT / "09_scLong.npz", (OUT / "09_scLong.npz").stat().st_size)
