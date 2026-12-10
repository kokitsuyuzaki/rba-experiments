"""13 biolord: GEARS side of Extended Data Fig. 2b, following biolord_reproducibility
notebooks/perturbations/norman/1_perturbations_norman_preprocessing.ipynb (cells 8-13 no_perturb, 28-34 GEARS).

GEARS = git commit aa1e003 (API used by the notebook: PertData(..., gene_path=...), model_initialize(go_path=...)).
The notebook's GEARS.train() returned (subgroup_analysis, deeper, test_metrics); public aa1e003 returns None, so
the subgroup analysis is recomputed here with the same functions GEARS.train() uses internally
(evaluate + compute_metrics on the best model, mean per test subgroup). GEARS code itself is not modified.

Usage:
  python run_gears.py split                       # (CPU) load data, build PyG cell graphs, regenerate 5 simulation splits
  python run_gears.py train --seeds 1 2 3 4 5 --epochs 15 [--no_perturb]
Outputs: /data/rba/runs/13_biolord/gears/{no_perturb,gears}/seed{s}/...
"""
import argparse
import os
import pickle
import sys
import time

import numpy as np
import pandas as pd
import torch

DATA = "/data/rba/processed/13_biolord/gears_data"
OUT = "/data/rba/runs/13_biolord/gears"


def load_pertdata(seed):
    from gears import PertData
    pert_data = PertData(DATA, gene_path=os.path.join(DATA, "essential_norman.pkl"))
    np.random.seed(0)  # RBA: fixes the random control-cell pairing in create_dataset_file (first call only)
    pert_data.load(data_path=os.path.join(DATA, "norman2019"))
    pert_data.prepare_split(split="simulation", seed=seed)
    return pert_data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["split", "train"])
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--no_perturb", action="store_true")
    ap.add_argument("--batch_size", type=int, default=32)
    args = ap.parse_args()

    if args.mode == "split":
        for s in args.seeds:
            pd_ = load_pertdata(s)
            print("seed", s, {k: len(v) for k, v in pd_.set2conditions.items()},
                  {k: len(v) for k, v in pd_.subgroup["test_subgroup"].items()}, flush=True)
        return

    from gears import GEARS
    from gears.inference import evaluate, compute_metrics
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tag = "no_perturb" if args.no_perturb else "gears"
    for s in args.seeds:
        t0 = time.time()
        torch.manual_seed(s); np.random.seed(s)  # RBA: the notebook set no seed; recorded as deviation
        pert_data = load_pertdata(s)
        pert_data.get_dataloader(batch_size=args.batch_size, test_batch_size=args.batch_size)
        model = GEARS(pert_data, device=device, weight_bias_track=False, proj_name="norman2019",
                      exp_name=f"{tag}_seed{s}")
        model.model_initialize(hidden_size=64, no_perturb=args.no_perturb,
                               go_path=os.path.join(DATA, "go_essential_norman.csv"))
        model.train(epochs=0 if args.no_perturb else args.epochs)
        # same computation as inside GEARS.train() (aa1e003 L403-404 + subgroup loop)
        test_res = evaluate(model.dataloader["test_loader"], model.best_model, model.config["uncertainty"], device)
        test_metrics, test_pert_res = compute_metrics(test_res)
        sub = {}
        for name, perts in pert_data.subgroup["test_subgroup"].items():
            sub[name] = {m: float(np.mean([test_pert_res[p][m] for p in perts])) for m in ["mse", "pearson", "mse_de", "pearson_de"]}
        od = os.path.join(OUT, tag, f"seed{s}")
        os.makedirs(od, exist_ok=True)
        with open(os.path.join(od, "subgroup_analysis.pkl"), "wb") as f:
            pickle.dump(sub, f)
        rows = []
        pc = test_res["pert_cat"]
        means = {}
        for p in np.unique(pc):
            idx = np.where(pc == p)[0]
            means[p] = test_res["pred"][idx].mean(0)
            rows.append({"condition": p, "n_cells": len(idx), **{m: float(v) for m, v in test_pert_res[p].items()}})
        pd.DataFrame(rows).to_csv(os.path.join(od, "per_condition_metrics.tsv"), sep="\t", index=False)
        np.savez_compressed(os.path.join(od, "pred_means.npz"), conditions=np.array(list(means)),
                            pred=np.stack(list(means.values())).astype(np.float32))
        if not args.no_perturb:
            torch.save(model.best_model.state_dict(), os.path.join(od, "best_model.pt"))
        print(f"[{tag}] seed {s} done in {time.time()-t0:.0f}s; subgroup mse_de:",
              {k: round(v["mse_de"], 4) for k, v in sub.items()}, flush=True)
        if torch.cuda.is_available():
            print("peak VRAM GB", torch.cuda.max_memory_allocated() / 1e9, flush=True)


if __name__ == "__main__":
    main()
