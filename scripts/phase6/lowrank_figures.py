#!/usr/bin/env python
"""Phase 6 §3.4 の図。results/phase6/lowrank/*.tsv を読んで 2 枚組の図を描く。

A: ε の**厳密な直交分解**（遺伝子加法部分空間 col(M) とその直交補空間）
B: 「131 組の行列を低ランク近似できる」ことと「未観測ペアを予測できる」ことの桁違いの差
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path("/home/ubuntu/rba-experiments/results/phase6/lowrank")
TEXT, TEXT2, GRID = "#1a1a1a", "#555555", "#d9d9d9"
C_PAR, C_PERP = "#4c72b0", "#dd8452"


def main():
    D = pd.read_csv(OUT / "lowrank_orthogonal_decomposition.tsv", sep="\t")
    T = pd.read_csv(OUT / "lowrank_insample_vs_outofsample.tsv", sep="\t")

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 3.8))

    # ---- A -----------------------------------------------------------------
    ax = axes[0]
    labels = {"eps_observed_pseudobulk": "observed ε\n(131 × 5,045)",
              "eps_true_noise_corrected": "noise-corrected ε_true\n(split-half cross-product)",
              "isotropic_null_reference": "isotropic null\n(= rank(M)/131)"}
    rows = [r for r in D.itertuples() if r.matrix in labels]
    y = range(len(rows))
    par = [r.proj_frac for r in rows]
    per = [r.perp_frac for r in rows]
    ax.barh(list(y), par, color=C_PAR, height=0.55,
            label="in gene-additive subspace col(M)")
    ax.barh(list(y), per, left=par, color=C_PERP, height=0.55,
            label="orthogonal complement")
    for i, (a, b) in enumerate(zip(par, per)):
        ax.text(a / 2, i, f"{a*100:.1f}%", ha="center", va="center", color="white", fontsize=9)
        ax.text(a + b / 2, i, f"{b*100:.1f}%", ha="center", va="center", color="white", fontsize=9)
    ax.set_yticks(list(y))
    ax.set_yticklabels([labels[r.matrix] for r in rows], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("fraction of squared Frobenius norm", fontsize=9, color=TEXT2)
    ax.set_title("A  Exact orthogonal decomposition of ε (sums to 100%)",
                 fontsize=10, color=TEXT, loc="left")
    ax.legend(fontsize=7.5, frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.22), ncol=2)

    # ---- B -----------------------------------------------------------------
    ax = axes[1]
    ax.plot(T["rank"], T["insample_frac_var_noise_corrected"], "o-", color="#55a868",
            label="in-sample: rank-k fit of the observed matrix (noise-corrected)")
    ax.plot(T["rank"], T["insample_frac_var_observed"], "s--", color="#8fbc8f",
            label="in-sample: rank-k fit of the observed matrix (uncorrected)")
    ax.plot(T["rank"], T["crossfit_r2_true"], "^-", color=C_PAR,
            label="cross-fit R²_true of rank-k shrinkage (all 131 pairs seen)")
    ax.plot(T["rank"], T["oos_eps_r2_best_over_lambda"], "v-", color="#c44e52",
            label="out-of-sample ε R² for unseen pairs (best λ, chosen on test)")
    ax.axhline(0, color=GRID, lw=0.8)
    ax.set_xscale("log")
    ax.set_xticks([1, 2, 3, 5, 10, 20, 46, 73, 131])
    ax.set_xticklabels([1, 2, 3, 5, 10, 20, 46, 73, 131], fontsize=8)
    ax.set_ylim(-0.05, 1.05)
    ax.set_xlabel("rank k", fontsize=9, color=TEXT2)
    ax.set_ylabel("fraction of ε explained", fontsize=9, color=TEXT2)
    ax.set_title("B  Approximating 131 observed pairs ≠ predicting unseen pairs",
                 fontsize=10, color=TEXT, loc="left")
    ax.annotate("out-of-sample stays at ~0\n(max +0.0025 over all rank × λ)",
                xy=(10, 0.0016), xytext=(2.2, 0.21), fontsize=7.5, color="#c44e52",
                arrowprops=dict(arrowstyle="->", color="#c44e52", lw=0.8))
    ax.legend(fontsize=6.8, frameon=False, loc="upper left", bbox_to_anchor=(0.02, 0.99))

    for a in axes:
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            a.spines[s].set_color(GRID)
        a.tick_params(colors=TEXT2, labelsize=8, length=3, width=0.8)
        a.set_axisbelow(True)

    fig.text(0.0, -0.20,
             "Norman2019 (GEARS preprocessing), 131 double perturbations x 5,045 genes. "
             "col(M) = span of the 73 perturbed genes' main effects, rank(M) = 71. "
             "Panels A and B use different denominators: A is a norm ratio, B's cross-fit curve is a score.",
             fontsize=7, color=TEXT2, ha="left")
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"lowrank_interpretation.{ext}", bbox_inches="tight",
                    facecolor="white", dpi=160)
    print("saved")


if __name__ == "__main__":
    main()
