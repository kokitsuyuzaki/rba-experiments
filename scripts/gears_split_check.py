"""Phase 1: inspect the ORIGINAL GEARS 'simulation' split of the GEARS-processed Norman data.

Runs in env `rba-gears-split` (cell-gears 0.1.2, CPU). No training.
The split is produced by the unmodified GEARS code (PertData.prepare_split). The only deviation
from PertData.load() is that the per-cell PyG graph file (cell_graphs.pkl) is NOT built, because it
is not used by prepare_split; the data loading + GO filtering steps are executed exactly as in
gears/pertdata.py PertData.load() (cell-gears 0.1.2, lines ~150-189).

Usage: python -I scripts/gears_split_check.py --data /data/rba/raw/gears --out results/phase1/gears_norman_split
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc
from gears import PertData
from gears.utils import filter_pert_in_go, zip_data_download_wrapper

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rba_additive as ra  # noqa: E402

NORMAN_URL = "https://dataverse.harvard.edu/api/access/datafile/6154020"  # as in gears/pertdata.py load('norman')


def load_like_gears(data_root):
    pd_ = PertData(data_root)
    data_path = os.path.join(pd_.data_path, "norman")
    zip_data_download_wrapper(NORMAN_URL, data_path, pd_.data_path)
    pd_.dataset_name = data_path.split("/")[-1]
    pd_.dataset_path = data_path
    pd_.adata = sc.read_h5ad(os.path.join(data_path, "perturb_processed.h5ad"))
    pd_.set_pert_genes()
    n_before = pd_.adata.n_obs
    conds_before = set(pd_.adata.obs.condition.unique())
    keep = pd_.adata.obs[pd_.adata.obs.condition.apply(lambda x: filter_pert_in_go(x, pd_.pert_names))]
    pd_.adata = pd_.adata[keep.index.values, :]
    removed = sorted(conds_before - set(pd_.adata.obs.condition.unique()))
    return pd_, n_before, removed


def cond_type(c):
    if c == "ctrl":
        return "ctrl"
    genes = [g for g in c.split("+") if g != "ctrl"]
    return "single" if len(genes) == 1 else f"combo{len(genes)}"


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    pdat, n_cells_raw, removed = load_like_gears(a.data)
    obs = pdat.adata.obs
    h5 = os.path.join(pdat.dataset_path, "perturb_processed.h5ad")
    all_conds = obs.condition.unique().tolist()
    meta = {
        "source_url": NORMAN_URL,
        "h5ad_md5": md5(h5),
        "n_cells_raw": int(n_cells_raw),
        "n_genes": int(pdat.adata.n_vars),
        "n_cells_after_go_filter": int(pdat.adata.n_obs),
        "conditions_removed_by_go_filter": removed,
        "n_conditions_after_filter": len(all_conds),
        "n_single": sum(cond_type(c) == "single" for c in all_conds),
        "n_combo2": sum(cond_type(c) == "combo2" for c in all_conds),
        "n_ctrl_cells": int((obs.condition == "ctrl").sum()),
        "X_max": float(pdat.adata.X.max()),
        "X_is_integer": bool(np.allclose(pdat.adata.X[:2000].toarray() % 1, 0)) if hasattr(pdat.adata.X, "toarray") else None,
    }
    (out / "dataset_meta.json").write_text(json.dumps(meta, indent=2))

    rows_sets, rows_sub, rows_app = [], [], []
    for seed in [int(s) for s in a.seeds.split(",")]:
        pdat.prepare_split(split="simulation", seed=seed)  # GEARS defaults: train_gene_set_size=0.75, combo_seen2_train_frac=0.75
        s2c = pdat.set2conditions
        sub = pdat.subgroup["test_subgroup"]
        cond2set = {c: s for s, cs in s2c.items() for c in cs}
        split_col = obs.condition.map(cond2set)
        for s in ["train", "val", "test"]:
            cs = s2c.get(s, [])
            rows_sets.append({"seed": seed, "set": s, "n_cells": int((split_col == s).sum()),
                              "n_ctrl_condition": sum(cond_type(c) == "ctrl" for c in cs),
                              "n_single": sum(cond_type(c) == "single" for c in cs),
                              "n_combo2": sum(cond_type(c) == "combo2" for c in cs)})
        for k, v in sub.items():
            rows_sub.append({"seed": seed, "subgroup": k, "n_conditions": len(v)})

        train = [ra.canonical_condition(c) for c in s2c["train"]]
        trval = train + [ra.canonical_condition(c) for c in s2c.get("val", [])]
        train_singles = {c[0] for c in train if len(c) == 1}
        val_singles = {ra.canonical_condition(c)[0] for c in s2c.get("val", []) if cond_type(c) == "single"}
        vocab_tr = sorted({g for c in train for g in c})
        D = ra.design_matrix(train, vocab_tr)
        for scope, tr in [("train", train), ("train+val", trval)]:
            vocab = sorted({g for c in tr for g in c})
            Dm = ra.design_matrix(tr, vocab)
            rank = int(np.linalg.matrix_rank(Dm))
            for k, v in sub.items():
                if not v:
                    continue
                t = ra.applicability_table(tr, v)
                # GEARS-defined 'seen' genes for this subgroup vs genes actually observed as singles in `tr`
                rows_app.append({
                    "seed": seed, "info_scope": scope, "subgroup": k, "n_test_conditions": len(v),
                    "n_single_applicable": int(t.additive_single_applicable.sum()),
                    "single_rate": float(t.additive_single_applicable.mean()),
                    "n_regression_estimable": int(t.additive_regression_estimable.sum()),
                    "regression_rate": float(t.additive_regression_estimable.mean()),
                    "n_with_any_single_missing": int((t.n_singles_missing_in_train > 0).sum()),
                    "n_with_gene_unseen_in_scope": int((t.n_genes_unseen_in_train > 0).sum()),
                    "design_n_conditions": len(tr), "design_n_params": Dm.shape[1], "design_rank": rank,
                })
        # constituent singles of test combo_seen2 that GEARS moved to validation
        seen2_genes = {g for c in sub["combo_seen2"] for g in ra.canonical_condition(c)}
        rows_sets.append({"seed": seed, "set": "note", "n_cells": None, "n_ctrl_condition": None,
                          "n_single": len(val_singles), "n_combo2": None,
                          "val_singles_needed_by_test_combo_seen2": len(seen2_genes & val_singles),
                          "train_design_rank": int(np.linalg.matrix_rank(D)),
                          "train_design_params": D.shape[1]})
        pd.DataFrame(ra.applicability_table(train, sub["combo_seen2"])).assign(seed=seed).to_csv(
            out / f"combo_seen2_applicability_seed{seed}.tsv", sep="\t", index=False)

    pd.DataFrame(rows_sets).to_csv(out / "split_sets.tsv", sep="\t", index=False)
    pd.DataFrame(rows_sub).to_csv(out / "test_subgroups.tsv", sep="\t", index=False)
    pd.DataFrame(rows_app).to_csv(out / "applicability.tsv", sep="\t", index=False)
    print("done", out)


if __name__ == "__main__":
    main()
