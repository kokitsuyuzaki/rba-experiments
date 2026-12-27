#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Phase 6: build manuscript main Figure 4 (non-additive effects).

Figures 1, 2, 3, 5 and 6 are built by scripts/phase6/make_figures.py, whose style
conventions (Okabe-Ito palette, 7 pt base font, 180 mm canvas, PNG/SVG/PDF at dpi=600)
this script imports rather than duplicates.

Usage
-----
    /data/conda/envs/rba-additive/bin/python scripts/phase6/make_figure4.py

Rules followed (CLAUDE.md, docs/subagent_brief.md)
-------------------------------------------------
* No number is computed here that is not already present in a TSV under results/.  The
  only arithmetic is selection, unit conversion for display, and the median/quartiles of
  the per-combination ratio column in panel (a), which the audit reports directly.
* Every plotted value is written verbatim to manuscript/tables/figure_source_data/.
* No existing file under results/ or docs/ is modified.
* All labels are English (no Japanese font is installed in this environment).

Panels
------
a  Magnitude of the non-additive effect: distribution of ||eps||_2 / ||delta_A+delta_B||_2
   over the 131 decomposable Norman2019 combinations, on three preprocessing scales, with
   the cos(additive, eps) < 0 fact annotated.
b  Predictability: the eps skill score for each of the 14 audited method variants, with the
   naive interval and the combination-clustered interval side by side.  The point of the
   panel is that the verdict is unchanged while the intervals widen.
c  Reference point: for scLAMBDA, the only method with all 234 conditions stored, the score
   against observed singles (a) and against the model's own predicted singles (b), split by
   how many of the two constituent singles are in the training set.
d  Low-rankness in sample versus out of sample: the fraction of variance a rank-k truncation
   of the observed eps matrix captures, against the cross-fitted and held-out scores for the
   same k.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_figures import C, FULL_W, MM, dump, save  # noqa: E402  (shared style)

ROOT = Path(__file__).resolve().parents[2]
P4 = ROOT / "results" / "phase4"
P6 = ROOT / "results" / "phase6"


def _read(path: Path) -> pd.DataFrame:
    assert path.exists(), f"missing input: {path}"
    return pd.read_csv(path, sep="\t")


# --------------------------------------------------------------------------------------
# panel a — magnitude
# --------------------------------------------------------------------------------------
def panel_a(ax) -> pd.DataFrame:
    eff = _read(P4 / "nonadditive" / "effect_table_norman_gears_all_scales.tsv")
    summ = _read(P4 / "nonadditive" / "scale_dependence_summary.tsv")

    # Scale order as reported in docs/phase4c_nonadditive_effect.md.
    order = [s for s in ("lognorm", "raw_counts", "cpm") if s in set(eff["scale"])]
    order += [s for s in sorted(set(eff["scale"])) if s not in order]

    data, rows = [], []
    for scale in order:
        v = eff.loc[eff["scale"] == scale, "ratio_l2"].dropna().to_numpy()
        data.append(v)
        srow = summ.loc[summ["scale"] == scale]
        rows.append(
            {
                "scale": scale,
                "n_combinations": int(v.size),
                "median_ratio_l2": float(np.median(v)),
                "q25": float(np.percentile(v, 25)),
                "q75": float(np.percentile(v, 75)),
                "frac_ratio_gt1": float(srow["frac ratio_l2>1"].iloc[0]) if len(srow) else np.nan,
                "median_cos_additive_eps": float(srow["median cos(additive,eps)"].iloc[0])
                if len(srow)
                else np.nan,
                "frac_cos_lt0": float(srow["frac cos<0"].iloc[0]) if len(srow) else np.nan,
            }
        )
    src = pd.DataFrame(rows)

    parts = ax.violinplot(data, showextrema=False, widths=0.75)
    cycle = [C["blue"], C["orange"], C["green"], C["sky"], C["purple"]]
    for body, col in zip(parts["bodies"], cycle):
        body.set_facecolor(col)
        body.set_alpha(0.45)
        body.set_edgecolor(col)
        body.set_linewidth(0.6)
    for i, v in enumerate(data, start=1):
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        ax.plot([i, i], [q1, q3], color=C["black"], lw=1.2, solid_capstyle="butt", zorder=3)
        ax.plot([i], [med], marker="o", ms=3.0, color=C["black"], zorder=4)
        ax.annotate(
            f"{med:.3f}",
            (i, med),
            textcoords="offset points",
            xytext=(7, -1),
            fontsize=6,
            color=C["black"],
        )

    ax.axhline(1.0, color=C["grey"], lw=0.6, ls=":")
    ax.annotate(
        "eps as large as the additive main effects",
        (0.98, 1.0),
        xycoords=("axes fraction", "data"),
        textcoords="offset points",
        xytext=(0, 3),
        fontsize=5.4,
        color=C["grey"],
        ha="right",
    )
    ax.set_xticks(range(1, len(order) + 1))
    ax.set_xticklabels([s.replace("_", " ") for s in order])
    ax.set_ylabel(r"$\|\varepsilon\|_2\ /\ \|\delta_A+\delta_B\|_2$")
    ax.set_title("a  Non-additive effects are not small", loc="left", fontweight="bold")
    ax.set_ylim(0, 2.45)
    cos_med = src["median_cos_additive_eps"].iloc[0]
    frac = src["frac_cos_lt0"].iloc[0]
    ax.annotate(
        f"median cos($\\delta_A$+$\\delta_B$, $\\varepsilon$) = {cos_med:.3f}\n"
        f"({frac*100:.0f}% of combinations negative):\n"
        "the two components do not add in norm",
        (0.02, 0.985),
        xycoords="axes fraction",
        va="top",
        fontsize=5.4,
        color=C["verm"],
    )
    return src


# --------------------------------------------------------------------------------------
# panel b — predictability, naive vs clustered intervals
# --------------------------------------------------------------------------------------
def panel_b(ax) -> pd.DataFrame:
    df = _read(P6 / "nonadditive" / "t1_variant_units_and_cluster_ci.tsv")
    df = df.sort_values("eps_r2_mean", ascending=True).reset_index(drop=True)
    src = df[
        [
            "variant",
            "paper",
            "algorithm",
            "n_rows",
            "n_unique_conditions",
            "rows_per_condition",
            "eps_r2_mean",
            "eps_r2_lo_naive",
            "eps_r2_hi_naive",
            "eps_r2_lo_cluster",
            "eps_r2_hi_cluster",
            "n_clusters",
        ]
    ].copy()
    src["ci_width_naive"] = src["eps_r2_hi_naive"] - src["eps_r2_lo_naive"]
    src["ci_width_cluster"] = src["eps_r2_hi_cluster"] - src["eps_r2_lo_cluster"]
    src["ci_widening_factor"] = src["ci_width_cluster"] / src["ci_width_naive"]

    y = np.arange(len(src))
    ax.hlines(
        y + 0.16,
        src["eps_r2_lo_naive"],
        src["eps_r2_hi_naive"],
        color=C["lgrey"],
        lw=2.6,
        label="95% CI, method x condition rows (as previously reported)",
    )
    ax.hlines(
        y - 0.16,
        src["eps_r2_lo_cluster"],
        src["eps_r2_hi_cluster"],
        color=C["blue"],
        lw=2.6,
        label="95% CI, clustered on perturbation combinations",
    )
    ax.plot(src["eps_r2_mean"], y, ls="none", marker="D", ms=3.0, color=C["black"], zorder=4)
    ax.axvline(0.0, color=C["verm"], lw=0.8)
    ax.annotate(
        "Additive-Single",
        (0.0, len(src) - 0.4),
        textcoords="offset points",
        xytext=(3, 0),
        fontsize=5.8,
        color=C["verm"],
        rotation=90,
        va="top",
    )
    ax.set_yticks(y)
    ax.set_yticklabels(
        [f"{str(v)[:34]}  ({int(p):02d})" for v, p in zip(src["variant"], src["paper"])]
    )
    ax.set_ylim(-0.9, len(src) - 0.1)
    ax.set_xlabel(r"skill score for the non-additive component $\varepsilon$")
    ax.set_title(
        "b  No audited variant predicts eps better than assuming it is zero",
        loc="left",
        fontweight="bold",
    )
    ax.set_xlim(-4.5, 0.55)
    worst = src["ci_widening_factor"].max()
    ax.annotate(
        f"14/14 upper bounds below 0 under both schemes;\n"
        f"clustering widens the intervals by up to {worst:.1f}x\n"
        f"(14 variants = 7 algorithms, 7 of 17 studies, 1 experiment)",
        (0.015, 0.965),
        xycoords="axes fraction",
        fontsize=5.6,
        color=C["black"],
        va="top",
    )
    ax.legend(loc="upper left", fontsize=5.6, bbox_to_anchor=(0.015, 0.80))
    assert (src["eps_r2_hi_cluster"] < 0).all(), "panel b caption claims 14/14 but a CI reaches 0"
    return src


# --------------------------------------------------------------------------------------
# panel c — reference point
# --------------------------------------------------------------------------------------
def panel_c(ax) -> pd.DataFrame:
    df = _read(P6 / "nonadditive" / "o4_sclambda_a_vs_b.tsv")
    # One method head and the held-out conditions only: the train/val rows are not the
    # evaluation unit any verdict rests on.
    df = df[(df["method"] == "scLAMBDA (generate)") & (df["condition_role"] == "test")]
    df = df.dropna(subset=["eps_r2_mean"]).copy()
    src = df[
        [
            "method",
            "condition_role",
            "n_singles_in_train",
            "reference",
            "n_rows",
            "n_unique_conditions",
            "eps_r2_mean",
            "lo_cluster",
            "hi_cluster",
            "n_clusters",
        ]
    ].sort_values(["n_singles_in_train", "reference"])

    refs = sorted(src["reference"].unique())
    label = {
        refs[0]: "(a) vs observed single effects",
        refs[1] if len(refs) > 1 else refs[0]: "(b) vs the model's own predicted singles",
    }
    colour = {refs[0]: C["orange"], refs[-1]: C["blue"]}
    xs = sorted(src["n_singles_in_train"].unique())
    for j, ref in enumerate(refs):
        sub = src[src["reference"] == ref].set_index("n_singles_in_train")
        pos = np.arange(len(xs)) + (j - 0.5) * 0.26
        m = sub.loc[xs, "eps_r2_mean"].to_numpy()
        lo = sub.loc[xs, "lo_cluster"].to_numpy()
        hi = sub.loc[xs, "hi_cluster"].to_numpy()
        ax.errorbar(
            pos,
            m,
            yerr=np.vstack([m - lo, hi - m]),
            ls="none",
            marker="o",
            ms=3.4,
            lw=1.2,
            capsize=2.0,
            color=colour[ref],
            label=label.get(ref, ref),
        )
    ax.axhline(0.0, color=C["grey"], lw=0.6, ls=":")
    ax.set_xticks(np.arange(len(xs)))
    ax.set_xticklabels([f"{int(x)} of 2" for x in xs])
    ax.set_xlabel("constituent single perturbations present in the training set")
    ax.set_ylabel(r"skill score for $\varepsilon$")
    ax.set_title(
        "c  Where the singles are present, the\n    reference point does not matter",
        loc="left",
        fontweight="bold",
    )
    ax.set_ylim(-3.45, 0.75)
    ax.legend(loc="lower center", fontsize=5.6)
    both = src[src["n_singles_in_train"] == max(xs)]
    ax.annotate(
        "on the condition set the\nprimary verdict rests on,\nthe two agree",
        (len(xs) - 1, float(both["eps_r2_mean"].max())),
        textcoords="offset points",
        xytext=(-6, -34),
        fontsize=5.4,
        color=C["black"],
        ha="right",
        va="top",
        arrowprops=dict(arrowstyle="-", lw=0.5, color=C["grey"]),
    )
    return src


# --------------------------------------------------------------------------------------
# panel d — low-rankness in sample vs out of sample
# --------------------------------------------------------------------------------------
def panel_d(ax) -> pd.DataFrame:
    df = _read(P6 / "lowrank" / "lowrank_insample_vs_outofsample.tsv")
    dec = _read(P6 / "lowrank" / "lowrank_orthogonal_decomposition.tsv")
    src = df.copy()

    ax.plot(
        src["rank"],
        src["insample_frac_var_noise_corrected"],
        marker="o",
        ms=3.0,
        lw=1.2,
        color=C["blue"],
        label="in sample: variance captured by a rank-k truncation (noise-corrected)",
    )
    ax.plot(
        src["rank"],
        src["crossfit_r2_true"],
        marker="s",
        ms=3.0,
        lw=1.2,
        color=C["green"],
        label="cross-fitted: rank-k shrinkage of the same combinations",
    )
    ax.plot(
        src["rank"],
        src["oos_eps_r2_best_over_lambda"],
        marker="^",
        ms=3.4,
        lw=1.2,
        color=C["verm"],
        label="held out: best score over lambda for unseen combinations",
    )
    ax.axhline(0.0, color=C["grey"], lw=0.6, ls=":")
    ax.set_xscale("log")
    ax.set_xlabel("rank k")
    ax.set_ylabel(r"fraction of variance / $R^2$ for $\varepsilon$")
    ax.set_title(
        "d  A matrix of known combinations is low-rank; unknown combinations\n    are not thereby predictable",
        loc="left",
        fontweight="bold",
    )
    ax.set_ylim(-0.12, 1.62)
    k10 = src.loc[src["rank"] == 10]
    if len(k10):
        ax.annotate(
            f"at k = 10: {float(k10['insample_frac_var_noise_corrected'].iloc[0]):.3f} in sample "
            f"vs {float(k10['oos_eps_r2_best_over_lambda'].iloc[0]):+.5f} held out "
            "(a factor of about 500)",
            (0.28, 0.12),
            xycoords="axes fraction",
            fontsize=5.6,
            color=C["black"],
            va="bottom",
            ha="left",
        )
    row = dec[(dec["correction"] != "none") & (dec["stat"] == "exact_orthogonal")]
    if len(row):
        ax.annotate(
            "exact orthogonal decomposition of the same matrix:\n"
            f"{float(row['proj_frac'].iloc[0])*100:.2f}% lies in the gene-additive space, "
            f"{float(row['perp_frac'].iloc[0])*100:.2f}% outside it\n"
            "(the two shares sum to 100% by construction; this is not a cross-validated score)",
            (0.015, 0.99),
            xycoords="axes fraction",
            fontsize=5.6,
            color=C["black"],
            va="top",
        )
    ax.legend(loc="upper right", fontsize=5.6, ncol=1, bbox_to_anchor=(1.0, 0.82))
    return src


# --------------------------------------------------------------------------------------
def main() -> None:
    fig = plt.figure(figsize=(FULL_W, 195 * MM))
    # Three separate grids: panel b needs a wide left margin for its variant names, the
    # others do not, and a single shared margin would clip panel c.
    gs_top = fig.add_gridspec(1, 2, left=0.085, right=0.985, top=0.930, bottom=0.760, wspace=0.30)
    gs_mid = fig.add_gridspec(1, 1, left=0.245, right=0.985, top=0.690, bottom=0.400)
    gs_bot = fig.add_gridspec(1, 1, left=0.085, right=0.985, top=0.272, bottom=0.055)
    ax_a = fig.add_subplot(gs_top[0, 0])
    ax_c = fig.add_subplot(gs_top[0, 1])
    ax_b = fig.add_subplot(gs_mid[0, 0])
    ax_d = fig.add_subplot(gs_bot[0, 0])

    dump(panel_a(ax_a), "fig4_a")
    dump(panel_c(ax_c), "fig4_c")
    dump(panel_b(ax_b), "fig4_b")
    dump(panel_d(ax_d), "fig4_d")

    save(fig, "fig4")


if __name__ == "__main__":
    main()
