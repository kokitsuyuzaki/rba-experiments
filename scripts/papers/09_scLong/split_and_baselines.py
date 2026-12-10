"""09 scLong: regenerate the original GEARS-fork simulation split, and evaluate No-Change / Additive-Single /
Additive-Regression with the ORIGINAL evaluation functions (scLong GEARS/gears_reduce/inference.py).

Run in env rba-sclong (CPU only). Usage:
  python split_and_baselines.py --seeds 1 2 3 4 5 [--pairing <ctrl_pairing.npz>]
Outputs (small): results/09_scLong/splits/, results/09_scLong/baselines/
Split pkl files are written by the fork's own PertData.prepare_split into
/data/rba/processed/09_scLong/data/norman/splits/ (the same files the training script will read).
"""
import argparse, hashlib, json, os, sys, pickle
from pathlib import Path
import numpy as np, pandas as pd, scipy.sparse as sp

REPO = Path("/home/ubuntu/rba-experiments")
SRC = Path("/data/rba/runs/09_scLong/src/scLong")
sys.path.insert(0, str(SRC)); sys.path.insert(0, str(SRC / "GEARS")); sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra
import anndata as ad
from gears_reduce.pertdata import PertData
from gears_reduce.inference import compute_metrics, deeper_analysis, non_dropout_analysis

DATA_DIR = "/data/rba/processed/09_scLong/data"
OUT = REPO / "results/09_scLong"
KEYS = {  # candidate metric keys produced by the original evaluation code
    "mse_de": "compute_metrics", "pearson_de": "compute_metrics",
    "pearson_delta_de": "deeper_analysis", "mse_top20_de_non_dropout": "non_dropout_analysis",
    "pearson_delta_top20_de_non_dropout": "non_dropout_analysis", "pearson_top20_de_non_dropout": "non_dropout_analysis"}
SUB = {"combo_seen0": "Seen 0/2", "combo_seen1": "Seen 1/2", "combo_seen2": "Seen 2/2", "unseen_single": "Seen 0/1"}


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()


def load_adata():
    a = ad.read_h5ad(f"{DATA_DIR}/norman/perturb_processed.h5ad")
    return a


def make_split(adata, seed):
    pd_ = PertData.__new__(PertData)
    pd_.data_path = DATA_DIR; pd_.dataset_name = "norman"; pd_.dataset_path = f"{DATA_DIR}/norman"
    pd_.adata = adata; pd_.gene_names = None
    pd_.prepare_split(split="simulation", seed=seed, train_gene_set_size=0.75)  # defaults of train_dual_ddp_reduce_dec.py
    f = f"{DATA_DIR}/norman/splits/norman_simulation_{seed}_0.75.pkl"
    return pd_.set2conditions, pd_.subgroup, {"split_pkl": f, "split_md5": md5(f),
                                              "subgroup_md5": md5(f[:-4] + "_subgroup.pkl")}


def cond_means(adata):
    conds = adata.obs["condition"].astype(str).to_numpy()
    codes, uniq = pd.factorize(conds)
    ind = sp.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(len(uniq), len(codes)))
    n = np.asarray(ind.sum(1)).ravel()
    m = np.asarray((ind @ adata.X).todense()) / n[:, None]
    return pd.DataFrame(m, index=uniq, columns=adata.var_names), pd.Series(n, index=uniq)


def evaluate_means(adata, pred_means, truth_means, conds):
    """Original metric functions, fed one row per condition (all used keys depend on per-condition means only)."""
    name = dict(adata.obs[["condition", "condition_name"]].astype(str).values)
    top = adata.uns["rank_genes_groups_cov_all"]
    de = [np.where(adata.var_names.isin(np.array(top[name[c]][:20])))[0] for c in conds]  # as create_cell_graph_dataset
    P = pred_means.loc[conds].to_numpy(); T = truth_means.loc[conds].to_numpy()
    # two rows per condition (truth +/- 1e-6) only so that the auxiliary per-cell statistics in deeper_analysis /
    # non_dropout_analysis (std, quantiles) do not divide by zero; per-condition means are unchanged.
    P = np.repeat(P, 2, axis=0); T = np.repeat(T, 2, axis=0) + np.tile([[1e-6], [-1e-6]], (len(conds), 1))
    de = [d for d in de for _ in range(2)]; conds = [c for c in conds for _ in range(2)]
    res = {"pert_cat": np.array(conds), "pred": P, "truth": T,
           "pred_de": np.stack([P[i, d] for i, d in enumerate(de)]), "truth_de": np.stack([T[i, d] for i, d in enumerate(de)])}
    _, per = compute_metrics(res)
    out = deeper_analysis(adata, res); nd = non_dropout_analysis(adata, res)
    rows = []
    for c in dict.fromkeys(conds):
        r = {"condition": c}
        for k, src in KEYS.items():
            r[k] = {"compute_metrics": per, "deeper_analysis": out, "non_dropout_analysis": nd}[src][c].get(k, np.nan)
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--nochange_rng", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--pairing", default=None, help="npz: condition -> paired ctrl-cell mean (from the run's cell_graphs.pkl)")
    a = ap.parse_args()
    (OUT / "splits").mkdir(parents=True, exist_ok=True); (OUT / "baselines").mkdir(parents=True, exist_ok=True)
    adata = load_adata()  # obs.condition stays categorical as in the original (prepare_split depends on it)
    means, ncell = cond_means(adata)
    ctrl_mean = means.loc["ctrl"].to_numpy()
    ctrl_X = adata[adata.obs.condition.astype(str) == "ctrl"].X
    genes = list(adata.var_names)
    pairing = None
    if a.pairing:
        z = np.load(a.pairing, allow_pickle=False)
        pairing = pd.DataFrame(z["means"], index=[str(x) for x in z["conds"]], columns=genes)
    allrows, meta = [], {"h5ad_md5": "0b7f5cd203a27ff6e54c242213885ccc (shared raw; see docs/gears_split_check.md)",
                         "n_cells": int(adata.n_obs), "n_genes": int(adata.n_vars), "seeds": {}}
    for s in a.seeds:
        s2c, sub, info = make_split(adata.copy(), s)
        test_sub = sub["test_subgroup"]
        json.dump({"set2conditions": s2c, "test_subgroup": {k: list(v) for k, v in test_sub.items()},
                   "val_subgroup": {k: list(v) for k, v in sub["val_subgroup"].items()}},
                  open(OUT / f"splits/seed{s}.json", "w"), indent=0)
        tr, va, te = s2c["train"], s2c["val"], s2c["test"]
        info.update({k: len(v) for k, v in s2c.items()})
        info["n_cells"] = {k: int(ncell.loc[v].sum()) for k, v in s2c.items()}
        info["test_subgroup_n"] = {k: len(v) for k, v in test_sub.items()}
        meta["seeds"][s] = info
        grp = {c: SUB[k] for k, v in test_sub.items() for c in v}
        test = [c for c in te if c in grp]
        assert len(test) == len(te), "test condition without subgroup"
        # ----- No-Change: paired random control cells (emulates GEARS input pairing) -----
        preds = {}
        for r in a.nochange_rng:
            rng = np.random.default_rng(1000 * s + r)
            pm = {c: np.asarray(ctrl_X[rng.integers(0, ctrl_X.shape[0], int(ncell[c]))].mean(0)).ravel() for c in test}
            preds[f"NoChange_rng{r}"] = pd.DataFrame(pm, index=genes).T
        preds["NoChange_ctrlmean"] = pd.DataFrame({c: ctrl_mean for c in test}, index=genes).T
        base = preds["NoChange_rng0"] if pairing is None else pairing.loc[test]
        # ----- additive models (train / train+val), canonical set mode -----
        for scope, conds in (("train", tr), ("trainval", tr + va)):
            # pool A+ctrl / ctrl+A by cell-weighted mean (same gene, GEARS input does not distinguish order)
            w = ncell.loc[conds].to_numpy()
            keys = [ra.canonical_condition(c) for c in conds]
            dfw = pd.DataFrame(means.loc[conds].to_numpy() * w[:, None]); dfw["k"] = keys; dfw["w"] = w
            g = dfw.groupby("k", sort=False).sum()
            tm = pd.DataFrame(g.drop(columns="w").to_numpy() / g["w"].to_numpy()[:, None],
                              index=pd.Index(list(g.index), tupleize_cols=False), columns=genes)
            tm.attrs["mode"] = "set"
            ra.assert_disjoint(tm.index, test, allow_control=False)
            ms = ra.fit_additive_single(tm)
            mr = ra.fit_additive_regression(tm, seed=0)
            meta["seeds"][s][f"regression_{scope}"] = {"lambda": mr["lambda"], "sel": mr["lambda_selection"],
                                                       "rank": mr["rank"], "n_params": mr["n_params"],
                                                       "cv_loss": {str(k): v for k, v in mr["cv_loss"].items()},
                                                       "cv_skipped": {str(k): v for k, v in mr["cv_skipped_not_estimable"].items()}}
            for nm, (P, ok) in (("AdditiveSingle", ra.predict_additive_single(ms, test)),
                                ("AdditiveRegression", ra.predict_additive_regression(mr, test))):
                shift = P.to_numpy() - ctrl_mean  # predicted shift added to the same paired control cells
                pm = pd.DataFrame(base.loc[test].to_numpy() + shift, index=test, columns=genes)
                preds[f"{nm}_{scope}"] = pm
                preds[f"{nm}_{scope}__ok"] = pd.Series(ok.to_numpy(), index=test)
            at = ra.applicability_table(tm.index, test)
            at["subgroup"] = [grp[c] for c in test]; at["seed"] = s; at["info_scope"] = scope
            at.to_csv(OUT / f"baselines/applicability_seed{s}_{scope}.tsv", sep="\t", index=False)
        for k, P in preds.items():
            if k.endswith("__ok"): continue
            okc = preds.get(k + "__ok")
            ev = evaluate_means(adata, P.fillna(np.nan), means, test) if okc is None else None
            if okc is not None:
                sel = [c for c in test if okc[c]]
                ev = evaluate_means(adata, P, means, sel) if sel else pd.DataFrame(columns=["condition"] + list(KEYS))
            ev["method"] = k; ev["seed"] = s; ev["subgroup"] = ev["condition"].map(grp)
            allrows.append(ev)
        print("seed", s, info, flush=True)
    res = pd.concat(allrows, ignore_index=True)
    tag = "" if pairing is None else "_runpairing"
    res.to_csv(OUT / f"baselines/per_condition_metrics{tag}.tsv", sep="\t", index=False)
    json.dump(meta, open(OUT / f"baselines/meta{tag}.json", "w"), indent=1, default=str)
    summ = res.groupby(["method", "seed", "subgroup"])[list(KEYS)].mean()
    summ["n"] = res.groupby(["method", "seed", "subgroup"]).size()
    summ.to_csv(OUT / f"baselines/summary{tag}.tsv", sep="\t")
    print(summ.round(3).to_string())


if __name__ == "__main__":
    main()
