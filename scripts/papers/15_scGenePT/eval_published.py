"""RBA: re-evaluate the published seed-42 Norman checkpoints (S3) with the official evaluate-perturbation.py path.

Replicates evaluate-perturbation.py __main__ (load_dataloader -> load_trained_scgenept_model [flash-attn disabled,
as the official script does] -> compute_test_metrics), plus saves per-condition outputs (see train_eval.py).
Usage (cwd=/data/rba/processed/15_scGenePT):
  python eval_published.py <model_type> <ckpt_path> <models_dir/> <out_dir>
"""
import json, os, sys, time
REPO = "/data/rba/raw/scgenept_repo/repo"
sys.path.insert(0, REPO)
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts/papers/15_scGenePT")
import torch
import train as T
import utils.evaluation as E
from utils.data_loading import *        # noqa
from utils.scgpt_config import *        # noqa
from pathlib import Path
import train_eval as RE                 # capture wrapper + save_condition_outputs

if __name__ == "__main__":
    model_type, ckpt, models_dir, out_dir = sys.argv[1:5]
    device = "cuda:0"
    save_dir = Path(out_dir); T.make_output_dirs(save_dir)
    t0 = time.time()
    # NOTE: in cell-gears 0.0.2 get_dataloader() builds the TEST loader with `batch_size` (1st arg), not test_batch_size.
    # Official evaluate-perturbation.py: batch 64. RBA_EVAL_BS overrides it (deviation, recorded) only if needed.
    EVAL_BS = int(os.environ.get("RBA_EVAL_BS", "64"))
    pert_data = T.load_dataloader("norman", EVAL_BS, 64, split="simulation")
    model, gene_ids = load_trained_scgenept_model(pert_data.adata, model_type, models_dir, ckpt, device, verbose=False)
    model.to(device)
    m = E.compute_test_metrics(pert_data, model, "test", save_dir, device, INCLUDE_ZERO_GENE, gene_ids)
    (save_dir / "metrics/test/test_metrics_detailed.json").write_text(json.dumps(m))
    RE.save_condition_outputs(pert_data, RE._CAPTURE["res"], str(save_dir / "rba_published"))
    info = {"model_type": model_type, "ckpt": ckpt, "seconds": time.time() - t0,
            "peak_gpu_mem_gb": torch.cuda.max_memory_allocated() / 1e9}
    (save_dir / "rba_run_info.json").write_text(json.dumps(info, indent=2))
    print("RBA_DONE", json.dumps(info))
