"""Smoke / timing job (GPU): (1) official eval of one authors' checkpoint; (2) 1000-step training + official eval."""
import json, time, sys, yaml, torch
from pathlib import Path
import train as T, eval as E
R = Path("/data/rba/runs/17_SAMS-VAE")
out = {}
print("cuda", torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_arch_list(), flush=True)
ck = next((R / "authors_ckpt/blooming-sweep-244").glob("best-*.ckpt"))
t = time.time(); E.evaluate_local_checkpoint(str(ck), "perturbseq", batch_size=128, ate_n_particles=2500)
out["authors_ckpt_eval_sec"] = time.time() - t; print(out, flush=True)
cfg = yaml.safe_load(open(R / "configs_smoke/smoke_sams_vae_correlated_f0.75_s0.yaml"))
torch.cuda.reset_peak_memory_stats()
t = time.time(); T.train(cfg); out["train_1000_steps_sec"] = time.time() - t
out["peak_vram_train_gb"] = torch.cuda.max_memory_allocated() / 1e9
t = time.time(); E.evaluate_local_experiment(str(R / "results" / cfg["name"]), "perturbseq", batch_size=128, ate_n_particles=2500)
out["eval_sec"] = time.time() - t; out["peak_vram_gb"] = torch.cuda.max_memory_allocated() / 1e9
import resource; out["peak_rss_gb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
print(json.dumps(out), flush=True)
(R / "smoke_timing.json").write_text(json.dumps(out, indent=1))
