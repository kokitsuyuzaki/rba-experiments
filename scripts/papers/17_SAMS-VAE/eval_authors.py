"""Official eval (eval.evaluate_local_checkpoint, perturbseq, 2500 ATE particles, batch 128) of the 25 authors'
best checkpoints (f=0.75). Writes <ckpt>_test_metrics.csv next to the copies in /data/rba/runs/17_SAMS-VAE/authors_ckpt."""
import time
from pathlib import Path
import eval as E
R = Path("/data/rba/runs/17_SAMS-VAE/authors_ckpt")
for ck in sorted(R.glob("*/best-*.ckpt")):
    if list(ck.parent.glob("*_test_metrics.csv")):
        print("[skip]", ck.parent.name, flush=True); continue
    t = time.time()
    E.evaluate_local_checkpoint(str(ck), "perturbseq", batch_size=128, ate_n_particles=2500)
    print("[done]", ck.parent.name, round(time.time() - t, 1), "s", flush=True)
