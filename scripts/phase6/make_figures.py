#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Phase 6: build the manuscript main figures (Fig 1, 2, 3, 5, 6).

Figure 4 (non-additive effects) is produced by a different agent and is NOT built here.

Usage
-----
    /data/conda/envs/rba-additive/bin/python scripts/phase6/make_figures.py --fig 1
    /data/conda/envs/rba-additive/bin/python scripts/phase6/make_figures.py --fig all

Rules followed (CLAUDE.md, docs/subagent_brief.md)
-------------------------------------------------
* No number is computed here that is not already present in an existing TSV under
  results/phase4/, results/phase5/ or results/phase6/.  The only arithmetic performed is
  (a) parsing "a/b" applicability strings, (b) re-deriving per-paper rates from
  rank_changes.tsv.gz / nochange_discrimination.tsv.gz with the filters documented in
  docs/phase4a_metric_audit.md, and (c) percentages for display.  Every plotted value is
  written verbatim to manuscript/tables/figure_source_data/fig<N>_<panel>.tsv.
* No existing file under results/ or docs/ is modified.
* All labels are English (no Japanese font available in this environment).
* Okabe-Ito colour-blind-safe palette + hatches + distinct markers, so panels survive
  grayscale printing.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch

# --------------------------------------------------------------------------------------
# paths
# --------------------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
P4 = ROOT / "results" / "phase4"
P5 = ROOT / "results" / "phase5"
P6 = ROOT / "results" / "phase6"
FIGDIR = ROOT / "manuscript" / "figures"
SRCDIR = ROOT / "manuscript" / "tables" / "figure_source_data"

# --------------------------------------------------------------------------------------
# style
# --------------------------------------------------------------------------------------
MM = 1.0 / 25.4
FULL_W = 180 * MM  # 180 mm = full width of a two-column page

# Okabe-Ito
C = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "purple": "#CC79A7",
    "sky": "#56B4E9",
    "verm": "#D55E00",
    "yellow": "#F0E442",
    "grey": "#7F7F7F",
    "lgrey": "#CFCFCF",
    "black": "#000000",
}

plt.rcParams.update(
    {
        "font.size": 7,
        "axes.titlesize": 8,
        "axes.labelsize": 7,
        "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5,
        "legend.fontsize": 6.5,
        "axes.linewidth": 0.6,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 2.5,
        "ytick.major.size": 2.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "legend.frameon": False,
        "hatch.linewidth": 0.5,
    }
)

PAPERS = {
    1: "01 CPA",
    2: "02 GEARS",
    3: "03 AttentionPert",
    4: "04 scGPT",
    5: "05 scFoundation",
    6: "06 GeneCompass",
    7: "07 AIDO.Cell",
    8: "08 Scouter",
    9: "09 scLong",
    10: "10 PertAdapt",
    11: "11 TxPert",
    12: "12 scLAMBDA",
    13: "13 biolord",
    14: "14 GenePert",
    15: "15 scGenePT",
    16: "16 SC-MAMBA2",
    17: "17 SAMS-VAE",
}


# --------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------
def save(fig, name: str) -> None:
    """Save at exactly the declared canvas size (no tight bbox: the width must stay <=180 mm)."""
    FIGDIR.mkdir(parents=True, exist_ok=True)
    w_in = fig.get_size_inches()[0]
    assert w_in <= FULL_W + 1e-6, f"{name}: width {w_in/MM:.1f} mm exceeds 180 mm"
    for ext in ("png", "svg", "pdf"):
        fig.savefig(FIGDIR / f"{name}.{ext}", dpi=600 if ext == "png" else None,
                    bbox_inches=None)
    plt.close(fig)
    print(f"  wrote {name}.png / .svg / .pdf  ({w_in/MM:.0f} x {fig.get_size_inches()[1]/MM:.0f} mm)")


def dump(df: pd.DataFrame, name: str) -> None:
    """Write the exact numbers that were plotted."""
    SRCDIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(SRCDIR / f"{name}.tsv", sep="\t", index=False)
    print(f"  wrote source data {name}.tsv ({len(df)} rows)")


def panel_label(ax, s: str, dx: float = -0.085, dy: float = 1.06) -> None:
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=9, fontweight="bold",
            va="bottom", ha="left")


def box(ax, x, y, w, h, text, fc, ec=C["black"], fs=6.2, lw=0.7, ls="-", weight=None):
    ax.add_patch(
        FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
                       facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls)
    )
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            linespacing=1.25, fontweight=weight)


def arrow(ax, p0, p1, color=C["black"], lw=0.8, ls="-", mut=4.0):
    ax.add_patch(
        FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=mut, linewidth=lw,
                        color=color, linestyle=ls, shrinkA=0, shrinkB=0)
    )


def blank(ax):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")


def parse_frac(s):
    """'71/71・44/48・4/6' -> (119, 125); '9-15/split' -> (nan, nan)."""
    if not isinstance(s, str):
        return (np.nan, np.nan)
    num = den = 0
    found = False
    for part in re.split(r"[・,;]", s):
        m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", part)
        if not m:
            return (np.nan, np.nan)
        num += int(m.group(1))
        den += int(m.group(2))
        found = True
    return (num, den) if found else (np.nan, np.nan)


# ======================================================================================
# FIGURE 1 -- the RBA concept
# ======================================================================================
def fig1() -> None:
    """Figure 1: what a Retrospective Benchmark Audit is, and the concentration of the field.

    Source TSVs
    -----------
    panel a : none (schematic; the box captions are written to fig1_a.tsv for traceability)
    panel b : results/phase5/t02a_reproduction_implementation_axis.tsv
              results/phase5/t02b_reproduction_conclusion_axis.tsv
              results/phase5/t04a_additive_added_paper_level.tsv
              results/phase5/t07_verdicts.tsv
              results/phase4/ablation_audit/ablation_inventory_all.tsv  (n papers audited)
              results/phase4/metric_audit/rank_changes.tsv.gz           (n papers audited)
    panel c : results/phase5/t12a_units_hierarchy.tsv
              results/phase5/t12b_norman_preprocessing_concentration.tsv
              results/phase4/learning_curve/coverage_comparison.tsv      (pair coverage 2.40%)
    """
    t02a = pd.read_csv(P5 / "t02a_reproduction_implementation_axis.tsv", sep="\t")
    t02b = pd.read_csv(P5 / "t02b_reproduction_conclusion_axis.tsv", sep="\t")
    t04a = pd.read_csv(P5 / "t04a_additive_added_paper_level.tsv", sep="\t")
    t07 = pd.read_csv(P5 / "t07_verdicts.tsv", sep="\t")
    t12a = pd.read_csv(P5 / "t12a_units_hierarchy.tsv", sep="\t")
    t12b = pd.read_csv(P5 / "t12b_norman_preprocessing_concentration.tsv", sep="\t")
    cov = pd.read_csv(P4 / "learning_curve" / "coverage_comparison.tsv", sep="\t")

    def g(df, lab, col="n"):
        return int(df.loc[df["label"] == lab, col].iloc[0])

    n_cohort = g(t02a, "実行不能") * 0 + int(t02a["denominator"].iloc[0])
    n_not_runnable = g(t02a, "実行不能")
    n_ran = n_cohort - n_not_runnable
    n_not_reproduced = g(t02b, "再現できなかった")
    n_conclusion_ok = (
        g(t02b, "維持") + g(t02b, "維持（Norman）／再現できなかった（Wessels）") + g(t02b, "一部維持")
    )
    n_additive_any = g(t04a, "Additive-Single を 1 条件以上追加できた論文")
    n_additive_all = g(t04a, "全テスト条件で Additive-Single を追加できた論文")
    n_abl = pd.read_csv(P4 / "ablation_audit" / "ablation_inventory_all.tsv",
                        sep="\t", dtype=str)["id"].nunique()
    n_metric = pd.read_csv(P4 / "metric_audit" / "rank_changes.tsv.gz",
                           sep="\t", usecols=["paper_id"])["paper_id"].nunique()
    ts = t07[t07.additive_model == "single"].set_index("label")["n"]
    tr = t07[t07.additive_model == "regression"].set_index("label")["n"]
    n_verdict_single = int(n_cohort - ts["判定不能（再現不能）"])
    n_verdict_reg = int(n_cohort - tr["判定不能（再現不能）"])
    pair_cov = float(cov.loc[cov.dataset.str.startswith("Norman2019"),
                             "observed_pair_fraction"].iloc[0])

    fig = plt.figure(figsize=(FULL_W, 142 * MM))
    ax_a = fig.add_axes([0.020, 0.700, 0.965, 0.275])
    ax_b = fig.add_axes([0.020, 0.405, 0.965, 0.270])
    ax_c = fig.add_axes([0.270, 0.090, 0.715, 0.230])

    # ---------------- panel a : conventional benchmark vs RBA -------------------------
    blank(ax_a)
    panel_label(ax_a, "a", dx=-0.02, dy=0.99)
    ax_a.text(0.245, 0.99, "Conventional benchmark study", ha="center", va="top",
              fontsize=7.5, fontweight="bold")
    ax_a.text(0.755, 0.99, "Retrospective Benchmark Audit (this study)", ha="center",
              va="top", fontsize=7.5, fontweight="bold")
    ax_a.plot([0.5, 0.5], [0.02, 0.93], color=C["lgrey"], lw=0.8, ls=(0, (3, 3)))

    a_rows = []
    # left side
    for i, nm in enumerate(["Method A", "Method B", "Method C"]):
        box(ax_a, 0.035 + i * 0.145, 0.665, 0.125, 0.135, nm, C["lgrey"], fs=6.0)
        arrow(ax_a, (0.0975 + i * 0.145, 0.665), (0.245, 0.60))
        a_rows.append(["a", "conventional", "input", nm])
    box(ax_a, 0.055, 0.36, 0.38, 0.24,
        "ONE common dataset\nONE common split\nONE common metric", C["sky"], fs=6.2)
    a_rows.append(["a", "conventional", "harmonisation", "one common dataset / split / metric"])
    arrow(ax_a, (0.245, 0.36), (0.245, 0.28))
    box(ax_a, 0.070, 0.08, 0.35, 0.20,
        "A single ranking\n(each paper's own evaluation\ncondition is discarded)",
        C["yellow"], fs=6.2)
    a_rows.append(["a", "conventional", "output", "a single ranking; original conditions discarded"])
    ax_a.text(0.245, 0.02, "answers: “which method is best here?”", ha="center",
              va="center", fontsize=6.0, style="italic")
    a_rows.append(["a", "conventional", "question", "which method is best here?"])

    # right side
    for i, nm in enumerate(["Paper 1", "Paper 2", "Paper 17"]):
        box(ax_a, 0.550 + i * 0.145, 0.645, 0.125, 0.175,
            f"{nm}\nown data,\nsplit, metric", C["lgrey"], fs=5.0)
        arrow(ax_a, (0.6125 + i * 0.145, 0.645), (0.6125 + i * 0.145, 0.60))
        a_rows.append(["a", "RBA", "input", f"{nm}: own data, split, metric"])
    ax_a.text(0.828, 0.745, "…", ha="center", va="center", fontsize=9)
    box(ax_a, 0.550, 0.36, 0.415, 0.24,
        "EACH paper's evaluation condition is kept\n"
        "+ the missing additive baselines are added\n"
        "(Additive-Single, Additive-Regression)", C["green"], fs=5.9)
    a_rows.append(["a", "RBA", "procedure",
                   "keep each paper's condition; add Additive-Single and Additive-Regression"])
    for i in range(3):
        arrow(ax_a, (0.6125 + i * 0.145, 0.36), (0.6125 + i * 0.145, 0.28))
    for i, nm in enumerate(["Verdict\npaper 1", "Verdict\npaper 2", "Verdict\npaper 17"]):
        box(ax_a, 0.550 + i * 0.145, 0.08, 0.125, 0.20, nm, C["yellow"], fs=5.8)
        a_rows.append(["a", "RBA", "output", nm.replace("\n", " ")])
    ax_a.text(0.758, 0.02, "answers: “is each paper's own claim still supported?”",
              ha="center", va="center", fontsize=6.0, style="italic")
    a_rows.append(["a", "RBA", "question", "is each paper's own claim still supported?"])
    dump(pd.DataFrame(a_rows, columns=["panel", "side", "role", "text"]), "fig1_a")

    # ---------------- panel b : audit flow --------------------------------------------
    blank(ax_b)
    panel_label(ax_b, "b", dx=-0.02, dy=0.99)
    stages = [
        ("1. Cohort\nselected", f"{n_cohort} papers\n(11 initial\n+ 6 added)", ""),
        ("2. Original\ncode run",
         f"{n_ran} / {n_cohort} ran",
         f"{n_not_runnable} could not\nbe run\n(06, 09, 10, 11)"),
        ("3. Conclusion\nreproduced",
         f"{n_conclusion_ok} / {n_cohort} kept\n(incl. 2 partial,\n1 dataset-split)",
         f"{n_not_reproduced} not\nreproduced (16)"),
        ("4. Additive\nbaselines added",
         f"{n_additive_any} / {n_cohort}\nwith ≥1\ncondition",
         f"all test conditions:\nonly {n_additive_all} / {n_cohort}\n(01, 17)"),
        ("5. Metric &\nablation audit",
         f"metric {n_metric} / {n_cohort}\nablation {n_abl} / {n_cohort}", ""),
        ("6. Verdict\nreached",
         f"Single {n_verdict_single} / {n_cohort}\nRegression {n_verdict_reg} / {n_cohort}",
         "5 undecidable\n(06, 09, 10,\n11, 16)"),
    ]
    w, gap = 0.138, 0.028
    for i, (title, mid, note) in enumerate(stages):
        x = 0.016 + i * (w + gap)
        box(ax_b, x, 0.56, w, 0.22, title, C["sky"], fs=5.7, weight="bold")
        box(ax_b, x, 0.26, w, 0.26, mid, "white", fs=5.9)
        if note:
            ax_b.text(x + w / 2, 0.21, note, ha="center", va="top", fontsize=5.2,
                      color=C["verm"], linespacing=1.2)
        if i < len(stages) - 1:
            arrow(ax_b, (x + w, 0.67), (x + w + gap, 0.67), lw=0.9, mut=5)
    ax_b.text(0.012, 0.92,
              "Numbers are papers carried forward; red text is what stalled at that stage "
              "(a stalled paper stays in the denominator).",
              ha="left", va="center", fontsize=6.0, style="italic")
    b_rows = pd.DataFrame(
        [
            ["1_cohort_selected", n_cohort, n_cohort, "11 initial + 6 added (2026-12-10)"],
            ["2_original_code_run", n_ran, n_cohort, "4 not runnable: 06, 09, 10, 11"],
            ["3_conclusion_reproduced", n_conclusion_ok, n_cohort,
             "kept 9 + partial 2 + Norman-only 1; 1 not reproduced (16); 4 undecidable"],
            ["4_additive_added_ge1_condition", n_additive_any, n_cohort,
             f"all test conditions only {n_additive_all} (01 CPA, 17 SAMS-VAE)"],
            ["5_metric_audit", n_metric, n_cohort, "11 TxPert absent from rank_changes.tsv.gz"],
            ["5_ablation_audit", n_abl, n_cohort, "all 17 papers inventoried"],
            ["6_verdict_additive_single", n_verdict_single, n_cohort, "5 undecidable (reproduction)"],
            ["6_verdict_additive_regression", n_verdict_reg, n_cohort, "5 undecidable (reproduction)"],
        ],
        columns=["stage", "n_carried_forward", "denominator", "note"],
    )
    dump(b_rows, "fig1_b")

    # ---------------- panel c : concentration -----------------------------------------
    ax_c.set_axis_on()
    panel_label(ax_c, "c", dx=-0.02, dy=1.02)
    items = [
        ("Papers in the audit cohort", 17),
        ("Independent primary experiments", 1),
        ("Cell lines", 1),
        ("Perturbation modalities", 1),
        ("Preprocessed versions of Norman2019\nused as a primary dataset", 8),
        ("…of which differ in content", 7),
        ("Triple-or-higher perturbations", 0),
    ]
    labels = [a for a, _ in items]
    vals = [b for _, b in items]
    cols = [C["blue"]] + [C["verm"]] * 3 + [C["orange"], C["orange"], C["verm"]]
    hats = ["", "//", "//", "//", "..", "..", "//"]
    ypos = np.arange(len(items))[::-1]
    ax_c.barh(ypos, vals, color=cols, edgecolor=C["black"], linewidth=0.6, height=0.62)
    for yp, v, h in zip(ypos, vals, hats):
        ax_c.barh([yp], [v], color="none", edgecolor=C["black"], linewidth=0.0,
                  height=0.62, hatch=h)
    for yp, v in zip(ypos, vals):
        ax_c.text(v + 0.25, yp, str(v), va="center", ha="left", fontsize=6.5,
                  fontweight="bold")
    ax_c.set_yticks(ypos)
    ax_c.set_yticklabels(labels, fontsize=6.2)
    ax_c.set_xlim(0, 19.5)
    ax_c.set_xlabel("count")
    ax_c.set_title("17 papers, one experiment: Norman2019 (K562, CRISPRa, GEO GSE133344)",
                   loc="left", fontsize=7.2)
    ax_c.text(
        0.995, 0.06,
        f"observed fraction of gene pairs in Norman2019 = {pair_cov*100:.2f}%\n"
        "most common preprocessing: GEARS version, 9/17 papers",
        transform=ax_c.transAxes, ha="right", va="bottom", fontsize=6.2,
        bbox=dict(boxstyle="round,pad=0.3", facecolor=C["yellow"], edgecolor=C["black"],
                  linewidth=0.5),
    )

    c_rows = pd.DataFrame(items, columns=["unit", "n"])
    c_rows["source"] = "results/phase5/t12a_units_hierarchy.tsv"
    extra = pd.DataFrame(
        [["Norman2019 observed pair fraction", pair_cov,
          "results/phase4/learning_curve/coverage_comparison.tsv"],
         ["papers sharing the GEARS preprocessing (content group N-GEARS)",
          int(t12b.loc[t12b.content_group == "N-GEARS", "n_papers"].iloc[0]),
          "results/phase5/t12b_norman_preprocessing_concentration.tsv"]],
        columns=["unit", "n", "source"])
    dump(pd.concat([c_rows, extra], ignore_index=True), "fig1_c")

    save(fig, "fig1")


# ======================================================================================
# FIGURE 2 -- reproduction and baseline audit
# ======================================================================================
def fig2() -> None:
    """Figure 2: reproducibility (two axes), additive applicability, and the three events.

    Source TSVs
    -----------
    panel a : results/phase5/t02a_reproduction_implementation_axis.tsv
    panel b : results/phase5/t02b_reproduction_conclusion_axis.tsv
              results/phase5/t02c_reproduction_cross.tsv  (both-axes-clean count)
    panel c : results/phase5/t04b_applicability_per_paper.tsv
    panel d : results/phase5/t10_three_events.tsv
              results/phase6/e2_comparator_inventory.tsv
    """
    t02a = pd.read_csv(P5 / "t02a_reproduction_implementation_axis.tsv", sep="\t")
    t02b = pd.read_csv(P5 / "t02b_reproduction_conclusion_axis.tsv", sep="\t")
    t04b = pd.read_csv(P5 / "t04b_applicability_per_paper.tsv", sep="\t")
    t10 = pd.read_csv(P5 / "t10_three_events.tsv", sep="\t")
    e2 = pd.read_csv(P6 / "e2_comparator_inventory.tsv", sep="\t", dtype=str)

    fig = plt.figure(figsize=(FULL_W, 168 * MM))
    ax_a = fig.add_axes([0.225, 0.790, 0.235, 0.125])
    ax_b = fig.add_axes([0.715, 0.790, 0.265, 0.125])
    ax_c = fig.add_axes([0.085, 0.470, 0.895, 0.150])
    ax_d = fig.add_axes([0.085, 0.190, 0.895, 0.148])

    # ---------------- panel a : implementation provenance (axis A) ---------------------
    lab_a_en = {
        "公式実装による再現": "Official implementation",
        "公式実装の最小限の修正による再現": "Official code, minimal fixes",
        "非公開部分の独自再実装": "Re-implemented by us",
        "原著の公開済み予測値による再評価": "Authors' released predictions",
        "原著の報告値を参照した比較": "Reported values only",
        "実行したが再現できなかった": "Ran, values not reproduced",
        "実行不能": "Could not be run",
    }
    a = t02a.copy()
    a["label_en"] = a["label"].map(lab_a_en)
    a = a[a.n > 0] if False else a  # keep zero rows: the zeros are informative
    ypos = np.arange(len(a))[::-1]
    colmap_a = [C["green"], C["green"], C["sky"], C["lgrey"], C["lgrey"], C["orange"], C["verm"]]
    hat_a = ["", "//", "..", "", "xx", "\\\\", "xx"]
    ax_a.barh(ypos, a["n"], color=colmap_a, edgecolor=C["black"], linewidth=0.6, height=0.65)
    for yp, h in zip(ypos, hat_a):
        ax_a.barh([yp], [a["n"].iloc[len(a) - 1 - yp]], color="none", edgecolor=C["black"],
                  linewidth=0.0, height=0.65, hatch=h)
    for yp, v in zip(ypos, a["n"]):
        ax_a.text(v + 0.12, yp, str(int(v)), va="center", fontsize=6.3, fontweight="bold")
    ax_a.set_yticks(ypos)
    ax_a.set_yticklabels(a["label_en"], fontsize=5.9)
    ax_a.set_xlim(0, 8.6)
    ax_a.set_xlabel("papers (denominator = 17)")
    ax_a.set_title("Axis A: provenance of the\nimplementation we ran", loc="left", fontsize=7.0)
    panel_label(ax_a, "a", dx=-0.86, dy=1.22)
    dump(a[["label", "label_en", "n", "denominator", "rate", "members"]], "fig2_a")

    # ---------------- panel b : conclusion axis (axis B) -------------------------------
    lab_b_en = {
        "維持": "Reproduced",
        "維持（Norman）／再現できなかった（Wessels）": "Reproduced on Norman only",
        "一部維持": "Partly reproduced",
        "再現できなかった": "Not reproduced",
        "判定不能（実行不能）": "Undecidable: not runnable",
        "判定不能（未実行）": "Undecidable: not run (compute)",
    }
    b = t02b.copy()
    b["label_en"] = b["label"].map(lab_b_en)
    ypos = np.arange(len(b))[::-1]
    colmap_b = [C["green"], C["sky"], C["orange"], C["verm"], C["lgrey"], C["lgrey"]]
    hat_b = ["", "..", "\\\\", "xx", "//", "++"]
    ax_b.barh(ypos, b["n"], color=colmap_b, edgecolor=C["black"], linewidth=0.6, height=0.65)
    for yp, h in zip(ypos, hat_b):
        ax_b.barh([yp], [b["n"].iloc[len(b) - 1 - yp]], color="none", edgecolor=C["black"],
                  linewidth=0.0, height=0.65, hatch=h)
    for yp, v in zip(ypos, b["n"]):
        ax_b.text(v + 0.12, yp, str(int(v)), va="center", fontsize=6.3, fontweight="bold")
    ax_b.set_yticks(ypos)
    ax_b.set_yticklabels(b["label_en"], fontsize=5.9)
    ax_b.set_xlim(0, 11.0)
    ax_b.set_xlabel("papers (denominator = 17)")
    ax_b.set_title("Axis B: was the original\nconclusion reproduced?", loc="left", fontsize=7.0)
    panel_label(ax_b, "b", dx=-0.70, dy=1.22)
    ax_b.text(
        0.99, -0.52,
        "Axes A and B are NOT collapsed into a single “reproduction rate”.\n"
        "Only 6 / 17 papers are clean on both axes: 02, 05, 08, 12, 15, 17.",
        transform=ax_b.transAxes, ha="right", va="top", fontsize=6.2,
        bbox=dict(boxstyle="round,pad=0.3", facecolor=C["yellow"], edgecolor=C["black"],
                  linewidth=0.5),
    )
    bb = b[["label", "label_en", "n", "denominator", "rate", "members"]].copy()
    bb.loc[len(bb)] = ["両軸 clean", "clean on both axis A and axis B", 6, 17, 6 / 17,
                       "02 GEARS;05 scFoundation;08 Scouter;12 scLAMBDA;15 scGenePT;17 SAMS-VAE"]
    dump(bb, "fig2_b")

    # ---------------- panel c : additive applicability per paper -----------------------
    rows = []
    for _, r in t04b.iterrows():
        ns, ds = parse_frac(r["n_applicable_single"])
        nr, dr = parse_frac(r["n_applicable_regression"])
        rows.append(
            dict(
                paper_id=int(r["paper_id"]),
                paper=r["label"],
                applicable_unit=r["applicable_unit"],
                n_applicable_single=r["n_applicable_single"],
                n_applicable_regression=r["n_applicable_regression"],
                single_num=ns, single_den=ds,
                regression_num=nr, regression_den=dr,
                single_pct=np.nan if np.isnan(ns) else 100.0 * ns / ds,
                regression_pct=np.nan if np.isnan(nr) else 100.0 * nr / dr,
                single_pct_reported=r.get("applicable_fraction_single_pct", np.nan),
            )
        )
    appl = pd.DataFrame(rows).sort_values("paper_id")
    # self-check against the published column
    chk = appl.dropna(subset=["single_pct", "single_pct_reported"])
    assert np.allclose(chk["single_pct"], chk["single_pct_reported"], atol=0.06), \
        "parsed Additive-Single applicability disagrees with t04b"

    x = np.arange(len(appl))
    wdt = 0.38
    ax_c.bar(x - wdt / 2, appl["single_pct"].fillna(0), wdt, color=C["blue"],
             edgecolor=C["black"], linewidth=0.6, label="Additive-Single", hatch="//")
    ax_c.bar(x + wdt / 2, appl["regression_pct"].fillna(0), wdt, color=C["orange"],
             edgecolor=C["black"], linewidth=0.6, label="Additive-Regression", hatch="..")
    for xi, r in zip(x, appl.itertuples()):
        if np.isnan(r.single_pct):
            ax_c.text(xi, 4, "NA", ha="center", va="bottom", fontsize=6.0, rotation=90,
                      color=C["verm"], fontweight="bold")
        else:
            ax_c.text(xi - wdt / 2, r.single_pct + 1.5, f"{r.single_pct:.0f}", ha="center",
                      va="bottom", fontsize=5.3, rotation=90)
            ax_c.text(xi + wdt / 2, r.regression_pct + 1.5, f"{r.regression_pct:.0f}",
                      ha="center", va="bottom", fontsize=5.3, rotation=90)
    ax_c.axhline(100, color=C["black"], lw=0.7, ls=(0, (4, 2)))
    ax_c.text(5.6, 102.0, "100% of the paper's own test conditions", ha="left",
              va="bottom", fontsize=6.0)
    ax_c.set_xticks(x)
    ax_c.set_xticklabels(appl["paper"], rotation=38, ha="right", fontsize=5.9)
    ax_c.set_ylim(0, 132)
    ax_c.set_yticks([0, 25, 50, 75, 100])
    ax_c.set_ylabel("% of the paper's own\ntest conditions covered")
    ax_c.text(0.0, 1.28,
              "Additive baselines apply to only part of each paper's test set; no average is "
              "taken across papers (NA: denominator varies by split)",
              transform=ax_c.transAxes, fontsize=6.6, va="bottom", ha="left")
    ax_c.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, 1.06), fontsize=6.2)
    panel_label(ax_c, "c", dx=-0.075, dy=1.28)
    ax_c.annotate("only 01 CPA and 17 SAMS-VAE cover every test condition",
                  xy=(16.3, 102), xytext=(8.0, 124), fontsize=6.0, ha="left",
                  arrowprops=dict(arrowstyle="->", lw=0.6, color=C["black"]))

    dump(appl, "fig2_c")

    # ---------------- panel d : three events ------------------------------------------
    def ev(model, key):
        r = t10[(t10.additive_model == model) & (t10.label.str.startswith(key))]
        return int(r["n"].iloc[0]), int(r["denominator"].iloc[0])

    n_e2_inner = int(((e2.e2_scope == "all_comparators_rerun") & (e2.e2_phase5_single == "yes")).sum())
    n_e2_inner_r = int(((e2.e2_scope == "all_comparators_rerun")
                        & (e2.e2_phase5_regression == "yes")).sum())

    cats = [
        ("E1\nadditive model beats\nthe paper's own method", "E1", None),
        ("E2\nbest among comparators\nthis study could\nreproduce and evaluate", "E2 加法モデルが全比較手法中で最良", None),
        ("E2 (inner)\nbest after re-running\nALL of the paper's\ncomparators", None, "inner"),
        ("E3 strict\noriginal superiority\nclaim overturned", "E3 原著の優位性の主張が覆った", None),
        ("E3 broad\nrank reversal within\nauditable evaluation units", "E3 広義", None),
    ]
    d_rows, vals_s, vals_r, dens = [], [], [], []
    for lab, key, special in cats:
        if special == "inner":
            vs, ds = n_e2_inner, 17
            vr, dr = n_e2_inner_r, 17
        else:
            vs, ds = ev("single", key)
            vr, dr = ev("regression", key)
        vals_s.append(100.0 * vs / ds)
        vals_r.append(100.0 * vr / dr)
        dens.append((vs, ds, vr, dr))
        d_rows.append(dict(event=lab.split("\n")[0], label_en=" ".join(lab.split("\n")[1:]),
                           n_single=vs, denominator_single=ds,
                           n_regression=vr, denominator_regression=dr,
                           pct_single=100.0 * vs / ds, pct_regression=100.0 * vr / dr))

    x = np.arange(len(cats))
    wdt = 0.36
    bs = ax_d.bar(x - wdt / 2, vals_s, wdt, color=C["blue"], edgecolor=C["black"],
                  linewidth=0.6, hatch="//", label="Additive-Single")
    br = ax_d.bar(x + wdt / 2, vals_r, wdt, color=C["orange"], edgecolor=C["black"],
                  linewidth=0.6, hatch="..", label="Additive-Regression")
    # mark the E2 inner bar as a subset of E2
    for i in (2,):
        bs[i].set_edgecolor(C["verm"]); bs[i].set_linewidth(1.1)
        br[i].set_edgecolor(C["verm"]); br[i].set_linewidth(1.1)
    for xi, (vs, ds, vr, dr) in zip(x, dens):
        ax_d.text(xi - wdt / 2, 100.0 * vs / ds + 1.6, f"{vs}/{ds}", ha="center",
                  va="bottom", fontsize=5.8)
        ax_d.text(xi + wdt / 2, 100.0 * vr / dr + 1.6, f"{vr}/{dr}", ha="center",
                  va="bottom", fontsize=5.8)
    ax_d.set_xticks(x)
    ax_d.set_xticklabels([c[0] for c in cats], fontsize=5.8)
    ax_d.set_ylim(0, 72)
    ax_d.set_ylabel("% of the denominator")
    ax_d.set_title("Three events, each with its own denominator "
                   "(E1/E2: 17 papers; E3: the 16 papers that claimed superiority)",
                   loc="left", fontsize=7.0)
    ax_d.legend(loc="upper center", ncol=1, fontsize=6.2, bbox_to_anchor=(0.62, 1.02))
    panel_label(ax_d, "d", dx=-0.075, dy=1.12)
    ax_d.text(0.5, -0.80,
              "E2 reads “best among the comparators this study could reproduce and evaluate”, "
              "not “best among all comparators”.\n"
              "Red outline: the subset in which every comparator the paper listed was re-run "
              "(01 CPA, 05 scFoundation, 13 biolord, 17 SAMS-VAE).\n"
              "E3 strict = the superiority claim itself is overturned.  E3 broad = a rank reversal "
              "within the auditable evaluation units only; it is NOT “overall claim overturned”.",
              transform=ax_d.transAxes, ha="center", va="top", fontsize=5.9, linespacing=1.5)
    dd = pd.DataFrame(d_rows)
    dd["note"] = [
        "verdict = reversal", "point estimate; significance not required",
        "subset of E2 with e2_scope = all_comparators_rerun (01, 05, 13, 17)",
        "denominator 16: 01 CPA claimed no superiority on Norman",
        "denominator 16; includes papers whose evaluation units are limited",
    ]
    dump(dd, "fig2_d")

    save(fig, "fig2")


# ======================================================================================
# FIGURE 3 -- benchmark design audit
# ======================================================================================
def fig3() -> None:
    """Figure 3: additive baselines in the originals, metric validity, ablations, rank reversal.

    Source TSVs
    -----------
    panel a : results/phase5/t03a_original_additive_comparison.tsv
              results/phase5/t03b_additive_baseline_definition.tsv
    panel b : results/phase4/metric_audit/nochange_discrimination.tsv.gz
              (filters as in docs/phase4a_metric_audit.md §6.3: metric=pearson_raw,
               gene_set=all, agg_stat=mean, representative proposed method, mean over the
               paper's own subgroups, falling back to __pooled__ when the pack has none)
    panel c : results/phase4/ablation_audit/ablation_item_summary.tsv
    panel d : results/phase4/metric_audit/rank_changes.tsv.gz
              (filters as in docs/phase4a_metric_audit.md §6.1: agg_stat=mean,
               subgroup=__pooled__, all three condition_subset values pooled)
    """
    t03a = pd.read_csv(P5 / "t03a_original_additive_comparison.tsv", sep="\t")
    t03b = pd.read_csv(P5 / "t03b_additive_baseline_definition.tsv", sep="\t")
    abl = pd.read_csv(P4 / "ablation_audit" / "ablation_item_summary.tsv", sep="\t")

    fig = plt.figure(figsize=(FULL_W, 176 * MM))
    ax_a = fig.add_axes([0.085, 0.805, 0.215, 0.135])
    ax_b = fig.add_axes([0.470, 0.805, 0.510, 0.135])
    ax_c = fig.add_axes([0.330, 0.390, 0.650, 0.180])
    ax_d = fig.add_axes([0.085, 0.120, 0.895, 0.145])

    # ---------------- panel a : definition of the original additive baseline ----------
    def members(df, lab):
        v = df.loc[df["label"] == lab, "members"].iloc[0]
        return set() if not isinstance(v, str) else {m.split()[0] for m in v.split(";")}

    strict = members(t03a, "実施あり（結果付き）")                    # 6 papers
    broad = members(t03b, "(b) 何らかの『加法的』基準を持つ論文")      # 10 papers
    # Phase 7 re-count. The Phase 5 table merges three different situations into
    # "mis-specified"; they have different consequences, so they are drawn separately here.
    #   - 11 TxPert is additive in form but EXTENDED by imputing unobserved singles; that is not
    #     a mis-definition, and the imputation turns out to help the baseline (Results 4).
    #   - 09 scLong's "ALM" has no definition in the paper, supplement or released code, so it
    #     moves to "could not be determined": we do not assert that it is wrong.
    EXTENDED = {"11"}          # additive in form, extended by imputation
    UNDETERMINED_EXTRA = {"09"}  # merged into "could not be determined"
    mis_raw = members(t03b, "うち定義が加法でない（取り違え）")
    unk_raw = members(t03b, "うち定義を特定できない（未確認）")
    mis = mis_raw - EXTENDED - UNDETERMINED_EXTRA
    ext = mis_raw & EXTENDED
    unk = unk_raw | (mis_raw & UNDETERMINED_EXTRA)
    assert len(mis) == 3 and len(ext) == 1 and len(unk) == 3, (mis, ext, unk)
    stacks = {}
    for name, base in [("Reported an additive\ncomparison with results\n(6 / 17)", strict),
                       ("Has some “additive”\nbaseline anywhere\n(10 / 17)", broad)]:
        ok = base - mis - ext - unk
        stacks[name] = dict(correct=len(ok), misdefined=len(base & mis),
                            extended=len(base & ext),
                            unidentifiable=len(base & unk), none=17 - len(base),
                            correct_members=";".join(sorted(ok)),
                            misdefined_members=";".join(sorted(base & mis)),
                            extended_members=";".join(sorted(base & ext)),
                            unidentifiable_members=";".join(sorted(base & unk)))
    names = list(stacks)
    segs = [("correct", "A sum of single effects over the control", C["green"], ""),
            ("misdefined", "Not a sum in expression space (a mean; a sum\n"
                           "of embeddings; one guide orientation only)", C["verm"], "xx"),
            ("extended", "A sum, extended by imputing unobserved singles", C["sky"], "//"),
            ("unidentifiable", "Definition could not be determined", C["orange"], "\\\\"),
            ("none", "No additive baseline", C["lgrey"], "..")]
    bottom = np.zeros(len(names))
    for key, lab, col, hat in segs:
        v = np.array([stacks[n][key] for n in names], dtype=float)
        ax_a.bar(np.arange(len(names)), v, 0.52, bottom=bottom, color=col,
                 edgecolor=C["black"], linewidth=0.6, hatch=hat, label=lab)
        for xi, (vi, bi) in enumerate(zip(v, bottom)):
            if vi > 0:
                ax_a.text(xi, bi + vi / 2, f"{int(vi)}", ha="center", va="center",
                          fontsize=6.2, fontweight="bold",
                          color="white" if col in (C["verm"], C["green"]) else C["black"])
        bottom += v
    ax_a.set_xticks(np.arange(len(names)))
    ax_a.set_xticklabels(names, fontsize=5.8)
    ax_a.set_ylabel("papers (denominator = 17)")
    ax_a.set_ylim(0, 17.8)
    ax_a.set_title("What the original studies called\nan additive baseline",
                   loc="left", fontsize=7.0)
    ax_a.legend(loc="upper left", bbox_to_anchor=(-0.28, -0.44), fontsize=5.4,
                handlelength=1.4, labelspacing=0.55, borderpad=0.4)
    panel_label(ax_a, "a", dx=-0.28, dy=1.22)
    ax_a.text(-0.28, -1.40,
              "6 / 17 or 10 / 17 depending on the definition used;\n"
              "both are shown. Three of the ten could not be\n"
              "determined and are NOT counted as mis-specified.",
              transform=ax_a.transAxes, ha="left", va="top", fontsize=5.9,
              bbox=dict(boxstyle="round,pad=0.25", facecolor=C["yellow"],
                        edgecolor=C["black"], linewidth=0.5))
    a_rows = pd.DataFrame(
        [dict(definition=n.replace("\n", " "), **{k: v for k, v in stacks[n].items()})
         for n in names])
    dump(a_rows, "fig3_a")

    # ---------------- panel b : No-Change vs original method (raw Pearson) ------------
    nc = pd.read_csv(P4 / "metric_audit" / "nochange_discrimination.tsv.gz", sep="\t")
    rep = {"01_CPA": "CPA", "02_GEARS": "GEARS", "03_AttentionPert": "AttentionPert",
           "04_scGPT": "scGPT", "05_scFoundation": "scFoundation", "07_AIDO.Cell": "AIDO.Cell",
           "08_Scouter": "Scouter", "12_scLAMBDA": "scLAMBDA", "13_biolord": "biolord",
           "14_GenePert": "GenePert_GPT-4", "15_scGenePT": "scGenePT_GO-all",
           "16_SC-MAMBA2": "SC-MAMBA2", "17_SAMS-VAE": "SAMS-VAE"}
    sel = nc[(nc.metric == "pearson_raw") & (nc.gene_set == "all") & (nc.agg_stat == "mean")
             & nc.is_proposed_method]
    brows = []
    for pack, target in rep.items():
        s = sel[(sel.pack == pack) & (sel.target == target)]
        sub = s[(s.subgroup != "__pooled__") & s.subgroup.notna()]
        if len(sub) > 0:
            vt, vn, agg = sub.value_target.mean(), sub.value_nochange.mean(), "mean over subgroups"
            nsub = len(sub)
        else:
            p = s[s.subgroup == "__pooled__"].iloc[0]
            vt, vn, agg, nsub = p.value_target, p.value_nochange, "__pooled__", 0
        brows.append(dict(paper_id=int(pack.split("_")[0]), paper=PAPERS[int(pack.split("_")[0])],
                          pack=pack, proposed_method=target, value_target=vt,
                          value_nochange=vn, ratio_nochange_over_target=vn / vt,
                          aggregation=agg, n_subgroups=nsub))
    bdf = pd.DataFrame(brows).sort_values("ratio_nochange_over_target", ascending=False)
    x = np.arange(len(bdf))
    cols = [C["verm"] if r >= 1.0 else C["blue"] for r in bdf.ratio_nochange_over_target]
    hats = ["xx" if r >= 1.0 else "//" for r in bdf.ratio_nochange_over_target]
    ax_b.bar(x, bdf.ratio_nochange_over_target, 0.62, color=cols, edgecolor=C["black"],
             linewidth=0.6)
    for xi, (v, h) in enumerate(zip(bdf.ratio_nochange_over_target, hats)):
        ax_b.bar([xi], [v], 0.62, color="none", edgecolor=C["black"], linewidth=0.0, hatch=h)
    ax_b.axhline(1.0, color=C["black"], lw=0.8)
    ax_b.axhline(0.90, color=C["purple"], lw=0.9, ls=(0, (4, 2)))
    ax_b.text(-0.4, 0.862, "threshold 0.90, set in advance", ha="left", va="bottom",
              fontsize=5.9, color=C["purple"])
    ax_b.text(len(bdf) - 0.4, 1.003, "No-Change equals the original method", ha="right",
              va="bottom", fontsize=5.9)
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(bdf.paper, rotation=50, ha="right", fontsize=5.5)
    ax_b.set_ylim(0.855, 1.045)
    ax_b.set_ylabel("No-Change ÷ original method\n(raw Pearson, all genes)")
    ax_b.set_title("M2: raw Pearson cannot separate No-Change from the paper's own method\n"
                   "(ratio ≥ 0.98 in all 13 papers for which it could be computed)",
                   loc="left", fontsize=7.0)
    panel_label(ax_b, "b", dx=-0.115, dy=1.22)
    dump(bdf, "fig3_b")

    # ---------------- panel c : ablation items ----------------------------------------
    abl = abl.rename(columns={abl.columns[0]: "item"})
    item_en = {
        "i01_remove_dl": "Remove the deep-learning component",
        "i02_remove_pretrain": "Remove pre-training",
        "i03_remove_gene_emb": "Remove gene embeddings",
        "i04_remove_graph": "Remove the knowledge graph",
        "i05_remove_attention": "Remove attention",
        "i06_remove_interaction": "Remove the interaction module",
        "i07_remove_nonlinearity": "Remove the non-linearity\n(the very component that creates non-additivity)",
        "i08_random_embedding": "Replace embeddings with random vectors",
        "i09_compute_aware": "Compute-matched comparison",
        "i10_additive_comparison": "Comparison against an additive baseline",
        "i11_hp_retune_per_ablation": "Re-tune hyper-parameters for each ablation",
    }
    abl["item_en"] = abl["item"].map(item_en)
    abl = abl.sort_values("rate", ascending=True)
    ypos = np.arange(len(abl))
    is_i07 = (abl["item"] == "i07_remove_nonlinearity").to_numpy()
    cols = [C["verm"] if f else C["blue"] for f in is_i07]
    ax_c.barh(ypos, abl["rate"] * 100, 0.62, color=cols, edgecolor=C["black"], linewidth=0.6,
              hatch="")
    for yp, f, v in zip(ypos, is_i07, abl["rate"] * 100):
        ax_c.barh([yp], [v], 0.62, color="none", edgecolor=C["black"], linewidth=0.0,
                  hatch="xx" if f else "//")
    for yp, r in zip(ypos, abl.itertuples()):
        ax_c.text(max(r.rate * 100, 0) + 1.2, yp,
                  f"{int(r.done)} / {int(r.applicable)} applicable  ({r.rate*100:.1f}%)",
                  va="center", fontsize=5.8,
                  fontweight="bold" if r.item == "i07_remove_nonlinearity" else None,
                  color=C["verm"] if r.item == "i07_remove_nonlinearity" else C["black"])
    ax_c.set_yticks(ypos)
    ax_c.set_yticklabels(abl["item_en"], fontsize=5.8)
    ax_c.get_yticklabels()[int(np.where(is_i07)[0][0])].set_color(C["verm"])
    ax_c.get_yticklabels()[int(np.where(is_i07)[0][0])].set_fontweight("bold")
    ax_c.set_xlim(0, 100)
    ax_c.set_xlabel("% of the papers for which the item is applicable")
    ax_c.set_title("Ablation items across the 17 papers: no paper ablated the component\n"
                   "that creates non-additivity (0 of the 16 papers it applies to)",
                   loc="left", fontsize=7.0)
    panel_label(ax_c, "c", dx=-0.46, dy=1.30)
    dump(abl[["item", "item_en", "applicable", "done", "rate", "実施なし", "未確認", "該当しない"]],
         "fig3_c")

    # ---------------- panel d : rank reversal rate per paper --------------------------
    rc = pd.read_csv(P4 / "metric_audit" / "rank_changes.tsv.gz", sep="\t",
                     usecols=["paper_id", "agg_stat", "subgroup", "condition_subset", "swapped"])
    overall_n, overall_d = int(rc.swapped.sum()), len(rc)
    f = rc[(rc.agg_stat == "mean") & (rc.subgroup == "__pooled__")]
    per = (f.groupby("paper_id").swapped.agg(n_swapped="sum", n_pairs="size"))
    per["pct"] = 100.0 * per.n_swapped / per.n_pairs
    per = per.reset_index().sort_values("pct", ascending=False)
    per["paper"] = per.paper_id.map(PAPERS)
    x = np.arange(len(per))
    ax_d.bar(x, per.pct, 0.62, color=C["sky"], edgecolor=C["black"], linewidth=0.6, hatch="//")
    for xi, v in zip(x, per.pct):
        ax_d.text(xi, v + 0.5, f"{v:.1f}", ha="center", va="bottom", fontsize=5.5)
    ov = 100.0 * overall_n / overall_d
    ax_d.axhline(ov, color=C["verm"], lw=0.9, ls=(0, (4, 2)))
    ax_d.text(len(per) - 0.4, ov + 0.6,
              f"all pairs pooled: {ov:.1f}% ({overall_n:,} / {overall_d:,})",
              ha="right", va="bottom", fontsize=6.0, color=C["verm"])
    ax_d.set_xticks(x)
    ax_d.set_xticklabels(per.paper, rotation=45, ha="right", fontsize=5.7)
    ax_d.set_ylim(0, 34)
    ax_d.set_ylabel("% of method pairs that\nreverse order")
    ax_d.set_title("Changing the metric reverses the order of methods in all 16 audited papers "
                   "(rate > 0 everywhere)", loc="left", fontsize=7.0)
    panel_label(ax_d, "d", dx=-0.075, dy=1.10)
    per_out = per[["paper_id", "paper", "n_swapped", "n_pairs", "pct"]].copy()
    per_out.loc[len(per_out)] = [np.nan, "ALL PAIRS POOLED (unfiltered file)", overall_n,
                                 overall_d, ov]
    dump(per_out, "fig3_d")

    save(fig, "fig3")


# ======================================================================================
# FIGURE 5 -- measurement noise and the ceiling on predictive performance
# ======================================================================================
def fig5() -> None:
    """Figure 5: split-half reliability, cell-count dependence, and the noise floor.

    Source TSVs
    -----------
    panel a : results/phase4/noise_ceiling/splithalf_summary.tsv   (ctrl_mode = 'split')
    panel b : results/phase4/noise_ceiling/downsample_summary.tsv  (comparison = 'indep_half')
    panel c : results/phase4/noise_ceiling/ceiling_vs_methods_summary.tsv (scope = 'common_subset')
    """
    sh = pd.read_csv(P4 / "noise_ceiling" / "splithalf_summary.tsv", sep="\t")
    ds = pd.read_csv(P4 / "noise_ceiling" / "downsample_summary.tsv", sep="\t")
    cm = pd.read_csv(P4 / "noise_ceiling" / "ceiling_vs_methods_summary.tsv", sep="\t")

    fig = plt.figure(figsize=(FULL_W, 152 * MM))
    ax_a = fig.add_axes([0.095, 0.690, 0.350, 0.230])
    ax_b = fig.add_axes([0.620, 0.690, 0.360, 0.230])
    ax_c1 = fig.add_axes([0.095, 0.130, 0.350, 0.330])
    ax_c2 = fig.add_axes([0.620, 0.130, 0.360, 0.330])

    # ---------------- panel a : split-half reliability ---------------------------------
    quants = [("main_effect", "Main effect\nδA (singles)"),
              ("total_combo", "Total combination\neffect"),
              ("epsilon", "Non-additive\neffect ε")]
    arows = []
    for q, _ in quants:
        for gset in ["all", "de20"]:
            r = sh[(sh.quantity == q) & (sh.ctrl_mode == "split") & (sh.gene_set == gset)]
            r = r.iloc[0]
            arows.append(dict(quantity=q, gene_set=gset, ctrl_mode="split",
                              n_cond=int(r.n_cond), n_half_median=r.n_half_median,
                              pearson_median=r.pearson_median, pearson_p5=r.pearson_p5,
                              pearson_p95=r.pearson_p95))
    adf = pd.DataFrame(arows)
    x = np.arange(3)
    wdt = 0.36
    for k, (gset, lab, col, hat) in enumerate(
            [("all", "all 5,045 genes", C["blue"], "//"),
             ("de20", "top-20 DE genes", C["orange"], "..")]):
        sub = adf[adf.gene_set == gset].set_index("quantity").loc[[q for q, _ in quants]]
        pos = x + (k - 0.5) * wdt
        err = np.vstack([sub.pearson_median - sub.pearson_p5,
                         sub.pearson_p95 - sub.pearson_median])
        ax_a.bar(pos, sub.pearson_median, wdt, color=col, edgecolor=C["black"], linewidth=0.6,
                 hatch=hat, label=lab, yerr=err, capsize=1.6,
                 error_kw=dict(lw=0.6, ecolor=C["black"]))
        for p, v in zip(pos, sub.pearson_median):
            ax_a.text(p, 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=5.6,
                      rotation=90, color="white" if v > 0.3 else C["black"])
    ax_a.set_xticks(x)
    ax_a.set_xticklabels([l for _, l in quants], fontsize=6.0)
    ax_a.set_ylim(0, 1.08)
    ax_a.set_ylabel("reliability between cell half-samples\n(median Pearson, bars = 5–95%)")
    ax_a.set_title("The non-additive effect is the least\nreliable quantity",
                   loc="left", fontsize=7.0, pad=16)
    ax_a.legend(loc="lower center", ncol=2, fontsize=6.0, bbox_to_anchor=(0.5, 1.01))
    panel_label(ax_a, "a", dx=-0.21, dy=1.28)
    dump(adf, "fig5_a")

    # ---------------- panel b : cells per condition ------------------------------------
    sel = ds[ds.comparison == "indep_half"]
    brows, styles = [], [
        ("main_effect", "all", C["blue"], "o", "-", "main effect, all genes"),
        ("total_combo", "all", C["green"], "s", "-", "total combination effect, all genes"),
        ("epsilon", "all", C["verm"], "^", "-", "non-additive effect ε, all genes"),
        ("epsilon", "de20", C["purple"], "v", (0, (4, 2)), "non-additive effect ε, top-20 DE"),
    ]
    for q, gset, col, mk, ls, lab in styles:
        s = sel[(sel.quantity == q) & (sel.gene_set == gset)].sort_values("n_cells")
        ax_b.plot(s.n_cells, s.pearson_median, marker=mk, ms=3.0, lw=1.0, ls=ls, color=col,
                  label=lab, markeredgecolor=C["black"], markeredgewidth=0.3)
        for _, r in s.iterrows():
            brows.append(dict(quantity=q, gene_set=gset, comparison="indep_half",
                              n_cells=int(r.n_cells), n_cond=int(r.n_cond),
                              pearson_median=r.pearson_median, pearson_p5=r.pearson_p5,
                              pearson_p95=r.pearson_p95))
    ax_b.axhline(0.9, color=C["grey"], lw=0.7, ls=(0, (2, 2)))
    ax_b.text(5.2, 0.885, "reliability 0.9", fontsize=5.8, color=C["grey"],
              ha="left", va="top")
    ax_b.set_xscale("log")
    ax_b.set_xticks([5, 10, 20, 50, 100, 200, 500])
    ax_b.set_xticklabels(["5", "10", "20", "50", "100", "200", "500"])
    ax_b.set_xlabel("cells per condition (down-sampled)")
    ax_b.set_ylabel("reliability between two half-samples\nof the same cells")
    ax_b.set_ylim(0, 1.40)
    ax_b.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_b.set_title("More cells buy reliability for main\neffects long before ε",
                   loc="left", fontsize=7.0, pad=16)
    ax_b.legend(loc="upper left", bbox_to_anchor=(-0.01, 1.01), fontsize=5.4)
    panel_label(ax_b, "b", dx=-0.19, dy=1.28)
    dump(pd.DataFrame(brows), "fig5_b")

    # ---------------- panel c : noise floor vs methods ---------------------------------
    sub = cm[cm.scope == "common_subset"].copy()
    mse = sub[sub.metric == "mse_de"].copy()

    def kind(m):
        if m.startswith("Additive-Regression"):
            return "Additive-Regression"
        if m.startswith("Additive-Single"):
            return "Additive-Single"
        if m in ("GEARS", "GEARS (baseline)"):
            return "GEARS baseline"
        if m == "Ctrl":
            return "Ctrl reference"
        return "paper's own method"

    mse["kind"] = mse.method.map(kind)
    kinds = ["Additive-Regression", "Additive-Single", "paper's own method",
             "GEARS baseline", "Ctrl reference"]
    kcol = {"Additive-Regression": C["orange"], "Additive-Single": C["blue"],
            "paper's own method": C["green"], "GEARS baseline": C["purple"],
            "Ctrl reference": C["lgrey"]}
    khat = {"Additive-Regression": "..", "Additive-Single": "//",
            "paper's own method": "xx", "GEARS baseline": "\\\\",
            "Ctrl reference": ""}
    papers_mse = sorted(mse.paper.unique())
    x = np.arange(len(papers_mse))
    wdt = 0.17
    for k, kd in enumerate(kinds):
        vals, labs = [], []
        for p in papers_mse:
            r = mse[(mse.paper == p) & (mse.kind == kd)]
            vals.append(r.ratio_value_over_floor.max() if len(r) else np.nan)
            labs.append(";".join(r.method) if len(r) else "")
        ax_c1.bar(x + (k - 2.0) * wdt, vals, wdt, color=kcol[kd], edgecolor=C["black"],
                  linewidth=0.6, hatch=khat[kd], label=kd)
    ax_c1.axhline(1.0, color=C["black"], lw=0.9)
    ax_c1.text(-0.48, 1.08, "noise floor", fontsize=6.0, ha="left", va="bottom",
               bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
    ax_c1.set_yscale("log")
    ax_c1.set_ylim(0.8, 900)
    ax_c1.set_xticks(x)
    ax_c1.set_xticklabels([p.replace("_", " ") for p in papers_mse], fontsize=6.0)
    ax_c1.set_ylabel("MSE (top-20 DE) ÷ noise floor")
    ax_c1.set_title("MSE: the additive models sit 10–42× above the noise floor;\n"
                    "the papers' own methods and the GEARS baselines, 45–122×",
                    loc="left", fontsize=7.0)
    panel_label(ax_c1, "c", dx=-0.21, dy=1.33)

    corr = sub[sub.metric.isin(["pearson_de_delta", "pearson_delta"])].copy()
    corr["kind"] = corr.method.map(kind)
    cpairs = [("pearson_de_delta", "top-20 DE Pearson-delta"),
              ("pearson_delta", "all-gene Pearson-delta")]
    papers_c = sorted(corr.paper.unique())
    x2 = np.arange(len(papers_c))
    for k, kd in enumerate(kinds[:4]):
        for j, (met, _) in enumerate(cpairs):
            vals = []
            for p in papers_c:
                r = corr[(corr.paper == p) & (corr.kind == kd) & (corr.metric == met)]
                vals.append(100.0 * r.ratio_value_over_floor.max() if len(r) else np.nan)
            off = (k - 1.5) * 0.21 + (j - 0.5) * 0.10
            ax_c2.bar(x2 + off, vals, 0.095, color=kcol[kd], edgecolor=C["black"],
                      linewidth=0.5, hatch=khat[kd] if j == 0 else "",
                      alpha=1.0 if j == 0 else 0.55,
                      label=kd if j == 0 else None)
    ax_c2.axhline(100, color=C["black"], lw=0.9)
    ax_c2.text(-0.45, 101, "reliability ceiling", fontsize=6.0,
               bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
    ax_c2.set_xticks(x2)
    ax_c2.set_xticklabels([p.replace("_", " ") for p in papers_c], fontsize=6.0)
    ax_c2.set_ylim(0, 118)
    ax_c2.set_ylabel("% of the reliability ceiling attained")
    ax_c2.set_title("Correlation: the additive models already reach\n"
                    "96–97% of the reliability ceiling (top-20 DE)",
                    loc="left", fontsize=7.0)
    hleg = [Patch(facecolor=kcol[k], edgecolor=C["black"], hatch=khat[k], label=k)
            for k in kinds]
    hleg += [Patch(facecolor=C["grey"], edgecolor=C["black"],
                   label="right-hand panel — solid bar: top-20 DE, pale bar: all genes")]
    fig.legend(handles=hleg, loc="upper center", ncol=3, fontsize=6.0,
               bbox_to_anchor=(0.53, 0.600))

    cdump = sub[["paper", "space", "unit", "metric", "method", "scope", "n_cond", "value_mean",
                 "floor_or_ceiling_mean", "ratio_value_over_floor"]].copy()
    cdump["kind"] = cdump.method.map(kind)
    dump(cdump, "fig5_c")

    save(fig, "fig5")


# ======================================================================================
# FIGURE 6 -- the case for more data
# ======================================================================================
def fig6() -> None:
    """Figure 6: combination coverage, learning curves, simulation, and the shape of coverage.

    Source TSVs
    -----------
    panel a  : results/phase4/learning_curve/coverage_comparison.tsv
    panel b  : results/phase4/learning_curve/learning_curve_summary.tsv          (Norman2019)
               results/phase4/learning_curve/replogle_learning_curve_summary.tsv (Replogle2020)
               results/phase4/learning_curve/wessels_learning_curve_summary.tsv  (Wessels2023)
    panel c  : results/phase4/learning_curve/simulation_winner_by_structure.tsv
    panel d  : results/phase4/learning_curve/coverage_shape_hub_vs_spread.tsv
               results/phase4/learning_curve/coverage_shape_design.tsv
               results/phase4/learning_curve/coverage_shape_mechanism.tsv (predictor collinearity)
    """
    cov = pd.read_csv(P4 / "learning_curve" / "coverage_comparison.tsv", sep="\t")
    lc_n = pd.read_csv(P4 / "learning_curve" / "learning_curve_summary.tsv", sep="\t")
    lc_r = pd.read_csv(P4 / "learning_curve" / "replogle_learning_curve_summary.tsv", sep="\t")
    lc_w = pd.read_csv(P4 / "learning_curve" / "wessels_learning_curve_summary.tsv", sep="\t")
    simw = pd.read_csv(P4 / "learning_curve" / "simulation_winner_by_structure.tsv", sep="\t")
    shp = pd.read_csv(P4 / "learning_curve" / "coverage_shape_hub_vs_spread.tsv", sep="\t")
    shd = pd.read_csv(P4 / "learning_curve" / "coverage_shape_design.tsv", sep="\t")
    shm = pd.read_csv(P4 / "learning_curve" / "coverage_shape_mechanism.tsv", sep="\t")

    fig = plt.figure(figsize=(FULL_W, 200 * MM))
    ax_a = fig.add_axes([0.100, 0.855, 0.175, 0.095])
    ax_a2 = fig.add_axes([0.345, 0.845, 0.640, 0.110])
    ax_b = [fig.add_axes([0.115, 0.635, 0.235, 0.110]),
            fig.add_axes([0.440, 0.635, 0.235, 0.110]),
            fig.add_axes([0.755, 0.635, 0.225, 0.110])]
    ax_c1 = fig.add_axes([0.215, 0.375, 0.420, 0.135])
    ax_c2 = fig.add_axes([0.790, 0.375, 0.190, 0.135])
    ax_d1 = fig.add_axes([0.085, 0.080, 0.500, 0.160])
    ax_d2 = fig.add_axes([0.780, 0.080, 0.200, 0.160])

    short = {"Norman2019 (GEARS 版)": "Norman2019\nK562 CRISPRa",
             "Replogle2020 (2-gene, exp6)": "Replogle2020\nK562 CRISPRi",
             "Wessels2023 (CaRPool-seq)": "Wessels2023\nTHP-1 Cas13d"}
    tiny = {"Norman2019 (GEARS 版)": "Norman\n2019",
            "Replogle2020 (2-gene, exp6)": "Replogle\n2020",
            "Wessels2023 (CaRPool-seq)": "Wessels\n2023"}
    cov = cov.copy()
    cov["short"] = cov.dataset.map(short)
    cov["tiny"] = cov.dataset.map(tiny)
    cov = cov.set_index("dataset").loc[list(short)].reset_index()

    # ---------------- panel a : combination coverage -----------------------------------
    x = np.arange(len(cov))
    pct = cov.observed_pair_fraction * 100
    ax_a.bar(x, pct, 0.58, color=[C["verm"], C["orange"], C["green"]], edgecolor=C["black"],
             linewidth=0.6)
    for xi, (v, h) in enumerate(zip(pct, ["xx", "..", "//"])):
        ax_a.bar([xi], [v], 0.58, color="none", edgecolor=C["black"], linewidth=0.0, hatch=h)
        ax_a.text(xi, v + 1.4, f"{v:.2f}%", ha="center", va="bottom", fontsize=6.0,
                  fontweight="bold")
    ax_a.set_xticks(x)
    ax_a.set_xticklabels(cov["tiny"], fontsize=6.0)
    ax_a.set_ylim(0, 52)
    ax_a.set_ylabel("% of gene pairs\nobserved", fontsize=6.4)
    ax_a.set_title("Observed combination coverage", loc="left", fontsize=7.0)
    panel_label(ax_a, "a", dx=-0.38, dy=1.08)

    # companion table of what the coverage is made of
    blank(ax_a2)
    hdr = ["dataset", "genes in\nsingles", "observed\ncombinations", "theoretical\npairs",
           "coverage", "median pairs\nper gene", "cells per\ncombination"]
    colx = [0.000, 0.278, 0.402, 0.530, 0.642, 0.732, 0.870]
    for cx, h in zip(colx, hdr):
        ax_a2.text(cx, 0.95, h, fontsize=5.3, fontweight="bold", va="top", linespacing=1.25)
    ax_a2.plot([0, 1.0], [0.62, 0.62], color=C["black"], lw=0.6)
    for i, r in cov.iterrows():
        y = 0.50 - i * 0.165
        for cx, v in zip(colx, [r["short"].replace("\n", " ("),
                                f"{r.n_single_genes}", f"{r.n_combo}", f"{r.theoretical_pairs}",
                                f"{r.observed_pair_fraction*100:.2f}%",
                                f"{r.pairs_per_gene_median:g}",
                                f"{r.cells_per_combo_median:g}"]):
            ax_a2.text(cx, y, v + ")" if cx == 0.0 else v, fontsize=5.6, va="center")
        ax_a2.plot([0, 1.0], [y - 0.075, y - 0.075], color=C["lgrey"], lw=0.4)
    ax_a2.text(0.0, 0.03,
               "Norman2019 — the primary dataset of all 17 audited papers — has the sparsest "
               "coverage of the three.", fontsize=5.9, style="italic")
    dump(cov[["dataset", "short", "cell_line", "modality", "n_genes_eval", "n_single_genes",
              "n_combo", "theoretical_pairs", "observed_pair_fraction", "pairs_per_gene_median",
              "pairs_per_gene_min", "pairs_per_gene_max", "n_ctrl_cells",
              "cells_per_combo_median"]], "fig6_a")

    # ---------------- panel b : learning curves (three separate sub-panels) -------------
    models = [("additive_single", "Additive-Single", C["blue"], "o", (0, (4, 2))),
              ("additive_regression", "Additive-Regression", C["orange"], "s", "-"),
              ("interaction_ridge", "Interaction-Ridge", C["green"], "^", "-"),
              ("interaction_knn", "Interaction-kNN", C["purple"], "v", "-"),
              ("lowrank_r1", "Low-rank (r=1)", C["sky"], "D", "-"),
              ("no_change", "No-Change", C["grey"], "x", (0, (1, 2)))]
    brows = []
    for ax, (dfl, title, src) in zip(
            ax_b,
            [(lc_n, "Norman2019 (K562 CRISPRa)", "learning_curve_summary.tsv"),
             (lc_r, "Replogle2020 (K562 CRISPRi)", "replogle_learning_curve_summary.tsv"),
             (lc_w, "Wessels2023 (THP-1 Cas13d)", "wessels_learning_curve_summary.tsv")]):
        s_all = dfl[dfl.gene_set == "all"]
        for key, lab, col, mk, ls in models:
            s = s_all[(s_all.model == key) & (s_all.n_train_combos > 0)].sort_values("n_train_combos")
            if len(s) == 0:
                continue
            ax.plot(s.n_train_combos, s.mse_mean, marker=mk, ms=2.4, lw=0.9, ls=ls, color=col,
                    label=lab, markeredgecolor=C["black"], markeredgewidth=0.25)
            for _, r in s.iterrows():
                brows.append(dict(dataset=title, source_tsv=src, model=key, gene_set="all",
                                  n_train_combos=int(r.n_train_combos), mse_mean=r.mse_mean,
                                  mse_std=r.mse_std, n_rep=r.get("n_rep", np.nan)))
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("training combinations", fontsize=6.4)
        ax.set_title(title, loc="left", fontsize=6.6)
        ax.tick_params(labelsize=5.8)
    ax_b[0].set_ylabel("MSE, all genes (log scale;\neach panel has its own axis)", fontsize=6.3)
    h_b, l_b = ax_b[2].get_legend_handles_labels()
    fig.legend(h_b, l_b, loc="upper center", bbox_to_anchor=(0.53, 0.578), ncol=6,
               fontsize=5.8)
    panel_label(ax_b[0], "b", dx=-0.32, dy=1.18)
    ax_b[1].text(0.5, 1.30,
                 "Three separate panels with separate axes: the datasets use different DE "
                 "definitions and different gene spaces,\nso their curves must not be overlaid "
                 "and the top-20 DE numbers must not be compared across them.",
                 transform=ax_b[1].transAxes, ha="center", va="bottom", fontsize=5.9,
                 style="italic", linespacing=1.4)
    dump(pd.DataFrame(brows), "fig6_b")

    # ---------------- panel c : simulation ---------------------------------------------
    struct_en = {"none": "none (ε = 0, noise only)", "additive_gene": "additive per gene",
                 "lowrank": "low-rank ε", "sparse": "sparse ε", "random": "dense random ε"}
    simw = simw.copy()
    simw["structure_en"] = simw.structure.map(struct_en)
    simw["beats_additive"] = ~simw.best_model_mse.isin(["additive_single", "additive_regression"])
    sizes = sorted(simw.n_train_combos.unique())
    strs = ["none", "additive_gene", "lowrank", "sparse", "random"]
    grid = np.full((len(strs), len(sizes)), np.nan)
    for i, st in enumerate(strs):
        for j, nz in enumerate(sizes):
            r = simw[(simw.structure == st) & (simw.n_train_combos == nz)]
            if len(r):
                grid[i, j] = 100.0 * float(r.rel_gain_vs_additive_single.iloc[0])
    im = ax_c1.imshow(grid, cmap="BuPu", aspect="auto", vmin=0, vmax=70)
    for i, st in enumerate(strs):
        for j, nz in enumerate(sizes):
            r = simw[(simw.structure == st) & (simw.n_train_combos == nz)]
            if not len(r):
                continue
            v = grid[i, j]
            beats = bool(r.beats_additive.iloc[0])
            ax_c1.text(j, i, f"{v:.1f}" + ("*" if beats else ""), ha="center", va="center",
                       fontsize=5.4, color="white" if v > 40 else C["black"],
                       fontweight="bold" if beats else None)
    ax_c1.set_xticks(range(len(sizes)))
    ax_c1.set_xticklabels([str(s) for s in sizes], fontsize=5.8)
    ax_c1.set_yticks(range(len(strs)))
    ax_c1.set_yticklabels([struct_en[s] for s in strs], fontsize=5.8)
    ax_c1.set_xlabel("training combinations (simulated)", fontsize=6.4)
    ax_c1.set_title("Simulation: MSE gain of the best model over Additive-Single (%)\n"
                    "* = the winner is a non-additive model", loc="left", fontsize=6.8)
    for sp in ax_c1.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.6)
    cb = fig.colorbar(im, ax=ax_c1, fraction=0.028, pad=0.018)
    cb.ax.tick_params(labelsize=5.4)
    cb.set_label("% gain vs Additive-Single", fontsize=5.6)
    panel_label(ax_c1, "c", dx=-0.47, dy=1.14)

    crows = simw[["structure", "structure_en", "n_train_combos", "best_model_mse", "best_mse",
                  "additive_single_mse", "rel_gain_vs_additive_single", "best_eps_r2",
                  "best_eps_r2_model", "n_models", "beats_additive"]].copy()
    dump(crows, "fig6_c1")

    null_level = float(simw.loc[(simw.structure == "none")
                                & (simw.n_train_combos == max(sizes)), "best_eps_r2"].iloc[0])
    for st, col, mk in [("none", C["verm"], "o"), ("additive_gene", C["orange"], "s"),
                        ("lowrank", C["blue"], "^"), ("sparse", C["green"], "v"),
                        ("random", C["purple"], "D")]:
        s = simw[simw.structure == st].sort_values("n_train_combos")
        ax_c2.plot(s.n_train_combos, s.best_eps_r2, marker=mk, ms=2.4, lw=0.9, color=col,
                   label=struct_en[st], markeredgecolor=C["black"], markeredgewidth=0.25)
    ax_c2.axhline(null_level, color=C["verm"], lw=1.0, ls=(0, (4, 2)))
    ax_c2.text(9500, null_level - 0.11,
               f"null level {null_level:.2f}\n(ε = 0, noise only;\nAdditive-Regression)",
               fontsize=5.0, color=C["verm"], va="top", ha="right")
    ax_c2.axhline(0, color=C["black"], lw=0.6)
    ax_c2.set_xscale("log")
    ax_c2.set_xlabel("training combinations", fontsize=6.4)
    ax_c2.set_ylabel("best R² on ε", fontsize=6.4)
    ax_c2.set_ylim(-0.05, 1.60)
    ax_c2.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_c2.tick_params(labelsize=5.8)
    ax_c2.set_title("A positive R² on ε does not\nmean ε was learned", loc="left", fontsize=6.6)
    ax_c2.legend(loc="upper left", bbox_to_anchor=(-0.02, 1.01), fontsize=4.9, ncol=1)
    dump(simw[["structure", "structure_en", "n_train_combos", "best_eps_r2",
               "best_eps_r2_model"]], "fig6_c2")

    # ---------------- panel d : shape of coverage ---------------------------------------
    sel = shp[(shp.model == "additive_regression") & (shp.gene_set == "all")
              & (shp.metric == "mse")].sort_values("n_train_combos")
    as_mse = float(shp[(shp.model == "additive_single") & (shp.gene_set == "all")
                       & (shp.metric == "mse")].spread_mean.iloc[0])
    sizes_d = sel.n_train_combos.to_numpy()
    xd = np.arange(len(sizes_d))
    wdt = 0.26
    for k, (col_name, lab, col, hat) in enumerate(
            [("hub_mean", "hub (concentrated)", C["verm"], "xx"),
             ("random_mean", "random", C["grey"], ""),
             ("spread_mean", "spread (broad and thin)", C["green"], "//")]):
        ax_d1.bar(xd + (k - 1) * wdt, sel[col_name] * 1e3, wdt, color=col,
                  edgecolor=C["black"], linewidth=0.6, hatch=hat, label=lab)
    for i, r in enumerate(sel.itertuples()):
        pct = 100.0 * r.hub_minus_spread / as_mse
        ax_d1.text(xd[i] - wdt, r.hub_mean * 1e3 + 0.035,
                   f"+{pct:.0f}%" + ("*" if r.significant else ""),
                   ha="center", va="bottom", fontsize=6.0, color=C["verm"], fontweight="bold")
    ax_d1.axhline(as_mse * 1e3, color=C["blue"], lw=0.9, ls=(0, (4, 2)))
    ax_d1.text(len(sizes_d) - 0.55, 1.86,
               f"Additive-Single = {as_mse*1e3:.2f} (shape-invariant by construction)",
               ha="right", va="bottom", fontsize=5.7, color=C["blue"])
    ax_d1.set_xticks(xd)
    ax_d1.set_xticklabels([str(s) for s in sizes_d], fontsize=6.0)
    ax_d1.set_xlabel("training combinations (held fixed within each group)", fontsize=6.4)
    ax_d1.set_ylabel("MSE, all genes ($\\times10^{-3}$)\nAdditive-Regression", fontsize=6.4)
    ax_d1.set_ylim(0, 2.30)
    ax_d1.set_title("Holding the number of combinations fixed, the shape alone moves\n"
                    "MSE by 7–17%: spread \u2248 random, both better than hub  (orange label =\n"
                    "hub − spread as a % of the Additive-Single MSE; * = CI excludes 0)",
                    loc="left", fontsize=6.8)
    ax_d1.legend(loc="upper right", ncol=3, fontsize=5.8)
    panel_label(ax_d1, "d", dx=-0.135, dy=1.30)

    dsel = sel[["model", "n_train_combos", "gene_set", "metric", "n_rep", "hub_mean",
                "spread_mean", "random_mean", "hub_minus_spread", "ci_lo", "ci_hi",
                "significant"]].copy()
    dsel["additive_single_mse_reference"] = as_mse
    dsel["hub_minus_spread_pct_of_additive_single"] = 100.0 * dsel.hub_minus_spread / as_mse
    dump(dsel, "fig6_d1")

    # the two coverage statistics that hub and spread move in opposite directions
    for strat, col, mk in [("hub", C["verm"], "x"), ("random", C["grey"], "o"),
                           ("spread", C["green"], "s")]:
        s = shd[shd.strategy == strat].sort_values("n_train_combos")
        ax_d2.plot(s.frac_test_genes_in_train_pairs, s.pairs_per_gene_max, marker=mk, ms=3.0,
                   lw=0.9, color=col, label=strat, markeredgecolor=C["black"],
                   markeredgewidth=0.25)
        for _, r in s.iterrows():
            ax_d2.annotate(f"{int(r.n_train_combos)}",
                           (r.frac_test_genes_in_train_pairs, r.pairs_per_gene_max),
                           textcoords="offset points", xytext=(3, 2.0), fontsize=4.6,
                           color=col)
    corrs = shm.corr_of_two_predictors.unique()
    ax_d2.set_xlabel("fraction of test genes seen\nin a training pair", fontsize=6.4)
    ax_d2.set_ylabel("max pairs per gene", fontsize=6.4)
    ax_d2.tick_params(labelsize=5.8)
    ax_d2.set_ylim(1.2, 11.5)
    ax_d2.set_title("hub and spread move the two\ncoverage statistics in opposite\ndirections",
                    loc="left", fontsize=6.4)
    ax_d2.legend(loc="upper left", fontsize=5.6)
    ax_d2.text(1.0, 0.02,
               f"collinearity of the two\npredictors: r = {min(corrs):.2f} to {max(corrs):.2f}",
               transform=ax_d2.transAxes, ha="right", va="bottom", fontsize=4.9,
               bbox=dict(boxstyle="round,pad=0.25", facecolor=C["yellow"],
                         edgecolor=C["black"], linewidth=0.4))
    d2 = shd.copy()
    d2["corr_of_two_predictors_min"] = min(corrs)
    d2["corr_of_two_predictors_max"] = max(corrs)
    dump(d2, "fig6_d2")

    save(fig, "fig6")



# ======================================================================================
MAKERS = {"1": fig1, "2": fig2, "3": fig3, "5": fig5, "6": fig6}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fig", default="all", help="1 | 2 | 3 | 5 | 6 | all")
    args = ap.parse_args()
    keys = list(MAKERS) if args.fig == "all" else [args.fig]
    for k in keys:
        if k not in MAKERS:
            raise SystemExit(f"unknown figure {k!r} (Figure 4 is built by another agent)")
        print(f"[fig{k}]")
        MAKERS[k]()


if __name__ == "__main__":
    main()
