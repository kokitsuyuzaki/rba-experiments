"""02 GEARS — CPU preparation (no GPU): PertData.load + simulation splits + custom GO graph.

Mirrors GEARS_misc/paper/fig2_train.py (authors' Fig. 2 script, "Tested with GEARS v 0.1.1"):
    PertData('./data', default_pert_graph=False); load('norman'); prepare_split('simulation', seed)
Run from /data/rba/processed/02_GEARS (fig2_train.py uses the relative path ./data, and GEARS make_GO()
writes ./data/go_essential_norman.csv relative to the CWD).

Steps executed with the unmodified cell-gears 0.1.1 code:
  1. PertData.load('norman') -> GO filter + cell_graphs.pkl (random control pairing; cached, shared by all seeds)
  2. prepare_split('simulation', seed) for seeds 1..5 -> ./data/norman/splits/*.pkl
  3. gears.utils.make_GO(...) with num_workers=4 instead of the default 25 (CPU limit of this project; the output
     file is identical because each worker computes an independent row set). model_initialize() later reads it.
Writes a JSON summary to --out.
"""
import argparse
import hashlib
import json
import os
import time

import numpy as np


def md5(path, chunk=1 << 22):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    a = ap.parse_args()
    import gears
    from gears import PertData
    from gears.utils import make_GO

    t0 = time.time()
    pdat = PertData("./data", default_pert_graph=False)
    n_raw = None
    pdat.load(data_name="norman")
    summ = {"gears_version": __import__("importlib.metadata").metadata.version("cell-gears"), "gears_file": gears.__file__,
            "default_pert_graph": False, "n_pert_names": int(len(pdat.pert_names)),
            "n_cells_after_go_filter": int(pdat.adata.n_obs), "n_genes": int(pdat.adata.n_vars),
            "conditions_after_filter": int(pdat.adata.obs.condition.nunique()),
            "h5ad_md5": md5(os.path.join(pdat.dataset_path, "perturb_processed.h5ad")),
            "load_seconds": round(time.time() - t0, 1), "splits": {}}
    import scanpy as sc
    raw = sc.read_h5ad(os.path.join(pdat.dataset_path, "perturb_processed.h5ad"), backed="r")
    summ["n_cells_raw"] = int(raw.n_obs)
    summ["conditions_removed_by_go_filter"] = sorted(set(raw.obs.condition.unique()) - set(pdat.adata.obs.condition.unique()))
    for s in [int(x) for x in a.seeds.split(",")]:
        pdat.prepare_split(split="simulation", seed=s)
        sub = {k: len(v) for k, v in pdat.subgroup["test_subgroup"].items()}
        sets = {k: len(v) for k, v in pdat.set2conditions.items()}
        f = os.path.join(pdat.dataset_path, "splits", f"norman_simulation_{s}_0.75.pkl")
        summ["splits"][s] = {"set_sizes_conditions": sets, "test_subgroup_sizes": sub,
                             "split_pkl": f, "split_pkl_md5": md5(f),
                             "subgroup_pkl_md5": md5(f[:-4] + "_subgroup.pkl")}
    t1 = time.time()
    pert_list = pdat.pert_names.tolist()
    go = make_GO(pdat.data_path, pert_list, pdat.dataset_name, num_workers=4, save=True)
    summ["go_graph_edges"] = int(len(go))
    summ["go_graph_seconds"] = round(time.time() - t1, 1)
    summ["go_graph_file"] = os.path.abspath("./data/go_essential_" + pdat.dataset_name + ".csv")
    with open(a.out, "w") as fh:
        json.dump(summ, fh, indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
