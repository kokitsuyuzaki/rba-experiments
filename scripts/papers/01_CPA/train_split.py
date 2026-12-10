"""Train CPA on one Norman split exactly as theislab/cpa-reproducibility seml/norman_splits.py (d5d1e56),
with the seml/sacred wrapper and cluster paths removed (no other change). CPA code: facebookresearch/CPA @ 50e283a
(put on PYTHONPATH). Usage: python train_split.py SPLIT_INT SAVE_DIR [MAX_EPOCHS] [MAX_MINUTES]
MAX_EPOCHS/MAX_MINUTES default to the original 2000 / 240; smaller values are only for the timing test."""
import sys, time, json, resource
import numpy as np
import scanpy as sc
import torch
import cpa

np.random.seed(420)  # as in norman_splits.py L9
split_key_int = int(sys.argv[1]); save_dir = sys.argv[2].rstrip("/") + "/"
max_epochs = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
max_minutes = float(sys.argv[4]) if len(sys.argv) > 4 else 2 * 120
DATA = "/data/rba/processed/01_CPA/Norman2019_prep_new.h5ad"
print("torch", torch.__version__, "cuda", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
t0 = time.time()
adata = sc.read(DATA)
cpa_api = cpa.api.API(
    adata, perturbation_key='condition', covariate_keys=['cell_type'], dose_key='dose_val',
    split_key=f'split{split_key_int}', loss_ae='gauss', doser_type='linear', decoder_activation='ReLU',
    patience=500, only_parameters=False, save_dir=save_dir,
    hparams={'adversary_depth': 1, 'adversary_width': 128, 'adversary_lr': 1e-3, 'adversary_wd': 1e-8,
             'adversary_steps': 3, 'autoencoder_depth': 2, 'autoencoder_width': 512, 'autoencoder_lr': 6e-4,
             'autoencoder_wd': 1e-8, 'batch_size': 256, 'dim': 64, 'dosers_depth': 3, 'dosers_width': 128,
             'dosers_lr': 6e-4, 'dosers_wd': 1e-8, 'penalty_adversary': 33, 'reg_adversary': 45, 'step_size_lr': 45.},
)
print("setup_sec", round(time.time() - t0, 1))
t1 = time.time()
cpa_api.train(filename=f"model_split{split_key_int}.pt", run_eval=True, max_epochs=max_epochs, max_minutes=max_minutes)
h = cpa_api.model.history
summary = {"split": split_key_int, "epochs_run": len(h["epoch"]), "train_sec": round(time.time() - t1, 1),
           "elapsed_time_min_history": h.get("elapsed_time_min"),
           "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else None,
           "peak_rss_gb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6,
           "last_ood_r2": h["ood"][-1] if "ood" in h else None}
print("SUMMARY", json.dumps(summary))
json.dump(summary, open(f"{save_dir}summary_split{split_key_int}.json", "w"))
