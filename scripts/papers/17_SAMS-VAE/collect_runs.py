"""Collect official eval outputs (results/<name>/test_metrics.csv) of the RBA re-runs into one per-split table.
Relative IWELBO as in figures.ipynb cells 7-9 (minus SAMS-VAE correlated f=0 of the same split, n_layers=1).
Usage: python collect_runs.py <runs_dir> <out_tsv>"""
import sys, json
from pathlib import Path
import pandas as pd

runs, out = Path(sys.argv[1]), Path(sys.argv[2])
names = [l.strip() for l in (runs / "configs/all_runs.txt").read_text().split("\n") if l.strip()]
log = {}
if (runs / "run_log.jsonl").exists():
    for l in (runs / "run_log.jsonl").read_text().splitlines():
        r = json.loads(l)
        if "error" not in r: log[r["name"]] = r
rows = []
for n in names:
    p = runs / "results" / n / "test_metrics.csv"
    model, f, s = n.rsplit("_f", 1)[0], float(n.rsplit("_f", 1)[1].split("_s")[0]), int(n.rsplit("_s", 1)[1])
    row = {"name": n, "model": {"svaeplus": "svae+"}.get(model, model), "frac_combinations_train": f, "split_seed": s,
           "done": p.exists()}
    if p.exists():
        m = pd.read_csv(p, index_col=0).iloc[:, 0]
        for k in ["test/IWELBO", "ATE_pearsonr-test", "ATE_pearsonr_top20-test", "ATE_r2-test", "checkpoint"]:
            row[k] = m.get(k)
        row.update({k: log.get(n, {}).get(k) for k in ["train_sec", "eval_sec", "val_IWELBO", "peak_vram_gb"]})
    rows.append(row)
df = pd.DataFrame(rows)
for k in ["test/IWELBO", "ATE_pearsonr-test", "ATE_pearsonr_top20-test", "ATE_r2-test"]:
    if k in df: df[k] = pd.to_numeric(df[k], errors="coerce")
if "test/IWELBO" in df:
    base = df[(df.model == "sams_vae_correlated") & (df.frac_combinations_train == 0)].set_index("split_seed")["test/IWELBO"]
    df["test/IWELBO_relative"] = df["test/IWELBO"] - df.split_seed.map(base)
df.to_csv(out, sep="\t", index=False)
print(f"{int(df.done.sum())}/{len(df)} runs done")
