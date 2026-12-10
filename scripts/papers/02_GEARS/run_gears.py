"""02 GEARS — Fig. 2f training/evaluation driver (GPU; launch only through scripts/gpu_run.sh).

Faithful copy of GEARS_misc/paper/fig2_train.py (commit abd4626, "Tested with GEARS v 0.1.1") for --dataset norman:
    PertData('./data', default_pert_graph=False); load('norman'); prepare_split('simulation', seed)
    get_dataloader(batch_size=32, test_batch_size=32)
    GEARS(...); model_initialize(hidden_size=64, no_perturb=<model=='no_perturb'>); train(epochs=15 | 0)
Differences (recorded as deviations, none changes the algorithm):
  * weight_bias_track=False (no wandb login); device 'cuda' instead of 'cuda:3'.
  * torch.manual_seed(seed) before model_initialize (the original does not fix the torch RNG).
  * --epochs can override 15 only for the pilot timing run (not used for the reported results).
  * After GEARS.train() (which itself prints the test subgroup metrics), we re-run gears.inference.evaluate on the
    test loader with the best model and save per-condition MEAN predictions/truth plus GEARS's own per-condition metrics,
    so that additive baselines can be evaluated with exactly the same metric code (scripts/papers/02_GEARS/gears_eval.py).
Run from /data/rba/processed/02_GEARS (relative ./data as in fig2_train.py).
"""
import argparse
import json
import os
import resource
import time

import numpy as np
import pandas as pd
import torch

KEEP = ["mse", "pearson", "mse_de", "pearson_de",  # compute_metrics
        "pearson_delta", "pearson_delta_de",  # deeper_analysis
        "mse_top20_de_non_dropout", "pearson_delta_top20_de_non_dropout",
        "frac_opposite_direction_top20_non_dropout", "frac_sigma_below_1_non_dropout"]  # non_dropout_analysis


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--model", default="gears", choices=["gears", "no_perturb"])
    ap.add_argument("--epochs", type=int, default=None, help="default: 15 (gears) / 0 (no_perturb) as fig2_train.py")
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import gears
    from gears import GEARS, PertData
    from gears.inference import compute_metrics, deeper_analysis, evaluate, non_dropout_analysis

    epochs = a.epochs if a.epochs is not None else (0 if a.model == "no_perturb" else 15)
    t0 = time.time()
    pert_data = PertData("./data", default_pert_graph=False)
    pert_data.load(data_name="norman")
    pert_data.prepare_split(split="simulation", seed=a.seed)
    pert_data.get_dataloader(batch_size=32, test_batch_size=32)
    t_data = time.time() - t0

    torch.manual_seed(a.seed)
    m = GEARS(pert_data, device=a.device, weight_bias_track=False, proj_name="norman",
              exp_name=f"{a.model}_seed{a.seed}")
    m.model_initialize(hidden_size=64, no_perturb=(a.model == "no_perturb"))
    torch.cuda.reset_peak_memory_stats() if a.device.startswith("cuda") else None
    t1 = time.time()
    m.train(epochs=epochs)
    t_train = time.time() - t1
    if a.model == "gears":
        m.save_model(os.path.join(a.out, "model"))

    # Re-evaluate test set with the selected (best-val) model and save condition means + GEARS metrics.
    res = evaluate(pert_data.dataloader["test_loader"], m.best_model, m.config["uncertainty"], a.device)
    cm, cm_pert = compute_metrics(res)
    deep = deeper_analysis(pert_data.adata, res)
    nd = non_dropout_analysis(pert_data.adata, res)
    perts = np.unique(res["pert_cat"])
    pred_mean = np.stack([res["pred"][res["pert_cat"] == p].mean(0) for p in perts])
    truth_mean = np.stack([res["truth"][res["pert_cat"] == p].mean(0) for p in perts])
    ncell = np.array([(res["pert_cat"] == p).sum() for p in perts])
    np.savez_compressed(os.path.join(a.out, "test_means.npz"), perts=perts, pred_mean=pred_mean,
                        truth_mean=truth_mean, n_cells=ncell, genes=np.asarray(m.gene_list))
    sub = {p: k for k, v in pert_data.subgroup["test_subgroup"].items() for p in v}
    rows = []
    for p in perts:
        r = {"condition": p, "subgroup": sub.get(p, ""), "n_cells": int((res["pert_cat"] == p).sum())}
        for d in (cm_pert[p], deep[p], nd[p]):
            r.update({k: v for k, v in d.items() if k in KEEP})
        rows.append(r)
    pd.DataFrame(rows).to_csv(os.path.join(a.out, "test_metrics_per_condition.tsv"), sep="\t", index=False)
    info = {"gears_version": __import__("importlib.metadata").metadata.version("cell-gears"), "torch": torch.__version__, "seed": a.seed, "model": a.model,
            "epochs": epochs, "data_seconds": round(t_data, 1), "train_seconds": round(t_train, 1),
            "train_seconds_per_epoch": round(t_train / epochs, 1) if epochs else None,
            "peak_vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2) if a.device.startswith("cuda") else None,
            "peak_rss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2),
            "n_test_conditions": int(len(perts)), "overall_compute_metrics": {k: float(v) for k, v in cm.items()},
            "config": {k: v for k, v in m.config.items() if k not in ("G_go", "G_go_weight", "G_coexpress", "G_coexpress_weight")}}
    with open(os.path.join(a.out, "run_info.json"), "w") as fh:
        json.dump(info, fh, indent=1, default=str)
    print(json.dumps(info, indent=1, default=str))


if __name__ == "__main__":
    main()
