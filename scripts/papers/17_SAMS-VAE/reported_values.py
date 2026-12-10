"""Reported values for Fig. 4 left (norman-ood) from the authors' precomputed per-run metrics
(s3://insitro-research-2023-sams-vae/norman_ood/norman_ood_results.csv, anonymous HTTPS),
using exactly the filters / aggregation of paper/experiments/norman_ood/figures.ipynb cells 7-12.
Usage: python reported_values.py <results.csv> <out_dir>"""
import sys
from pathlib import Path
import pandas as pd

src, out = sys.argv[1], Path(sys.argv[2])
results = pd.read_csv(src)
# figures.ipynb cell 7-9: relative IWELBO vs SAMS-VAE correlated, f=0, same split and n_layers
b = results[(results.model == "sams_vae_correlated") & (results.mean_field_encoder == False)
            & (results.encode_unique == False) & (results.frac_combinations_train == 0)]
b = b[["split_seed", "n_layers", "val/IWELBO", "test/IWELBO"]].rename(
    columns={"val/IWELBO": "val/IWELBO_baseline", "test/IWELBO": "test/IWELBO_baseline"})
r = results.merge(b, on=["split_seed", "n_layers"])
r["test/IWELBO_relative"] = r["test/IWELBO"] - r["test/IWELBO_baseline"]
# cell 10 + cell 12 (bar plot filter)
c = r[(r.n_layers == 1) & (r.mean_field_encoder != True)]
c = c[((c.encode_unique == False) | (c.model == "svae+"))
      & c.model.isin(["sams_vae_correlated", "cpa_vae", "conditional_vae", "svae+"])]
cols = ["test/IWELBO", "test/IWELBO_relative", "ATE_pearsonr-test", "ATE_pearsonr_top20-test", "val/IWELBO"]
per_run = c[["model", "frac_combinations_train", "split_seed", "path", "best_checkpoint_path"] + cols]\
    .sort_values(["model", "frac_combinations_train", "split_seed"])
per_run.to_csv(out / "reported_per_split.tsv", sep="\t", index=False)
agg = c.groupby(["model", "frac_combinations_train"])[cols].agg(["mean", "std", "count"])
agg.columns = ["|".join(x) for x in agg.columns]
agg.reset_index().to_csv(out / "reported_fig4_left.tsv", sep="\t", index=False)
print(agg[[k for k in agg.columns if k.startswith(("ATE_pearsonr-test", "test/IWELBO_relative"))]].round(3).to_string())
