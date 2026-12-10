"""RBA evaluation for 12 scLAMBDA (独自再実装 of the paper's metric definitions; the authors' evaluation
scripts are not public). Methods: scLAMBDA (official model, predictions from train_predict.py),
GenePert (独自再実装 following official GenePert code: Ridge(alpha, intercept) on L2-normalised summed GenePT embeddings -> absolute condition means; alpha in {0.1,1,10} chosen by mean val PCC_delta), Additive-Single, Additive-Regression
(scripts/rba_additive.py; info scope train [primary] and train+val [sensitivity]).

Metrics (paper Methods "Evaluation metrics", L400-409; Fig. 5 / Supp. Fig. 5):
  PCC_delta: corr(mean_pred - ctrl_mean, mean_true - ctrl_mean); ctrl_mean = all control cells (= Model.ctrl_mean).
  W2: sqrt(ot.emd2(uniform, uniform, ||x_i - y_j||^2)) between 100 true cells and 100 predicted cells.
      scLAMBDA: generated cells (generate(), tutorial). Mean-only methods: 100 random control cells + predicted
      mean shift (paper L130-132, approach applied to GenePert/GEARS) -- also used for additive models.
  gene sets: all 5,044 HVGs; top-20 DEGs = first 20 genes of adata.uns['rank_genes_groups_cov'][cov_cond]
      (scanpy rank_genes_groups output shipped in the authors' h5ad; assumed = "top 20 DEGs, t-test, Scanpy").
GI (Fig. 6a, Methods L428-439): combo_seen2 test combos; genes = HVG with var.ncounts>=100 & var.ncells>=3;
  c_a, c_b by Theil-Sen regression without intercept (GEARS-style, regression type unconfirmed in paper);
  magnitude = sqrt(c_a^2+c_b^2); model fit = dcor(c_a d_a + c_b d_b, d_ab); similarity = dcor([d_a,d_b], d_ab).
  Truth uses observed means; a method's scores use its own predicted singles and double.
Usage: python evaluate.py SEED [RUNTAG]
"""
import sys, os, json, warnings
import numpy as np, pandas as pd, anndata as ad, ot, dcor
from sklearn.linear_model import Ridge, TheilSenRegressor
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
import rba_additive as ra

seed = int(sys.argv[1]); tag = sys.argv[2] if len(sys.argv) > 2 else "main"
RUN = f"/data/rba/runs/12_scLAMBDA/{tag}/seed{seed}"
OUT = f"/data/rba/runs/12_scLAMBDA/eval_{tag}"; os.makedirs(OUT, exist_ok=True)
CACHE = "/data/rba/cache/12_scLAMBDA"; os.makedirs(CACHE, exist_ok=True)

# ---------------- data (cached condition means) ----------------
H5AD = "/data/rba/raw/sclambda/drive/adata_norman_preprocessed.h5ad"
a = ad.read_h5ad(H5AD)
X = np.asarray(a.X, dtype=np.float32)
cond = a.obs["condition"].astype(str).values
genes = a.var["symbol"].astype(str).values
ens2i = {e: i for i, e in enumerate(a.var.index)}
conds_all = sorted(set(cond) - {"ctrl"})
idx_by = {c: np.where(cond == c)[0] for c in set(cond)}
ctrl_idx = idx_by["ctrl"]; ctrl_mean = X[ctrl_idx].mean(0)
true_mean = {c: X[idx_by[c]].mean(0) for c in conds_all}
cc = a.obs[["condition", "cov_cond"]].astype(str).drop_duplicates()
cov_of = dict(zip(cc["condition"], cc["cov_cond"]))
rg = a.uns["rank_genes_groups_cov"]
deg20 = {c: np.array([ens2i[e] for e in list(rg[cov_of[c]])[:20]]) for c in conds_all}
gi_genes = np.where((a.var["ncounts"].values >= 100) & (a.var["ncells"].values >= 3))[0]
emb = pd.read_pickle("/data/rba/raw/sclambda/drive/GPT_3_5_gene_embeddings_3-large.pickle")

sp = json.load(open(f"/data/rba/processed/12_scLAMBDA/splits/split_seed{seed}.json"))
c2s = sp["cond2set"]
sub_of = {c: g for g, cs in sp["test_subgroup"].items() for c in cs}
test = [c for c in conds_all if c2s.get(c) == "test"]
train_c = [c for c in c2s if c2s[c] == "train"]; val_c = [c for c in c2s if c2s[c] == "val"]

def means_df(cs):
    rows = {}
    for c in cs:
        rows[c] = ctrl_mean if c == "ctrl" else true_mean[c]
    df = pd.DataFrame(np.stack(list(rows.values())), index=list(rows.keys()), columns=genes)
    df.index = pd.Index([ra.canonical_condition(c) for c in df.index], tupleize_cols=False)
    df.attrs["mode"] = "set"
    return df

preds = {}   # method -> {cond: (mean, cells or None)}
# ---------------- scLAMBDA ----------------
rc = open(f"{RUN}/conditions.txt").read().split("\n")
gm = np.load(f"{RUN}/pred_generate_mean.npy"); gc = np.load(f"{RUN}/pred_generate_cells100.npy", mmap_mode="r")
pm = np.load(f"{RUN}/pred_predict_mean.npy"); pc = np.load(f"{RUN}/pred_predict_cells100.npy", mmap_mode="r")
ri = {c: i for i, c in enumerate(rc)}
preds["scLAMBDA"] = {c: (gm[ri[c]], np.asarray(gc[ri[c]])) for c in conds_all}
preds["scLAMBDA_predict"] = {c: (pm[ri[c]], np.asarray(pc[ri[c]])) for c in conds_all}

# ---------------- additive models ----------------
add_info = {}
for scope, cs in (("train", train_c), ("trainval", train_c + val_c)):
    tm = means_df(cs)
    ra.assert_disjoint(tm.index, test)
    ms = ra.fit_additive_single(tm)
    ps, oks = ra.predict_additive_single(ms, conds_all)
    mr = ra.fit_additive_regression(tm, seed=0)
    pr, okr = ra.predict_additive_regression(mr, conds_all)
    add_info[scope] = {"lambda": mr["lambda"], "lambda_selection": mr["lambda_selection"], "rank": mr["rank"],
                       "n_params": mr["n_params"], "n_train_conditions": len(cs),
                       "cv_loss": {str(k): v for k, v in mr["cv_loss"].items()}}
    for name, P, OK in (("Additive-Single", ps, oks), ("Additive-Regression", pr, okr)):
        d = {}
        for c, (k, row) in zip(conds_all, P.iterrows()):
            if OK.loc[[k]].iloc[0]:
                d[c] = (row.to_numpy(np.float32), None)
        preds[f"{name}|{scope}"] = d
    t = ra.applicability_table(cs, test)
    t["subgroup"] = [sub_of[c] for c in test]; t["scope"] = scope; t["seed"] = seed
    t.to_csv(f"{OUT}/applicability_seed{seed}_{scope}.tsv", sep="\t", index=False)

# ---------------- GenePert (独自再実装) ----------------
def pemb(c):
    g = [x for x in c.split("+") if x != "ctrl"]
    v = np.sum([emb[x] for x in g], axis=0)
    return v / np.linalg.norm(v)
Xtr = np.stack([pemb(c) for c in train_c if c != "ctrl"]); Ytr = np.stack([true_mean[c] for c in train_c if c != "ctrl"])
best = None
for alpha in (0.1, 1, 10):   # GenePert official grid (GenePertExperiment.py L230-231); selection on scLAMBDA val split (RBA choice)
    m = Ridge(alpha=alpha).fit(Xtr, Ytr)   # official: sklearn Ridge default fit_intercept=True, absolute means
    pv = m.predict(np.stack([pemb(c) for c in val_c]))
    r = np.mean([np.corrcoef(p - ctrl_mean, true_mean[c] - ctrl_mean)[0, 1] for p, c in zip(pv, val_c)])
    if best is None or r > best[1]:
        best = (alpha, r, m)
gp_alpha = best[0]
P = best[2].predict(np.stack([pemb(c) for c in conds_all]))
preds["GenePert(reimpl)"] = {c: (P[i].astype(np.float32), None) for i, c in enumerate(conds_all)}

# ---------------- metrics ----------------
rng = np.random.default_rng(1000 + seed)
ctrl100 = X[rng.choice(ctrl_idx, 100, replace=False)]
true100 = {c: X[rng.choice(idx_by[c], 100, replace=len(idx_by[c]) < 100)] for c in test}

def w2(x, y):
    M = ot.dist(x.astype(np.float64), y.astype(np.float64))  # squared euclidean
    return float(np.sqrt(ot.emd2(np.full(len(x), 1 / len(x)), np.full(len(y), 1 / len(y)), M, numItermax=1_000_000)))

rows = []
for meth, d in preds.items():
    for c in test:
        if c not in d:
            continue
        mu, cells = d[c]
        if cells is None:
            cells = ctrl100 + (mu - ctrl_mean)[None, :]
        dp, dt = mu - ctrl_mean, true_mean[c] - ctrl_mean
        g = deg20[c]
        rows.append({"seed": seed, "method": meth, "condition": c, "subgroup": sub_of[c],
                     "pcc_hvg": np.corrcoef(dp, dt)[0, 1], "pcc_deg": np.corrcoef(dp[g], dt[g])[0, 1],
                     "w2_hvg": w2(cells, true100[c]), "w2_deg": w2(cells[:, g], true100[c][:, g]),
                     "mse_hvg": float(np.mean((mu - true_mean[c]) ** 2))})
pd.DataFrame(rows).to_csv(f"{OUT}/metrics_seed{seed}.tsv", sep="\t", index=False)

# ---------------- GI scores (combo_seen2) ----------------
def gi(dab, da, db):
    Xr = np.stack([da, db], 1)
    r = TheilSenRegressor(fit_intercept=False, max_subpopulation=int(1e5), max_iter=1000, random_state=1000).fit(Xr, dab)
    ca, cb = r.coef_
    oa, ob = np.linalg.lstsq(Xr, dab, rcond=None)[0]   # OLS sensitivity (regression type unconfirmed)
    return {"ca": ca, "cb": cb, "magnitude": float(np.sqrt(ca ** 2 + cb ** 2)),
            "model_fit": float(dcor.distance_correlation(ca * da + cb * db, dab)),
            "similarity": float(dcor.distance_correlation(Xr, dab)),
            "magnitude_ols": float(np.sqrt(oa ** 2 + ob ** 2)),
            "model_fit_ols": float(dcor.distance_correlation(oa * da + ob * db, dab))}
gir = []
for c in sp["test_subgroup"]["combo_seen2"]:
    A, B = c.split("+"); sa, sb = f"{A}+ctrl", f"{B}+ctrl"
    if sa not in true_mean or sb not in true_mean:
        continue
    g = gi_genes
    tr = gi((true_mean[c] - ctrl_mean)[g], (true_mean[sa] - ctrl_mean)[g], (true_mean[sb] - ctrl_mean)[g])
    gir.append({"seed": seed, "method": "truth", "condition": c, **tr})
    for meth, d in preds.items():
        if c in d and sa in d and sb in d:
            pr_ = gi((d[c][0] - ctrl_mean)[g], (d[sa][0] - ctrl_mean)[g], (d[sb][0] - ctrl_mean)[g])
            gir.append({"seed": seed, "method": meth, "condition": c, **pr_})
pd.DataFrame(gir).to_csv(f"{OUT}/gi_seed{seed}.tsv", sep="\t", index=False)
json.dump({"seed": seed, "additive": add_info, "genepert_alpha": gp_alpha, "genepert_val_pcc": best[1],
           "n_test": len(test), "n_gi_genes": int(len(gi_genes))}, open(f"{OUT}/info_seed{seed}.json", "w"), indent=1)
print("done seed", seed, len(rows), len(gir))
