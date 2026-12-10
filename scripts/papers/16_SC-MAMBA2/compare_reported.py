"""報告値参照比較 for 16 SC-MAMBA2 Fig. 4a: reported values (read from the vector figure) vs additive models
(original split + original evaluation code). Also condition-level bootstrap CIs of the additive subgroup means
(10,000 resamples; only for describing the additive values - the reported values have no condition-level data).
Optionally adds RBA-reproduced SC-MAMBA2 values (per-condition table) if given.
Usage: python compare_reported.py <results dir> [reproduced_per_condition.tsv]"""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = sys.argv[1]
rep = pd.read_csv(f"{R}/fig4a_reported_values.tsv", sep="\t")
per = pd.read_csv(f"{R}/additive/additive_per_condition.tsv", sep="\t")
repro = pd.read_csv(sys.argv[2], sep="\t") if len(sys.argv) > 2 else None
rng = np.random.default_rng(0)
rows = []
for (scope, meth, sg), g in per.groupby(["info_scope", "method", "subgroup"]):
    for m in ("pearson_delta", "pearson_delta_de"):
        v = g[m].to_numpy(); bs = rng.choice(v, (10000, len(v))).mean(1)
        rows.append({"panel": sg, "metric": m, "method": f"{meth} ({scope})", "value": v.mean(), "n_conditions": len(v),
                     "ci_low": np.quantile(bs, .025), "ci_high": np.quantile(bs, .975), "source": "RBA additive"})
add = pd.DataFrame(rows)
rep2 = rep.assign(source="reported (read from Fig. 4a vector graphics)", n_conditions=np.nan)[["panel", "metric", "method", "value", "n_conditions", "source"]]
tab = pd.concat([rep2, add], ignore_index=True)
if repro is not None:
    rr = []
    for (meth, sg), g in repro.groupby(["method", "subgroup"]):
        for m in ("pearson_delta", "pearson_delta_de"):
            rr.append({"panel": sg, "metric": m, "method": meth, "value": g[m].mean(), "n_conditions": len(g), "source": "RBA reproduction"})
    tab = pd.concat([tab, pd.DataFrame(rr)], ignore_index=True)
tab.to_csv(f"{R}/fig4a_reported_vs_additive.tsv", sep="\t", index=False)

panels = ["Average", "Seen0", "Seen1", "Seen2", "Single Unseen"]
meths = ["GEARS", "scFoundation", "scGPT", "SC-MAMBA2", "Additive-Single (train)", "Additive-Regression (train)",
         "Additive-Single (train+val)", "Additive-Regression (train+val)"]
cols = ["#87CEEB", "#F5DEB3", "#20B2AA", "#F08080", "#555555", "#999999", "#555555", "#999999"]
hatch = ["", "", "", "", "", "", "//", "//"]
fig, axs = plt.subplots(1, 5, figsize=(13, 3.4), sharey=True)
for ax, p in zip(axs, panels):
    for mi, met in enumerate(("pearson_delta", "pearson_delta_de")):
        for k, (me, c, h) in enumerate(zip(meths, cols, hatch)):
            r = tab[(tab.panel == p) & (tab.metric == met) & (tab.method == me)]
            x = mi * 10 + k
            if len(r):
                ax.bar(x, r.value.iloc[0] - 0.2, bottom=0.2, color=c, hatch=h, edgecolor="white" if not h else "k", lw=0.3)
                if "Additive" in me:
                    ax.errorbar(x, r.value.iloc[0], yerr=[[r.value.iloc[0] - r.ci_low.iloc[0]], [r.ci_high.iloc[0] - r.value.iloc[0]]], color="k", lw=0.6)
            elif "Additive" in me:
                ax.text(x, 0.22, "n/a", rotation=90, fontsize=5, ha="center", va="bottom")
    ax.set_title(p, fontsize=9); ax.set_xticks([3.5, 13.5]); ax.set_xticklabels(["pearson_delta", "pearson_delta_de"], fontsize=7, rotation=20)
    ax.set_ylim(0.2, 1.0)
axs[0].set_ylabel("Value")
from matplotlib.patches import Patch
fig.legend([Patch(facecolor=c, hatch=h, edgecolor="k" if h else c) for c, h in zip(cols, hatch)], meths, ncol=4, fontsize=7, loc="lower center", frameon=False)
fig.suptitle("SC-MAMBA2 Fig. 4a: reported values (read from figure) + additive models on the original split (cell-gears 0.0.2, seed 1)\n"
             "additive: Seen2 only applicable (train 14/18, train+val 18/18); n/a = not applicable; bars = means over applicable conditions", fontsize=8)
fig.tight_layout(rect=(0, 0.1, 1, 0.9))
fig.savefig(f"{R}/figures/fig4a_reported_plus_additive.png", dpi=110); fig.savefig(f"{R}/figures/fig4a_reported_plus_additive.svg")
print(tab[tab.panel.isin(["Seen2", "Average"])].round(4).to_string())
