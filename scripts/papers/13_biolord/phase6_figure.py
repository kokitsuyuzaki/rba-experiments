"""Phase 6 C1: figures for the 13 biolord ablations (reads results/phase6/13_biolord/*.tsv)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path("/home/ubuntu/rba-experiments/results/phase6/13_biolord")
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
NM = pd.read_csv(OUT / "normalized_mse.tsv", sep="\t")

SG = ["combo_seen0", "combo_seen1", "combo_seen2", "unseen_single"]
SGL = ["seen0\n(2 unseen)", "seen1\n(1 unseen)", "seen2\n(0 unseen)", "unseen_single"]
PANEL_A = [("ABL0 original[seed42]", "biolord (original)", "#4878cf"),
           ("ABL1 GO-zero[seed42]", "ABL1 GO removed", "#d65f5f"),
           ("ABL2 GO-shuffle[perm1]", "ABL2 GO shuffled (perm1)", "#ee854a"),
           ("ABL3 lin-decoder[seed42]", "ABL3 linear decoder", "#6acc64"),
           ("ABL3b lin-all[seed42]", "ABL3b fully linear path", "#956cb4")]
PANEL_B = PANEL_A + [("GEARS", "GEARS", "#8c8c8c"),
                     ("Additive-Single[train]", "Additive-Single [train]", "#000000"),
                     ("Additive-Regression[train]", "Additive-Regression [train]", "#555555")]


def bars(ax, df, methods, groups, glabels, title):
    w = 0.8 / len(methods)
    for i, (m, lab, col) in enumerate(methods):
        mu, sd = [], []
        for g in groups:
            d = df[(df.subgroup == g) & (df.method == m)].nmse
            mu.append(d.mean())
            sd.append(d.std())
        x = np.arange(len(groups)) + i * w - 0.4 + w / 2
        ax.bar(x, mu, w, yerr=sd, capsize=2, label=lab, color=col, edgecolor="black", linewidth=0.3,
               error_kw={"linewidth": 0.7})
    ax.axhline(1.0, color="black", ls="--", lw=0.8)
    ax.text(len(groups) - 0.45, 1.02, "no-perturbation baseline", fontsize=6, ha="right")
    ax.set_xticks(np.arange(len(groups)))
    ax.set_xticklabels(glabels, fontsize=7)
    ax.set_ylabel("normalized MSE (top-20 DE)\nlower is better", fontsize=7)
    ax.set_title(title, fontsize=8)
    ax.tick_params(labelsize=7)


fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.6))
a = NM[NM.set == "all [original normaliser]"]
bars(axes[0], a, PANEL_A, SG, SGL, "All test conditions, original normaliser\n(Extended Data Fig. 2b conditions)")
axes[0].legend(fontsize=6, frameon=False, ncol=1)

b = NM[NM.set == "Additive-Single applicable [train]"]
bars(axes[1], b, PANEL_B, ["combo_seen2"], ["seen2, Additive-applicable\n(64 condition-splits)"],
     "Additive-applicable seen2 subset [train scope]")
axes[1].legend(fontsize=6, frameon=False, ncol=1)
fig.suptitle("Phase 6 C1 — 13 biolord ablations under the original evaluation conditions", fontsize=9)
fig.tight_layout()
for ext in ("png", "svg"):
    fig.savefig(FIG / f"ablation_c1_biolord.{ext}", dpi=180, bbox_inches="tight")
print("saved", FIG)
