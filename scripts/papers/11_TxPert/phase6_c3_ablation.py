"""Phase 6 C3 (11 TxPert) — Additive-Baseline *definition* ablation on the real Norman cache.

Pre-registration: docs/phase6/ablation_c3_txpert.md §0. This ablates the ORIGINAL PAPER'S
"Additive Baseline" (gspp MeanBaseline), NOT the TxPert model (whose training loop is unpublished).

Variants (only the handling of a single perturbation that is absent from the training data differs):
  V1 'global' : official code, unmodified  (gspp/models/baselines.py L301-304)
  V3 'zero'   : global_delta[ct]['single'] vector replaced by zeros after prepare_baseline
                (sample count preserved); official apply_baseline otherwise untouched
  V2 'exclude': not a prediction change -- V1 re-aggregated over conditions with no substitution.
                Verified here by recomputing the official metric on the filtered results dict and
                checking the per-condition values are identical to the full-set computation.

Metric: official gspp.metrics.metrics_calculation(..., ['pearson_delta'], match_cntr=True), i.e. the
same code path compute_metrics() uses, with the metric list narrowed to pearson_delta for speed.

CPU only (CUDA hidden). Usage:
  python -I phase6_c3_ablation.py --cache DIR --task norman_gem_s1 --out DIR
"""
import os, sys, argparse, json, time

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for v in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"]:
    os.environ.setdefault(v, "1")
REPO = "/data/rba/raw/txpert_repo/TxPert"
sys.path.insert(0, REPO)
from pathlib import Path
import numpy as np
import pandas as pd
import torch

torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "1")))
import gspp.constants as cs

ap = argparse.ArgumentParser()
ap.add_argument("--cache", required=True)
ap.add_argument("--task", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
cs.CACHE_DIR = Path(a.cache)

from gspp.data.datamodule import PertDataModule
from gspp.models.baselines import MeanBaseline
from gspp.metrics import metrics_calculation
from gspp.utils import set_seed

out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
t0 = time.time()
set_seed(1)  # config-baseline.yaml seed: 1

dm = PertDataModule(batch_size=64, match_cntr=True, avg_cntr=True, embed_cntr=True, obsm_key="raw",
                    task_type=a.task, mode="baseline", train_cell_types="K562", test_cell_type="K562")
dm.prepare_data()
dm.setup("fit")
CT = "K562"
info = {"task": a.task, "n_test_cells": int(dm.test_data.pert_data.shape[0]), "n_genes": int(dm.output_dim)}

mb = MeanBaseline()
mb.prepare_baseline(**mb.parse_inputs(dm))
local = set(mb.delta_dict[CT].keys())
gd_vec, gd_n = mb.global_delta[CT]["single"]
info["global_single_delta"] = {"n_train_single_cells": int(gd_n), "l2_norm": float(gd_vec.norm()),
                               "mean_abs": float(gd_vec.abs().mean())}
info["n_local_single_deltas"] = sum(1 for k in local if len(k) == 1)
info["n_local_double_deltas"] = sum(1 for k in local if len(k) == 2)


def gene_status(pert_cond: str):
    """Per-condition breakdown of which constituent singles have a local (train-observed) delta."""
    genes = [g for g in pert_cond.split("+") if g != "ctrl"]
    loc, sub = [], []
    for g in genes:
        (loc if (dm.pert2id[g],) in local else sub).append(g)
    return genes, loc, sub


def per_cond(res, tag):
    _, mp = metrics_calculation(res, ["pearson_delta"], dm.adata, True)
    return {k: float(v["pearson_delta"]) for k, v in mp.items()}


# ---- V1: official, unmodified ---------------------------------------------------------------
res1 = mb.apply_baseline(dm.test_data)
pc1 = per_cond(res1, "V1")

# ---- V3: global single-delta fallback zeroed ---------------------------------------------------
mb.global_delta[CT]["single"] = (torch.zeros_like(gd_vec), gd_n)
res3 = mb.apply_baseline(dm.test_data)
pc3 = per_cond(res3, "V3")
mb.global_delta[CT]["single"] = (gd_vec, gd_n)  # restore

# ---- V2 check: per-condition values are independent of the condition set ------------------------
pert_cat = res1["pert_cat"]
keys = sorted(set(pert_cat))
nosub = [k for k in keys if not gene_status(k)[2]]
chk = {}
if nosub:
    sel = np.isin(pert_cat, nosub)
    sub_res = {k: (v[sel] if isinstance(v, np.ndarray) and v.shape[0] == len(pert_cat) else v)
               for k, v in res1.items()}
    pc1_sub = per_cond(sub_res, "V1_subset")
    chk = {"n_conditions_checked": len(nosub),
           "max_abs_diff_vs_full_set": float(max(abs(pc1_sub[k] - pc1[k]) for k in nosub))}
info["v2_reaggregation_check"] = chk

# ---- per-condition table -----------------------------------------------------------------------
sub_map = {c: k for k, v in dm.subgroup["test_subgroup"].items() for c in v}
n_cells = pd.Series(pert_cat).value_counts()
cg = dm.condition_group
train_conds = set(map(str, cg["train"]))
val_conds = set(map(str, cg["val"]))
# which substituted genes appear as a single in val (i.e. moved out of train by the GEARS 2nd stage)
val_singles = {c.split("+")[0] for c in val_conds if c.endswith("+ctrl")} | \
              {c.split("+")[1] for c in val_conds if c.startswith("ctrl+")}
train_singles = {c.split("+")[0] for c in train_conds if c.endswith("+ctrl")} | \
                {c.split("+")[1] for c in train_conds if c.startswith("ctrl+")}

rows = []
for k in keys:
    genes, loc, sub = gene_status(k)
    rows.append({
        "condition": k,
        "subgroup_gears": sub_map.get(k, "NA"),
        "n_genes": len(genes),
        "n_cells": int(n_cells[k]),
        "n_local_singles": len(loc),
        "n_substituted_singles": len(sub),
        "substituted_genes": ",".join(sub),
        "substituted_in_val_as_single": ",".join(g for g in sub if g in val_singles),
        "substituted_absent_everywhere": ",".join(g for g in sub if g not in val_singles and g not in train_singles),
        "general_mode": f"{len(loc)}/{len(genes)}_local",
        "V1_global": pc1[k],
        "V3_zero": pc3[k],
    })
tab = pd.DataFrame(rows).sort_values(["subgroup_gears", "condition"])
tab.to_csv(out / "per_condition_variants.tsv", sep="\t", index=False)

info["n_test_conditions"] = len(keys)
info["n_conditions_with_substitution"] = int((tab.n_substituted_singles > 0).sum())
info["seconds"] = time.time() - t0
(out / "run_info.json").write_text(json.dumps(info, indent=1, default=str))
print(json.dumps(info, indent=1, default=str))
