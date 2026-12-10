"""11 TxPert: run the official General baseline (gspp MeanBaseline) and Experimental reproducibility
(gspp ExperimentalAccuracy) on a TxPert-format Norman cache, and evaluate Additive-Single / Additive-Regression
with the SAME official metric code (gspp.metrics.compute_metrics, Pearson delta vs batch-matched control).
CPU only (CUDA hidden). Env rba-txpert.
Official-code deviations (minimal; see diff note in docs/audits/11_TxPert.md):
 * main.py's mode=baseline never evaluates (only prepare_baseline); we add trainer.test() exactly as for mode=inference.
 * gspp.constants.CACHE_DIR is redirected to /data (the repo stays read-only); Zenodo auto-download skipped (unused).
Usage: python -I run_eval.py --cache DIR --task norman_gem_s1 --out DIR [--exp_seeds 1,2,3,4,5]
"""
import os, sys, argparse, json, random, time
os.environ["CUDA_VISIBLE_DEVICES"] = ""
for v in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"]: os.environ[v] = "4"
REPO = "/data/rba/raw/txpert_repo/TxPert"
sys.path.insert(0, REPO); sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
from pathlib import Path
import numpy as np, pandas as pd, torch
torch.set_num_threads(4)
import gspp.constants as cs

ap = argparse.ArgumentParser()
ap.add_argument("--cache", required=True); ap.add_argument("--task", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--exp_seeds", default="1,2,3,4,5"); ap.add_argument("--skip_trainer_test", action="store_true")
a = ap.parse_args()
cs.CACHE_DIR = Path(a.cache)
from lightning import Trainer
from gspp.data.datamodule import PertDataModule
from gspp.predictor import PertPredictor
from gspp.models.baselines import ExperimentalAccuracy
from gspp.metrics import compute_metrics
import gspp.metrics as gm
from gspp.utils import set_seed
import rba_additive as ra

out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
t0 = time.time(); set_seed(1)  # config-baseline.yaml seed: 1
dm = PertDataModule(batch_size=64, match_cntr=True, avg_cntr=True, embed_cntr=True, obsm_key="raw",
                    task_type=a.task, mode="baseline", train_cell_types="K562", test_cell_type="K562")
dm.prepare_data(); dm.setup("fit")
info = {"task": a.task, "n_train_cells": int(dm.train_data.pert_data.shape[0]), "n_test_cells": int(dm.test_data.pert_data.shape[0]),
        "n_genes": int(dm.output_dim)}

# ---- official General baseline ------------------------------------------------------------------
model = PertPredictor(input_dim=dm.input_dim, output_dim=dm.output_dim, model_args={"model_type": "mean_baseline"},
                      adata_output_dim=dm.adata_output_dim, device="cpu", match_cntr_for_eval=True)
model.model.prepare_baseline(**model.model.parse_inputs(dm))
if not a.skip_trainer_test:
    tr = Trainer(accelerator="cpu", logger=False, enable_checkpointing=False, enable_progress_bar=False)
    tr.test(model, dm)
    info["official_trainer_test_metrics"] = {k: float(v) for k, v in tr.callback_metrics.items()}
    gm.CELL_TYPE_MEAN_CONTROL.clear(); gm.PERT_MEANS.clear()
test_ds = dm.test_data
res_G = model.model.apply_baseline(test_ds)
met_G, pert_G = compute_metrics(res_G, dm.adata, cs.EXTENDED, match_cntr=True)
info["general_direct"] = {k: float(v) for k, v in met_G.items()}

# how the General baseline built each test double (local single deltas vs global fallback)
id2pert = dm.id2pert
local = {tuple(k) for k in model.model.delta_dict["K562"].keys()}
def gen_mode(pc):
    genes = [g for g in pc.split("+") if g != "ctrl"]
    n_local = sum((dm.pert2id[g],) in local for g in genes)
    return f"{n_local}/{len(genes)}_local"

# ---- Experimental reproducibility (split-half, several seeds) ------------------------------------
exp = {}
for s in [int(x) for x in a.exp_seeds.split(",") if x]:
    random.seed(s); np.random.seed(s)
    ea = ExperimentalAccuracy(test_seen=0.5)
    ea.prepare_baseline(**ea.parse_inputs(dm))
    r = ea.apply_baseline(test_ds)
    m, p = compute_metrics(r, dm.adata, cs.EXTENDED, match_cntr=True)
    exp[s] = {k: v["pearson_delta"] for k, v in p.items()}
    info.setdefault("exp_repro_overall", {})[s] = float(m["pearson_delta"])

# ---- additive models, plugged into the same evaluation -------------------------------------------
cond_all = dm.adata.obs[cs.CONDITION].astype(str)
X_all = dm.adata.X
cg = dm.condition_group
batches_test = test_ds.treatment_cell_batches.astype(str).values
ctrl_by_batch = {b: test_ds.control_data[idx, :].mean(0).cpu().numpy()
                 for b, idx in test_ds.control_ct_batch_indices["K562"].items()}
base = np.stack([ctrl_by_batch[b] if b in ctrl_by_batch else ctrl_by_batch[str(b)] for b in test_ds.treatment_cell_batches.values])
pert_cat = res_G["pert_cat"]
test_keys = sorted(set(pert_cat))
add_res, add_info = {}, {}
for scope_name, scope in [("train", list(cg["train"])), ("trainval", list(cg["train"]) + list(cg["val"]))]:
    m = cond_all.isin(scope).values
    means = ra.pseudobulk(X_all[m], cond_all.values[m], genes=list(dm.adata.var_names), mode="set")
    ra.assert_disjoint(means.index, [ra.canonical_condition(c) for c in cg["test"]], allow_control=False)
    ctrl = means.loc[[()]].iloc[0].to_numpy()
    as_model = ra.fit_additive_single(means)
    ar_model = ra.fit_additive_regression(means)
    pS, okS = ra.predict_additive_single(as_model, test_keys)
    pR, okR = ra.predict_additive_regression(ar_model, test_keys)
    add_info[scope_name] = {"lambda": ar_model["lambda"], "lambda_selection": ar_model["lambda_selection"],
                            "cv_loss": {str(k): v for k, v in ar_model["cv_loss"].items()},
                            "rank": ar_model["rank"], "n_params": ar_model["n_params"], "n_train_conditions": len(means),
                            "ctrl_source": as_model["ctrl_source"]}
    for name, P, ok in [("AS", pS, okS), ("AR", pR, okR)]:
        shift = {k: (P.iloc[i].to_numpy() - ctrl) for i, k in enumerate(test_keys) if bool(ok.iloc[i])}
        sel = np.array([pc in shift for pc in pert_cat])
        if sel.sum() == 0:
            add_res[f"{name}_{scope_name}"] = {}; continue
        pred = base[sel] + np.stack([shift[pc] for pc in pert_cat[sel]])
        r = {"pert_cat": pert_cat[sel], "dose_cat": res_G["dose_cat"][sel], "cell_type": res_G["cell_type"][sel],
             "pred": pred.astype(np.float32), "truth": res_G["truth"][sel], "experimental_batch": res_G["experimental_batch"][sel]}
        mm, pp = compute_metrics(r, dm.adata, cs.EXTENDED, match_cntr=True)
        add_res[f"{name}_{scope_name}"] = {k: v["pearson_delta"] for k, v in pp.items()}
info["additive"] = add_info

# ---- per-condition table --------------------------------------------------------------------------
sub = {c: k for k, v in dm.subgroup["test_subgroup"].items() for c in v}
trs = [ra.canonical_condition(c) for c in cg["train"]]; trv = trs + [ra.canonical_condition(c) for c in cg["val"]]
appT = ra.applicability_table(trs, test_keys).set_index(pd.Index(test_keys))
appV = ra.applicability_table(trv, test_keys).set_index(pd.Index(test_keys))
n_cells = pd.Series(pert_cat).value_counts()
rows = []
for k in test_keys:
    row = {"condition": k, "subgroup_gears": sub.get(k, "NA"), "n_genes": len([g for g in k.split("+") if g != "ctrl"]),
           "n_cells": int(n_cells[k]), "general_mode": gen_mode(k),
           "AS_applicable_train": bool(appT.loc[k, "additive_single_applicable"]), "AR_estimable_train": bool(appT.loc[k, "additive_regression_estimable"]),
           "AS_applicable_trainval": bool(appV.loc[k, "additive_single_applicable"]), "AR_estimable_trainval": bool(appV.loc[k, "additive_regression_estimable"]),
           "General": pert_G[k]["pearson_delta"], "fast_retrieval_General": pert_G[k].get("fast_retrieval", np.nan)}
    for nm, d in add_res.items(): row[nm] = d.get(k, np.nan)
    row["ExpRepro_mean"] = float(np.mean([exp[s][k] for s in exp])) if exp else np.nan
    rows.append(row)
tab = pd.DataFrame(rows)
tab.to_csv(out / "per_condition.tsv", sep="\t", index=False)
info["seconds"] = time.time() - t0
(out / "run_info.json").write_text(json.dumps(info, indent=1, default=str))
print(json.dumps(info, indent=1, default=str)[:3000])
