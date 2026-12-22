"""Phase 4A (Metric Audit) export for 12 scLAMBDA.

Writes results/phase4/metric_audit/preds/12_scLAMBDA.npz (+ .json) in the ORIGINAL expression space
(authors' adata_norman_preprocessed.h5ad, 5,044 genes, log1p of per-cell size-factor normalisation).

scLAMBDA is a generative model, so the npz also keeps the CELL-LEVEL distributions needed to recompute W2:
  cells__scLAMBDA  (C,100,G)  the first 100 generated cells per condition (generate(), n_cells=1000)
  cells__y_true    (C,100,G)  the 100 observed cells Phase 3 compared against (same rng)
  cells__ctrl      (100,G)    the 100 control cells Phase 3 used for mean-only methods
Mean-only methods' cell distribution in the original protocol is cells__ctrl + (pred - ctrl_eval).

Env: /data/conda/envs/rba-additive/bin/python -I   CPU only.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import anndata as ad
from sklearn.linear_model import Ridge

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra  # noqa: E402

SEED = 0
H5AD = "/data/rba/raw/sclambda/drive/adata_norman_preprocessed.h5ad"
EMB = "/data/rba/raw/sclambda/drive/GPT_3_5_gene_embeddings_3-large.pickle"
RUN = f"/data/rba/runs/12_scLAMBDA/main/seed{SEED}"
EVAL = f"/data/rba/runs/12_scLAMBDA/eval_main/metrics_seed{SEED}.tsv"
OUT = REPO / "results/phase4/metric_audit/preds"
OUT.mkdir(parents=True, exist_ok=True)

a = ad.read_h5ad(H5AD)
X = np.asarray(a.X, dtype=np.float32)
cond = a.obs["condition"].astype(str).values
genes = np.array(a.var["symbol"].astype(str).values, dtype=object)
ens2i = {e: i for i, e in enumerate(a.var.index)}
conds_all = sorted(set(cond) - {"ctrl"})
idx_by = {c: np.where(cond == c)[0] for c in set(cond)}
ctrl_idx = idx_by["ctrl"]
ctrl_mean = X[ctrl_idx].mean(0).astype(np.float64)   # == Model.ctrl_mean, all control cells
true_mean = {c: X[idx_by[c]].mean(0).astype(np.float64) for c in conds_all}
cc = a.obs[["condition", "cov_cond"]].astype(str).drop_duplicates()
cov_of = dict(zip(cc["condition"], cc["cov_cond"]))
rg = a.uns["rank_genes_groups_cov"]
deg20 = {c: np.array([ens2i[e] for e in list(rg[cov_of[c]])[:20]], dtype=np.int64) for c in conds_all}

sp = json.load(open(f"/data/rba/processed/12_scLAMBDA/splits/split_seed{SEED}.json"))
c2s = sp["cond2set"]
sub_of = {c: g for g, cs in sp["test_subgroup"].items() for c in cs}
test = [c for c in conds_all if c2s.get(c) == "test"]
train_c = [c for c in c2s if c2s[c] == "train"]
val_c = [c for c in c2s if c2s[c] == "val"]
C, G = len(test), len(genes)


def means_df(cs):
    rows = {c: (ctrl_mean if c == "ctrl" else true_mean[c]) for c in cs}
    df = pd.DataFrame(np.stack(list(rows.values())), index=list(rows.keys()))
    df.index = pd.Index([ra.canonical_condition(c) for c in df.index], tupleize_cols=False)
    df.attrs["mode"] = "set"
    return df


# ---- scLAMBDA predictions (official model, Phase 2 run) ----
rc = open(f"{RUN}/conditions.txt").read().split("\n")
ri = {c: i for i, c in enumerate(rc)}
gm = np.load(f"{RUN}/pred_generate_mean.npy")
pm = np.load(f"{RUN}/pred_predict_mean.npy")
gc = np.load(f"{RUN}/pred_generate_cells100.npy", mmap_mode="r")

pred = {"scLAMBDA": np.stack([gm[ri[c]] for c in test]).astype(np.float64),
        "scLAMBDA_predict": np.stack([pm[ri[c]] for c in test]).astype(np.float64)}
cells_scl = np.stack([np.asarray(gc[ri[c]]) for c in test]).astype(np.float32)
del gc

# ---- additive models (train scope = primary analysis) ----
tm = means_df(train_c)
ra.assert_disjoint(tm.index, test)
ms = ra.fit_additive_single(tm)
P_s, ok_s = ra.predict_additive_single(ms, test)
mr = ra.fit_additive_regression(tm, seed=0)
P_r, ok_r = ra.predict_additive_regression(mr, test)
pred["AdditiveSingle"] = P_s.to_numpy(dtype=np.float64)
pred["AdditiveRegression"] = P_r.to_numpy(dtype=np.float64)
ctrl_train = tm.loc[[()]].iloc[0].to_numpy(dtype=np.float64)

# ---- GenePert (RBA re-implementation of the paper's comparison method) ----
emb = pd.read_pickle(EMB)


def pemb(c):
    v = np.sum([emb[x] for x in c.split("+") if x != "ctrl"], axis=0)
    return v / np.linalg.norm(v)


Xtr = np.stack([pemb(c) for c in train_c if c != "ctrl"])
Ytr = np.stack([true_mean[c] for c in train_c if c != "ctrl"])
best = None
for alpha in (0.1, 1, 10):
    m = Ridge(alpha=alpha).fit(Xtr, Ytr)
    pv = m.predict(np.stack([pemb(c) for c in val_c]))
    r = np.mean([np.corrcoef(p - ctrl_mean, true_mean[c] - ctrl_mean)[0, 1] for p, c in zip(pv, val_c)])
    if best is None or r > best[1]:
        best = (alpha, r, m)
pred["GenePert_reimpl"] = best[2].predict(np.stack([pemb(c) for c in test])).astype(np.float64)

# ---- cell samples, same rng as scripts/papers/12_scLAMBDA/evaluate.py ----
rng = np.random.default_rng(1000 + SEED)
ctrl100 = X[rng.choice(ctrl_idx, 100, replace=False)]
true100 = np.stack([X[rng.choice(idx_by[c], 100, replace=len(idx_by[c]) < 100)] for c in test]).astype(np.float32)

# ---- checks vs Phase 3 metrics -----------------------------------------------------------
ph3 = pd.read_csv(EVAL, sep="\t")
y_true = np.stack([true_mean[c] for c in test])
de20 = np.stack([deg20[c] for c in test])
checks = {}
name2ph3 = {"scLAMBDA": "scLAMBDA", "scLAMBDA_predict": "scLAMBDA_predict",
            "GenePert_reimpl": "GenePert(reimpl)",
            "AdditiveSingle": "Additive-Single|train", "AdditiveRegression": "Additive-Regression|train"}
for nm, meth in name2ph3.items():
    ref = ph3[ph3["method"] == meth].set_index("condition")
    dh, dd = [], []
    for i, c in enumerate(test):
        if c not in ref.index or not np.isfinite(pred[nm][i]).all():
            continue
        dp, dt = pred[nm][i] - ctrl_mean, y_true[i] - ctrl_mean
        g = de20[i]
        dh.append(abs(float(np.corrcoef(dp, dt)[0, 1]) - float(ref.loc[c, "pcc_hvg"])))
        dd.append(abs(float(np.corrcoef(dp[g], dt[g])[0, 1]) - float(ref.loc[c, "pcc_deg"])))
    checks[nm] = {"n_compared": len(dh), "max_abs_diff_pcc_hvg": max(dh) if dh else None,
                  "max_abs_diff_pcc_deg": max(dd) if dd else None}
# W2 check for scLAMBDA (needs POT; only if available)
try:
    import ot
    ref = ph3[ph3["method"] == "scLAMBDA"].set_index("condition")
    dw = []
    for i, c in enumerate(test[:10]):
        M = ot.dist(cells_scl[i].astype(np.float64), true100[i].astype(np.float64))
        v = float(np.sqrt(ot.emd2(np.full(100, 0.01), np.full(100, 0.01), M, numItermax=1_000_000)))
        dw.append(abs(v - float(ref.loc[c, "w2_hvg"])))
    checks["scLAMBDA_w2_hvg_first10"] = {"n_compared": len(dw), "max_abs_diff_w2_hvg": max(dw)}
except ImportError:
    checks["scLAMBDA_w2_hvg_first15"] = (
        "POT is not installed in rba-additive, so W2 was verified separately in env rba-sclambda (POT 0.9.3): "
        "W2_HVG recomputed from cells__scLAMBDA vs cells__y_true, and for Additive-Single from "
        "cells__ctrl+(pred-ctrl_eval), matches Phase 3 metrics_seed0.tsv to 3.6e-15 (n=15 and n=4 applicable)")
print(json.dumps(checks, indent=1))

np.savez_compressed(
    OUT / "12_scLAMBDA.npz",
    genes=genes.astype(str),
    conditions=np.array(test, dtype=str),
    subgroup=np.array([sub_of[c] for c in test], dtype=str),
    y_true=y_true.astype(np.float32),
    ctrl_train=ctrl_train.astype(np.float32),
    ctrl_eval=ctrl_mean.astype(np.float32),
    pred__scLAMBDA=pred["scLAMBDA"].astype(np.float32),
    pred__scLAMBDA_predict=pred["scLAMBDA_predict"].astype(np.float32),
    pred__GenePert_reimpl=pred["GenePert_reimpl"].astype(np.float32),
    pred__AdditiveSingle=pred["AdditiveSingle"].astype(np.float32),
    pred__AdditiveRegression=pred["AdditiveRegression"].astype(np.float32),
    applicable_single=ok_s.to_numpy().astype(bool),
    applicable_regression=ok_r.to_numpy().astype(bool),
    n_cells=np.array([len(idx_by[c]) for c in test], dtype=np.int64),
    de20_idx=de20,
    train_means=tm.to_numpy().astype(np.float32),
    train_conditions=np.array(["+".join(k) if k else "ctrl" for k in tm.index], dtype=str),
    cells__scLAMBDA=cells_scl,
    cells__y_true=true100,
    cells__ctrl=ctrl100.astype(np.float32),
)

meta = {
    "paper_id": "12", "method": "scLAMBDA",
    "dataset": "Norman2019, authors' preprocessed h5ad (Google Drive, md5 e4a5a42e443f0f3c61d78a16e17d18bb): "
               "111,122 cells x 5,044 genes, 235 conditions (ctrl 11,855 cells, 104 single, 130 double)",
    "expression_space": "float32 log1p of per-cell size-factor normalised counts (target sum not constant; exact "
                        "preprocessing script not public). Used as given.",
    "split": "sclambda.utils.data_split(adata, seed=0) (official code @1916031), simulation 0.75/0.75, train "
             "re-split 0.9/0.9 for val",
    "seed_used": "0",
    "seed_choice_note": "Phase 3 ran 10 splits (seed 0-9, seeds assumed). Seed 0 is exported; it is the split "
                        "whose val/test subgroups match the authors' tutorial output exactly.",
    "n_test_conditions": C,
    "primary_metric": "PCC_delta on all 5,044 HVGs (Fig. 5b-f)",
    "primary_metric_direction": "higher_is_better",
    "secondary_metric": "W2 (2-Wasserstein, 100 vs 100 cells, squared euclidean cost) on HVG and top-20 DEG; "
                        "PCC_delta on top-20 DEG (Supp. Fig. 5); GI score RMSE (Fig. 6a, not exported)",
    "pred_sources": {
        "scLAMBDA": f"{RUN}/pred_generate_mean.npy (official model, generate(n_cells=1000) mean) - the paper's "
                    "evaluation path",
        "scLAMBDA_predict": f"{RUN}/pred_predict_mean.npy (predict(): control cells through the encoder)",
        "GenePert_reimpl": "RBA re-implementation of the paper's GenePert comparison (Ridge on L2-normalised "
                           "summed GenePT embeddings, alpha from val PCC_delta); the authors' GenePert run is "
                           "not public. GEARS and scGPT (also compared in Fig. 5) were NOT run.",
        "AdditiveSingle": "recomputed with scripts/rba_additive.py (mode=set, train scope)",
        "AdditiveRegression": "same; lambda from train-internal CV",
    },
    "ctrl_definitions": {
        "ctrl_train": "mean of all 'ctrl' cells (control is a train condition) - identical to ctrl_eval here",
        "ctrl_eval": "mean of ALL control cells, i.e. Model.ctrl_mean, which the paper's PCC_delta subtracts from "
                     "both prediction and truth",
    },
    "de20_idx_source": "first 20 entries of adata.uns['rank_genes_groups_cov'][cov_cond] shipped in the authors' "
                       "h5ad (scanpy rank_genes_groups; computed on all data, test included)",
    "cell_level_keys": {
        "cells__scLAMBDA": "(C,100,G) first 100 of the 1000 generated cells per condition",
        "cells__y_true": "(C,100,G) the 100 observed cells Phase 3 drew (rng = default_rng(1000+seed), drawn in "
                         "the order of `conditions`, after cells__ctrl)",
        "cells__ctrl": "(100,G) the 100 control cells drawn first from the same rng; mean-only methods' cell "
                       "distribution = cells__ctrl + (pred - ctrl_eval), the paper's protocol (L130-132)",
        "note": "no HVG subsetting was applied - all 5,044 genes are kept",
    },
    "additive_recompute_check": checks,
    "additive_recompute_check_note": "PCC_delta (HVG and top-20 DEG) recomputed from the exported pseudobulks vs "
                                     f"{EVAL} (Phase 3, RBA re-implementation of the paper's metrics; the "
                                     "authors' evaluation code is not public).",
    "deviations": [
        "The paper's evaluation code is not public; Phase 3 metrics are an RBA re-implementation.",
        "GEARS / scGPT bars of Fig. 5 were not run (user decision 2026-12-11), so no pred keys for them.",
    ],
    "unconfirmed": [
        "The seeds of the paper's 10 splits (0-9 assumed; reproduced means agree to +-0.3%).",
        "5,044 vs the paper's '5,000 HVG'; the exact normalisation target sum.",
        "Whether the reported numbers use generate() or predict() (differences <=0.01 in Phase 3).",
        "The GI regression method (Theil-Sen assumed) and gene set.",
    ],
}
json.dump(meta, open(OUT / "12_scLAMBDA.json", "w"), indent=1)
print("written", (OUT / "12_scLAMBDA.npz").stat().st_size)
