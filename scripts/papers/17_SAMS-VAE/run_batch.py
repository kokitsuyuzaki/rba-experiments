"""Sequentially train + evaluate a list of runs with the OFFICIAL train.py / eval.py functions (unmodified).
Run from cwd=/data/rba/runs/17_SAMS-VAE with PYTHONPATH=<sams-vae repo> and SAMS_VAE_DATASET_DIR set.
Equivalent to `python train.py --config <cfg>` then `python eval.py results/<name> --perturbseq --batch_size 128
--ate_n_particles 2500` (sweep-eval settings: launch_sweep.evaluate_sweep batch_size=128, 2_launch_sweep_evals.py
perturbseq=1, ate_n_particles=2500). The only addition is a pass-through wrapper around eval.align_adatas that saves
the aligned (data ATE, model ATE) matrices for each run (needed for the Baseline Audit); metrics are unchanged.
After evaluation the periodic (every-2000-step) checkpoints are deleted; the best checkpoint is kept.
Usage: python run_batch.py <run_list.txt | name ...>"""
import json, os, shutil, sys, time, traceback
from pathlib import Path

import yaml
import torch

import train as T
import eval as E

RUNS = Path.cwd()
CFG = RUNS / "configs"
ATE_DIR = RUNS / "ate"; ATE_DIR.mkdir(exist_ok=True)
LOG = RUNS / "run_log.jsonl"


def names_from_args(args):
    out = []
    for a in args:
        p = Path(a)
        out += [l.strip() for l in p.read_text().split("\n") if l.strip()] if p.suffix == ".txt" else [a]
    return out


def run_one(name):
    res_dir = RUNS / "results" / name
    if (res_dir / "test_metrics.csv").exists():
        print(f"[skip] {name}", flush=True); return
    if res_dir.exists():
        shutil.rmtree(res_dir)   # partial run from an interrupted job (train.py would otherwise create name-2)
    config = yaml.safe_load(open(CFG / f"{name}.yaml"))
    rec = {"name": name, "start": time.strftime("%Y-%m-%dT%H:%M:%S")}
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    val_iwelbo = T.train(config)
    rec["train_sec"] = time.time() - t0
    rec["val_IWELBO"] = float(val_iwelbo) if val_iwelbo is not None else None
    rec["peak_vram_gb_train"] = torch.cuda.max_memory_allocated() / 1e9

    captured = {}
    orig = E.align_adatas
    def _capture(a, b):
        a2, b2 = orig(a, b); captured["data"], captured["model"] = a2, b2; return a2, b2
    E.align_adatas = _capture
    t1 = time.time()
    E.evaluate_local_experiment(str(res_dir), "perturbseq", batch_size=128, ate_n_particles=2500)
    E.align_adatas = orig
    rec["eval_sec"] = time.time() - t1
    rec["peak_vram_gb"] = torch.cuda.max_memory_allocated() / 1e9
    captured["model"].write_h5ad(ATE_DIR / f"{name}.model_ate.h5ad")
    ck = res_dir / "checkpoints"
    for f in ck.iterdir():
        if not f.name.startswith("best"):
            f.unlink()
    rec["ckpt_gb"] = sum(f.stat().st_size for f in ck.iterdir()) / 1e9
    rec["end"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(LOG, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(f"[done] {json.dumps(rec)}", flush=True)


if __name__ == "__main__":
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "4")))
    names = names_from_args(sys.argv[1:])
    print(f"{len(names)} runs", flush=True)
    for n in names:
        try:
            run_one(n)
        except Exception:
            traceback.print_exc()
            with open(LOG, "a") as fh:
                fh.write(json.dumps({"name": n, "error": traceback.format_exc()[-2000:]}) + "\n")
