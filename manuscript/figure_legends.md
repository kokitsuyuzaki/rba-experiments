# Manuscript figure legends

Main figures only. Each legend is the final text for the figure of the same number in
`manuscript/figures/`; the numbers in every legend are the numbers written verbatim to
`manuscript/tables/figure_source_data/fig<N>_<panel>.tsv` by the generating script.

| Figure | Generating script | Source data |
|---|---|---|
| 1, 2, 3, 5, 6 | `scripts/phase6/make_figures.py --fig <N>` | `manuscript/tables/figure_source_data/fig{1,2,3,5,6}_*.tsv` |
| 4 | `scripts/phase6/make_figure4.py` | `manuscript/tables/figure_source_data/fig4_*.tsv` |

Every figure is saved as PNG (600 dpi), SVG and PDF at a fixed width of 180 mm. Colours are the
Okabe-Ito colour-blind-safe palette, supplemented by hatching and distinct markers so that the panels
survive greyscale printing.

**A note that applies to every figure in this study.** All 17 audited papers use the same primary
experiment (Norman2019, K562, CRISPRa). Counts out of 17 are counts of *papers*, never of independent
biological validations, and rates with different denominators are never pooled.

---

## Figure 1

**Figure 1 | What a Retrospective Benchmark Audit is, and how concentrated the field it audits is.**
**(a)** A conventional benchmark study collects several methods onto one common dataset, one common split and
one common metric, and returns a single ranking; each paper's own evaluation condition is discarded.
A Retrospective Benchmark Audit instead preserves each paper's own data, split and metric, adds the baselines
that were missing from that paper — here Additive-Single and Additive-Regression — and asks, separately for
every paper, whether that paper's own claim is still supported. The two designs answer different questions and
the audit's verdicts are per paper, never pooled into one ranking.
**(b)** Flow of the 17-paper audit cohort. Numbers are the papers carried forward at each stage; the red text
gives what stalled there. A paper that stalls stays in the denominator of every later rate, so no rate in this
study is computed over "the papers that worked". Additive baselines could be added to at least one test
condition in all 17 papers, but to *every* test condition in only 2 (01 CPA, 17 SAMS-VAE).
**(c)** All 17 audited papers use the same primary experiment: Norman2019 (K562, CRISPRa, GEO GSE133344).
The cohort covers one cell line and one perturbation modality, contains no triple-or-higher perturbation, and
observes only 2.40% of the gene pairs that its 105 single-perturbation genes could in principle form. The 17
papers nevertheless preprocess that one experiment into 8 versions of which 7 differ in content; the most
common version (the GEARS preprocessing) is shared by 9 of the 17 papers.

---

## Figure 2

**Figure 2 | Reproduction on two axes, where the additive baselines could be applied, and the three events.**
**(a, b)** The two reproduction axes are reported separately and are **not** collapsed into a single
"reproduction rate": axis A records the provenance of the implementation this study actually ran, axis B records
whether the paper's own conclusion was reproduced. Only 6 of the 17 papers are clean on both axes
(02 GEARS, 05 scFoundation, 08 Scouter, 12 scLAMBDA, 15 scGenePT, 17 SAMS-VAE). Denominator 17 throughout.
**(c)** Fraction of each paper's own test conditions to which the additive baselines could be applied, shown
per paper and **never averaged across papers**, because each paper's denominator is a different set of
conditions. 02 GEARS is marked NA: its applicable set is 9–15 conditions per split, so the denominator itself
varies between splits. Only 01 CPA and 17 SAMS-VAE reach 100%; 04 scGPT reaches 12.1% (14 of 116 conditions).
**(d)** The three events, each with its own denominator. E1 and E2 have denominator 17; E3 has denominator 16,
because 01 CPA made no superiority claim on Norman. **E2 means "best among the comparators this study could
reproduce and evaluate", not "best among all comparators"**; the red-outlined bars are the subset in which every
comparator the paper listed was re-run (01 CPA, 05 scFoundation, 13 biolord, 17 SAMS-VAE), which is 4 / 17 for
both additive models. E3 strict requires the superiority claim itself to be overturned; **E3 broad is a rank
reversal within the auditable evaluation units only and is not "the overall claim was overturned"**.
Additive-Single and Additive-Regression are shown as separate bars throughout; neither is selected on the test set.

---

## Figure 3

**Figure 3 | Three recurring defects in the benchmark designs themselves.**
**(a)** What each paper called an additive baseline, classified into five categories.
**The count depends on the definition used — 6 / 17 papers report an additive comparison with results, while
10 / 17 have some "additive" baseline somewhere in the paper — and both denominators are shown.** Of the ten,
three are a sum of single effects over the control (02 GEARS, 08 Scouter, 15 scGenePT); three are demonstrably
not a sum in expression space (01 CPA takes a *mean*; 14 GenePert sums *embeddings*; 13 biolord uses one guide
orientation only); one (11 TxPert) is a sum extended by imputing single effects absent from training, which
helps rather than weakens that baseline (Results 4); and **three (04 scGPT, 09 scLong, 17 SAMS-VAE) could not be
determined from the paper, its supplement or its released code, and are therefore NOT counted as mis-specified.**
**(b)** Raw Pearson correlation over all genes cannot separate a No-Change prediction from the paper's own
method: the raw-Pearson ratio is at least 0.98 in all 13 studies for which it could be computed
(0.98056 at lowest; 0.96 for raw R² on the same slice), far above the 0.90 threshold set in advance, and
in 05 scFoundation and 07 AIDO.Cell No-Change is the better of the two. This is defect M2. **The slice is
part of the claim: subgroups pooled, all genes, mean aggregation. On the top-20 DE genes the same ratio
falls to 0.83–0.95.** The papers' *primary* metrics (MSE or Pearson-delta on the top-20 DE genes) are not
affected by this failure.
**(c)** Eleven ablation items across the 17 papers, as a fraction of the papers each item applies to.
**No paper ablated the component that creates the non-additivity its method is built to capture
(0 of the 16 papers to which the item applies, 0 / 17 overall)**, and only 1 of 14 re-tuned hyper-parameters
per ablation.
**(d)** Fraction of method pairs whose order reverses when the paper's primary metric is replaced by another
metric. The rate is above zero in all 16 audited packs, from 29.2% (01 CPA) to 2.2% (10 PertAdapt); pooled over
all 231,678 method-pair comparisons it is 12.1% (28,136). Restricted to the per-paper slice the bars are drawn
from (mean aggregation, pooled subgroup) the pooled rate is 11.3% (5,497 of 48,567). **11 TxPert is absent from
both denominators because it could not be run, so the denominator here is 16 papers (17 packs; 14 GenePert
contributes one pack per dataset), not 17 papers. In three further packs (06 GeneCompass, 09 scLong,
10 PertAdapt) the study's own method could not be run either, so their bars rank the additive baselines,
the reference models and — in 06 only — the GEARS comparator against one another; these are the three
lowest bars (2.19%–2.97%, pooled 2.71%). Over the 14 packs from the 13 studies whose own method is
present the pooled rate is 12.21% and the range is 3.98%–29.20%.** **This is M1 — the metrics measure different aspects of the
prediction — and is not on its own evidence that the papers' metrics are inappropriate.**

---

## Figure 4

**Figure 4 | Non-additive effects: how large they are, whether anyone predicts them, and what
low-rankness does and does not buy.**
**(a)** Magnitude of the non-additive effect ε = μ_AB − μ_A − μ_B + μ_0 over the 131 decomposable
Norman2019 combinations, on four preprocessing scales. The median ‖ε‖₂ is 0.39–0.44 of the additive
main effects on every scale, so the conclusion does not depend on the normalisation. **The additive
and non-additive parts do not add in norm**: the median cos(δ_A+δ_B, ε) is −0.420 and 72.5% of
combinations are negative, so ‖ε‖₂/‖δ_A+δ_B‖₂ must not be read as a variance share.
**(b)** Skill score for ε, zero at Additive-Single, for each of the 14 audited method variants.
Grey bars are the 95% intervals over method × condition rows, as previously reported; blue bars cluster
the resampling on perturbation combinations, which is the unit that actually repeats (each combination
contributes 8.6 rows on average). **All 14 upper bounds stay below zero under both schemes, but the
clustered intervals are up to 2.2× wider, so the previously reported intervals were too narrow.**
In six variants (scGenePT's five annotation variants and the scGPT checkpoint distributed with that
study) the grey and blue bars are identical, because those variants have one split, one run and 14
conditions, so every condition is already its own cluster and clustering is inert by construction.
The 14 variants are 7 distinct algorithms from 7 of the 17 studies and a single experiment; these are
separate denominators and are not pooled. biolord's score of ≈0 is structural — its combination
prediction is the sum of its own single predictions — and is not a measure of skill.
**(c)** Whether the reference point changes the answer, for scLAMBDA, the one method whose predictions
are stored for all 234 conditions so that both references can be computed on identical conditions.
(a) scores the model against the observed single effects; (b) against the model's own predicted singles.
Error bars are 95% intervals clustered on combinations. **Where the constituent singles are absent from
training the two diverge (−2.42 vs −0.22), so most of the negative score there is the model's own
single-perturbation error rather than its handling of interaction; where both singles are in training —
the condition set every primary verdict in this study rests on — the two agree.**
**(d)** Low-rankness in sample against predictability out of sample, for the same ε matrix. A rank-10
truncation captures 0.833 of the noise-corrected variance of the combinations it was fitted on, while the
best held-out score over the regularisation grid for unseen combinations is +0.00164, about 1/500 of it.
**That a matrix of known combinations is low-rank does not make unknown combinations predictable.**
The inset gives the exact orthogonal decomposition of the same matrix: 77.70% ± 0.15 of the
*noise-corrected* ‖ε‖² lies in the gene-additive subspace of the 131-dimensional combination space and
22.30% ± 0.15 outside it (76.62% / 23.38% without the noise correction). These two shares sum to 100% by
construction and are a decomposition of a measured matrix, **not** a cross-validated score; the
cross-validated quantity often quoted as "13%" is a different thing and is defined in Results 5.

---

## Figure 5

**Figure 5 | Measurement noise, and the ceiling it places on predictive performance.**
**(a)** Split-half reliability of three quantities estimated from the same cells (median Pearson across 131
combination or 105 single conditions; bars are the 5th–95th percentiles). The main effect δA reaches 0.906 over
all 5,045 genes and the total combination effect 0.937, but the non-additive effect ε reaches only 0.544; on the
top-20 DE genes ε improves to 0.858. The quantity every non-additive method is built to predict is the least
reliably measured one.
**(b)** The same reliability as a function of the number of cells per condition. Main effects pass reliability
0.9 at a few hundred cells per condition, while ε over all genes is still at 0.57 at 200 cells.
**(c)** Where the methods sit relative to that noise. **Only studies whose error could be recomputed on
the conditions the floor is defined for appear here: 3 studies for MSE (AttentionPert, scFoundation,
AIDO.Cell) and 3 for correlation (AttentionPert, scGPT, SC-MAMBA2). The ranges below are the spread over
those three, not an audit-wide rate.** On MSE over the top-20 DE genes (left, log axis) the additive
models sit 10–42× above the noise floor, those studies' own methods 44.6–51.7× and the GEARS baselines
they compare against 53× and 121×, so no method is close to the floor. On correlation (right) the same
additive models already attain 96–97% of the reliability ceiling on the top-20 DE genes (91–92% over all
genes); that range comes from 2 studies (AttentionPert, scGPT), while 16 SC-MAMBA2 appears on this axis
with its own method only (0.63–0.74 of the ceiling) and contributes no additive value. **The two metrics therefore support
opposite conclusions about how much room is left, and the figure shows both.**
**Norman2019 contains no independent biological replicates. The floor and the ceiling shown here were computed
by splitting the cells of a single experiment, so they reflect cell-sampling error only and are optimistic:
the true reproducibility between independent replicates would be lower, and the room left for improvement
correspondingly smaller.** A split-half of cells must not be read as reproducibility between biological
replicates.

---

## Figure 6

**Figure 6 | What more data would and would not buy.**
**(a)** Observed combination coverage in the three datasets used in this study. Norman2019 — the primary dataset
of all 17 audited papers — observes 2.40% of the gene pairs its single-perturbation genes could form, against
4.43% for Replogle2020 and 41.80% for Wessels2023.
**(b)** Learning curves against the number of training combinations, on all genes. **The three datasets are
drawn in three separate panels with separate axes and are not overlaid**, because their DE definitions and gene
spaces differ; for the same reason their top-20 DE numbers must not be compared with one another and are not
shown. In all three, Additive-Regression and Interaction-Ridge improve with more combinations while
Additive-Single, which uses only the single perturbations, is flat by construction; the rank-1 low-rank model
diverges at small training sizes.
**(c)** Simulation. Left: percentage by which the best of seven models beats Additive-Single in MSE, for each
generative process and training size; an asterisk marks the cells where the winner is a non-additive model.
A non-additive model wins only when the simulated ε has low-rank, sparse or dense random structure *and* at
least ~100 training combinations are available, and even then by at most 8.5%. Right: the best R² attained on ε.
**The dashed line is the null level: with ε = 0 — pure noise, no non-additive effect at all — Additive-Regression
still reaches an ε R² of 0.56, because re-estimating the main effects from the combination data removes noise.
A positive R² on ε is therefore not evidence that non-additive structure was learned.**
**(d)** The shape of the coverage, with the number of training combinations held fixed. Left: concentrating the
training pairs on a few hub genes costs 7–17% of the Additive-Single MSE relative to spreading them thinly, at
every training size, and random selection behaves like spreading. Right: why only the sign of that effect can be
trusted. **The hub and spread strategies move the two coverage statistics — the fraction of test genes seen in a
training pair and the maximum number of pairs per gene — in opposite directions (r = −0.75 to −0.90 between the
two predictors), so the two are not separated by this design; only the sign of the coefficient is reliable, not
its magnitude, and the figure must not be read as attributing the effect to either statistic alone.**
