"""Train scLAMBDA (official code @1916031, unmodified) on one split and save predictions.
Usage: python train_predict.py SEED [EPOCHS] [OUTTAG]
Follows demos/Norman_tutorial.ipynb (cells 4, 10, 13). Default hyperparameters (paper Methods = code defaults).
Saves to /data/rba/runs/12_scLAMBDA/<OUTTAG>/seed{S}/:
  pred_generate_mean.npy  (generate(n_cells=1000) mean; tutorial evaluation)  [n_cond x genes]
  pred_generate_cells100.npy (first 100 generated cells per condition, float32) [n_cond x 100 x genes]
  pred_predict_mean.npy   (predict(): all control cells through encoder, mean)
  pred_predict_cells100.npy (100 randomly chosen control cells' predictions)
  conditions.txt, meta.json; checkpoint in /data/rba/models/12_scLAMBDA/<OUTTAG>/seed{S}/ckpt.pth
"""
import sys, os, json, time, resource
import numpy as np, pandas as pd, anndata as ad, torch
torch.set_num_threads(8)
sys.path.insert(0, "/data/rba/raw/sclambda/repo")
import sclambda

seed = int(sys.argv[1]); epochs = int(sys.argv[2]) if len(sys.argv) > 2 else 200
tag = sys.argv[3] if len(sys.argv) > 3 else "main"
out = f"/data/rba/runs/12_scLAMBDA/{tag}/seed{seed}"; os.makedirs(out, exist_ok=True)
mpath = f"/data/rba/models/12_scLAMBDA/{tag}/seed{seed}"
t0 = time.time()
gene_embeddings = pd.read_pickle("/data/rba/raw/sclambda/drive/GPT_3_5_gene_embeddings_3-large.pickle")
adata = ad.read_h5ad("/data/rba/raw/sclambda/drive/adata_norman_preprocessed.h5ad")
adata.var.index = adata.var["symbol"]
adata, split = sclambda.utils.data_split(adata, seed=seed)
ref = json.load(open(f"/data/rba/processed/12_scLAMBDA/splits/split_seed{seed}.json"))
assert ref["test_subgroup"] == {k: [str(x) for x in v] for k, v in split["test_subgroup"].items()}, "split mismatch"
t_load = time.time() - t0
model = sclambda.model.Model(adata, gene_embeddings, model_path=mpath, training_epochs=epochs)
torch.cuda.reset_peak_memory_stats()
t1 = time.time(); model.train(); t_train = time.time() - t1
conds = sorted(c for c in adata.obs["condition"].unique() if c != "ctrl")
rng = np.random.default_rng(seed)
ctrl_idx = rng.choice(model.ctrl_x.shape[0], 100, replace=False)
gm, gc, pm, pc = [], [], [], []
t2 = time.time()
with torch.no_grad():
    for c in conds:
        r = model.generate(c, return_type="cells", n_cells=1000)[c].X
        gm.append(r.mean(0)); gc.append(r[:100].astype(np.float32))
        r = model.predict(c, return_type="cells")[c].X
        pm.append(r.mean(0)); pc.append(r[ctrl_idx].astype(np.float32))
t_pred = time.time() - t2
np.save(f"{out}/pred_generate_mean.npy", np.stack(gm)); np.save(f"{out}/pred_generate_cells100.npy", np.stack(gc))
np.save(f"{out}/pred_predict_mean.npy", np.stack(pm)); np.save(f"{out}/pred_predict_cells100.npy", np.stack(pc))
open(f"{out}/conditions.txt", "w").write("\n".join(conds))
meta = {"seed": seed, "epochs": epochs, "model_seed": 1234, "t_load_s": t_load, "t_train_s": t_train, "t_pred_s": t_pred,
        "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9,
        "peak_rss_gb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6,
        "ckpt_bytes": os.path.getsize(f"{mpath}/ckpt.pth"), "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__, "ctrl_idx_for_predict_cells": ctrl_idx.tolist(), "genes": list(map(str, adata.var.index))}
json.dump(meta, open(f"{out}/meta.json", "w"))
print("DONE", {k: v for k, v in meta.items() if k not in ("genes", "ctrl_idx_for_predict_cells")})
