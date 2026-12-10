"""RBA 15 scGenePT: create the cell-gears 0.0.2 Norman pyg cache + simulation split (seed 1) exactly as the first
train.py run would (set_seed(42) -> PertData("data/").load("norman") -> prepare_split("simulation", seed=1)),
then export the split and compare the test/val subgroups with the pickle shipped in the repo
(tutorials/norman_pert_data_subgroups.pkl, loaded with a restricted unpickler: builtins containers only).
CPU only. cwd = /data/rba/processed/15_scGenePT
"""
import hashlib, json, pickle, sys, os
REPO = "/data/rba/raw/scgenept_repo/repo"
sys.path.insert(0, REPO)
import numpy as np, pandas as pd
import train as T
import gears

OUT = "/home/ubuntu/rba-experiments/results/15_scGenePT/split"
os.makedirs(OUT, exist_ok=True)


class SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        # only numpy string scalars occur in the shipped pickle (checked with pickletools)
        if (module, name) in {("numpy.core.multiarray", "scalar"), ("numpy", "dtype")}:
            return getattr(__import__(module, fromlist=[name]), name)
        raise pickle.UnpicklingError(f"blocked global {module}.{name}")


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


if __name__ == "__main__":
    T.set_seed(42)
    pd_ = T.load_dataloader("norman", 64, 64, split="simulation")
    s2c, sub = pd_.set2conditions, pd_.subgroup
    rows = [{"set": k, "condition": c} for k, v in s2c.items() for c in v]
    pd.DataFrame(rows).to_csv(f"{OUT}/set2conditions.tsv", sep="\t", index=False)
    srows = [{"group": g, "subgroup": k, "condition": c} for g, d in sub.items() for k, v in d.items() for c in v]
    pd.DataFrame(srows).to_csv(f"{OUT}/subgroups.tsv", sep="\t", index=False)
    with open(f"{REPO}/tutorials/norman_pert_data_subgroups.pkl", "rb") as f:
        shipped = SafeUnpickler(f).load()
    cmp = {}
    for g in ("test_subgroup", "val_subgroup"):
        for k in sub[g]:
            a, b = list(sub[g][k]), list(shipped.get(g, {}).get(k, []))
            cmp[f"{g}/{k}"] = {"n_regen": len(a), "n_shipped": len(b), "same_set": set(a) == set(b), "same_order": a == b}
    adata = pd_.adata
    split_dir = "data/norman/splits"
    meta = {"cell_gears_version": getattr(gears, "__version__", "0.0.2"), "gears_file": gears.__file__,
            "h5ad_md5": md5("data/norman/perturb_processed.h5ad"), "n_cells": int(adata.n_obs), "n_genes": int(adata.n_vars),
            "X_dtype": str(adata.X.dtype), "X_max": float(adata.X.max()),
            "n_conditions": int(adata.obs["condition"].nunique()),
            "set_counts": {k: {"n_conditions": len(v), "n_cells": int(adata.obs["condition"].isin(v).sum())} for k, v in s2c.items()},
            "test_subgroup_counts": {k: len(v) for k, v in sub["test_subgroup"].items()},
            "val_subgroup_counts": {k: len(v) for k, v in sub["val_subgroup"].items()},
            "split_files_md5": {f: md5(os.path.join(split_dir, f)) for f in sorted(os.listdir(split_dir))},
            "shipped_pkl_md5": md5(f"{REPO}/tutorials/norman_pert_data_subgroups.pkl"),
            "comparison_with_shipped": cmp, "split_call": "prepare_split(split='simulation', seed=1) defaults train_gene_set_size=0.75, combo_seen2_train_frac=0.75",
            "rng_note": "set_seed(42) before load (as train.py --rnd-seed 42); cell_graphs.pkl control pairing drawn from global numpy RNG at cache creation"}
    json.dump(meta, open(f"{OUT}/split_meta.json", "w"), indent=2, default=str)
    print(json.dumps(meta, indent=2, default=str))
