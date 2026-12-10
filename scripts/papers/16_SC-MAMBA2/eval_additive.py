"""16 SC-MAMBA2: Additive-Single / Additive-Regression on the original split (cell-gears 0.0.2, simulation, seed 1)
evaluated with the ORIGINAL evaluation code: gears/inference.py::deeper_analysis bundled in the SC-MAMBA2 repo
(identical to cell-gears 0.0.2), aggregated per test subgroup with np.mean as in reproduce/Fig4_PerturbPred.py L621-641.

Predictions are inserted as cell-level arrays: for each test cell of condition P the prediction row is the additive
prediction for P (deeper_analysis averages predictions per condition, so this equals the condition-level prediction);
truth rows are the test cells' expression (= batch.y of the GEARS 0.0.2 test loader, one graph per test cell).
Usage: python eval_additive.py <SC-MAMBA2 repo dir> <out dir>
"""
import json, os, pickle, sys
import numpy as np, pandas as pd, scanpy as sc, scipy.sparse as sp

REPO_CODE, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
import rba_additive as ra
sys.path.insert(0, REPO_CODE)           # bundled gears (== cell-gears 0.0.2 for inference.py)
from gears.inference import deeper_analysis
import gears.inference as gi
os.makedirs(OUT, exist_ok=True)

D = "/data/rba/processed/16_SC-MAMBA2/data/norman"
adata = sc.read_h5ad(f"{D}/perturb_processed.h5ad")
s2c = pickle.load(open(f"{D}/splits/norman_simulation_1_0.75.pkl", "rb"))
sub = pickle.load(open(f"{D}/splits/norman_simulation_1_0.75_subgroup.pkl", "rb"))["test_subgroup"]
X = adata.X.tocsr() if sp.issparse(adata.X) else sp.csr_matrix(adata.X)
genes = adata.var.gene_name.tolist()
cond = adata.obs.condition.astype(str).values
test_conds = list(s2c["test"])
SG = {"Seen0": "combo_seen0", "Seen1": "combo_seen1", "Seen2": "combo_seen2", "Single Unseen": "unseen_single"}
cond2sg = {c: k for k, v in SG.items() for c in sub[v]}
assert set(cond2sg) == set(test_conds)

de20 = {}
p2name = dict(adata.obs[["condition", "condition_name"]].values)
gid2idx = {g: i for i, g in enumerate(adata.var.index)}
for c in test_conds:
    de20[c] = [gid2idx[g] for g in adata.uns["rank_genes_groups_cov_all"][p2name[c]][:20]]

def run(scope_name, scope_conds):
    m = np.isin(cond, list(scope_conds))
    tm = ra.pseudobulk(X[m], cond[m], genes=genes, mode="set")
    ra.assert_disjoint(tm.index, test_conds, mode="set")
    ms = ra.fit_additive_single(tm)
    mr = ra.fit_additive_regression(tm, seed=0)
    ps, oks = ra.predict_additive_single(ms, test_conds)
    pr, okr = ra.predict_additive_regression(mr, test_conds)
    app = ra.applicability_table(list(tm.index), test_conds, mode="set")
    app["original_label"] = test_conds
    app["subgroup"] = [cond2sg[c] for c in test_conds]
    app["info_scope"] = scope_name
    reg_info = {k: mr[k] for k in ("lambda", "lambda_selection", "rank", "n_params")}
    reg_info["cv_loss"] = {str(k): v for k, v in mr["cv_loss"].items()}
    reg_info["n_train_conditions"] = len(tm.index)
    per = []
    for model_name, pred, ok in (("Additive-Single", ps, oks), ("Additive-Regression", pr, okr)):
        sel = [c for c, o in zip(test_conds, ok.to_numpy()) if o]
        rows_pred, rows_truth, pc, pde, tde = [], [], [], [], []
        P = pred.to_numpy()
        for i, c in enumerate(test_conds):
            if c not in sel: continue
            idx = np.where(cond == c)[0]
            t = X[idx].toarray().astype(np.float32)
            p = np.repeat(P[i][None, :].astype(np.float32), len(idx), 0)
            rows_pred.append(p); rows_truth.append(t); pc += [c] * len(idx)
            pde.append(p[:, de20[c]]); tde.append(t[:, de20[c]])
        res = {"pert_cat": np.array(pc), "pred": np.vstack(rows_pred), "truth": np.vstack(rows_truth),
               "pred_de": np.vstack(pde), "truth_de": np.vstack(tde)}
        dr = deeper_analysis(adata, res)
        for c in sel:
            per.append({"info_scope": scope_name, "method": model_name, "condition": c, "subgroup": cond2sg[c],
                        "pearson_delta": dr[c]["pearson_delta"], "pearson_delta_de": dr[c]["pearson_delta_de"]})
    return app, pd.DataFrame(per), reg_info

apps, pers, regs = [], [], {}
for name, sets in (("train", ["train"]), ("train+val", ["train", "val"])):
    scope = set(c for s in sets for c in s2c[s])
    a, p, r = run(name, scope)
    apps.append(a); pers.append(p); regs[name] = r
app = pd.concat(apps); per = pd.concat(pers)
app.to_csv(f"{OUT}/applicability_per_condition.tsv", sep="\t", index=False)
per.to_csv(f"{OUT}/additive_per_condition.tsv", sep="\t", index=False)
json.dump(regs, open(f"{OUT}/regression_fit.json", "w"), indent=1, default=float)
summ = app.groupby(["info_scope", "subgroup"]).agg(n_test=("condition", "size"),
        n_single_applicable=("additive_single_applicable", "sum"), n_regression_estimable=("additive_regression_estimable", "sum"),
        n_with_gene_unseen=("n_genes_unseen_in_train", lambda s: int((s > 0).sum()))).reset_index()
summ["rate_single"] = summ.n_single_applicable / summ.n_test; summ["rate_regression"] = summ.n_regression_estimable / summ.n_test
summ.to_csv(f"{OUT}/applicability_summary.tsv", sep="\t", index=False)
agg = per.groupby(["info_scope", "method", "subgroup"])[["pearson_delta", "pearson_delta_de"]].agg(["mean", "count"])
agg.columns = ["_".join(c) for c in agg.columns]
agg.reset_index().to_csv(f"{OUT}/additive_subgroup_means.tsv", sep="\t", index=False)
print(summ.to_string()); print(agg.round(4).to_string()); print(json.dumps(regs, indent=1, default=float))
