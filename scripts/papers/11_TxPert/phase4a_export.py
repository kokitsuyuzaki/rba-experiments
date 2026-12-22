"""Phase 4A (Metric Audit) export for 11 TxPert.

Writes results/phase4/metric_audit/preds/11_TxPert.npz (+ .json) in the ORIGINAL expression space
(GEARS-preprocessed Norman, 5,045 genes, log-normalised; TxPert cache built in Phase 2).

TxPert itself is NOT reproducible (no training loop published, proprietary PxMap/TxMap KG), so there is
NO pred__TxPert key. Exported: the official General baseline (the paper's "Additive Baseline") and the two
RBA additive models, reconstructed exactly as in Phase 3 (scripts/papers/11_TxPert/run_eval.py).

Env: /data/conda/envs/rba-txpert/bin/python -I   CPU only (CUDA hidden).
Usage: python -I phase4a_export.py --cache DIR --task norman_gem_s1
"""
import argparse
import json
import os
import sys

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"]:
    os.environ[_v] = "4"
REPO_CODE = "/data/rba/raw/txpert_repo/TxPert"
sys.path.insert(0, REPO_CODE)
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402

torch.set_num_threads(4)
import gspp.constants as cs  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--cache", default="/data/rba/processed/11_TxPert/txpert_cache")
ap.add_argument("--task", default="norman_gem_s1")
a = ap.parse_args()
cs.CACHE_DIR = Path(a.cache)

from gspp.data.datamodule import PertDataModule  # noqa: E402
from gspp.predictor import PertPredictor  # noqa: E402
from gspp.utils import set_seed  # noqa: E402
import rba_additive as ra  # noqa: E402

REPO = Path("/home/ubuntu/rba-experiments")
OUT = REPO / "results/phase4/metric_audit/preds"
OUT.mkdir(parents=True, exist_ok=True)

set_seed(1)  # config-baseline.yaml seed: 1
dm = PertDataModule(batch_size=64, match_cntr=True, avg_cntr=True, embed_cntr=True, obsm_key="raw",
                    task_type=a.task, mode="baseline", train_cell_types="K562", test_cell_type="K562")
dm.prepare_data()
dm.setup("fit")

model = PertPredictor(input_dim=dm.input_dim, output_dim=dm.output_dim,
                      model_args={"model_type": "mean_baseline"}, adata_output_dim=dm.adata_output_dim,
                      device="cpu", match_cntr_for_eval=True)
model.model.prepare_baseline(**model.model.parse_inputs(dm))
test_ds = dm.test_data
res_G = model.model.apply_baseline(test_ds)
pert_cat = np.asarray(res_G["pert_cat"])

# batch-matched control of every test cell (exactly what gspp.metrics uses with match_cntr=True)
ctrl_by_batch = {b: test_ds.control_data[idx, :].mean(0).cpu().numpy()
                 for b, idx in test_ds.control_ct_batch_indices["K562"].items()}
base = np.stack([ctrl_by_batch[b] if b in ctrl_by_batch else ctrl_by_batch[str(b)]
                 for b in test_ds.treatment_cell_batches.values]).astype(np.float64)

cg = dm.condition_group
test_keys = sorted(set(pert_cat))
C = len(test_keys)
genes = np.array(dm.adata.var_names, dtype=object)
G = len(genes)

# how the General baseline built each test condition (local single deltas vs global fallback)
local = {tuple(k) for k in model.model.delta_dict["K562"].keys()}


def gen_mode(pcd):
    gl = [g for g in pcd.split("+") if g != "ctrl"]
    return f"{sum((dm.pert2id[g],) in local for g in gl)}/{len(gl)}_local"


# ---- condition pseudobulks -----------------------------------------------------------------
def agg(M):
    out = np.zeros((C, G))
    for i, k in enumerate(test_keys):
        out[i] = M[pert_cat == k].mean(0)
    return out


y_true = agg(np.asarray(res_G["truth"], dtype=np.float64))
ctrl_matched = agg(base)
pred_general = agg(np.asarray(res_G["pred"], dtype=np.float64))
n_cells = np.array([(pert_cat == k).sum() for k in test_keys], dtype=np.int64)

# ---- additive models, same construction as Phase 3 -------------------------------------------
cond_all = dm.adata.obs[cs.CONDITION].astype(str)
X_all = dm.adata.X
ctrl_global = np.asarray(X_all[(cond_all == cs.CONTROL_LABEL).values].mean(0), dtype=np.float64).ravel()

m = cond_all.isin(list(cg["train"])).values
tm = ra.pseudobulk(X_all[m], cond_all.values[m], genes=list(genes), mode="set")
ra.assert_disjoint(tm.index, [ra.canonical_condition(c) for c in cg["test"]], allow_control=False)
ctrl_train = tm.loc[[()]].iloc[0].to_numpy(dtype=np.float64)
ms = ra.fit_additive_single(tm)
mr = ra.fit_additive_regression(tm)
P_s, ok_s = ra.predict_additive_single(ms, test_keys)
P_r, ok_r = ra.predict_additive_regression(mr, test_keys)

pred = {"General": pred_general}
for nm, P in (("AdditiveSingle", P_s), ("AdditiveRegression", P_r)):
    pred[nm] = ctrl_matched + (P.to_numpy(dtype=np.float64) - ctrl_train)

# ---- check vs Phase 3 per-condition Pearson delta (official metric) --------------------------
seed = a.task.split("_s")[-1]
ph3 = pd.read_csv(REPO / f"results/11_TxPert/eval/{a.task}/per_condition.tsv", sep="\t").set_index("condition")
checks = {}
for nm, col in (("General", "General"), ("AdditiveSingle", "AS_train"), ("AdditiveRegression", "AR_train")):
    d = []
    for i, k in enumerate(test_keys):
        if k not in ph3.index or not np.isfinite(pred[nm][i]).all() or not np.isfinite(ph3.loc[k, col]):
            continue
        v = float(np.corrcoef(pred[nm][i] - ctrl_matched[i], y_true[i] - ctrl_matched[i])[0, 1])
        d.append(abs(v - float(ph3.loc[k, col])))
    checks[nm] = {"n_compared": len(d), "max_abs_diff_pearson_delta": max(d) if d else None}
print(json.dumps(checks, indent=1))

sub = {c: k for k, v in dm.subgroup["test_subgroup"].items() for c in v}
np.savez_compressed(
    OUT / "11_TxPert.npz",
    genes=genes.astype(str),
    conditions=np.array(test_keys, dtype=str),
    subgroup=np.array([sub.get(k, "n/a") for k in test_keys], dtype=str),
    y_true=y_true.astype(np.float32),
    ctrl_train=ctrl_train.astype(np.float32),
    ctrl_eval=ctrl_global.astype(np.float32),
    ctrl_eval_matched=ctrl_matched.astype(np.float32),
    pred__General=pred["General"].astype(np.float32),
    pred__AdditiveSingle=pred["AdditiveSingle"].astype(np.float32),
    pred__AdditiveRegression=pred["AdditiveRegression"].astype(np.float32),
    applicable_single=ok_s.to_numpy().astype(bool),
    applicable_regression=ok_r.to_numpy().astype(bool),
    n_cells=n_cells,
    general_mode=np.array([gen_mode(k) for k in test_keys], dtype=str),
    train_means=tm.to_numpy().astype(np.float32),
    train_conditions=np.array(["+".join(k) if k else "ctrl" for k in tm.index], dtype=str),
)

meta = {
    "paper_id": "11", "method": "TxPert",
    "dataset": "Norman2019 (GEARS Dataverse 6154020, md5 0b7f5cd2..., 5,045 genes; TxPert-format cache built by "
               "scripts/papers/11_TxPert/build_cache.py - the authors' Norman cache is not public). "
               "277 conditions / 89,357 cells after the GO filter.",
    "expression_space": "GEARS log-normalised X, used as given (TxPert obsm_key='raw')",
    "split": f"cell-gears 0.1.2 simulation split, seed {seed}; batch = 10x GEM group (barcode suffix)",
    "seed_used": seed,
    "n_test_conditions": C,
    "primary_metric": "Pearson delta over all 5,045 genes vs batch-matched control (Fig. 3B / Fig. 11)",
    "primary_metric_direction": "higher_is_better",
    "proposed_method_prediction": "NOT AVAILABLE - TxPert is 実行不能: the public repo has no training loop and "
                                  "the paper's best double-perturbation model uses Recursion's proprietary "
                                  "PxMap/TxMap graphs. No pred__TxPert key. scLAMBDA / GEARS bars of Fig. 11 were "
                                  "also not run (reported values only).",
    "pred_sources": {
        "General": "official gspp MeanBaseline (gspp/models/baselines.py L282-329) = the paper's 'Additive "
                   "Baseline'; for a test double whose constituent single is not in train it substitutes the "
                   "GLOBAL mean delta (see general_mode: 'k/n_local')",
        "AdditiveSingle": "recomputed with scripts/rba_additive.py (mode=set, train scope) as in Phase 3: "
                          "batch-matched control mean + (additive pseudobulk - ctrl_train)",
        "AdditiveRegression": "same; lambda from train-internal CV = 0.1, rank 69/69",
    },
    "extra_keys": {
        "ctrl_eval_matched": "(C,G) per-condition mean of the per-cell batch-matched control that "
                             "gspp.metrics uses when match_cntr=True. Needed to reproduce Pearson delta exactly; "
                             "ctrl_eval (G,) is the single global control mean (match_cntr=False path).",
        "general_mode": "(C,) how many constituent singles the General baseline had locally, e.g. '2/2_local' "
                        "(pure additive) vs '1/2_local' (one global-delta substitution).",
    },
    "de20_idx": "not exported - the paper's double-perturbation metric uses ALL genes, no DE subset "
                "(gspp registers pearson_delta_de* breakdowns but they are not in the EXTENDED list used here).",
    "additive_recompute_check": checks,
    "additive_recompute_check_note": "Pearson delta recomputed from the exported pseudobulks vs "
                                     "results/11_TxPert/eval/<task>/per_condition.tsv (official "
                                     "gspp.metrics.compute_metrics, match_cntr=True).",
    "deviations": [
        "Experimental reproducibility (split-half) is NOT exported: it is a reference ceiling computed from test "
        "cells, not a prediction method.",
        "Norman batch definition is unstated by the paper; GEM group used (main), single batch as sensitivity "
        "(differences <=0.007 in Phase 3).",
    ],
    "unconfirmed": [
        "GEARS split version and seed used by the paper (seed 1 inferred from the General baseline matching "
        "Fig. 11 to <=0.007).",
        "Norman normalisation used by the authors; the origin of their '94 single / 110 double' counts.",
        "Whether Fig. 3B and Fig. 11 'Both' come from different runs (values differ in the figures).",
    ],
}
json.dump(meta, open(OUT / "11_TxPert.json", "w"), indent=1)
print("written", (OUT / "11_TxPert.npz").stat().st_size)
