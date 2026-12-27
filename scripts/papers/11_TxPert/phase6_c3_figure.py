"""Phase 6 C3 (11 TxPert) — small figure: the Additive-Baseline definition ablation by subgroup.

Bars: V1 (official, global-mean-delta substitution), V2 (substitution-free condition subset),
V3 (substitution replaced by a zero delta). Dashed lines: digitized reported values (Fig. 11),
which are NOT re-aggregated on the V2 subset and are therefore marked as a different condition set.
Usage: python phase6_c3_figure.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path("/home/ubuntu/rba-experiments")
OUT = ROOT / "results/phase6/11_TxPert"
s = pd.read_csv(OUT / "subgroup_summary.tsv", sep="\t")
p = s[s.seed == "mean_sd_over_5_splits"].set_index("subgroup")
rep = pd.read_csv(ROOT / "results/11_TxPert/reported_values_digitized.tsv", sep="\t")
rep11 = rep[rep.figure == "Fig11"].set_index(["panel", "method"])["value_digitized"]

sgs = ["combo_seen2", "combo_seen1", "combo_seen0", "unseen_single", "all_test"]
labels = ["combo_seen2\n(Both)", "combo_seen1\n(One)", "combo_seen0\n(None)", "unseen_single", "all test\n(Overall)"]
panels = {"combo_seen2": "both_singles_seen", "combo_seen1": "one_single_seen",
          "combo_seen0": "no_single_seen", "all_test": "overall"}
series = [("V1_all_mean", "V1 global (official)", "#4C72B0"),
          ("V2_no_sub_only_mean", "V2 no-substitution subset", "#55A868"),
          ("V3_all_mean", "V3 zero fallback", "#C44E52")]

fig, ax = plt.subplots(figsize=(8.2, 4.0))
x = np.arange(len(sgs))
w = 0.26
ncol = {"V1_all_mean": "n_all_mean", "V2_no_sub_only_mean": "n_no_substitution_mean",
        "V3_all_mean": "n_all_mean"}
for i, (col, lab, c) in enumerate(series):
    v = [p.loc[sg, col] if sg in p.index else np.nan for sg in sgs]
    e = [p.loc[sg, col.replace("_mean", "_std")] if sg in p.index else np.nan for sg in sgs]
    ax.bar(x + (i - 1) * w, v, w, yerr=e, capsize=2, label=lab, color=c)
    # mean number of conditions behind each bar: the V2 bar is a *subset*, never the full panel
    for j, sg in enumerate(sgs):
        n = p.loc[sg, ncol[col]] if sg in p.index else np.nan
        if np.isnan(n) or np.isnan(v[j]):
            continue
        ax.annotate(f"n={n:g}", (j + (i - 1) * w, -0.13), fontsize=5.5, ha="center", color=c)
for j, sg in enumerate(sgs):
    pn = panels.get(sg)
    if pn is None:
        continue
    for meth, st in [("TxPert", "--"), ("General_baseline", ":")]:
        try:
            y = float(rep11.loc[(pn, meth)])
        except (KeyError, ValueError):
            continue
        ax.plot([j - 1.6 * w, j + 1.6 * w], [y, y], st, color="k", lw=1.2)
        ax.annotate(f"{meth.split('_')[0]} {y:.3f}", (j + 1.6 * w, y), fontsize=5.5,
                    ha="right", va="bottom")
ax.set_xticks(x, labels, fontsize=8)
ax.set_ylabel("Pearson $\\Delta$ (official gspp metric, condition mean)")
ax.set_title("11 TxPert: ablation of the ORIGINAL Additive Baseline's definition\n"
             "(mean $\\pm$ SD over 5 GEARS splits; dashed = digitized reported values, different condition set)",
             fontsize=9)
ax.legend(fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 0.06), framealpha=0.95)
ax.axhline(0, color="grey", lw=0.6)
ax.set_ylim(-0.18, 1.02)
fig.tight_layout()
for ext in ("png", "svg"):
    fig.savefig(OUT / f"ablation_c3_subgroups.{ext}", dpi=160)
print("wrote", OUT / "ablation_c3_subgroups.png")
