"""RBA wrapper around the official scGenePT train.py (czi-ai/scGenePT @ 5847c57).

The __main__ block of train.py is replicated statement by statement (same order of RNG-consuming calls),
using train.py's own functions (get_args, set_seed, make_output_dirs, load_dataloader). Additions (RBA only):
  * eval_perturb is wrapped to keep its raw output (no change to what it computes);
  * after the train.py test evaluation (which uses the LAST-epoch `model`, train.py L262), the saved
    best_model (lowest val MSE) is evaluated the same way (compute_test_metrics, epoch='bestmodel');
  * per-condition mean prediction/truth and GEARS per-condition metrics are saved for both models;
  * timing / peak GPU memory are written to rba_run_info.json.
Run with cwd = /data/rba/processed/15_scGenePT (train.py uses the relative path "data/").
"""
import json, os, sys, time
REPO = "/data/rba/raw/scgenept_repo/repo"
sys.path.insert(0, REPO)
import numpy as np
import torch
import train as T                       # official module (its __main__ block is not executed)
import utils.evaluation as E
from utils.data_loading import *        # noqa  (same star-imports as train.py)
from utils.scgpt_config import *        # noqa
from models.scGenePT import *           # noqa
from pathlib import Path
from gears.inference import compute_metrics, deeper_analysis

_CAPTURE = {}
_orig_eval_perturb = E.eval_perturb
def _eval_perturb_capture(*a, **k):
    res = _orig_eval_perturb(*a, **k)
    _CAPTURE["res"] = res
    return res
E.eval_perturb = _eval_perturb_capture


def save_condition_outputs(pert_data, res, out_prefix):
    conds = np.unique(res["pert_cat"])
    pm = np.stack([res["pred"][res["pert_cat"] == c].mean(0) for c in conds])
    tm = np.stack([res["truth"][res["pert_cat"] == c].mean(0) for c in conds])
    ncell = np.array([(res["pert_cat"] == c).sum() for c in conds])
    np.savez_compressed(out_prefix + "_condmeans.npz", conditions=conds, pred=pm, truth=tm, n_cells=ncell,
                        genes=np.asarray(pert_data.adata.var["gene_name"].values, dtype=str))
    m, mp = compute_metrics(res)
    d = deeper_analysis(pert_data.adata, res)
    rows = []
    for c in conds:
        rows.append({"condition": c, "n_cells": int((res["pert_cat"] == c).sum()),
                     "mse": float(mp[c]["mse"]), "mse_de": float(mp[c]["mse_de"]),
                     "pearson": float(mp[c]["pearson"]), "pearson_de": float(mp[c]["pearson_de"]),
                     "pearson_delta": float(d[c]["pearson_delta"]), "pearson_delta_de": float(d[c]["pearson_delta_de"])})
    import pandas as pd
    pd.DataFrame(rows).to_csv(out_prefix + "_percondition.tsv", sep="\t", index=False)


if __name__ == "__main__":
    t0 = time.time()
    # ---------------- train.py __main__ (verbatim order) ----------------
    args = T.get_args()
    T.set_seed(args.rnd_seed)
    device = args.device
    dataset_name = args.dataset
    model_type = args.model_type
    use_fast_transformer = True
    amp = True
    scgpt_pretrained_model_location = args.pretrained_model_dir + 'pretrained/scgpt'
    save_dir = Path(args.outputs_dir + dataset_name + "/" + model_type + "/seed_" + str(args.rnd_seed) + "/")
    T.make_output_dirs(save_dir)
    logger = scg.logger
    scg.utils.add_file_handler(logger, save_dir / "run.log")
    logger.info(f"Running on {time.strftime('%Y-%m-%d %H:%M:%S')}")
    load_param_prefixs = ["encoder", "value_encoder", "transformer_encoder"]
    pert_data = T.load_dataloader(args.dataset, args.batch_size, args.eval_batch_size, split='simulation')
    embs_to_include = get_embs_to_include(args.model_type)
    vocab_file = Path(scgpt_pretrained_model_location) / "vocab.json"
    vocab, gene_ids, dataset_genes, gene2idx = match_genes_to_scgpt_vocab(vocab_file, pert_data, logger, SPECIAL_TOKENS)
    ntokens = len(vocab)
    genept_embs, genept_emb_type, genept_emb_dim, found_genes_genept = initialize_genept_embeddings(embs_to_include, dataset_genes, vocab, args.model_type, args.pretrained_model_dir)
    go_embs_to_include, go_emb_type, go_emb_dim, found_genes_go = initialize_go_embeddings(embs_to_include, dataset_genes, vocab, args.model_type, args.pretrained_model_dir)
    model = scGenePT(ntoken=ntokens, d_model=EMBSIZE, nhead=NHEAD, d_hid=D_HID, nlayers=NLAYERS,
                     nlayers_cls=N_LAYERS_CLS, n_cls=N_CLS, vocab=vocab, n_perturbagens=2, dropout=args.dropout,
                     pad_token=PAD_TOKEN, pad_value=PAD_VALUE, pert_pad_id=PERT_PAD_ID,
                     use_fast_transformer=use_fast_transformer, embs_to_include=embs_to_include,
                     genept_embs=genept_embs, genept_emb_type=genept_emb_type, genept_emb_size=genept_emb_dim,
                     go_embs_to_include=go_embs_to_include, go_emb_type=go_emb_type, go_emb_size=go_emb_dim)
    if 'no_attention' in args.model_type:
        load_param_prefixs = ["encoder", "value_encoder"]
    model = load_pretrained_model(model, load_param_prefixs, False, Path(scgpt_pretrained_model_location) / "best_model.pt", device)
    model.to(device)
    loss_fn = masked_mse_loss
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    scheduler = torch.optim.lr_scheduler.StepLR(optimizer, args.schedule_interval_lr, gamma=0.9)
    scaler = torch.cuda.amp.GradScaler(enabled=amp)
    save_models_each_epoch = False
    t_train = time.time()
    best_model = train_model(model, pert_data, args.num_epochs, loss_fn, optimizer, scheduler, scaler, device, gene_ids, logger, INCLUDE_ZERO_GENE, amp, dataset_name, args.model_type, args.rnd_seed, args.max_seq_len, args.log_interval, args.early_stop, gene2idx, save_models_each_epoch, save_dir)
    t_train = time.time() - t_train
    print(f"Saving best model under {save_dir}/models/best_model.pt")
    torch.save(best_model.state_dict(), save_dir / "models/best_model.pt")
    print(f"Evaluating best model on test data:")
    t_eval = time.time()
    test_metrics = E.compute_test_metrics(pert_data, model, 'test', save_dir, device, INCLUDE_ZERO_GENE, gene_ids)
    t_eval = time.time() - t_eval
    with open(save_dir / "metrics/test/test_metrics_detailed.json", "w") as outfile:
        outfile.write(json.dumps(test_metrics))
    # ---------------- RBA additions ----------------
    save_condition_outputs(pert_data, _CAPTURE["res"], str(save_dir / "rba_lastepoch"))
    test_metrics_best = E.compute_test_metrics(pert_data, best_model, 'test', save_dir, device, INCLUDE_ZERO_GENE, gene_ids, epoch='bestmodel')
    with open(save_dir / "metrics/test/test_metrics_detailed_bestmodel.json", "w") as outfile:
        outfile.write(json.dumps(test_metrics_best))
    save_condition_outputs(pert_data, _CAPTURE["res"], str(save_dir / "rba_bestmodel"))
    info = {"args": vars(args), "train_seconds": t_train, "eval_seconds_one_model": t_eval,
            "total_seconds": time.time() - t0, "peak_gpu_mem_gb": torch.cuda.max_memory_allocated() / 1e9,
            "flash_attn_used": bool(getattr(model, "use_fast_transformer", None)),
            "best_model_ckpt_bytes": os.path.getsize(save_dir / "models/best_model.pt")}
    try:
        import resource
        info["peak_rss_gb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    except Exception:
        pass
    (save_dir / "rba_run_info.json").write_text(json.dumps(info, indent=2, default=str))
    print("RBA_DONE", json.dumps(info, default=str))
