"""Phase 4A follow-up (01 CPA): identify OOD conditions whose true mean on the 20 DEGs is exactly 0 in every cell,
then recompute Fig 5D summaries and the Claim Audit on the 120-condition subset (all methods on the same subset).
Writes NEW files only: results/01_CPA/degenerate_de_check.tsv, degenerate_excluded_{box_stats,claims,repro}.tsv"""
import sys; sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts/papers/01_CPA")
import numpy as np, pandas as pd, scanpy as sc
import analysis as an
R = "/home/ubuntu/rba-experiments/results/01_CPA/"
adata = sc.read("/data/rba/processed/01_CPA/Norman2019_prep_new.h5ad")
X = adata.X.tocsr(); cond = adata.obs.condition.astype(str).values; var = adata.var_names
degs = adata.uns["rank_genes_groups_cov"]; ctrl = cond == "ctrl"
rows = []
for s in range(2, 15):
    ood = adata.obs[f"split{s}"].values == "ood"
    for c in pd.unique(cond[ood]):
        idx = np.where(var.isin(np.array(degs[f"A549_{c}_1+1"])))[0]
        m = ood & (cond == c); sub = X[m][:, idx]
        rows.append(dict(split=s, condition=c, n_cells=int(m.sum()), n_deg=len(idx),
                         true_mean_on_de=float(sub.mean()), n_nonzero_entries_on_de=int(sub.nnz),
                         n_de_genes_with_true_mean_0=int((np.asarray(sub.mean(0)).ravel() == 0).sum()),
                         ctrl_mean_on_de=float(X[ctrl][:, idx].mean()),
                         degenerate_all_de_true_zero=bool(sub.nnz == 0)))
T = pd.DataFrame(rows); T.to_csv(R + "degenerate_de_check.tsv", sep="\t", index=False)
bad = set(T.loc[T.degenerate_all_de_true_zero, "condition"])
print("degenerate:", len(bad), sorted(bad))
D = an.load_long("/data/rba/runs/01_CPA/eval/baselines.tsv", "/data/rba/runs/01_CPA/eval/cpa_eval.tsv")
# per-condition R2 of degenerate rows (for the record)
print(D[D.condition.isin(bad) & D.model.isin(["cpa","linear_code","random","additive_single_train","additive_regression_train"])]
      .pivot_table(index="condition", columns="model", values="R2_mean_DE").round(3).to_string())
ORDER = ["cpa", "linear_code", "random", "additive_single_train", "additive_regression_train",
         "additive_single_train_test", "additive_regression_train_test"]
box, cl = [], []
for label, Dx in [("all_131", D), ("excl_degenerate_120", D[~D.condition.isin(bad)])]:
    for met in ["R2_mean", "R2_mean_DE"]:
        for m in ORDER:
            box.append(dict(set=label, metric=met, method=m, **an.box_stats(Dx.loc[Dx.model == m, met])))
        for agg in ["median", "mean"]:
            comp = {b: an.paired_split_ci(Dx, "cpa", b, met, agg) for b in ["linear_code", "random"]}
            Bs = max(comp, key=lambda b: comp[b]["M_D"])
            for Dm in ORDER[1:]:
                r = an.paired_split_ci(Dx, "cpa", Dm, met, agg)
                r.update(set=label, B_star=Bs, M_Bstar=comp[Bs]["M_D"],
                         verdict=an.verdict(r, comp[Bs]["M_D"]) if Dm.startswith("additive") else "(reference)")
                cl.append(r)
B = pd.DataFrame(box); C = pd.DataFrame(cl)
B.to_csv(R + "degenerate_excluded_box_stats.tsv", sep="\t", index=False)
C.to_csv(R + "degenerate_excluded_claims.tsv", sep="\t", index=False)
rep = pd.read_csv(R + "reported_values_fig5d_read.tsv", sep="\t"); MAP = {"CPA": "cpa", "linear": "linear_code", "random": "random"}
rr = []
for _, r in rep.iterrows():
    for label in ["all_131", "excl_degenerate_120"]:
        v = B[(B.set == label) & (B.metric == r.metric) & (B.method == MAP[r.method])][r.stat].iloc[0]
        rr.append(dict(set=label, metric=r.metric, method=r.method, stat=r.stat, reported=r.reported_value, reproduced=v,
                       abs_diff=v - r.reported_value, rel_diff=(v - r.reported_value) / abs(r.reported_value)))
P = pd.DataFrame(rr); P["within_5pct"] = P.rel_diff.abs() <= .05
P.to_csv(R + "degenerate_excluded_repro.tsv", sep="\t", index=False)
pd.set_option("display.width", 250)
print(B[B.metric == "R2_mean_DE"][["set", "method", "n", "Q1", "median", "Q3", "mean"]].round(4).to_string(index=False))
print(C[C.D.str.startswith("additive") | C.D.isin(["linear_code", "random"])][["set", "metric", "agg", "D", "M_A", "M_D", "delta", "ci_low", "ci_high", "B_star", "M_Bstar", "verdict"]].round(4).to_string(index=False))
print(P[P.method == "CPA"].round(4).to_string(index=False))
