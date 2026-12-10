"""02 GEARS — Additive-Single / Additive-Regression on the GEARS Norman simulation splits (CPU, env rba-gears).

* Expression space: GEARS perturb_processed.h5ad (log-normalised, 5,045 genes), GO-filtered exactly as
  PertData.load (= the conditions present in the split pkl).
* Training information: main = split 'train' conditions only; sensitivity = 'train'+'val'.
  Condition means from all cells of each training condition; mode="set" (GEARS sums perturbation embeddings, i.e.
  order-invariant), so 'A+ctrl' and 'ctrl+A' cells are pooled as the single perturbation of A for fitting.
  Test expression is used only through gears_eval (evaluation genes / truth means).
* Evaluation: scripts/papers/02_GEARS/gears_eval.py (GEARS 0.1.1 metric definitions on condition means).
Outputs (per seed): results/02_GEARS/additive/seed{s}_{scope}_metrics.tsv, ..._applicability.tsv, lambda.json
"""
import argparse
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))  # scripts/
import rba_additive as ra  # noqa: E402
import gears_eval as ge  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="/data/rba/processed/02_GEARS/data/norman")
    ap.add_argument("--out", default=str(HERE.parents[2] / "results/02_GEARS/additive"))
    ap.add_argument("--seeds", default="1,2,3,4,5")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    adata = sc.read_h5ad(os.path.join(a.data, "perturb_processed.h5ad"))
    lam_log = {}
    for s in [int(x) for x in a.seeds.split(",")]:
        split = pickle.load(open(os.path.join(a.data, "splits", f"norman_simulation_{s}_0.75.pkl"), "rb"))
        subg = pickle.load(open(os.path.join(a.data, "splits", f"norman_simulation_{s}_0.75_subgroup.pkl"), "rb"))
        sub = {p: k for k, v in subg["test_subgroup"].items() for p in v}
        keep_conds = set(split["train"]) | set(split["val"]) | set(split["test"])
        ad = adata[adata.obs.condition.isin(keep_conds)]  # == GEARS GO filter (277 conditions)
        assert ad.n_obs == 89357, ad.n_obs
        ctx = ge.eval_context(ad)
        genes = ad.var["gene_name"].values
        test = list(split["test"])
        truth = ge.truth_means(ad, test)
        cond = ad.obs.condition.to_numpy()
        for scope, sets in [("train", ["train"]), ("trainval", ["train", "val"])]:
            tr_conds = [c for st in sets for c in split[st]]
            m = np.isin(cond, tr_conds)
            means = ra.pseudobulk(ad.X[m], cond[m], genes=genes, mode="set")
            ra.assert_disjoint(means.index, [ra.canonical_condition(c) for c in test])
            ms = ra.fit_additive_single(means)
            mr = ra.fit_additive_regression(means)
            lam_log[f"seed{s}_{scope}"] = {"lambda": mr["lambda"], "selection": mr["lambda_selection"],
                                           "cv_loss": mr["cv_loss"], "cv_skipped": mr["cv_skipped_not_estimable"],
                                           "rank": mr["rank"], "n_params": mr["n_params"],
                                           "n_train_conditions_canonical": len(means)}
            app = ra.applicability_table(list(means.index), test)
            app["subgroup"] = [sub.get(c, "") for c in test]
            app["gears_condition"] = test
            app.to_csv(os.path.join(a.out, f"seed{s}_{scope}_applicability.tsv"), sep="\t", index=False)
            rows = []
            for name, (pred, ok) in [("Additive-Single", ra.predict_additive_single(ms, test)),
                                     ("Additive-Regression", ra.predict_additive_regression(mr, test))]:
                pred.index = test  # back to GEARS labels (same order)
                ev = ge.evaluate_means(pred, truth, ctx, sub)
                ev.insert(0, "method", name)
                rows.append(ev)
            out = pd.concat(rows)
            out.insert(1, "seed", s)
            out.insert(2, "scope", scope)
            out.to_csv(os.path.join(a.out, f"seed{s}_{scope}_metrics.tsv"), sep="\t", index=False)
            print(s, scope, out.groupby(["method", "subgroup"]).mse_top20_de_non_dropout.agg(["size", "mean"]).to_string())
    with open(os.path.join(a.out, "lambda.json"), "w") as fh:
        json.dump(lam_log, fh, indent=1, default=str)


if __name__ == "__main__":
    main()
