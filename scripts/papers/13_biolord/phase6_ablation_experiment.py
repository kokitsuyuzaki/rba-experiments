# Phase 6 C1 ablation driver for 13 biolord.
# Copy of base_experiment_norman.py (itself the original
# biolord_reproducibility/scripts/biolord/norman/base_experiment_norman.py plus the RBA fixes recorded in
# biolord_reproducibility_16bfefc.diff) with ONE added hook: --ablation / --perm_seed.
# Data, split, evaluation genes, metric, normaliser, epochs and optimiser settings are unchanged.
# Diff vs base_experiment_norman.py: scripts/papers/13_biolord/phase6_ablation.diff
import hashlib
import json
import os
import sys
import scanpy as sc
import anndata
import numpy as np
import pandas as pd
import argparse

import biolord
import pickle
import wandb


from utils_perturbations import (
    compute_metrics_cpu,
    bool2idx,
    repeat_n
)


# RBA fix (path only): DATA_DIR was a pathlib.Path concatenated with str; use explicit paths from env vars.
RAW_DIR = os.environ.get("BIOLORD_RAW", "/data/rba/raw/biolord/")
NOPERT_PKL = os.environ["BIOLORD_NOPERT_PKL"]  # repo file data/perturbations/norman/no_perturb_subgroup_analysis.pkl
OUT_DIR = os.environ["BIOLORD_OUT"]
os.makedirs(OUT_DIR, exist_ok=True)

adata = sc.read(
    RAW_DIR + "norman2019_biolord.h5ad",
)

adata_single = sc.read(
    RAW_DIR + "norman2019_single_biolord.h5ad",
)

with open(NOPERT_PKL, "rb") as f:
    no_perturb_subgroup = pickle.load(f)


ABLATIONS = ("none", "go_zero", "go_shuffle", "lin_dec", "lin_all")


def _md5_arr(a):
    return hashlib.md5(np.ascontiguousarray(np.asarray(a, dtype=np.float64)).tobytes()).hexdigest()


def apply_go_ablation(adata_single_, key, ablation, perm_seed):
    """Phase 6 C1: modify ONLY the GO-derived ordered attribute matrix (adata_single.obsm[key]).

    go_zero    : same shape, all zeros (the GO feature is biolord's only perturbation representation here).
    go_shuffle : permute the GO vectors across the *gene names* (both guide orientations of a gene keep the
                 same vector; the `ctrl` row is left in place). Dimension and the multiset of rows -- hence
                 the marginal distribution of the features -- are preserved exactly; only the
                 gene <-> annotation correspondence is destroyed.
    """
    M = np.asarray(adata_single_.obsm[key], dtype=np.float64).copy()
    info = {"ablation": ablation, "key": key, "shape": list(M.shape), "md5_before": _md5_arr(M)}
    if ablation in ("none", "lin_dec", "lin_all"):
        info["md5_after"] = info["md5_before"]
        return info
    if ablation == "go_zero":
        adata_single_.obsm[key] = np.zeros_like(M)
    elif ablation == "go_shuffle":
        genes = adata_single_.obs["perts_name"].astype(str).to_numpy()
        uniq = [g for g in pd.unique(genes) if g != "ctrl"]
        # one GO vector per gene name (identical across the two guide orientations -- asserted below)
        vec = {}
        for g in uniq:
            rows = M[genes == g]
            assert np.abs(rows - rows[0]).max() == 0.0, f"GO vectors differ between orientations of {g}"
            vec[g] = rows[0]
        # Permute within groups of equal orientation-multiplicity (1 row vs 2 rows per gene) so that the
        # multiset of the 149 attribute rows -- i.e. the marginal distribution the model is trained on --
        # is preserved exactly. Only the gene <-> annotation correspondence changes.
        mult = {g: int((genes == g).sum()) for g in uniq}
        groups = {}
        for g in uniq:
            groups.setdefault(mult[g], []).append(g)
        rng = np.random.RandomState(int(perm_seed))
        mapping, fixed = {}, []
        for m_, gs in sorted(groups.items()):
            for _ in range(1000):
                perm = rng.permutation(len(gs))
                fx = [gs[i] for i, j in enumerate(perm) if np.abs(vec[gs[i]] - vec[gs[j]]).max() == 0.0]
                if not fx:
                    break
            fixed += fx
            mapping.update({gs[i]: gs[j] for i, j in enumerate(perm)})
        info["n_fixed_points"] = len(fixed)
        info["perm_seed"] = int(perm_seed)
        info["multiplicity_groups"] = {str(k): len(v) for k, v in sorted(groups.items())}
        newM = M.copy()
        for g_from, g_to in mapping.items():
            newM[genes == g_from] = vec[g_to]
        assert np.abs(np.sort(newM, axis=0) - np.sort(M, axis=0)).max() == 0.0, "row multiset changed"
        adata_single_.obsm[key] = newM
    else:
        raise ValueError(ablation)
    info["md5_after"] = _md5_arr(adata_single_.obsm[key])
    info["n_rows_changed"] = int((np.abs(np.asarray(adata_single_.obsm[key]) - M).max(1) > 0).sum())
    return info


def train_dataset():
    """
    Read arguments if this script is called from a terminal.
    """
    parser = argparse.ArgumentParser(description=".")
    parser.add_argument("--checkpoint_freq", type=int, default=20)
    parser.add_argument("--biolord_epochs", type=int, default=500)
    parser.add_argument("--project_name", type=str, default="norman") 
    parser.add_argument("--params_seed", type=int)
    parser.add_argument("--batch_size", type=int, default=32) 
    parser.add_argument("--model_name", type=str, default="norman")
    parser.add_argument("--optimal_params", default=False)
    # RBA additions (do not change defaults of the original run unless given)
    parser.add_argument("--latent_lr", type=float, default=None)
    parser.add_argument("--model_seed", type=int, default=None)
    parser.add_argument("--max_epochs", type=int, default=None)  # smoke tests only
    # Phase 6 C1 additions
    parser.add_argument("--ablation", type=str, default="none", choices=ABLATIONS)
    parser.add_argument("--perm_seed", type=int, default=1)  # go_shuffle only

    args = parser.parse_args()
    
    np.random.seed(args.params_seed)
    if args.optimal_params:
        print("Using optimal params for train.")
        from norman_optimal_config import varying_arg  # RBA fix: module name typo (file is norman_optimal_config.py)
    else:
        print("Using random params for train.")
        from norman_config import varying_arg
    
    # RBA: CLI overrides for the latent_lr discrepancy (SI Table 12 / parameters_norman.py: 0.1; norman_optimal_config.py: 0.01)
    if args.latent_lr is not None:
        varying_arg["latent_lr"] = args.latent_lr
    if args.model_seed is not None:
        varying_arg["seed"] = args.model_seed
    if args.max_epochs is not None:
        varying_arg["max_epochs"] = args.max_epochs
    print("varying_arg", varying_arg)
    wandb.init(project=args.project_name, entity="biolord", config = varying_arg)
    wandb.log({'params_seed': args.params_seed})

    pert2neighbor = np.asarray([val for val in adata.uns["pert2neighbor"].values()])
    keep_idx = pert2neighbor.sum(0) > 0

    name_map = dict(adata.obs[["condition", "condition_name"]].drop_duplicates().values)
    ctrl = np.asarray(adata[adata.obs["condition"].isin(["ctrl"])].X.mean(0)).flatten()


    df_perts_expression = pd.DataFrame(adata.X.A, index=adata.obs_names, columns=adata.var_names)
    df_perts_expression["condition"] = adata.obs["condition"]
    df_perts_expression = df_perts_expression.groupby(["condition"]).mean()
    df_perts_expression = df_perts_expression.reset_index()

    single_perts_condition = []
    single_pert_val = []
    double_perts = []
    for pert in adata.obs["condition"].cat.categories:
        if len(pert.split("+")) == 1:
            continue
        elif "ctrl" in pert:
            single_perts_condition.append(pert)
            p1, p2 = pert.split("+")
            if p2 == "ctrl":
                single_pert_val.append(p1)
            else:
                single_pert_val.append(p2)
        else:
            double_perts.append(pert)
    single_perts_condition.append("ctrl")
    single_pert_val.append("ctrl")

    df_singleperts_expression = pd.DataFrame(df_perts_expression.set_index("condition").loc[single_perts_condition].values, index=single_pert_val)
    df_singleperts_emb = np.asarray([adata.uns["pert2neighbor"][p1][keep_idx] for p1 in df_singleperts_expression.index])
    df_singleperts_pca = sc.pp.pca(df_singleperts_emb)
    df_singleperts_condition = pd.Index(single_perts_condition)
    df_single_pert_val = pd.Index(single_pert_val)

    df_doubleperts_expression = df_perts_expression.set_index("condition").loc[double_perts].values
    df_doubleperts_condition = pd.Index(double_perts)

    np.random.seed(42)

    module_params = {
        "attribute_nn_width":  varying_arg["attribute_nn_width"],
        "attribute_nn_depth": varying_arg["attribute_nn_depth"],
        "use_batch_norm": varying_arg["use_batch_norm"],
        "use_layer_norm": varying_arg["use_layer_norm"],
        "attribute_dropout_rate":  varying_arg["attribute_dropout_rate"],
        "unknown_attribute_noise_param": varying_arg["unknown_attribute_noise_param"],
        "seed": varying_arg["seed"],
        "n_latent_attribute_ordered": varying_arg["n_latent_attribute_ordered"],
        "n_latent_attribute_categorical": varying_arg["n_latent_attribute_categorical"],
        "reconstruction_penalty": varying_arg["reconstruction_penalty"],
        "unknown_attribute_penalty": varying_arg["unknown_attribute_penalty"],
        "decoder_width": varying_arg["decoder_width"],
        "decoder_depth": varying_arg["decoder_depth"],
        "decoder_activation": varying_arg["decoder_activation"],
        "attribute_nn_activation": varying_arg["attribute_nn_activation"],
        "unknown_attributes": varying_arg["unknown_attributes"],
    }

    # Phase 6 C1: architecture ablations (structure only; no hyper-parameter re-tuning)
    if args.ablation in ("lin_dec", "lin_all"):
        module_params["decoder_activation"] = False
    if args.ablation == "lin_all":
        module_params["attribute_nn_activation"] = False


    trainer_params = {
        "n_epochs_warmup": 0,
        "latent_lr": varying_arg["latent_lr"],
        "latent_wd": varying_arg["latent_wd"],
        "attribute_nn_lr": varying_arg["attribute_nn_lr"],
        "attribute_nn_wd": varying_arg["attribute_nn_wd"],
        "step_size_lr": varying_arg["step_size_lr"],
        "cosine_scheduler": varying_arg["cosine_scheduler"],
        "scheduler_final_lr": varying_arg["scheduler_final_lr"],
        "decoder_lr": varying_arg["decoder_lr"],
        "decoder_wd": varying_arg["decoder_wd"]
    }


    test_metrics_biolord_delta = {}
    test_metrics_biolord_delta_normalized = {}
    
    ordered_attributes_key = varying_arg["ordered_attributes_key"]

    # Phase 6 C1: GO-feature ablation, applied before setup_anndata (the model reads
    # adata_single.obsm[ordered_attributes_key] through scvi's ObsmField; biolord/_model.py L287-322).
    abl_info = apply_go_ablation(adata_single, ordered_attributes_key, args.ablation, args.perm_seed)
    abl_info.update({"module_params_changed": {k: module_params[k] for k in ("decoder_activation", "attribute_nn_activation")},
                     "model_seed": int(varying_arg["seed"]), "latent_lr": varying_arg["latent_lr"],
                     "max_epochs": int(varying_arg["max_epochs"])})
    with open(os.path.join(OUT_DIR, "ablation_manifest.json"), "w") as f_:
        json.dump(abl_info, f_, indent=1, default=str)
    print("ABLATION", json.dumps(abl_info, default=str))

    biolord.Biolord.setup_anndata(
        adata_single,
        ordered_attributes_keys=[ordered_attributes_key],
        categorical_attributes_keys=None,
        retrieval_attribute_key=None,
    )

    for split_seed in range(1,6):
        test_metrics_biolord_delta[split_seed] = {}
        test_metrics_biolord_delta_normalized[split_seed] = {}

        train_idx = df_singleperts_condition.isin(adata[adata.obs[f"split{split_seed}"] == "train"].obs["condition"].cat.categories)
        train_condition_perts = df_singleperts_condition[train_idx]
        train_condition_perts_double = df_doubleperts_condition[df_doubleperts_condition.isin(adata[adata.obs[f"split{split_seed}"] == "train"].obs["condition"].cat.categories)]
        train_perts = df_single_pert_val[train_idx]

        model = biolord.Biolord(
            adata=adata_single,
            n_latent=varying_arg["n_latent"],
            model_name="norman",
            module_params=module_params,
            train_classifiers=False,
            split_key=f"split{split_seed}"
        )

        model.train(
            max_epochs=int(varying_arg["max_epochs"]),
            batch_size=32,
            plan_kwargs=trainer_params,
            early_stopping=True,
            early_stopping_patience=int(varying_arg["early_stopping_patience"]),
            check_val_every_n_epoch=5,
            num_workers=1,
            enable_checkpointing=False
        )
        adata_control = adata_single[adata_single.obs["condition"] == "ctrl"].copy()
        dataset_control = model.get_dataset(adata_control)

        dataset_reference = model.get_dataset(adata_single)

        n_obs = adata_control.shape[0]
        # RBA addition: model-estimated expression for EVERY single label (decoder output from the control code),
        # to compare biolord's model-estimated single effects with observed single means (experiment_plan v0.3 sec 5.5).
        model_single = {}
        for idx_ref_, cond_ in enumerate(adata_single.obs["condition"]):
            dataset_pred_ = dataset_control.copy()
            dataset_pred_[ordered_attributes_key] = repeat_n(dataset_reference[ordered_attributes_key][idx_ref_, :], n_obs)
            preds_, _ = model.module.get_expression(dataset_pred_)
            model_single[cond_] = preds_.detach().cpu().numpy().flatten()
        with open(os.path.join(OUT_DIR, f"model_single_split{split_seed}.pkl"), "wb") as f_:
            pickle.dump({"model_single": model_single, "train_perts": list(train_perts), "ctrl": ctrl,
                         "train_condition_perts": list(train_condition_perts)}, f_)
        for ood_set in ["combo_seen0", "combo_seen1", "combo_seen2", "unseen_single"]:
            predictions_dict_delta = {}
            predictions_dict_mean = {}
            perts = adata[adata.obs[f"subgroup{split_seed}"] == ood_set].obs["condition"].cat.categories

            for i, pert in enumerate(perts):
                bool_de = adata.var_names.isin(
                            np.array(adata.uns["top_non_zero_de_20"][name_map[pert]])
                        )
                idx_de = bool2idx(bool_de)
                if pert in train_condition_perts:
                    idx_ref =  bool2idx(adata_single.obs["condition"] == pert)[0]
                    expression_pert = dataset_reference["X"][[idx_ref], :].mean(0).cpu().numpy()
                    test_preds_delta = expression_pert
                elif pert in train_condition_perts_double:
                    expression_pert = df_doubleperts_expression[df_doubleperts_condition.isin([pert]), :]
                    test_preds_delta = df_doubleperts_expression[df_doubleperts_condition.isin([pert]), :]
                elif "ctrl" in pert:
                    idx_ref =  bool2idx(adata_single.obs["condition"] == pert)[0]
                    expression_pert = dataset_reference["X"][[idx_ref], :].mean(0).cpu().numpy()

                    dataset_pred = dataset_control.copy()
                    dataset_pred[ordered_attributes_key] = repeat_n(dataset_reference[ordered_attributes_key][idx_ref, :], n_obs)
                    test_preds, _ = model.module.get_expression(dataset_pred)

                    test_preds_delta = test_preds.cpu().numpy()

                else:
                    expression_pert = df_doubleperts_expression[df_doubleperts_condition.isin([pert]), :]
                    test_preds_add = []
                    for p in pert.split("+"):
                        if p in train_perts:
                            test_predsp = df_singleperts_expression.values[df_single_pert_val.isin([p]), :]
                            test_preds_add.append(test_predsp[0, :])
                        else:
                            idx_ref =  bool2idx(adata_single.obs["perts_name"].isin([p]))[0]

                            dataset_pred = dataset_control.copy()
                            dataset_pred[ordered_attributes_key] = repeat_n(dataset_reference[ordered_attributes_key][idx_ref, :], n_obs)
                            test_preds, _ = model.module.get_expression(dataset_pred)
                            test_preds_add.append(test_preds.cpu().numpy())

                    test_preds_delta = test_preds_add[0] + test_preds_add[1] - ctrl

                predictions_dict_delta[name_map[pert]] = [
                        expression_pert.flatten(),
                        test_preds_delta.flatten(),
                        idx_de
                ]



            test_metrics_biolord_delta[split_seed][ood_set], _ = compute_metrics_cpu(predictions_dict_delta, ctrl=ctrl)
            # RBA addition: keep per-condition predictions for the audit (no effect on the metric)
            with open(os.path.join(OUT_DIR, f"pred_split{split_seed}_{ood_set}.pkl"), "wb") as f_:
                pickle.dump({k_: (np.asarray(v_[0]).flatten(), np.asarray(v_[1]).flatten(), np.asarray(v_[2])) for k_, v_ in predictions_dict_delta.items()}, f_)

            test_metrics_biolord_delta_normalized[split_seed][ood_set] = {key_: val_ / no_perturb_subgroup[split_seed][ood_set][key_] for key_, val_ in test_metrics_biolord_delta[split_seed][ood_set].items()}
            
            print(test_metrics_biolord_delta_normalized[split_seed][ood_set])
            wandb.log({"%s/seed_%d_mse_de"%(ood_set,split_seed): test_metrics_biolord_delta[split_seed][ood_set]['mse_de'],
                       })

            wandb.log({"normalized_%s/seed_%d_mse_de"%(ood_set,split_seed): test_metrics_biolord_delta_normalized[split_seed][ood_set]['mse_de'],
                       })
            
    res_biolord_delta_normalized = {}
    for key in test_metrics_biolord_delta_normalized:
        res_biolord_delta_normalized[f"mse_de_seed{key}"] = pd.DataFrame(test_metrics_biolord_delta_normalized[key]).T["mse_de"]

    if args.optimal_params:
        pd.DataFrame(res_biolord_delta_normalized).to_csv(os.path.join(OUT_DIR, "biolord_normalized_mse_de_seeds.csv"))
    # RBA addition: unnormalised subgroup metrics too
    pd.DataFrame({f"mse_de_seed{k}": pd.DataFrame(v).T["mse_de"] for k, v in test_metrics_biolord_delta.items()}).to_csv(os.path.join(OUT_DIR, "biolord_mse_de_seeds.csv"))
            
    for ood_set in ["combo_seen0", "combo_seen1", "combo_seen2", "unseen_single"]:
        print(ood_set)
        test_metrics_biolord_normalized_list = []
        for split_seed in range(1,6):
            print(f"test_metrics_biolord_delta_normalized[{split_seed}][{ood_set}]",test_metrics_biolord_delta_normalized[split_seed][ood_set])
            test_metrics_biolord_normalized_list.append(test_metrics_biolord_delta_normalized[split_seed][ood_set]['mse_de'])

        print(np.mean(test_metrics_biolord_normalized_list))
        wandb.log({
                "normalized_%s/mean_mse_de"%ood_set: np.mean(test_metrics_biolord_normalized_list),
                })

if __name__ == "__main__":
    train_dataset()
