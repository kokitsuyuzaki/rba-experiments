"""GEARS baseline for 04 scGPT Supp Table 6 (Norman). cell-gears 0.0.2 (same version / data dir / split file as scGPT run).
scGPT paper does not report GEARS hyperparameters ("all models trained with the same setting" in preprint v2 4.7, details
unconfirmed) -> GEARS 0.0.2 defaults (model_initialize defaults, train(epochs=20, lr=1e-3), batch 32 / test 128 as in GEARS README).
Evaluation: scGPT compute_perturbation_metrics (same function as for scGPT). Usage: python run_gears_baseline.py <save_dir> <seed>"""
import sys, os, json, random, time
from pathlib import Path
import numpy as np, torch
save_dir, seed = Path(sys.argv[1]), int(sys.argv[2])
save_dir.mkdir(parents=True, exist_ok=True)
random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
from gears import PertData, GEARS
from gears.inference import evaluate
sys.path.insert(0, "/data/rba/runs/04_scGPT/code")
from scgpt.utils import compute_perturbation_metrics
pert_data = PertData("/data/rba/processed/04_scGPT")
pert_data.load(data_name="norman")
pert_data.prepare_split(split="simulation", seed=1)
pert_data.get_dataloader(batch_size=32, test_batch_size=128)
g = GEARS(pert_data, device="cuda")
g.model_initialize(hidden_size=64)
t0 = time.time(); g.train(epochs=20, lr=1e-3); dt = time.time() - t0
print(f"[RBA] train seconds {dt:.0f} peak_vram_gb {torch.cuda.max_memory_allocated()/1e9:.2f}")
ctrl = pert_data.adata[pert_data.adata.obs["condition"] == "ctrl"]
for split in ("test", "val"):
    res = evaluate(pert_data.dataloader[f"{split}_loader"], g.best_model, False, "cuda")
    if split == "test":
        m = compute_perturbation_metrics(res, ctrl); print("[RBA] test", m)
        json.dump({k: float(v) for k, v in m.items()}, open(save_dir / "test_metrics.json", "w"))
    pc = res["pert_cat"]; conds = np.unique(pc)
    np.savez_compressed(save_dir / f"{split}_condition_means.npz", conditions=conds,
                        pred_mean=np.stack([res["pred"][pc == c].mean(0) for c in conds]).astype(np.float32),
                        truth_mean=np.stack([res["truth"][pc == c].mean(0) for c in conds]).astype(np.float32),
                        n_cells=np.array([(pc == c).sum() for c in conds]))
torch.save(g.best_model.state_dict(), save_dir / "best_model.pt")
