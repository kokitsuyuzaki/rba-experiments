#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Assemble the Supplementary Figures into one PDF, one figure per page with its caption.

    /data/conda/envs/rba-additive/bin/python scripts/phase7/build_supplementary_figures.py

The source images are the figures the analyses already produced under results/; nothing is
redrawn and no image is edited by hand. Each page carries the figure, its number, its caption
and the path of the file it came from, so every supplementary panel is traceable to the
analysis that made it. The individual PNG/SVG files stay where they are and are not deleted.

Also writes manuscript/supplementary_figure_legends.md with the same captions as text.
"""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path(__file__).resolve().parents[2]
OUT_PDF = ROOT / "manuscript" / "supplementary_figures.pdf"
OUT_MD = ROOT / "manuscript" / "supplementary_figure_legends.md"

A4 = (8.27, 11.69)

# (source path relative to repo root, caption)
FIGURES: list[tuple[str, str]] = [
    (
        "results/phase4/metric_audit/figures/fig1_synthetic_metric_behaviour.png",
        "Behaviour of seven metrics on a six-gene synthetic dataset with thirteen hand-constructed "
        "predictions whose correct ordering is known in advance. Colour is min–max scaled within each "
        "metric column, so it compares predictions, not metrics. Raw Pearson correlation scores a "
        "No-Change prediction at 0.91 and a prediction with every sign inverted at 0.58 — on that "
        "metric, moving every gene the wrong way still looks moderately good. The metrics computed on "
        "the difference from control (Pearson-delta, R²-delta) and direction concordance rank the same "
        "two predictions at or below zero. Note also row 08, a prediction containing only the "
        "non-additive component: every metric scores it poorly, which is why a benchmark cannot "
        "establish that a method captured non-additivity by scoring well overall. This is the synthetic "
        "half of the M2 diagnostic in Results 4; the real-data half is Supplementary Figure 2."
    ),
    (
        "results/phase4/metric_audit/figures/fig2_nochange_ratio_by_metric.png",
        "Ability of each metric to separate a No-Change prediction from the study's own proposed "
        "method, over every evaluation pack in which both could be computed. The quantity is the ratio "
        "of the No-Change score to the proposed method's score on the same conditions; a ratio near 1 "
        "means the metric cannot tell the two apart, and the dashed line marks the 0.90 threshold set "
        "in advance. Raw Pearson correlation has a median ratio of 0.983 over 616 comparisons and "
        "exceeds 0.90 in 77.6% of them; raw R² behaves the same way (median 0.968). The metrics the "
        "studies report as primary do separate the two: median 0.502 for MSE and for MSE on the "
        "difference from control, 0.710 for RMSE. Six metrics have no interpretable ratio at all — the "
        "delta-based correlations and R², and direction concordance — because a No-Change prediction "
        "leaves their denominator zero or undefined, which is itself a reason not to report them alone. "
        "Real-data half of the M2 diagnostic in Results 4."
    ),
    (
        "results/phase4/metric_audit/figures/fig3_additive_loses_by_metric.png",
        "Fraction of comparisons in which an additive baseline scores worse than the study's own "
        "proposed method, by metric and evaluation gene set. We looked for these cases deliberately "
        "rather than reporting only the comparisons the additive baselines win. Over all 10,656 "
        "comparisons the additive baselines lose 19.6% of the time, so the headline result is a "
        "majority and not a sweep. The losses concentrate in two places: effect-magnitude ratio, where "
        "the additive baselines over-estimate the size of the response while the original methods "
        "under-estimate it (0.29–0.32 across gene sets), and the sign-based metrics on the top-20 "
        "differentially expressed genes, where direction concordance and the fraction of genes moved "
        "the wrong way both reach 0.45. On squared error the additive baselines lose least often "
        "(0.10–0.20). Neither family of metric is broken; they measure a different aspect of the "
        "prediction from squared error, which is the point of M1."
    ),
    (
        "results/phase4/metric_audit/figures/fig4_w2_vs_mean_mse.png",
        "Why Wasserstein-2 distance and squared error can disagree, shown on constructed predictions. "
        "Wasserstein-2 compares whole distributions, so it penalises a deterministic prediction even "
        "when its mean is exactly correct: 'deterministic_mean_exact' has an MSE of the condition mean "
        "of zero but a W2 of 1.30, worse than 'generative_wrong_mean_half', whose mean is wrong by half "
        "the effect (W2 = 0.87). A method that outputs a single profile per condition is therefore "
        "penalised by W2 relative to one that samples, independently of how accurate its mean is. This "
        "is the mechanism behind the one metric-dependent verdict in this audit: scLAMBDA, which "
        "samples, beats both additive baselines on W2 over highly variable and differentially expressed "
        "genes (13.26 versus 16.84–16.89) while losing to them on Pearson correlation (Results 3)."
    ),
    (
        "results/phase4/nonadditive/figures/fig05_additive_vs_epsilon.png",
        "Geometry of the additive and non-additive components over the 131 decomposable Norman2019 "
        "combinations, where ε = μ_AB − μ_A − μ_B + μ_0. Left: ‖ε‖₂ grows with ‖δ_A + δ_B‖₂ (Pearson r "
        "= 0.73) but stays below it in every combination. Middle: the ratio ‖ε‖₂/‖δ_A+δ_B‖₂ is mostly "
        "0.3–0.7 and falls slightly as the additive effect grows (Spearman ρ = −0.39). Right: the two "
        "components are not orthogonal — the median cos(δ_A+δ_B, ε) is −0.42 and the cosine is negative "
        "in about three-quarters of combinations, so ε typically cancels part of the additive effect, "
        "the signature of saturation. Because the components do not add in norm, the ratio reported in "
        "Figure 4a must not be read as a share of explained variance."
    ),
    (
        "results/phase4/nonadditive/figures/fig08_spectrum_effective_rank.png",
        "Singular spectrum of the additive, observed and non-additive effect matrices, with a noise "
        "reference generated by resampling cells. Left: the additive matrix δ_A+δ_B collapses to "
        "machine precision after about 73 components, which is its construction rank; the observed and "
        "non-additive matrices do not. Right: cumulative share of squared singular values. ε "
        "concentrates less than the additive and observed matrices but far more than the noise "
        "reference, reaching 90% at 46 components against 131 available (participation ratio 8.1, "
        "effective rank 93.8). These are descriptive statistics on uncorrected matrices and are not a "
        "formal test of low-rankness; the noise-corrected values and the orthogonal decomposition are "
        "reported in Figure 4d and Results 5."
    ),
    (
        "results/phase4/nonadditive/figures/fig12_eps_r2_vs_eps0_null.png",
        "The ε skill score of every audited method variant, against the nulls that define what a "
        "positive score would have to beat. Zero on this axis is the zero-ε model, which is "
        "Additive-Single; a bar to the left of zero means the variant predicts the non-additive effect "
        "worse than assuming it is absent. All 17 variants shown, from 7 studies, fall to the left of "
        "zero, and the error bars of the 14 that enter the main analysis exclude zero (Figure 4b shows "
        "the same 14 with combination-clustered intervals). The vertical lines mark what can be scored "
        "without any non-additive signal at all: 0.011 and 0.008 on an all-noise synthetic control, and "
        "0.533 in a simulation with ε set exactly to zero and 1,000 training combinations, where "
        "Additive-Regression gains that much purely by using the double-perturbation data to shrink "
        "sampling error in the single-perturbation means. Any positive ε skill score below that level "
        "is uninformative about whether interaction was learned."
    ),
    (
        "results/phase4/noise_ceiling/fig5_epsilon_noise.png",
        "How much of the measured non-additive effect is cell-sampling error. ε is a fourfold "
        "difference of condition means, so it accumulates the sampling error of four estimates and is "
        "the least reliably measured quantity these benchmarks involve. Left: observed ‖ε‖² against the "
        "value expected from sampling noise alone; every one of the 131 combinations lies above the "
        "identity line, so the point estimate of the noise-corrected ‖ε‖² is positive in all of them. "
        "This is a statement about point estimates, not a per-combination significance test. Right: the "
        "distribution of the noise fraction, median 0.30 — in a typical combination, roughly a third of "
        "the measured ‖ε‖² is sampling error, and in a few it is nearly all of it. As the figure's own "
        "note states, the noise variance here is finite-cell sampling error from a split-half of one "
        "experiment; batch and biological variation are excluded, so it is an underestimate."
    ),
    (
        "results/phase4/noise_ceiling/fig2_batch_and_construct.png",
        "The limit on how far the noise estimates in this study can be trusted. Left: reliability "
        "across experimental batch (10x gemgroup) compared with a cell-count-matched random split of "
        "the same cells. With 4 versus 4 gemgroups the two curves nearly coincide, so no batch effect "
        "is detectable beyond cell sampling; the lower 1-versus-1 curve reflects fewer cells, not "
        "batch. Reliability falls from 1.00 for mean expression to 0.53 for the non-additive effect in "
        "the 4-versus-4 split and to 0.21 in the 1-versus-1 split. Right: splitting by guide construct "
        "(47 genes, median 258 cells per side) gives 0.999 against 0.999 for mean expression and 0.873 "
        "against 0.875 for the main effect — again indistinguishable from a random split of the same "
        "cells. The figure's own note states the reason this cannot settle the question: gemgroups and "
        "constructs come from the same screen and the same transduced cell pool, so they are not "
        "independent biological replicates. Every noise floor in this study is therefore cell-sampling "
        "error only, and is optimistic."
    ),
    (
        "results/phase4/learning_curve/learning_curve_mse.png",
        "Learning curves in Norman2019 (K562, CRISPRa) on the GEARS split: error on a fixed held-out "
        "set of 40 double perturbations against the number of double-perturbation combinations in "
        "training, with a band of ±1 SD over 20 draws of the training set. Additive-Single does not use "
        "the combinations and is flat by construction (dashed). Error decreases monotonically up to the "
        "maximum 91 combinations the data allow, and the final interval is no smaller than the one "
        "before it (60 → 91: −6.0% to −9.2% over all 5,045 genes, −10.4% to −15.2% on the top-20 "
        "differentially expressed genes), so the curve has not saturated within the measured range. No "
        "extrapolation beyond that range was performed. Low-rank (rank 5) is off scale at the smallest "
        "sizes."
    ),
    (
        "results/phase4/learning_curve/replogle_learning_curve.png",
        "Learning curves in Replogle2020 (K562, CRISPRi), an additional analysis and not a reproduction "
        "of any published benchmark. The training pool holds only 25 combinations, so the intervals are "
        "wide and the conclusions are correspondingly weak, as the figure's own subtitle states. (A) "
        "Prediction error still falls over the last step (20 → 25 combinations, −4.3% to −13.1%). (B) "
        "The ε skill score relative to the zero-ε model rises to about 0.35 for Additive-Regression and "
        "Interaction-Ridge — but this is the regime Supplementary Figure 7 warns about, where a "
        "positive score is obtainable without any non-additive signal. Low-rank variants are unstable "
        "here (83 points off scale)."
    ),
    (
        "results/phase4/learning_curve/wessels_learning_curve.png",
        "Learning curves in Wessels2023 (CaRPool-seq, THP-1, Cas13d), also an additional analysis. This "
        "dataset has by far the densest combination coverage of the three (41.8% of gene pairs "
        "observed, against 2.4% for Norman2019), and the dashed vertical line marks the largest "
        "training size Norman2019 can reach (91) for comparison. Error decreases over the last step (80 "
        "→ 118 combinations, −3% to −5%) and the ε skill score keeps rising to 118 combinations, so "
        "this curve has not saturated either. As the figure's note records, the cell line and "
        "perturbation modality both differ from Norman2019, so differences in curve shape must not be "
        "attributed to coverage alone, and the top-20 numbers are not comparable across datasets "
        "because the differential-expression definitions and gene spaces differ."
    ),
    (
        "results/phase4/learning_curve/coverage_shape.png",
        "Effect of the shape of perturbation coverage at a fixed number of training combinations "
        "(Norman2019, GEARS split; additional analysis). (A, B) The three strategies achieve the "
        "intended shapes: hub concentration maximises pairs per gene while spreading maximises the "
        "fraction of test genes seen in a training pair. (D–F) For all three predictors, concentrating "
        "the training pairs on a few hub genes is the worst strategy at every size tested; spreading "
        "and random behave similarly. The effect is 7–17% of MSE, comparable to multiplying the number "
        "of combinations by about 1.5. Only the ordering against hub concentration is claimed: the two "
        "coverage statistics move in opposite directions under these strategies (collinearity r = −0.90 "
        "to −0.75) and cannot be separated within Norman2019's pool of 91 combinations, so the sign of "
        "the coefficients is trustworthy but their magnitudes are not. (C) The low-rank diagnostic "
        "stays below the +0.05 threshold set in advance throughout, so no low-rank structure is "
        "recovered at these sizes under any coverage shape."
    ),
    (
        "results/phase4/learning_curve/simulation_structures.png",
        "Simulation across five generative processes for the non-additive effect (150 single "
        "perturbations, 100 genes, 200 held-out combinations, 3 replicates; band ±1 SD). The red dashed "
        "line marks 91, the largest number of combinations actually available in Norman2019. Top row: "
        "MSE relative to Additive-Single, where below 1 is better. Bottom row: ε skill score. A "
        "non-additive model overtakes Additive-Single only well to the right of the Norman2019 line, "
        "and in the three left-hand panels — the structures that would require learning interaction as "
        "such — the crossing needs 1,000–3,000 combinations, an order of magnitude beyond any current "
        "dataset. In the two right-hand panels the winners succeed because ε is absorbable into "
        "per-gene main effects or absent altogether, which is not evidence that interaction was "
        "learned. Across the full grid a non-additive model wins in 24 of 111 settings, of which one "
        "corresponds to genuinely learned bilinear interaction."
    ),
    (
        "results/phase6/13_biolord/figures/ablation_c1_biolord.png",
        "Ablation of biolord (C1), run in this audit under the original evaluation conditions. Left: "
        "normalised MSE on the top-20 differentially expressed genes by subgroup, for the original "
        "configuration, with the Gene Ontology features removed, with those features shuffled while "
        "preserving the exact multiset of feature rows, and with the non-linear decoder replaced by a "
        "linear map. Removing the GO features degrades performance in the three subgroups whose "
        "predictions pass through the decoder, and shuffling them is worse still — a result in the "
        "original study's favour, and the only one of the three Phase 6 ablations that came out that "
        "way. Right: on the 64 condition-splits where the additive baselines apply, all four biolord "
        "configurations give the same value (about 0.09) because a both-singles-observed prediction bypasses the "
        "decoder entirely; Additive-Single and Additive-Regression match it. Replacing the decoder with "
        "a linear map produced no clear degradation anywhere; we do not call this equivalence, as no "
        "margin was set in advance. This is the first executed instance of the non-linearity ablation, "
        "which 0 of the 16 applicable studies had reported."
    ),
    (
        "results/phase6/14_GenePert/phase6_c2_norman.png",
        "Factorial separation of two features of GenePert's released pipeline (C2). Left column: a 2 × "
        "2 over a condition-naming mismatch and selection of the penalty and model family on the test "
        "fold. Fixing the selection alone changes nothing (3.506 → 3.506 RMSE, 0.853 → 0.853 "
        "Pearson-delta; paired interval [0, 0]), because the nested cross-validation picks the same "
        "ridge penalty in every fold. The entire difference between the published procedure and the "
        "fully corrected one comes from the naming mismatch, which also changes the condition count "
        "from 129 to 131. Right column: under leakage-free selection on the 129 regression-estimable "
        "conditions, Additive-Regression attains a lower RMSE (3.459) and a higher Pearson-delta "
        "(0.904) than every GenePert variant and than GEARS. A training-set mean is far worse (6.789 / "
        "0.557), so the comparison is not trivially won. Selection on test bites in the opposite "
        "direction for other rows of the same table, so this null result does not generalise to other "
        "pipelines."
    ),
    (
        "results/phase6/11_TxPert/ablation_c3_subgroups.png",
        "How far TxPert's own 'Additive Baseline' departs from a sum of observed single effects (C3), "
        "by subgroup, as mean ± SD over 5 GEARS splits. V1 is the released definition, which "
        "substitutes a global mean Δ for single perturbations absent from training; V2 restricts to the "
        "conditions where no substitution occurs; V3 imputes zero instead. The baseline is purely "
        "additive in 64 of 561 test conditions (11.4%), and where neither single is in "
        "training no prediction is additive at all. Comparing V1 against V3 on the same conditions "
        "shows the substitution helps the baseline rather than weakening it (+0.0431 [+0.0147, "
        "+0.0715]); V3 even falls below zero there. Where no substitution occurs (V2 on "
        "both-singles-observed conditions) this baseline and our Additive-Single agree to within 3 × 10⁻⁸. The dashed and "
        "dotted lines are values digitised from the paper and are computed on a different condition "
        "set, so the vertical offset between them and the bars must not be read as the effect of the "
        "substitution rule."
    ),
    (
        "results/phase5/figures/fig2_applicability.png",
        "Fraction of each study's own test conditions to which Additive-Single could be applied, shown "
        "per study and never averaged, because each study's denominator is a different set of "
        "conditions. Only 01 CPA (131/131) and 17 SAMS-VAE (33/33) reach 100%; 04 scGPT reaches 12.1% "
        "(14 of 116). 02 GEARS is omitted because its condition count varies between splits, and 08 "
        "Scouter is shown with its three split-specific denominators (71/71, 0/48, 0/6) because it is "
        "the one study where Additive-Single and Additive-Regression do not have the same applicable "
        "set. This is the quantity that separates 'an additive baseline scored better' from 'the "
        "published claim no longer holds', and it is the reason the verdict counts (7 and 10 of 17) are "
        "so much larger than the claim counts (0 and 1 of 16)."
    ),
]


def main() -> int:
    missing = [src for src, _ in FIGURES if not (ROOT / src).exists()]
    if missing:
        print("MISSING SOURCE IMAGES:")
        for m in missing:
            print("  ", m)
        return 1

    md = [
        "# Supplementary figure legends",
        "",
        "Assembled into `manuscript/supplementary_figures.pdf` by "
        "`scripts/phase7/build_supplementary_figures.py`. Every panel is a figure produced by the "
        "analysis that it reports; none was redrawn or edited by hand for this document, and the "
        "individual image files remain in the repository at the paths given below.",
        "",
    ]

    with PdfPages(OUT_PDF) as pdf:
        for i, (src, caption) in enumerate(FIGURES, start=1):
            fig = plt.figure(figsize=A4)
            ax = fig.add_axes([0.07, 0.30, 0.86, 0.63])
            ax.imshow(mpimg.imread(ROOT / src))
            ax.axis("off")
            fig.text(0.07, 0.955, f"Supplementary Figure {i}", fontsize=11, fontweight="bold")
            body = f"Supplementary Figure {i} | {caption}"
            fig.text(
                0.07,
                0.265,
                "\n".join(textwrap.wrap(body, 108)),
                fontsize=8.2,
                va="top",
                linespacing=1.45,
            )
            fig.text(0.07, 0.030, f"Source: {src}", fontsize=6.5, color="#555555")
            pdf.savefig(fig)
            plt.close(fig)
            md += [f"**Supplementary Figure {i} |** {caption}", "", f"*Source: `{src}`*", ""]

        d = pdf.infodict()
        d["Title"] = "Supplementary Figures"
        d["Subject"] = (
            "Beyond Model Complexity: A Retrospective Benchmark Audit of Combinatorial "
            "Genetic Perturbation Prediction"
        )

    OUT_MD.write_text("\n".join(md))
    print(f"wrote {OUT_PDF.relative_to(ROOT)} ({len(FIGURES)} figures, "
          f"{OUT_PDF.stat().st_size/1e6:.1f} MB)")
    print(f"wrote {OUT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
