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

The legends below give what each panel shows, its axes, its denominator and its uncertainty.
Interpretation, derivations and the conditions under which each panel may not be read in the obvious
way are in the Results section that cites the figure and in Supplementary Methods S14, "Extended notes
on the main figures".

---

## Figure 1

**Figure 1 | What a Retrospective Benchmark Audit is, and how concentrated the field it audits is.**
**(a)** Schematic contrasting a conventional benchmark study, which unifies data, split and metric
across methods and returns one ranking, with a Retrospective Benchmark Audit, which preserves each
paper's own conditions, adds the baselines that paper omitted, and returns one verdict per paper.
**(b)** Flow of the audit cohort. Numbers are papers carried forward at each stage (n = 17 at entry);
red text names what stalled at that stage. Papers that stall remain in the denominator of every later
rate. **(c)** Concentration of the cohort's evaluation data. Left: all 17 papers use Norman2019 (K562,
CRISPRa, GEO GSE133344). Centre: observed two-gene coverage, 2.40% of the pairs formable from its 105
single-perturbation genes. Right: the 8 preprocessing variants of that one experiment (7 distinct
contents), with the number of papers using each; the GEARS preprocessing is shared by 9 of 17.

---

## Figure 2

**Figure 2 | Reproduction on two axes, applicability of the additive baselines, and the three events.**
**(a, b)** The two reproduction axes, reported separately and never collapsed into one rate. (a) axis A,
provenance of the implementation actually run; (b) axis B, whether the paper's own conclusion was
reproduced. Bars are counts of papers; denominator 17 in both. **(c)** Fraction of each paper's own test
conditions to which the additive baselines could be applied, one bar per paper, never averaged across
papers because each denominator is a different condition set. 02 GEARS is marked NA (its applicable set
is 9–15 conditions and varies between splits). **(d)** The three events E1–E3, Additive-Single and
Additive-Regression as separate bars. Denominator 17 for E1 and E2, 16 for E3 (01 CPA made no superiority
claim on Norman2019). Red-outlined bars mark the subset of E2 in which every comparator the paper listed
was re-run (4 / 17 for both additive models). Definitions of E1, E2, E3 strict and E3 broad are in
Results 3 and Table 1.

---

## Figure 3

**Figure 3 | Three recurring defects in the benchmark designs themselves.**
**(a)** What each paper called an additive baseline, in five categories; bar heights are counts of papers.
Two denominators are shown because the count depends on the definition: 6 / 17 report an additive
comparison with results, 10 / 17 have some "additive" baseline anywhere in the paper. **(b)** Whether the accuracy
measure can separate a method from a prediction of no change at all. Ratio of a No-Change prediction's raw
all-gene correlation to the paper's own method's, with subgroups pooled and mean aggregation; one point per
study, n = 13 studies for which it could be computed.
The dashed line is the 0.90 non-discrimination threshold set in advance. **(c)** Eleven pre-specified
ablation items, as the fraction of the papers each item applies to in which that ablation is reported;
the applicable denominator is printed on each bar. **(d)** Fraction of method pairs whose order reverses
when a paper's primary metric is replaced by another metric, one bar per pack; n = 17 packs from 16
papers (11 TxPert could not be run; 14 GenePert contributes one pack per dataset). Pooled over all
231,678 method-pair comparisons the rate is 12.1%.

---

## Figure 4

**Figure 4 | Non-additive effects: magnitude, predictability, and what low-rankness does not buy.**
**(a)** Size of the departure from additivity,
$\varepsilon = \mu_{AB} - \mu_A - \mu_B + \mu_0$, relative to the summed single-gene effects, as
$\lVert \varepsilon \rVert_2 / \lVert \delta_A + \delta_B \rVert_2$ over the 131 decomposable Norman2019
combinations on four preprocessing scales. Violins are the distribution across combinations;
point and bar are the median and interquartile range. **(b)** Skill score for that departure, one row per
audited method variant (n = 14 variants, 7 algorithms from 7 of the 17 studies). Zero is Additive-Single,
which predicts no departure at all; negative is worse. Grey bars are 95% intervals over method × condition rows, blue bars
95% intervals clustered on perturbation combinations. **(c)** The same skill score for scLAMBDA, the one
method with predictions stored for all 234 conditions, against two reference points: (a) the observed
single effects, (b) the model's own predicted singles. x axis: number of constituent singles present in
training (0, 1 or 2 of 2). Error bars are 95% intervals clustered on combinations. **(d)** Low-rank structure in
sample against predictability out of sample, for the matrix of departures from additivity. x axis is the
truncation rank (log scale); y axis is the fraction of noise-corrected variance (in-sample and
cross-fitted curves) or the held-out R² for unseen combinations. The inset gives the exact orthogonal
decomposition of the same matrix: 77.70% ± 0.15 reproducible from per-gene contributions, 22.30% not.

---

## Figure 5

**Figure 5 | Measurement noise, and the ceiling it places on predictive performance.**
**(a)** Reliability between two half-samples of the same cells, for three quantities: the single-gene
effect, the total effect of a combination, and the departure from additivity, each over all 5,045 genes and
over the top-20 differentially expressed genes. Bars are the median Pearson correlation across conditions (n = 131 combination conditions, 105
single conditions) with 5th–95th percentiles. **(b)** The same reliability against the number of cells per
condition; the dashed line marks reliability 0.9. **(c)** Where the audited methods sit relative to that
noise, on two metrics. Left (log axis): MSE over the top-20 DE genes as a multiple of the cell-sampling
MSE floor; n = 3 studies (AttentionPert, scFoundation, AIDO.Cell). Right: correlation as a fraction of the
reliability ceiling; n = 3 studies (AttentionPert, scGPT, SC-MAMBA2). Only studies whose error could be
recomputed on the conditions the floor is defined for appear; the spread shown is over those three studies
and is not an audit-wide rate. Norman2019 contains no independent biological replicates: the floor and
ceiling were computed by splitting the cells of a single experiment, reflect cell-sampling error only, and
are therefore optimistic.

---

## Figure 6

**Figure 6 | What more data would and would not buy.**
**(a)** Observed two-gene coverage in the three datasets, as the percentage of gene pairs formable from
each dataset's single-perturbation genes: Norman2019 2.40%, Replogle2020 4.43%, Wessels2023 41.80%.
**(b)** Learning curves against the number of training combinations, over all genes, in three separate
panels with separate axes; the datasets are not overlaid because their DE definitions and gene spaces
differ. Lines are the mean over 20 repetitions per training size; shading is
the interquartile range. **(c)** Simulation. Left: percentage by which the best of seven models beats
Additive-Single in MSE, for each generative process (rows) and training size (columns); an asterisk marks
the cells where the winner is a non-additive model. Right: the best R² attained on the departure from
additivity, same layout; the dashed line is the null level reached when that departure is exactly zero. **(d)** The shape of the coverage, with the number of
training combinations held fixed. Left: Additive-Single MSE for hub-concentrated, spread and random
selection of the training pairs, at each training size. Right: the two coverage statistics — fraction of
test genes seen in a training pair, and maximum pairs per gene — against each other, with their
correlation printed (r = −0.75 to −0.90).
