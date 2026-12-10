"""09 scLong: small-scale timing / VRAM test of the official fine-tuning model (single GPU, no DDP wrapper).
Builds PertData + GEARS model exactly as train_dual_ddp_reduce_dec.py (README settings), then times
N training micro-batches (batch 16, per-GPU batch of the original) and N eval batches. Not a reproduction.
Run via scripts/gpu_run.sh. Env: rba-sclong, PYTHONPATH=<scLong_rba root>:<scLong_rba>/GEARS
"""
import os, sys, time, json
import numpy as np, torch
import torch.distributed as dist
os.environ.setdefault("MASTER_ADDR", "127.0.0.1"); os.environ.setdefault("MASTER_PORT", "29519")
os.environ.setdefault("RANK", "0"); os.environ.setdefault("WORLD_SIZE", "1"); os.environ.setdefault("LOCAL_RANK", "0")
from gears_reduce.gears_ddp import GEARS
from gears_reduce import PertData
from gears_reduce.model import *
from gears_reduce.utils import loss_fct
from performer_pytorch_cont.ding_models import DualEncoderSCFM

M = "/data/rba/models/09_scLong"
N = int(os.environ.get("N_STEPS", "30"))
dist.init_process_group(backend="nccl", init_method="env://")
torch.cuda.set_device("cuda:0")
t0 = time.time()
pd_ = PertData("/data/rba/processed/09_scLong/data"); pd_.load(data_name="norman")
genes = pd_.adata.var.index.tolist()
scfm_genes = [l.rstrip("\n") for l in open(f"{M}/selected_genes_27k.txt")]
print("intersect", len(np.intersect1d(genes, scfm_genes)), flush=True)
pd_.prepare_split(split="simulation", seed=1, train_gene_set_size=0.75)
pd_.get_dataloader(batch_size=16, test_batch_size=16)
t_data = time.time() - t0
g = GEARS(pd_, local_rank=0, is_master=True, world_size=1, weight_bias_track=False, train_bs=16, test_bs=16,
          device="cuda:0", exp_name="timing")
g.model_initialize(hidden_size=1024, model_type="GO_CONT_SCFM", finetune_method="frozen", accumulation_steps=32, mode="v1",
                   input_genes_ens_ids=genes, scfm_genes_ens_ids=scfm_genes,
                   scfm_hyper_params_path=f"{M}/gocont_4096_48m_pretrain_1b_mix.pkl",
                   scfm_ckpt_path=f"{M}/gocont_4096_48m_pretrain_1b_mix_2024-02-05_16-23-37.pth",
                   scfm_class=DualEncoderSCFM, key_enc="merged_decodings",
                   scfm_gene2vec_file=f"{M}/selected_gene2vec_27k.npy", record_pred=False)
model = g.model
for n, p in model.named_parameters():
    if "singlecell_model" in n: p.requires_grad = False
ntr = sum(p.numel() for p in model.parameters() if p.requires_grad); ntot = sum(p.numel() for p in model.parameters())
opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=5e-4)
t_init = time.time() - t0 - t_data
torch.cuda.reset_peak_memory_stats(); model.train()
times = []
for step, batch in enumerate(g.dataloader["train_loader"]):
    if step >= N: break
    torch.cuda.synchronize(); s = time.time()
    batch.to("cuda:0")
    pred = model(batch)
    loss = loss_fct(pred, batch.y, batch.pert, ctrl=g.ctrl_expression, dict_filter=g.dict_filter, direction_lambda=0.1)
    loss.backward()
    if (step + 1) % 8 == 0: opt.step(); opt.zero_grad()
    torch.cuda.synchronize(); times.append(time.time() - s)
peak_train = torch.cuda.max_memory_allocated() / 1e9
model.eval(); etimes = []
with torch.no_grad():
    for step, batch in enumerate(g.dataloader["test_loader"]):
        if step >= N: break
        torch.cuda.synchronize(); s = time.time(); batch.to("cuda:0"); model(batch); torch.cuda.synchronize(); etimes.append(time.time() - s)
ntrain = len(g.dataloader["train_loader"].dataset); nval = len(pd_.dataloader["val_loader"].dataset); ntest = len(pd_.dataloader["test_loader"].dataset)
st, se = float(np.median(times[3:])), float(np.median(etimes[3:]))
import resource
out = {"data_load_s": t_data, "model_init_s": t_init, "train_step_s_median": st, "eval_step_s_median": se,
       "peak_vram_gb_train_bs16": peak_train, "peak_vram_gb_total": torch.cuda.max_memory_allocated() / 1e9,
       "n_train_cells": ntrain, "n_val_cells": nval, "n_test_cells": ntest, "params_trainable": ntr, "params_total": ntot,
       "peak_rss_gb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6}
ep_min = (ntrain / 16 * st + nval / 16 * se) / 60
out["epoch_minutes_est_1gpu"] = ep_min
out["run_hours_est_16ep"] = (16 * ep_min + ntest / 16 * se / 60) / 60
print("RBA_TIMING", json.dumps(out), flush=True)
