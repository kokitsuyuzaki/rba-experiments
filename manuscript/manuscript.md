# Beyond Model Complexity: A Retrospective Benchmark Audit of Combinatorial Genetic Perturbation Prediction

Koki Tsuyuzaki^1,2^ (ORCID: 0000-0003-3797-2148)

^1^ Data Science Core, Chiba University, 1-8-1 Inohana, Chuo, Chiba, Chiba 260-8670, Japan.

^2^ Omics AI Research Team, Advanced General Intelligence in Science Program (AGIS), TRIP Headquarters, RIKEN, 2-1 Hirosawa, Wako, Saitama 351-0198, Japan.

**Corresponding author:** Koki Tsuyuzaki (koki.tsuyuzaki@gmail.com)

---

## Abstract

**Background.** Models predicting transcriptome-wide responses to genetic perturbation combinations have
proliferated, each evaluated in its own benchmark. We audited 17 such studies
retrospectively: rather than pooling methods into one comparison, we reproduced each study's own
benchmark and added the additive baselines it omitted, under that study's own split, preprocessing,
expression space, evaluation genes and metric.

**Results.** Five studies could not be audited. Adding the sum of observed single-gene effects and a
ridge main-effects model reversed the overall verdict in 7 and 10 of 17 studies. In the 12 auditable
studies no study's method beat both baselines where they apply — predominantly `combo_seen2`, not
the subgroup these benchmarks emphasise — though two won on particular metrics. Far fewer specific
published claims failed (0 and 1 of 16, the latter not robust to a stricter dependence assumption); that
gap is coverage, not performance. Non-additive effects are not small (median ‖ε‖₂/‖δ_A+δ_B‖₂ = 0.430 over
all genes, 0.259 on the top-20 differentially expressed genes scored), and stay positive in all 131
combinations after subtracting expected cell-sampling error (point estimates, not per-combination
tests). Yet none of 14 audited method variants predicts ε better than Additive-Single, which assumes it
is zero.

**Conclusions.** Published gains mostly survive, but no audited method beats an additive
baseline where one applies. On a common scale, cell-sampling error explains only 2.4–9.5% of the
additive residual in 3 studies, and that floor, estimated without biological replicates, is optimistic.
Learning curves do not saturate, and all 17 studies audit one experiment.

## Keywords

Benchmarking; Combinatorial genetic perturbation; Perturb-seq; Additive baseline; Gene interaction;
Single-cell transcriptomics; Reproducibility; Research on research

---

## Background

Pooled single-cell CRISPR screens [@dixit_2016; @adamson_2016; @datlinger_2017] made it possible to read a transcriptome-wide response for each of
tens to hundreds of genetic perturbations in one experiment, and genome-scale screens followed. Combinatorial screens, in which two perturbations are
delivered to the same cell, extended this to interactions, and the Norman2019 CRISPRa screen in K562 cells [@norman_2019]
— 105 single-gene and 131 two-gene perturbations — has become the reference dataset for the task of
*predicting* the response to a combination that was never measured.

A rapidly growing family of models addresses that task: graph- and knowledge-base-informed perturbation
models, single-cell foundation models fine-tuned for perturbation response, models conditioned on
gene-description text embeddings, and latent-variable models of perturbation effects. Each reports a
benchmark showing that it outperforms the relevant prior work.

Several studies have asked whether this progress is real. The most direct precedent compares deep
perturbation-response models against simple baselines on common data and finds the simple baselines
competitive [@ahlmanneltze_2025]. **That work is the starting point of this study, not a reason to
abandon the question.** What such a comparison establishes is a ranking of methods under a single, newly
chosen set of conditions. What it cannot establish is whether each published paper's own conclusion, drawn
under that paper's own conditions, was correct — because once the conditions are unified, the original
claim is no longer the object being tested.

This distinction matters for a specific reason. A benchmark claim has three components: a method, a set of
comparators, and an evaluation design (data, split, subgroup, metric, aggregation). A unified benchmark
replaces the third component for every paper at once. If a claim fails under new conditions, one cannot
tell whether the method is weaker than reported or the conditions are merely different; and if it holds,
one cannot tell whether the original design was sound.

We therefore took the opposite approach. For each of 17 studies we **kept the original evaluation design
fixed** and changed only one thing: we added the additive baselines that the study omitted, computed under
the study's own split, preprocessing, expression space, evaluation genes and metric, with no access to any
information the original method did not have. We then audited the design itself — which metrics were used
and what they can and cannot detect, how models were selected, what was ablated, how large the non-additive
effects actually are, what the measurement noise permits, and how the amount and structure of training data
limit what is learnable.

We refer to this design as a retrospective benchmark audit (RBA). Its unit of analysis is a published
benchmark, not a method; its output is a verdict on each paper's claim, with the scope of that verdict
stated explicitly; and it deliberately preserves, rather than removes, the heterogeneity between papers.
**The design is not new.** Ferrari Dacrema and colleagues refactored recommender-system implementations
specifically so that *each paper's own evaluation procedure* could be applied — explicitly rejecting a
common evaluation environment because it would not reproduce what the original papers reported — and then
added the simple baselines those papers had omitted [@dacrema2019progress]. That is the same design in a
different field. Reproducibility and replication studies supply the reproduce-and-test-the-claim element;
benchmarking guidelines in computational biology already recommend including simple baselines
[@weber2019guidelines]; clinical-trial reanalyses already report what fraction of published conclusions change
[@ebrahim2014reanalyses]; and the self-assessment bias that motivates all of this has been quantified
[@buchka2021optimistic]. What we claim is narrower: to our knowledge this is the first application of that design
to combinatorial perturbation prediction, at the scale of 17 studies, under verdict criteria
specified in advance. Its relation to neutral comparison studies, reproducibility studies, meta-research and benchmark
critiques is set out in Results 1 and in Supplementary Methods.

The analysis plan, including the verdict criteria, was written down in a versioned document in the
project repository before the baselines were computed, and was not changed
after results were seen. It was not deposited with an external pre-registration service, so we call it
a pre-specified plan rather than a pre-registration; its revision history is public, which is what makes
the claim checkable. It is not a study designed to show that
additive models win: conditions under which the additive baselines lose were searched for explicitly, and
are reported whether or not they were found.

---

## Results

### 1. A retrospective benchmark audit of 17 studies

**Cohort** (Supplementary Tables S1, S1b). We audited 17 studies in two strata: an initial 11 [@cpa_lotfollahi_2023; @gears_roohani_2024; @attentionpert_bai_2024; @scgpt_cui_2024; @scfoundation_hao_2024; @genecompass_yang_2024; @aidocell_ho_2024; @scouter_zhu_2026; @sclong_bai_2026; @pertadapt_bai_2026; @txpert_wenkel_2025] and 6 added later under a criterion that required explicit evaluation of multi-gene perturbations [@sclambda_wang_2024; @biolord_piran_2024; @genepert_chen_2024; @scgenept_istrate_2024; @scmamba2_zhao_2024; @samsvae_bereket_2023]. **The two strata were selected by different criteria and are reported separately throughout; we
do not treat the 17 as a random sample of the literature.** No study was dropped from the cohort: studies
that could not be run remain in the denominator of every verdict, with the reason recorded (Fig. 1b).
Several later quantities are nevertheless restricted by what could be computed rather than by the cohort
— a study's MSE can only be compared with the noise floor where both exist on the same conditions, for
instance — and wherever that happens we give the restricted denominator, name the studies in it, and do
not present the resulting range as an audit-wide rate.

**The audit design** (Fig. 1a). A conventional benchmark study collects methods into one common evaluation
— common data, common split, common metric — and reports a ranking. A retrospective benchmark audit
instead (i) preserves the evaluation conditions each paper chose, (ii) reproduces each paper's benchmark,
(iii) adds the baselines that were missing, under those same conditions, (iv) audits the metrics, model
selection and ablations, and (v) asks how far each paper's own claim is reproduced and supported. The two
designs answer different questions and are complementary; the audit is not a substitute for a unified
benchmark.

**One experiment, seventeen designs** (Fig. 1c). Before any result is interpreted, one fact must be stated:
**all 17 studies use Norman2019 (K562 CRISPRa, GEO GSE133344) as their primary evaluation data** [@norman_2019]. Across
the cohort there is one cell line, one perturbation modality, and **no triple-or-higher perturbation
anywhere**. Norman2019's two-gene coverage is 2.40% of the pairs that could be formed from its 105
single-gene perturbations (Fig. 6a) (5.0% restricted to the 73 genes that appear in a pair). The 17 studies use 8
distinct preprocessing variants of this one experiment, reducible to 7 distinct contents; counting the files prepared for the
comparator methods as well, there are 10 files carrying 8 distinct contents (Supplementary Table S1b).
We do not count these as 8 datasets. Two
further experiments (Replogle2020, K562 CRISPRi [@replogle_2020]; Wessels2023, THP-1 Cas13d
[@wessels_2023]) appear in this work only as
additional analyses, never as reproductions of a published benchmark. One boundary needs stating, because
a single study straddles it: GenePert claims Wessels2023 as well as Norman2019, and our failure to
reproduce it there is reported in the reproduction axis of Results 2, but it is excluded from every
additive-comparison verdict, which is scoped to Norman2019 alone.

**Nor are there 17 independent designs.** Crossing the preprocessing content group, the split-generator
family and the mapped primary metric gives **10 distinct combinations across the 17 studies**; at the
finer grain of exact split-generator code and version together with the gene set it gives 15
(Supplementary Table S1c). Twelve of the 17 generate their splits with a
GEARS-lineage `DataSplitter`, 10 run the same official evaluation code (`gears/inference.py`), 11 contain
the GEARS-lineage undefined-value substitution described in Results 4, and the single largest design —
GEARS preprocessing, GEARS split, Pearson-delta on the top-20 DE genes — covers four studies. The heterogeneity this audit preserves is real, but it is concentrated on a small number of
shared evaluation pipelines rather than spread over 17 independent ones.

Consequently, every aggregate below is a count over benchmark designs applied to one experiment, not a
count of independent biological evidence.

<!-- FIGURE 1 -->

### 2. Reproducibility of published benchmarks

We separate two facts that are routinely merged into a single "reproduction rate": where the
code we ran came from (Fig. 2a) and whether the published conclusion held when we ran it (Fig. 2b).

**Provenance of the implementation** (Supplementary Table S2a). Reproduced with the official
implementation: 7/17 (GEARS,
AttentionPert, scFoundation, Scouter, scLAMBDA, scGenePT, SAMS-VAE). With minimal fixes to the official
implementation: 3/17 (CPA, scGPT, biolord). Reimplemented where code was unavailable: 2/17 (AIDO.Cell,
GenePert). Ran but could not reproduce: 1/17 (SC-MAMBA2). Could not run: 4/17 (GeneCompass, scLong,
PertAdapt, TxPert).

**Whether the conclusion reproduced** (Supplementary Table S2b). Held: 9/17 (CPA, GEARS, scGPT, scFoundation, AIDO.Cell,
Scouter, scLAMBDA, scGenePT, SAMS-VAE). Held on one dataset only: 1/17 (GenePert — held on Norman2019,
not reproduced on Wessels2023). Partly held: 2/17 (AttentionPert, biolord). Did not hold: 1/17
(SC-MAMBA2). Undecidable because the study could not be run: 2/17 (GeneCompass, TxPert). Undecidable
because it was not run, on compute-cost grounds: 2/17 (scLong, PertAdapt).

**Both axes clean — official implementation and conclusion held — in 6/17 studies** (Supplementary
Table S2c) (GEARS,
scFoundation, Scouter, scLAMBDA, scGenePT, SAMS-VAE). We report this intersection explicitly rather than
collapsing the two axes, and we do not describe either the 7 or the 9 alone as "reproduced".

**Studies we could not audit.** The five undecidable studies (GeneCompass, scLong, PertAdapt, TxPert,
SC-MAMBA2) are retained in all denominators. Their reasons are: non-public code, embeddings or knowledge
graph (GeneCompass, TxPert); not run because one configuration would cost ≈ 97–860 GPU hours (scLong,
PertAdapt); and ran but did not reproduce the reported values, with 8 of 10 reported cells outside the
range of three seeds (SC-MAMBA2). In each case the obstacle is reproduction, not the performance of the
additive baselines, and for these five studies the audit reaches no conclusion.

Reproduction also required substantial per-study effort that is itself a finding: every study needed its
own pinned environment, and in several cases the normalisation convention behind a headline number existed
only in a figure-generating script rather than in the released evaluation function (Results 4).

### 3. Impact of introducing additive baselines

**Definitions.** Additive-Single predicts the control mean plus the sum of the observed single-gene
effects; it has no free parameters. Additive-Regression fits per-gene main effects by ridge regression to
all conditions in the training scope, with no interaction terms, selecting λ by cross-validation **inside
the training scope only**. Both are treated as independent competing methods and judged separately; we
never report whichever did better on test as "the additive model".

**Only one of the two assumes that non-additivity is zero.** Additive-Single predicts ε̂ = 0 by
construction. Additive-Regression fits its main effects to *all* conditions in the training scope,
multi-gene conditions included, so it can absorb the gene-additive part of ε into re-parameterised main
effects and its ε̂ is not identically zero (Results 5 and 7 quantify this). Where the distinction matters
we therefore name the baseline rather than writing "the additive baselines".

Two distinct reference predictions recur below, under four names, and are defined once here. The first
predicts the control mean for every condition (equivalently, zero effect): we call it **No-Change**, and the
identical prediction appears as **No-Perturb** in the GEARS lineage, where it supplies the denominator of
the normalised MSE, and as **Ctrl** in the released evaluation code. The second, **Train Mean**, predicts the
mean over the training conditions. Where we quote a study's own table we keep that study's name for the
first prediction, so all four names appear below; only two predictions do.

**Applicability** (Fig. 2c, Supplementary Table S3). The additive baselines could be *computed* for at
least one test condition in 17/17 studies, and for all test conditions in only 2/17 (CPA and SAMS-VAE).
Applicability is a property of the split alone; a *comparison* additionally needs the study's own
predictions, which exist for the 12 studies that could be reproduced, so the five undecidable studies
appear in the applicability column but in no comparison. At the level of test conditions the applicable fraction ranges from 12.1% (scGPT, 14 of 116
conditions) to 100%; we do not average this across studies, because the denominator differs per study, and
GEARS has no single value because its condition count varies by split.

The reason is structural, and the two baselines are limited in different ways, so we state them
separately.

*Additive-Single* needs the control and both constituent single-gene effects to have been observed
within the training scope. In the GEARS-style simulation splits used by most of these studies this
restricts it to the `combo_seen2` subgroup. The subgroups these benchmarks emphasise most — where one or
both singles are unseen — therefore lie outside what this estimator can compute **from the training data
the original method was given**. This is a property of the split, not a claim that no additive model could
ever predict an unseen gene: a model with access to gene-level side information might, and GenePert's
embedding-space sum is an attempt at exactly that.

*Additive-Regression* is limited instead by estimability: its main-effect coefficients are identified
only if the corresponding row of the training design matrix lies in that matrix's row space. This is in
principle a weaker requirement, because a gene's main effect can be identified from combinations
containing it even when its own single perturbation was never measured. In this cohort the two
applicability sets nonetheless coincide in 16 of 17 studies, because the splits that withhold a single
perturbation usually withhold its combinations too; the one exception is Scouter, where
Additive-Regression additionally reaches 44 of 48 `seen1` and 4 of 6 `seen0` conditions that
Additive-Single cannot. Additive-Regression reverses more verdicts than Additive-Single for a different
reason — it is the more accurate estimator on the conditions where both apply — not because it is
applicable more widely.

For conditions where a baseline is inapplicable we imputed no value — in particular not zero effect for an
unseen gene — and excluded them, re-aggregating the original method on the same conditions.

Even the definition of `combo_seen2` requires care. Counting rather than assuming, the label
"0/2 unseen" = `combo_seen2` = 90 conditions across five GEARS splits. At the train+validation scope the
label agrees exactly with the observed singles: cross-tabulating the split label against the observed
singles puts all conditions on the diagonal (90 `combo_seen2`, 254 `combo_seen1`, 32 `combo_seen0`). **On train alone, 26 of those
90 conditions (28.9%) have one more missing single than the label implies**, because the second stage of
the GEARS split moves some training genes' singles into validation while the label is defined on the first
stage. Additive-Single is applicable to 64/90 on train and 90/90 on train+validation. We report all
results on the applicability level, not the label level.

**Three events, counted separately** (Fig. 2d, Table 1, Supplementary Tables S4a–S4c). Because "an
additive baseline scored better" and "the paper's claim is overturned" are different statements, we count
three events with their own denominators.

**Table 1 | The three events, each with its own denominator.**

| Event | Additive-Single | Additive-Regression |
|:--------------------------------------------------------|:----------------------|:----------------------|
| **E1** the additive baseline beat the original method | **7 / 17** | **10 / 17** |
| **E2** best among the comparators this study could reproduce and evaluate | **9 / 17** | **10 / 17** |
| — of which: every original comparator was re-run | **4 / 17** | **4 / 17** |
| **E3 (strict)** the original superiority claim is no longer supported | **0 / 16** | **1 / 16** |
| **E3 (broad)** rank reversal within the auditable evaluation units | 6 / 16 | 9 / 16 |

In every row of Table 1 the five studies that could not be reproduced (GeneCompass, scLong, PertAdapt,
TxPert, SC-MAMBA2) are counted in the denominator and never in the numerator: for those five no additive
comparison exists at all, and a "no" in this table means "not demonstrated", not "the original method
won". The E3 rows have denominator 16 rather than 17 because CPA makes no superiority claim on
Norman2019, not because any unreproducible study was dropped.

**How much each verdict rests on, and what a stricter dependence assumption does to it** (Supplementary
Table S4d). Each verdict in Table 1 is built on 9–131 applicable evaluation conditions per study (median
54 distinct perturbation combinations; the smallest are scFoundation and AIDO.Cell with 9, the largest
CPA with 131). Because the same perturbed genes recur across conditions, we re-estimated every primary
comparison twice more: with a paired bootstrap over perturbation combinations, and with the gene-cluster
bootstrap the analysis plan specifies as a sensitivity analysis for gene sharing. Intervals could be
re-estimated for 12 of the 17 studies; for the five that could not be reproduced, and for SAMS-VAE —
whose primary metric is a single correlation over a flattened condition × gene matrix, which does not
decompose by condition without new inference — no condition-level interval exists. **The gene-cluster
intervals are a median 1.8× wider than those reported above (range 0.8–3.3×, excluding CPA's DE-gene R²,
where a few extreme per-condition values widen it far more), and under them the interval crosses zero for
scFoundation (both baselines), biolord (Additive-Regression) and GenePert (both baselines).** Were that
sensitivity interval used as the decision rule rather than as the sensitivity analysis the plan designates
(Supplementary Methods S4.2), E1 would fall from 7/17 and 10/17 to at most 6/17 and 7/17 and strict E3
from 1/16 to 0/16. **Every one of those movements is in the direction that weakens the additive
baselines, and we report it for that reason**; the one movement in the other direction (AttentionPert,
Additive-Single) comes from a re-estimation that also changes the aggregation unit from splits to
conditions and cannot be attributed to clustering. We did not change the pre-specified rule after seeing
these numbers, and the verdicts above are the pre-specified ones.

Verdicts under the pre-specified criteria were: reversed 7 / no clear difference 2 / depends on the metric
3 / undecidable 5 for Additive-Single, and reversed 10 / no clear difference 1 / depends on the metric 1 /
undecidable 5 for Additive-Regression. *Superiority maintained* — the original method better overall — was
reached in no study for either baseline. A confidence interval containing zero is reported as "no clear
difference" and never as equivalence, since no equivalence margin was specified in advance.

**Where the original methods do win.** The paper-level verdict above is an aggregate, and reporting only
the aggregate would hide real wins. At the level of individual metrics within a study, the original method
is significantly better than an additive baseline in **2 of the 13 studies for which claim-level tables
could be built** (17 of 232 method × metric × scope rows; Supplementary Table S4a). scLAMBDA is the clearest case: on
Wasserstein-2 distance it beats both additive baselines on highly variable genes (13.26 versus 16.84–16.89)
and on differentially expressed genes, and it also beats both on the magnitude and model-fit components of
the genetic-interaction RMSE, with every interval excluding zero. Its verdict is "depends on the metric",
not "reversed": scLAMBDA loses on Pearson correlation and wins on distributional distance, and the two
metrics are measuring different things (M1 below). GenePert is the second case: on RMSE over double
perturbations it beats Additive-Single (3.73 versus 4.16, interval [0.05, 0.79]), though not
Additive-Regression. (AttentionPert also receives a metric-dependent verdict against Additive-Single, but
there the metric-dependence is between "reversed" and "no clear difference", not a win for the original
method.) These are the conditions under which the additive baselines lose, and we looked for them
deliberately.

Three points of scope qualify this table.

- **E2 is stated as "best among the comparators this study could reproduce and evaluate".** Only 4/17
  studies had every original comparator re-run (CPA, scFoundation, biolord, SAMS-VAE), and having them all
  does not mean having many: scFoundation and biolord list a single comparator each. For 13 of 17 studies
  E2 is therefore *not* "best among all comparators".
- **E3 broad is stated as rank reversal within the auditable evaluation units**, never as the paper's
  overall claim being overturned. The gap between E3 strict and E3 broad — 0 vs 6 and 1 vs 9 — is
  **entirely attributable to coverage**: the additive comparison reaches only part of the evaluation unit on
  which the original claim rested. Our verdict covered the full scope of the original claim in 3/17
  studies (Scouter, scLAMBDA, GenePert); in 8/17 the evaluation unit or metric is restricted; in 5/17 the
  study is undecidable; and 1/17 (CPA) makes no superiority claim.
- **Two studies are reported separately.** GenePert is the only strict E3 yes, and that verdict is scoped
  to the conditions of Norman2019 that we could evaluate; the paper also claims Wessels2023, which we could
  only approach through a reconstructed dataset that may differ from the authors' and which we did not
  reproduce. We therefore do not state that GenePert's overall claim is overturned. CPA sits outside
  the E3 denominator because it claims no superiority on Norman2019 — its `linear` baseline is reported as
  "on par"; our result is that the position CPA described as on-par becomes "CPA is worse" once the sum of
  single effects is included, and that CPA's own `linear` is the average, not the sum, of two single
  effects.

Stratifying by cohort, reversals were 5/11 (initial) and 2/6 (added) for Additive-Single and 6/11 and 4/6
for Additive-Regression; this difference was not tested, and the two strata were selected by different
criteria.

<!-- FIGURE 2 -->

### 4. Limitations of evaluation metrics and ablation designs

We separate five phenomena that are easily conflated: M1 metrics measuring different aspects of
performance; M2 a metric not reflecting the performance the study claims; M3 implementation
problems in the evaluation function; M4 effects of undefined-value handling; M5 test information
entering training or model selection. M1 is not a defect, and we never use a change of rank alone as
evidence that a metric is inappropriate.

**M1 — ranks change with the metric, and that is expected** (Fig. 3d, Supplementary Table S6). Comparing ranks under each paper's
primary metric against ranks under other metrics and gene sets, 28,136 of 231,678 method pairs (12.1%)
reverse. This rate is computed over 16 of the 17 studies: TxPert could not be run, so no rank table exists
for it, and it is undecidable rather than zero. Restricting to the slice used for the per-study rates —
mean aggregation, subgroups pooled — the pooled rate is 5,497 of 48,567 pairs (11.3%), and the per-study
rate is above zero in all 16 studies for which it is defined. **Those 16 studies occupy 17
evaluation packs (GenePert contributes two, one per dataset), and they are not equivalent, so the range
has to be split accordingly. In 3 packs (GeneCompass, scLong, PertAdapt) the study's own method could not
be run: the rate there measures how the additive baselines, the reference models and — in GeneCompass's
pack only — the GEARS comparator reorder among themselves (2.19%–2.97%, pooled 2.71%). In the 14 packs
from the 13 studies whose own method is present the rate is 3.98%–29.20%, pooled 12.21% (5,374 of 44,025
pairs).** The claim that metric choice reorders a study's own method against its comparators therefore
rests on those 13 studies, and the lower end of the range quoted for all 16 comes from packs in which the
study's own method is absent. The metric that reverses
the most ranks has a clear interpretation: on effect-magnitude ratio, the **additive baselines
over-estimate effect size (1.08–1.37) while the original methods under-estimate it (0.81–0.99)**. The
additive baselines win on squared error; the original methods win on closeness to unit magnitude. Neither
metric is broken.

**M2 — some metrics do not reflect the claim, shown by pairing a synthetic diagnostic with a real
instance** (Fig. 3b). On a six-gene synthetic dataset with hand-checked expectations, raw Pearson
correlation gives 0.914 to a No-Change prediction and 0.582 to a prediction with every sign inverted. In
real data, **raw Pearson correlation fails to separate No-Change from the proposed method in all 13
studies (14 evaluation packs) where it could be evaluated**: with subgroups pooled, over all genes, under
mean aggregation the ratio is 0.981–1.016, and in two studies (scFoundation, AIDO.Cell) No-Change scores
*better*. Raw R² behaves the same way on the same slice (0.961–1.046). **Both statements are specific to
that slice. Across all metric × subgroup × gene-set × aggregation slices the ratio runs from 0.50 to
1.06 (Supplementary Table S6b), so what fails to discriminate is these raw, all-gene metrics, not every
way of computing them** — on the top-20 DE genes, for instance, the same raw Pearson ratio falls to
0.83–0.95. Raw Pearson is
reported as a secondary metric in 7 of the 17 studies.

A second, sharper instance concerns degenerate evaluation genes: conditions in which every one of the
top-20 differential-expression genes has a true cell mean of exactly zero. Nine evaluation packs contain
such conditions, and in the 7 of those for which the study's own prediction exists, **No-Change achieves a
better MSE than the proposed method in 6** — by 11.3× for AIDO.Cell and 8.8× for scFoundation, and by
1.3–1.8× in the other four; only CPA is better than No-Change there. We exclude the two remaining packs
(GeneCompass, PertAdapt) from this count because neither study could be run, so neither has a prediction
of its own to compare; in those two packs No-Change beats the GEARS comparator by 34× and the additive
baselines respectively, which is a different statement. These conditions were averaged into the reported scores, and their existence is not
noted in any of the original reports. The cause is the choice of DE list
(`rank_genes_groups_cov_all[:20]` vs `top_non_dropout_de_20`), not the gene space: on the same data and the
same conditions, swapping the list takes the count of degenerate conditions from 15 to 0 in a 19,264-gene
space and from 8 to 0 in a 5,045-gene space. Excluding these conditions changed no verdict in this audit.

Across all 8,624 combinations of study × subgroup × gene set × metric × aggregation statistic in which the
proposed method could be compared with No-Change, 2,267 (26.3%) met the non-discrimination criterion
specified in advance; restricting the denominator to the 6,700 combinations in which the ratio is
interpretable at all — the criterion itself excludes orientation-free and sign-discordant quantities —
gives 33.8%. The original studies' primary metrics do not meet it: in the 9 packs where the primary
metric appears in this table, the ratio runs from 0.07 to 0.77 over subgroups and aggregation statistics
(0.18–0.55 with subgroups pooled under mean aggregation), and is lowest on `combo_seen2` and highest on
`unseen_single`. On this criterion the primary metrics discriminate where the secondary ones do not.

**M3 — differences in implementation and specification limit comparability.** Metrics sharing a name
differ in definition between studies; the aggregation order (mean of ratios vs ratio of means) is frequently
unrecorded, and it is not a detail: computing normalised MSE as a mean of ratios makes scFoundation (1.68)
and AIDO.Cell (1.82) *worse* than No-Change, while comparing mean MSEs on the same conditions makes them
better (0.193 vs 0.380 and 0.178 vs 0.380), because a few conditions with a very small No-Change MSE make
the ratio diverge. We do not decide which convention is correct; we report both.

The clearest case concerns GEARS's headline "normalised MSE": the numerator is in the inference module,
but the normalisation is defined only in the figure-generating notebook of the repository, so the
released evaluation function on its own does not reproduce the published number.

**The same ambiguity caught us.** An earlier phase of this work
reported that it could not reproduce GEARS's normalised MSE from raw data and concluded that the
convention had never been recorded. Both statements were wrong: the convention was recorded, and the
published values reproduce to 0.33% (rounding) once the paper's own denominator — a constant, the
No-Perturb mean over all `combo_seen2` conditions — is used. The failure was in our recomputation, which
had both omitted that denominator from its candidate list and silently averaged two training-information
scopes. The verdict was unaffected. We record it because the same class of
ambiguity that an audit looks for in other work can occur in the audit itself; the superseded values and
the correction history are given in Supplementary Methods.

**M4 — undefined-value handling acts only on the baselines, and only on correlation metrics.** The
GEARS-lineage metric code replaces a non-computable Pearson correlation with zero before averaging
(`if np.isnan(val): val = 0`). The substitution is gated: in `gears/inference.py` all 18 occurrences sit
inside an `if m == 'pearson'` or `if m != 'mse'` branch, so MSE is computed in the `else` branch and is
never substituted. Scanning the 31 located official implementations, 11 of 17 studies contain the
substitution. Measuring who it affects: in the 14 evaluation packs that carry a top-20 DE gene list, a
top-20 DE Pearson-delta is undefined **only for the reference models (No-Change, No-Perturb, control)
and for every one of their conditions** (107/107 for GEARS, 116/116 for scGPT, 47/47 at fewest for
Scouter); it never occurs for a trained method.

**Its size cannot be quantified in either direction, and we state why rather than leaving the impression
that it is large.** Because every one of those conditions is undefined, dropping them instead of
substituting leaves the reference model with no top-20 DE Pearson-delta at all rather than a worse one,
so there is no "without substitution" value to difference against. And GEARS's own Figure 2f is a
*normalised MSE* — numerator and denominator both `mse_top20_de_non_dropout` — which the substitution
does not touch: recomputing it with and without the substitution gives exactly the same value for GEARS
(0.220115), Additive-Single (0.078104), Additive-Regression (0.059194) and No-Perturb (1.050367). The
substitution replaces "undefined" with "zero correlation" for the reference models, in one direction and
for every affected condition, but **we could not identify a single published number that it moved**.

**M5 — test information entering training or model selection** is a property of the experimental design
rather than of the metric. Confirmed in 1 study: GenePert has no validation set and selects λ and the model family on the test
fold, separately for RMSE and for correlation. Suspected but not confirmed in 1 study: SC-MAMBA2's
distributed configuration evaluates test every five epochs with no documented validation-based selection,
but because neither weights nor logs are public, whether the reported numbers came from that path cannot be
determined from outside, and we do not assert that it did. Searched for and not found in the remaining 15,
with the caveat that two of those have partly non-public training code.

We distinguish this from evaluation-time use of test data, which is the original design in most of
these studies — selecting evaluation genes from a DE list computed over all cells — and which applies
identically to every method, including ours. We record it as a fact and do not call it leakage.

**Ablations** (Fig. 3c, Supplementary Table S5). The 11 pre-specified ablation items × 17 studies give
187 cells, but the items are not all applicable to every architecture: 39 cells are marked not
applicable, leaving 148 applicable cells, of which 2 could not be determined. Within those, the single
most consistent gap concerns **the two components that are supposed to carry the ability to exceed an additive
model: removal of non-linearity has a reported result in 0 of the 16 applicable studies**, and removal
of the interaction term between perturbations in 2 of 10. Sixteen studies have a non-linear decoder and
none reports what its predictions look like when that decoder is made linear; runnable code for the
linear variant is included in CPA's public repository, but its result is not reported. No reported number
in these studies separates the contribution of the non-linear or interaction component from the rest of
the architecture.
Where ablations were run, hyperparameters were re-tuned for the ablated model in only 1 of 14 studies,
which biases ablations towards showing that the removed component mattered.

**What the original studies called an additive baseline** (Fig. 3a). Counting is definition-dependent, so
we give both denominators: 6 of 17 studies placed an additive model among the comparators of their
benchmark, and 10 of 17 have something described as "additive" somewhere in the paper. Rather than
sorting the latter into "correct" and "wrong", we separate six situations, because they have different
consequences and only some are errors.

**Table 2 | What the original studies called an additive baseline.**

| What the baseline is | Studies | Consequence |
|:------------------------------|:----------------|:------------------------------------------------------|
| Correctly defined as a sum of single-gene effects over the control | 3 (GEARS, Scouter, scGenePT) | Comparable to Additive-Single |
| Defined as the *average* of two single effects | 1 (CPA) | Systematically weaker than a sum |
| Additive in one space but not in expression space | 1 (GenePert) | A sum of *embeddings*, sub-additive in output space by a factor 1/√(2 + 2cos θ) |
| Additive in form but aggregating the observations differently | 1 (biolord) | Uses the observed mean of only one of two guide orientations, disagreeing with a true sum in all 64 observed–observed conditions |
| Additive in form but **extended** to unobserved perturbations by imputation | 1 (TxPert) | A global mean Δ replaces single perturbations absent from training; this is an extension, not an error, and we quantify it below |
| Definition not determinable from paper, supplement or released code | 3 (scGPT "LR", scLong "ALM", SAMS-VAE "naive linear") | **Not classified as mis-specified.** We state that we could not determine the definition, not that it is wrong |

So three of the ten are definitely not a sum of single effects in expression space, one is an
extension whose effect we measure, and three we simply cannot classify. GEARS's "naive additive" is
correctly defined but appears only in an extended-data figure, scored on the 20 genes that deviate most
from an additive prediction. That gene set is a reasonable choice for the purpose of that figure, which
is to display non-additive behaviour; it is simply not a gene set from which a general disadvantage of an
additive model can be read. scLong's "ALM" deserves particular care: its reported MSE on the
same 18 conditions (0.135) differs from our Additive-Single (0.069) by about a factor of two, which tells
us the two are not the same quantity but not which one the paper computed.

**Additional ablations run in this audit.** We ran the three ablations that were feasible on CPU, with the
hypotheses and decision rules written down before the numbers were seen. Two of the three produced results
that cut against the simplest reading of our own findings, and we report them as prominently as the
rest.

*GenePert: separating a naming mismatch from test-set selection* (Supplementary Table S5c). Two features of GenePert's released
pipeline — a mismatch in condition naming, and the selection of λ and model family on the test fold —
were separated in a 2 × 2 factorial design. The leakage changed the published numbers by exactly zero (paired interval [0, 0] for
the headline method): the nested cross-validation selects ridge with α = 0.1 in every fold, every variant
and both embeddings, identical to what test-fold selection chose, and not marginally so (the runner-up is
0.034–0.054 behind). The entire difference between the original procedure and the fully corrected one is
attributable to the condition-naming mismatch (+0.0032 RMSE; unpaired interval [−0.0009, +0.0075]; all
RMSE values in this paragraph are on the same scale as the 3.73/4.16 figures above).
The selection on test is real, but the inference that GenePert's reported performance was inflated by it
does not follow for this paper — λ sat at the edge of the candidate grid, where the choice is stable across folds.
The leakage did bite elsewhere in the same table: for the Train-mean row selected on RMSE, selecting on the
test fold gives a *worse* (higher) RMSE than nested selection — 7.009 with test-fold selection against 6.927
with nested selection, a difference of −0.082 (nested minus test-fold; interval [−0.118, −0.047]; lower RMSE
is better). GenePert's
`interaction=True` option cannot be run as published (the feature matrix is ragged, and the public
driver never forwards the flag); with the minimal fix, it makes Norman2019 results worse (RMSE 3.768 →
3.941). Re-comparing on the corrected conditions, Additive-Regression still beats GenePert (3.459 vs
3.768; ΔRMSE −0.310 [−0.570, −0.084]), though the gene-cluster bootstrap interval crosses zero as it did
before. GenePert's strict E3 verdict is unchanged.

**This is the whole of the strict E3 count, so its fragility should be stated plainly.** The single
strict E3 positive in this audit is this GenePert comparison, and it is positive under the primary
estimator (paired bootstrap over test conditions, [−0.579, −0.090]) but not under the gene-cluster
bootstrap ([−0.989, +0.041]) — one of the three studies whose interval crosses zero under that stricter
assumption (Results 3). A reader should take "1 of 16" as a count that would become 0 of 16 under it,
not as a robust finding. The direction of the headline result is unaffected, because it is the
*smallness* of the strict E3 count, not its being one rather than zero, that carries the argument.

*TxPert: how far its additive baseline departs from a sum* (Supplementary Table S5d). TxPert's "Additive Baseline" substitutes a global
mean Δ for single perturbations missing from training. Counting how often: the baseline is **purely
additive in only 11.4% of test conditions (64 of 561)**, and in two of the three panels of the paper's
combination figure not a single prediction is additive at all. Scoring only the conditions in which no substitution occurs raises the baseline's Pearson-delta on
`combo_seen2` from 0.8673 ± 0.0342 to 0.9176 ± 0.0139 (difference −0.0502, interval [−0.0938, −0.0067]).
**This comparison changes the condition set, not only the imputation rule, and must not be read as the
effect of the substitution**: the substituted conditions are the harder ones, so dropping them raises the
score whatever is imputed. The paired comparison that does isolate the imputation rule is given next. The
difference is also split-dependent (1–10 substituted conditions per split), and in one split 92% of the
gap comes from three conditions sharing a single gene. **But the direction is the
opposite of the obvious one**: comparing the published substitution against imputing zero shows the
substitution *helps* the baseline rather than weakening it (+0.0431 [+0.0147, +0.0715] over all doubles;
sign undetermined on `combo_seen2` alone, +0.0211 [−0.0161, +0.0583]). The departure from a pure sum is therefore real, but it did not
disadvantage the baseline. **TxPert's verdict remains
undecidable (not reproducible)** — none of its predictions could be recovered — and this ablation adds
interpretation, not a verdict. We also note that TxPert's additive baseline and our Additive-Single return
the same prediction where no substitution occurs (difference 3 × 10⁻⁸ over all 561 conditions), so even a
successful reproduction of TxPert would not produce the comparison its benchmark implies.

*biolord: the one ablation that supports the original design* (Supplementary Table S5b). biolord conditions its decoder on Gene
Ontology features. We removed those features, randomised them (preserving the exact multiset of feature
rows while destroying only the gene-to-annotation correspondence), and replaced the non-linear decoder with
a linear map — 11 runs of five splits each, with the unablated control reproducing the earlier run to a
maximum prediction difference of 0.0.

**The GO features matter.** Removing them degrades normalised MSE by 12–81% in the three subgroups whose
predictions actually pass through the decoder (0.576 → 0.837 on `combo_seen0`, 0.723 → 0.860 on
`unseen_single`), with the paired condition-level interval excluding zero in 6 of 6 runs; under the
stricter split-level criterion (n = 5) the evidence is conclusive in 3 of 12 cells and suggestive in the
rest. Randomising the features is consistently worse than removing them (0.901 and 0.939), approaching
the No-Change prediction: a wrong gene-to-annotation mapping is more harmful than none. **This is a result
in the original study's favour, and we report it as such.** Replacing the non-linear decoder with a linear
map produced no clear degradation (0.652, 0.751; on `unseen_single` the paired interval contains zero in
3 of 3 runs, and the change is within the model-seed variation) — we do not call this equivalence, since no
margin was pre-specified. This is the first actual execution of ablation item 7 (removal of
non-linearity), which 0 of the 16 applicable studies had performed with a reported result.

Two things follow that matter for the audit as a whole. First, biolord's verdict is strictly unchanged:
on the condition set where the additive comparison is made (`combo_seen2`, 64 condition-splits), biolord's
prediction is the sum of observed single means, so all four ablations are bit-identical to the original
(0.0964, against Additive-Single 0.0906, Additive-Regression 0.0674, GEARS 0.2387). An ablation can therefore leave a
benchmark verdict untouched because the ablated component does not participate in the conditions being
scored, rather than because it does not matter.
Second, in the 26 `combo_seen2` conditions that *do* use the decoder, the original biolord (0.485) is worse
than GEARS (0.389), and removing the GO features *improves* the point estimate (0.462).

<!-- FIGURE 3 -->

### 5. Magnitude and predictability of non-additive effects

**Magnitude** (Fig. 4a). With ε_AB = μ_AB − μ_A − μ_B + μ_0, the median ‖ε‖₂/‖δ_A+δ_B‖₂ is 0.430 on
the log1p scale, and 0.39–0.44 on all four expression scales tested; the conclusion is not a scale
artefact. Non-additive effects are not small. Nor are they accounted for by cell-sampling error alone: after
subtracting the expected contribution of that error, the estimated ‖ε‖² remains positive in **131 of 131
combinations** (123 of 125 in a second preprocessing). This is a statement about a point estimate in every
combination, not a per-combination significance test, and the noise it corrects for is the sampling
error of a finite number of cells from one pooled screen; the correction is therefore a lower bound on
the noise and the residual ‖ε‖² an upper bound (Results 6).

Two cautions follow from the geometry. First, the additive and non-additive parts are not orthogonal:
cos(δ_A+δ_B, ε) has median −0.420 and is negative in 72.5% of combinations, so ε typically *cancels*
additive effects (saturation), and ‖ε‖²/‖δ_A+δ_B‖² must not be read as a fraction of unexplained variance.
Second, on the top-20 DE genes that the original studies actually score, the ratio falls to 0.259,
against 0.430 over all 5,045 genes.

**Predictability** (Fig. 4b, Supplementary Tables S7a–S7b). Scoring each method's predicted ε against the measured ε with a skill score
whose zero point is the prediction ε̂ = 0 — that is, Additive-Single — **all 14 audited method variants
have a 95% confidence interval below zero**: none predicts the non-additive component better than
assuming it is absent. (Additive-Regression also contains no interaction term, but it is not the zero
point of this score: it re-estimates the main effects, so its ε̂ is not identically zero and it can and
does score above the zero point.) The 14 variants come
from 7 of the 17 studies; the other 10 studies either have no recoverable predictions or were not run (see
"units of aggregation" below for the full set of denominators). The failure is specific:
the predicted ε has roughly the right shape but is 1.4–2.1× too large (magnitude ratio 1.38–2.06, ε
correlation 0.29–0.53), and the over-estimation is what destroys squared error.

**Three interpretive constraints are essential here, and we impose all three.**

1. **The reference point is Additive-Single.** A negative skill score means the model's double-perturbation
   prediction has larger error than the sum of observed single effects. **It does not, by itself, establish
   that a model has learned nothing about gene–gene interaction.** We therefore also score each model
   against its *own* predicted single effects, wherever stored predictions allow — in 12 of the 17
   studies, but on unequal condition sets, and the inequality falls exactly where it matters. **In 7 of
   those 12 (GEARS, AttentionPert, scGPT, Scouter, biolord, scGenePT, SC-MAMBA2) the own-single score
   exists only on `combo_seen0` conditions (4–34 per study), not on `combo_seen2`, the subgroup on which
   the primary verdicts of this audit rest**, because only test-side predictions were stored and
   recovering the training-side singles would require GPU re-inference, which we did not run. For
   scFoundation and AIDO.Cell the score rests on the 10 combinations whose constituent singles are
   themselves in the test set, and for GenePert on the 2–4 combinations per cross-validation fold whose
   singles fall in the same fold. Only scLAMBDA, whose predictions are stored for all 234 conditions, and
   SAMS-VAE, for which all 236 perturbation effects are stored, cover the condition set the primary
   verdicts rest on. The other five studies have no stored predictions at all.

   This distinction matters, and one study settles how much (Fig. 4c, Supplementary Table S7c). scLAMBDA is the only method for which
   all 234 conditions are stored, so both references can be computed on identical conditions. Where the constituent
   singles are not in training, the two diverge sharply (−2.42 vs −0.22): most of the negative score
   comes from the model's own single-perturbation error, not from its handling of interaction. **Where both
   singles are in training — the condition set on which our primary judgement rests — the two agree
   (−0.166 [−0.318, −0.028] vs −0.197 [−0.334, −0.068]).** So the main result is not an artefact of the
   reference point. One verdict does soften: for scGPT, the own-single score with clustered uncertainty
   gives [−0.839, +0.080], i.e. no clear difference rather than a negative score. biolord's own-single
   score is exactly zero, but that is structural — its combination prediction *is* the sum of its own single
   predictions — and is not a measure of skill.
2. **A positive ε correlation is not evidence of skill.** No-Change — which predicts nothing — attains an ε
   correlation of 0.329 because cos(δ_A+δ_B, ε) < 0, and on synthetic data in which ε is exactly zero
   Additive-Regression still reaches a positive ε R². Two distinct nulls are quoted in this paper and
   must not be merged: in the simulation grid (structure = none) a *single* run at 10,000 training
   combinations gives 0.56, and 0.533 at 1,000; in a separate synthetic control of 21 runs the mean is
   0.415 and the maximum 0.583.
   The improvement comes entirely from shrinking the sampling error in the
   single-perturbation means using the double-perturbation data. Every positive value is calibrated against
   these nulls.
3. **The only models that beat the zero-ε baseline carry no interaction term at all.** Additive-Regression
   (+0.145 [0.093, 0.193]) and a diagnostic uniform-saturation model μ_0 + α(δ_A+δ_B) with α ≈ 0.80
   (+0.143 [0.103, 0.181]) are the only ones whose intervals exclude zero. The component of ε that is
   currently predictable is therefore "additive effects are uniformly about 20% too large", not
   combination-specific interaction.

**Units of aggregation are reported separately and never pooled into one ratio.** The "14/14" above counts
**method variants**. Behind those 14 variants there are 7 distinct algorithms (GEARS and scGPT each
appear as two variants from different studies' environments), 7 of the 17 studies, 1 experiment, a
**single preprocessing variant**, 113 unique perturbation combinations (86.3% of Norman2019's 131),
69 genes appearing in those combinations, 23 splits, 70 runs, and **968 method × condition rows — which are
not 968 independent samples**: each combination contributes 8.6 rows on average.

Because the same combinations recur across methods and splits, we repeated the analysis with uncertainty
clustered on the unit that actually repeats. **Clustering on combinations, all 14 variants still have an
upper confidence bound below zero — but the intervals widen by up to 2.2×**, so the intervals reported
in the earlier phase were correspondingly too narrow. The widening is confined to the variants that have
repeats to cluster: **in 6 of the 14 (scGenePT's five annotation variants and the scGPT checkpoint
distributed with that study) there is one split, one run and 14 conditions, so each condition is its own
cluster and the clustered interval is numerically identical to the unclustered one** (Supplementary Table
S7b). For those six the robustness claim is that the unclustered interval was already the clustered one,
not that clustering left it unchanged. Giving each combination one vote, the share of
variants with a positive ε R² is 7.9% [4.5, 11.8]. Dropping the ten most influential combinations changes
nothing. Clustering on genes, all 14 variants again have an upper bound below zero (pooled across
variants, −1.259 [−1.415, −1.119]). The result is not driven by a few genes; if anything the reverse, since
removing the genes that contribute most of ε makes the scores *worse* (−4.42 after removing the top 360).
The negative values come from excessive variation on the many genes where ε ≈ 0: on the 347 genes that
enter a top-20 DE list the pooled score is −0.496, against −2.676 on the other 4,698.

**We searched for conditions where the audited methods do predict ε, and the search needs its own null,
which one of its two counts does not clear.** Thirteen of the 14 variants have a positive ε R² in at
least one condition and 23 of the 113 combinations have at least one variant positive. Under a
condition-swap null — each variant's predicted residual scored against the observed residual of a
different condition, 200 draws — the expected counts are 5.68 ± 1.44 variants and 27.59 ± 3.32
combinations. **The variant count clears the null** — 13 exceeds every one of the 200 draws, whose
largest value is 11 — **while the combination count does not**: 187 of the 200 draws give 23 or more, so
23 of 113 is if anything below chance. The *concentration* of the positives also exceeds the null: 5.22 positive method × condition rows per positive combination against 1.41 ± 0.13 in the
null, and the positives cluster on combinations containing CEBPE or CEBPB (for CEBPE+ZC3HAV1, 8 of 10
variants are positive). The gene-level result clears it by the widest margin: **76 of 5,045
genes — carrying 23.6% of the total ε energy — have a positive pooled R², against 0 such genes in all 200
null draws** (Supplementary Table S7d), many of them consistently across 9–14 variants (LST1 +0.40, AIF1 +0.48, MSN +0.45,
LMO4 +0.39). **What we searched for and did not find is any original method variant whose score
clears zero under combination clustering, gene clustering or influential-combination removal: zero of 14.**

**Low-rank structure, and what it does and does not imply** (Fig. 4d). The non-additive effect matrix is
low-rank: after correcting for the sampling noise in ε, the effective rank falls to a participation ratio
of 5.24 and n90 of 18 (from 8.12 and 46 uncorrected — the uncorrected estimate was inflated by
sampling error), whereas sparse and unstructured surrogates have participation ratios of 124–128 before noise correction
and 121–128 for their noise-free component, about 24 times the corrected real value either way. (This is
a descriptive comparison — five repetitions per surrogate, twenty cell split-halves for the real matrix —
and not a formal test of low-rankness.)

We then decompose ε against the gene-additive subspace. Write the measured ε as a 131 × 5,045 matrix
E whose rows are combinations and whose columns are genes, and let X be the 131 × 73 binary design matrix
recording which of the 73 perturbed genes each combination contains. The gene-additive subspace is the
column space of X, a rank-71 subspace of the 131-dimensional *combination* space; projecting E onto it
asks how much of ε is reproducible as a sum of per-gene contributions, one per perturbed gene. This is a
subspace of combinations, not of expression vectors. Under that projection, **77.70% ± 0.15 of the
noise-corrected ‖ε‖² lies in the subspace and 22.30% ± 0.15 in its orthogonal complement** (76.62% / 23.38% uncorrected; an isotropic null would give 54.20% = 71/131).
These two fractions sum to 100% by construction. The orthogonal complement is itself low-rank
(participation ratio 4.63), so the component outside gene-additivity is real and structured.

**The widely quoted "≈ 13%" is a different quantity and must not be substituted for the 22.30%.** It is a
*cross-validated score difference between two shrinkage estimators*: the rank-10 truncation reaches
R²_true = 0.6291 against the measured ε, while projecting that same truncation onto the gene-additive
subspace reaches 0.4954, a difference of 0.1337. The two numbers are related by an identity we verified, and the
verification is not circular: the recovery fraction of each component is estimated inside that subspace
with its own denominator, giving R²_∥ = 0.638 ± 0.037 for the gene-additive part and R²_⊥ = 0.600 ± 0.046
for its complement (± over 20 cell split-half repetitions × 2 fit/evaluate directions), neither defined
as a ratio of the other. Both sides then check out: 0.2230 × 0.5995 = 0.1337 reproduces the score
difference, and 0.7770 × 0.6376 = 0.4954 reproduces the cross-fitted score of the projected truncation
itself (agreement to 4 × 10⁻⁵ on both). **So 13% is not "the part of ε that is not gene-additive"; it is the ~60% of
that part which a rank-10 shrinkage estimator recovers, with 8.93% left unrecovered.** The percentages
reported in earlier phases that did not sum to 100% were ratios taken over different denominators, and we
state each denominator explicitly.

**But low-rank is not bilinear, and approximability is not predictability** (Supplementary Table S8). At rank 10 the in-sample
variance captured is 0.833 (noise-corrected; 0.689 observed) and the cross-fit score 0.629, while the
**out-of-sample skill on unobserved pairs is +0.00164 — about 1/500 of the in-sample figure.** Over all 120
rank × λ settings the maximum out-of-sample ε R² is +0.0025 across all genes (+0.0062 on top-20 DE), even
when rank and λ are chosen on test. For an unobserved pair, the row coefficients are simply not
determined by the observed matrix, however low its rank. **We did not extrapolate how many combinations
would be needed to recover the 22.30% component, and we did not build a tensor-regression or low-rank
prediction model**; both are recorded as separate research questions.

<!-- FIGURE 4 -->

### 6. Measurement noise and achievable prediction accuracy

**Reliability** (Fig. 5a, Supplementary Figure 8). Splitting cells within each condition in half 100 times, mean expression itself
reproduces almost perfectly (r > 0.997), but subtracting the control collapses this: main effects reach
r = 0.906 and total effects 0.937 over all 5,045 genes, while ε reaches only 0.544, with a relative L2
error of 1.09 — the difference between two independent estimates of ε exceeds ε itself. **On the top-20 DE
genes, however, ε reaches 0.858**, i.e. ε is poorly measured per gene across the whole transcriptome but
adequately measured where these benchmarks score. The same reliability as a function of cells per
condition (Fig. 5b) shows main effects passing 0.9 at a few hundred cells, while ε over all genes is
still at 0.57 at 200 cells per condition.

**Cell-sampling error does not account for the residual** (Fig. 5c, Supplementary Table S9). This
comparison is possible only where a study's MSE could be recomputed on the conditions the noise floor is
defined for, which is **3 of the 17 studies (AttentionPert, scFoundation, AIDO.Cell)**; the ranges below
are therefore the spread over those three and not an audit-wide rate. In them, the additive models'
residual MSE sits 10–42× above the estimated noise floor and cell-sampling error accounts for only
2.4–9.5% of it; **those three studies' own methods** sit further away still (44.6–51.7×), as do the GEARS
baselines they compare against (53× and 121×).
Excluding the degenerate conditions of Results 4 strengthens this: the
noise-explained fraction falls to 2.4–7.5% and the number of conditions below the floor becomes zero.
Because the additive model's residual *is* ε, the gap between the additive model and this floor is not
explained by cell sampling. Two cautions attach to that statement. The floor is estimated by splitting the
cells of a single pooled screen, so it omits technical and batch variation entirely and is an
underestimate of the true noise. And signal above a noise floor need not be predictable: whether it can be
predicted from conditions that were never observed is a separate question, which Results 5 answers
negatively for every method audited here.

Metric choice changes the picture in a way that must be stated: on correlation metrics the additive
baselines already reach 91–97% of the estimated ceiling (96–97% for top-DE Pearson-delta, leaving about
0.03 of headroom; 91–92% over all genes), while on MSE they are 10–42× above the floor. **This
correlation range comes from the 2 studies in which an additive baseline could be placed against the
ceiling (AttentionPert, scGPT); SC-MAMBA2 appears on the correlation axis of Fig. 5c with its own method
only (0.63–0.74 of the ceiling) and contributes no additive value.** Correlation is insensitive to
magnitude error; these two statements are not in conflict.

**An explicit limitation.** Norman2019 is a single pooled screen with **no independent biological
replicates**. Batch- and construct-level variation was not detectable above cell-sampling error, which we
state as a measured bound rather than as an absence: splitting each condition's cells by 10x gemgroup
instead of at random changes the median split-half Pearson correlation by at most 0.011 (range −0.011 to
+0.003 across quantity × gene set × partition size, largest for ε and smallest for mean expression), and
splitting by guide construct by at most 0.002. On the relative-L2 statistic a batch component does become
visible where sampling error is smallest: for the control mean (≈3,600 cells per side) the batch split's
relative L2 is 1.97× the cell-count-matched random split's. These are differences in a correlation and a
ratio of L2 norms respectively, both estimated within one screen, so they cannot separate batch from
biological variation. Cell split-half is not a biological replicate, so **this ceiling reflects cell
sampling error only and is optimistic.**

<!-- FIGURE 5 -->

### 7. Learning curves and the importance of perturbation coverage

**No curve saturates** (Fig. 6b). In Norman2019, error decreases monotonically up to the maximum 91
training combinations, with the *last* interval no smaller than the previous one (60→91 combinations:
−6.0% to −9.2% over all genes, −10.4% to −15.2% on top-20 DE). The same holds in Replogle2020 (K562
CRISPRi; 20→25 combinations, −4.3% to −13.1%) and Wessels2023 (THP-1 Cas13d; 80→118, −3% to −5%), across
three experiments, two cell lines (K562 and THP-1) and three perturbation modalities (CRISPRa, CRISPRi
and Cas13d). No study in this cohort trains on more combinations than the largest size on this ladder. Replogle2020 and Wessels2023 are additional analyses, not
reproductions; Replogle2020 has a training pool of only 25 combinations, so its intervals are wide, and
top-20 DE values must not be compared between the three datasets because their DE definitions differ.

**What the improvement actually is.** In the interaction model, **no interaction
term of an observed training pair ever enters a test prediction** — indicator variables for unobserved
pairs are absent from the design matrix. The improvement comes from **re-estimating main effects using the
double-perturbation data**, confirmed by the direction of the prediction change (cosine 0.90–0.94 with a
per-gene mean ε, in two datasets independently). Two contributions cannot be separated here and are
recorded as unresolved: shrinkage of sampling error in the single-perturbation estimates, and absorption of
the gene-additive part of ε into re-parameterised main effects.

**Coverage shape matters, not only coverage amount** (Fig. 6d). Holding the number of training
combinations fixed and varying only the *shape* of coverage moves MSE by 7–17% — comparable to
multiplying the number of combinations by 1.5 — with consistent sign in 32/32 comparisons and significance
in 24/32. Hub-concentrated coverage is the worst at every one of the four sizes tested; broad-and-thin and random
coverage are close to each other (random is marginally better at the two smallest sizes), so we claim the
ordering only against hub concentration, not between the other two. The operative
quantity is whether a test condition's perturbed genes appear in *any* training pair, not how many pairs
each gene has. None of the 17 studies reports this quantity, although it strongly affects benchmark
difficulty. A limitation constrains this result: hub concentration and test-gene coverage move two coverage
measures in opposite directions and cannot be separated within Norman2019's pool of 91 combinations
(collinearity −0.75 to −0.90), so only the sign of the coefficients is trustworthy, not the magnitude.

**More data alone is not the answer either** (Fig. 6c). The pre-specified hypothesis that concentrating
coverage would let a low-rank interaction model be learned was not supported: ε R² reached at most
+0.0007 against a threshold of +0.05 set in advance. Increasing coverage 5–8× produced no learning of
pair-specific interaction. In simulation, complex models beat additive ones in 24 of 111 settings, and only
one of those corresponds to learning interaction as such: a truly bilinear low-rank ε together with
1,000–3,000 training combinations. That range is where this simulation's non-additive models begin to
win; it is an order-of-magnitude guide to a necessary condition under the simulated generative process,
not a prediction of how many combinations a real experiment would need. The null level is the benchmark here too: with ε exactly zero,
Additive-Regression reaches an ε R² of 0.533 at 1,000 training combinations and 0.56 at 10,000, so any
positive value below that is uninformative. The other winning settings are ε absorbable into main
effects, ε absent, high noise, or ε confined to very few pairs.

<!-- FIGURE 6 -->

---

## Discussion

Auditing 17 published benchmarks in the conditions in which they were published gives a picture that a
unified comparison cannot: the overall verdict of a study changes far more readily than its specific
published claims do. Adding the two additive baselines reversed the overall verdict in 7 and 10 of 17
studies, yet only 0 and 1 of 16 specific superiority claims ceased to be supported. That gap is not a
contradiction. It is coverage: a published claim is usually scoped to a subgroup and a metric on which
the additive baselines either do not apply or were never the relevant comparator, so the audit can
overturn the summary verdict while leaving the sentence the paper actually wrote intact. The practical
consequence for a reader is that the headline ranking in these papers is the fragile part, and the
scope of any ranking — which conditions, which metric, which comparators — is what determines whether
it survives.

The second finding is about the quantity these models exist to predict. Non-additive effects are not
small (median ‖ε‖₂/‖δ_A+δ_B‖₂ = 0.430 over all genes), but none of the 14 audited method variants
predicts them better than the baseline that assumes they are zero, and the one manipulation that does
improve on that baseline — scaling the additive prediction down by a fixed 20% — contains no
interaction term at all. The models are not failing to capture a subtle interaction; on this data they
are not capturing interaction in any measurable sense.

### Why do current models not beat an additive baseline?

We evaluated seven candidate explanations. They are not mutually exclusive, and more than one is
supported. The first is that **non-additive effects are small** enough to ignore; the evidence supports
this only weakly, because ε is 0.430 of the additive main effects over all genes and still 0.259 on the
gene set these benchmarks actually score. The second is that **measurement noise prevents estimation**
of ε at all; this is partly true — ε is far less reliably measured than main effects — but cell-sampling
error accounts for only 2.4–9.5% of the additive residual in the three studies placed on a common scale.
The third is that there are **too few combinations** to learn from; no learning curve saturates, yet a
5–8× increase in coverage produced no pair-specific learning, so scarcity alone does not explain the
result. The fourth concerns the **models' hypothesis space**: ε is low-rank but not bilinear, which is
consistent with the architectures being mis-matched to the structure, though we did not isolate that
cause. The remaining three are supported. **Evaluation metrics** determine the ranking: ranks change
with the metric in all 16 studies for which rank tables exist. **Baseline selection** determines the
verdict: a correctly defined additive comparator appears in a minority of the cohort. And **missing
ablations** mean that no reported number separates the component responsible for non-additivity from
the rest of the architecture. Table 3 states each explanation, our verdict on it, and the principal
evidence.

**Table 3 | Seven candidate explanations. The verdict column is our overall judgement, not a
pre-specified decision rule; the pre-specified rules govern the evidence column only.**

| Explanation | Verdict | Principal evidence |
|:-------------------------|:----------------------|:-----------------------------------------------------|
| Non-additive effects are small | **Weakly supported only** | Median ‖ε‖₂/‖δ_A+δ_B‖₂ = 0.430; smaller (0.259) on the scored gene set but not small |
| Measurement noise prevents estimation | **Partly supported** | ε split-half r = 0.544 over all genes but 0.858 on top-20 DE; noise explains only 2.4–9.5% of the additive residual |
| Too few combinations | **Partly supported** | No curve saturates in three experiments; but 5–8× coverage produced no pair-specific learning |
| The models' hypothesis space | **Consistent with the data, not isolated** | ε is low-rank but not bilinear; the only models beating the zero-ε baseline carry no interaction term |
| Evaluation metrics | **Supported** | Ranks change with the metric in all 16 studies for which rank tables exist; raw Pearson cannot separate No-Change from the proposed method in 13/13 |
| Baseline selection | **Supported** | An additive comparator in 6/17 (10/17 by a looser definition); of those 10, 3 are demonstrably not a sum in expression space and 3 could not be classified |
| Missing ablations | **Supported** | Non-linearity removal reported in 0/16; interaction-term removal in 2/10; ablation-side re-tuning in 1/14 |

The sharpest way to state the finding is this: **the part of ε that current methods do capture is the part
that requires no interaction model at all.** A uniform saturation of additive effects by about 20% — one
scalar — reproduces *more* of ε than any of the audited architectures (+0.143, against negative scores
for all 14 variants), and the audited architectures' characteristic error is to predict ε with the right shape and roughly twice the right magnitude.

Four observations from the Results bear on this and are interpretations rather than measurements, so we
state them here rather than there. The gene set on which these benchmarks score — the top-20
differentially expressed genes — is the one of the two gene sets we measured on which ε is relatively
smallest (ratio 0.259 against 0.430 over all genes), so these benchmarks are scored where non-additivity
matters least of the two. The quantity every non-additive method is built to predict is also the least
reliably measured one (split-half r = 0.544 over all genes against 0.906 for main effects). No study in
this cohort trains on more combinations than the largest size on our ladder, and no curve saturates
there, so every published comparison in the cohort is made on the rising part of the curve. And because
no reported number in these studies separates the non-linear or interaction component from the rest of
the architecture, the original results alone cannot say whether that component contributes to predicting
non-additive effects.

### Recommendations

Table 4 lists what a benchmark of combinatorial perturbation prediction should report. Items 1–14 each
answer a defect measured in this audit, named in the evidence column. Item 15 is a recommendation we could
not verify, and is marked as such, because a checklist whose items are not traceable to an observed
failure is a matter of taste. Two of these recommendations follow from results reported above that are
otherwise easy to pass over: a metric whose normalisation lives only in plotting code is not reproducible
from the released evaluation function (item 9), and an ablation is uninformative unless the reader can
tell whether the ablated component is on the prediction path for the conditions being scored (item 4).

**Table 4 | Recommended reporting for benchmarks of combinatorial perturbation prediction (items 1–8 of 15).**

| # | Report this | Why — the defect observed in this audit |
|:-----|:----------------------------------------|:-------------------------------------------------------|
| 1 | **Additive-Single and Additive-Regression as comparators**, separately, neither chosen on the test set | An additive comparison appears in 6/17 studies (10/17 under a looser definition); an additive baseline reversed the overall verdict in 7/17 and 10/17 |
| 2 | **Additive baselines defined as a sum in expression space**, with the control term and the aggregation written out | Of the 10 studies with an "additive" baseline, 3 are demonstrably not a sum of single effects in expression space and 3 more could not be classified at all from the paper, supplement or released code |
| 3 | **No-Change and Train Mean**, to locate the floor of each metric | Raw Pearson cannot separate No-Change from the proposed method in 13/13 studies where it could be computed; in 2, No-Change scores better |
| 4 | **Which prediction path each subgroup actually uses** | All four biolord ablations are bit-identical on `combo_seen2`, because that subgroup never reaches the ablated decoder: the verdict is insensitive to the component being tested |
| 5 | **The training-information scope** (train, or train + validation) | Moving GEARS's singles into validation changes the Additive-Single applicable set from 90/90 to 64/90 on the same split label |
| 6 | **The evaluation set re-aggregated identically** for the proposed method and every comparator | Where a baseline covers fewer conditions, comparing it against a method scored on all conditions changes the ranking |
| 7 | **Main effects and non-additive effects scored separately** | ε is 0.430 of the main effects in norm but the two do not add in norm (median cos = −0.420), so a single aggregate score hides which part failed |
| 8 | **More than one metric**, with the aspect each one measures stated | Ranks reverse between metrics in all 16 studies for which rank tables could be built (12.1% of 231,678 method pairs); this reflects metrics measuring different things rather than a defect, and is legible only if more than one is reported |

**Table 4 (continued) | Recommended reporting for benchmarks of combinatorial perturbation prediction (items 9–15 of 15).**

| # | Report this | Why — the defect observed in this audit |
|:-----|:----------------------------------------|:-------------------------------------------------------|
| 9 | **The evaluation-gene list and its construction** | Swapping `rank_genes_groups_cov_all[:20]` for `top_non_dropout_de_20` takes degenerate conditions — every scored gene with a true mean of exactly zero — from 15 to 0 |
| 10 | **An ablation of the component that generates non-additivity** | Removal of non-linearity has a reported result in 0 of the 16 applicable studies; removal of the interaction term in 2 of 10 |
| 11 | **Hyperparameters re-tuned for each ablated model** | Done in 1 of 14 studies; reusing the full model's settings biases the ablation towards showing the removed component mattered |
| 12 | **Nested cross-validation or an independent validation set** for every model and hyperparameter choice | One study selects its reported model on the test set. Here the leakage changed the published numbers by exactly zero — but that could only be established by re-running it, not assumed |
| 13 | **Combination and gene coverage**, including the fraction of test conditions whose perturbed genes appear in some training pair | That fraction, not the raw number of training combinations, is what tracks performance; Norman2019 observes 2.40% of the pairs its genes could form |
| 14 | **A learning curve**, and **released data, code, configurations and trained weights** | No curve saturates in any of three experiments, so a single training-set size cannot show whether a method is data-limited; and only 7 of 17 studies ran on their official implementation unmodified, while 4 could not be run at all |
| 15 | **Reproducibility against independent experimental replicates** — *recommended, not verified here* | We could not do this. Norman2019 has no biological replicates, and a split-half of cells from one experiment is not a substitute; every reliability figure in this paper is therefore optimistic |

### Retrospective benchmark auditing as a study design

Six study designs can be separated by what they do with the original evaluation conditions and with the
original claim.

**Table 5 | Six study designs, separated by what they do with the original evaluation conditions.**

| Design | Unifies conditions? | Re-runs the computation? | Adds missing baselines? | Tests each paper's own claim? | Unit |
|:--------------------------|:-------------|:---------------|:--------------|:------------------|:--------------|
| Conventional benchmark study | yes | yes | sometimes | no | method |
| Neutral comparison study | yes | yes | recommended | no | method |
| Reproducibility / replication study | no | yes | no | yes | paper |
| Meta-research | n/a | usually no | no | yes, in aggregate | literature |
| Benchmark critique | varies | usually yes | **yes** | partly | field |
| **Retrospective benchmark audit** | **no** | **yes** | **yes** | **yes** | **paper's benchmark** |

**We make no claim of novelty for the design or the name**, and state the prior art explicitly. The
combination of preserving each paper's conditions *and* adding the omitted baselines is exactly what
Ferrari Dacrema et al. did for recommender systems in 2019; the phrase "benchmark audit" is already in use
in AI evaluation; and "retrospective benchmark" is used in biomedicine with a different meaning
(evaluation on historical data), which is a reason to define the term wherever it is used. A systematic
phrase search (Europe PMC, arXiv) returned no prior use of "retrospective benchmark audit" as the name of a
study design, but that search did not cover Scopus, Web of Science or arXiv full text, so this is a
negative search result and not a demonstration of novelty.

Two recent works overlap partially and should be read alongside this one. One re-scores published
perturbation benchmarks on their original metrics, using the authors' published per-perturbation results
rather than re-running the models for that re-scoring, and takes benchmark studies rather than method
papers as its unit [@wang2026reliable]. The other applies pre-registered replication categories to three transcriptomic foundation
models, but under unified conditions, on single perturbations only, and without additive baselines
[@shoeibi2026prereg]. Neither performs the audit done here, and both arrive at conclusions consistent with it.

The audit has a property a unified benchmark cannot have: it tests the claims that were actually
published, in the conditions in which they were published. It also has costs a unified benchmark does
not, set out under Limitations below. We suggest the two designs be used together, and that the scope
of every audit verdict be reported as explicitly as its value.

### Limitations

**One experiment, and no independent replication.** All 17 studies evaluate on Norman2019, a single
K562 CRISPRa experiment. Seventeen is a count of benchmark designs, not of independent validations, and
those designs are themselves concentrated on a small number of shared preprocessing pipelines and split
definitions (Results 1): 8 preprocessing variants reducible to 7 distinct contents. Errors in the shared
pipeline, and peculiarities of this one cell line, modality and perturbation library, propagate to every
verdict here. No triple-or-higher perturbation appears anywhere in the cohort. Repeating this audit on a
second combinatorial experiment is the necessary next step, and nothing here anticipates its result.

**No biological replicates, so every reliability figure is optimistic.** Norman2019 has no biological
replicates. The noise floor and the reliability ceiling in Results 6 are estimated from random split-halves
of cells within one experiment, which capture cell-sampling variation only and not biological or batch
variation. A split-half of cells is not a substitute for an independent replicate, so the ceiling we report
is an upper bound on what is achievable only under the assumption that estimation error is uncorrelated
across cells and scales as 1/n. This is also why item 15 of Table 4 is marked as recommended but not
verified here.

**Five of seventeen studies could not be audited**, because the original benchmark could not be reproduced.
They remain in the denominator of every verdict with the reason recorded, which makes the rates reported
here conservative rather than selective, but for those five the audit shows nothing at all. The cohort
itself was assembled in two strata by different criteria and is not a random sample of the literature; the
strata are reported separately throughout.

**The additive baselines do not apply everywhere, and where they do not, no verdict is drawn.** Additive-Single
requires both constituent single perturbations in the training information, so it is applicable predominantly
on `combo_seen2` and not on the subgroups several of these benchmarks emphasise. In this cohort the additive
comparison covered the full scope of the original claim in only 3 of 17 studies. Every restricted comparison
in this paper names its denominator; none of them should be read as an audit-wide rate.

**What the audit does not show.** It does not show that additive models are always best: they lose on
effect-magnitude calibration, they are inapplicable to the majority of the test conditions these benchmarks
emphasise, and in simulation they are beaten whenever ε is genuinely bilinear and enough combinations are
available. It does not show that complex models have no future value — no audited study was tested in the
regime where interaction could be learned, because no available dataset reaches it. And it does not show
that more data will necessarily help: curves do not saturate, but the improvement observed within the
measured range comes from better main-effect estimates, not from learning interactions.

**Estimation and sensitivity.** Uncertainty intervals use the estimator pre-specified for each situation —
a t interval across splits where there are at least three, a paired condition bootstrap where there are one
or two. The gene-cluster bootstrap, which widens intervals by up to 2.2× by treating perturbation
combinations as the resampling unit, is reported throughout as a sensitivity analysis and not as the primary
estimator; the principal finding survives it, and where a verdict does not, we say so. The verdicts in Table 1
follow criteria fixed before the results were seen, and were not revised afterwards. The search in Results 5
for conditions where the audited methods do predict ε was post hoc, is labelled as such, and one of its two
counts does not clear its own null.

**Costs of this study design.** The audit requires one software environment per study, it inherits every
ambiguity in the original evaluation design rather than resolving it, and its verdicts have narrow and
unequal scope. Three definitions of an "additive" baseline in the cohort could not be classified at all from
the paper, its supplement or its released code, and are reported as undetermined rather than as errors.

**Generalisability.** Every quantity here is specific to combinatorial transcriptome prediction on this
dataset. We do not claim that the pattern — a reversible overall verdict alongside intact specific claims —
holds in other benchmarking literatures, only that the design that detects it is transferable.

---

---

## Conclusions

Across 17 published benchmarks reproduced in their own conditions, adding the additive baselines those
benchmarks omitted reverses the overall verdict in 7 and 10 of 17 studies, while 0 and 1 of 16 specific
published superiority claims cease to be supported. The headline ranking is the fragile part; the scope
of a ranking — which conditions, which metric, which comparators — determines whether it survives. Where
the additive baselines apply, no audited method beats both of them overall, and none of the 14 audited
method variants predicts the non-additive component better than the baseline that assumes it is zero,
even though that component is not small. On this data the models are not capturing interaction in any
measurable sense, and the measurement floor, the amount of training data and the coverage of the
perturbation space are each sufficient on their own to limit what could be learned.

For the field this has two practical consequences. First, a combinatorial-perturbation benchmark that
omits an additive baseline cannot establish that a model has learned interaction, whatever its reported
correlation; Table 4 lists the reporting items that would make such a claim checkable. Second, the
audit's own gap between overturned verdicts and surviving claims shows that a unified re-benchmark and a
retrospective audit answer different questions, and that the second is needed to judge what a paper
actually claimed. We make no claim that the additive baselines are good models of combinatorial
perturbation; they are the comparison these benchmarks should have included, and on this evidence
they have not yet been surpassed.

## Methods

See Supplementary Methods for full detail; this section states what is necessary to interpret the results.

**Pre-specified analysis plan.** The cohort, additive-baseline definitions, applicability rules,
uncertainty estimators and verdict criteria were fixed in a versioned plan
before any baseline was computed, and were not changed after results were seen. The later analyses
(metrics, ablations, non-additive effects, noise, learning curves) were added to that plan — with their
decision thresholds — before the corresponding analyses were run, and are distinguished in the plan's
revision history from the criteria set at the outset. **The plan was not deposited with an external
pre-registration service**; we therefore describe it as pre-specified and documented before the
corresponding analyses, not as a pre-registration. Version history: v0.2 (verdict criteria), v0.4.1
(later analyses).

**Study selection.** Studies predicting transcriptome-wide responses to ≥ 2-gene perturbations that report
a quantitative multi-gene benchmark and make a comparative claim. Two strata, selected at different times
by different criteria, reported separately. No study removed.

**Reproduction.** One pinned conda environment per study; splits regenerated with the original code,
version and seed, in per-study directories; deviations recorded per study. Reproduction status classified
on two orthogonal axes (implementation provenance; whether the conclusion reproduced), never merged into a
single rate.

**Additive baselines.** Additive-Single: control mean plus the sum of observed single-gene effects within
the training scope; no free parameters; inapplicable where any constituent single, or the control, is
outside the training scope, with no imputation. Additive-Regression: per-gene main effects by ridge
regression with unpenalised intercept and no interaction terms; λ chosen by 5-fold cross-validation **inside
the training scope**, with folds cut over multi-gene conditions and a fixed all-gene MSE loss; applicability
determined by OLS estimability of the target row in the training design matrix. Both computed in the
original expression space, evaluated by the original evaluation code, and judged separately as independent
methods.

**What the baselines may see.** Only the original training split (primary) or train+validation
(sensitivity, reported separately). Test expression is never used for fitting, preprocessing parameters,
gene selection, normalisation or hyperparameter selection. Where the original evaluation selects evaluation
genes from information derived from all cells, the identical processing is applied to the baselines.

**Uncertainty.** Paired differences on identical conditions and genes; t intervals across splits where
≥ 3 splits exist, paired bootstrap over conditions (10,000 resamples) otherwise, plus a gene-cluster
bootstrap as a sensitivity analysis for pairs sharing a gene. Seed-only repetition is reported as training
randomness, distinct from test-condition sampling. Primary comparisons designated before any verdict;
everything else flagged as uncorrected for multiplicity. Equivalence is never claimed; no equivalence
margin was pre-specified.

**Non-additive effects.** ε_AB = μ_AB − μ_A − μ_B + μ_0 on pseudobulk condition means, computed on four
expression scales. Skill scores use Additive-Single as the zero point, with nulls from No-Change, a
condition-swap permutation, and synthetic data in which ε is exactly zero. Effective rank estimated from
the singular spectrum before and after noise correction. The noise-corrected spectrum contains negative
eigenvalues contributing 3.2% of the positive eigenvalue sum (−Σλ⁻ / Σλ⁺ = 0.0316); these are clipped to
zero before the participation ratio, n90 and the cumulative-variance curve are computed, which is why
that curve reaches 0.968 rather than 1 at full rank. **The ± on the 77.70% / 22.30% decomposition is the
standard deviation over 20 cell split-half repetitions — cell-sampling variability only, not uncertainty
about the projection itself.**

**Noise ceiling.** 100 within-condition cell split-halves with the control also split; downsampling to
fixed cell counts. The ceiling is an attenuation bound, not a split-half correlation. For condition *c*
and gene set *S*, let σ²_{c,g} = E[(a_{c,g} − b_{c,g})²]/4 be the sampling variance of the full-cell
condition mean, estimated from random cell split-halves a and b over 100 repetitions; with
d_c = μ_c − μ_0 the control-centred condition mean,

ρ_max(c,S) = √( max(0, (Var_{g∈S}[d_c] − mean_{g∈S}[σ²_{c,g} + σ²_{ctrl,g}]) / Var_{g∈S}[d_c]) ).

**Figure 5c reports this quantity; Figure 5a reports the raw split-half correlation; the Spearman–Brown
extrapolation is a third estimator, tabulated separately in Supplementary Table S9 and not used in any
figure.** The MSE floor of Figure 5c is mean_{g∈S} σ²_{c,g} in expression space, because the studies'
`mse_de` compares predicted and observed absolute means; the delta-space floor σ²_c + σ²_ctrl is
tabulated alongside it. Both rest on the assumption that estimation error is uncorrelated across cells
and scales as 1/n. **No biological replicates exist in this dataset**; the ceiling is optimistic.

**Learning curves and coverage.** Training combinations subsampled on a ladder with 20 repetitions per
size and a fixed test set, checked against five alternative test sets. An experiment specified in advance held
combination count fixed and varied only coverage shape. **No extrapolation beyond the measured range was
performed.**

**Compute.** One NVIDIA L40S (48 GB), GPU jobs serialised by a global lock; 65 jobs, 259.9 GPU hours in
total; all analyses from the metric audit onwards used CPU only.

**Use of generative AI and coding agents.** Two systems were used: ChatGPT (model 6.2 Sol), for drafting
the analysis plan, reviewing intermediate outputs and generating work instructions; and Claude Code
(several Claude models, including Claude Opus 5), as a coding agent that implemented environments, data
handling, reproductions, baselines, metrics, statistics, figures and reports. The research direction,
the cohort, the verdict criteria and all compute-intensive or irreversible decisions were made by the
author. The agent operated under standing rules in the repository requiring sourced statements, explicit
"unconfirmed" markers, no post-hoc changes to criteria fixed in advance, and active search for
conditions in which the additive baselines lose.

Verification. Every quantitative statement is tied to a named output file in a claim-evidence table
(Supplementary Table S10), and an automated test suite re-checks the figures, the supplementary tables
and the principal counts against those files. That suite is itself automated and is not an independent
recomputation. The errors it caught, including two of this study's own, are retracted above and in
Supplementary Methods with their superseded values. Before submission a separate language-model agent
reviewed the manuscript against the output files in a referee role; its report and a point-by-point
response are in the repository. **That review is not peer review and is not independent human
verification.** The author read the full manuscript, approved the research direction, cohort selection
and the principal decisions, cross-checked the reported numbers and figures against the output files,
and read and verified the code. The author is responsible for all content.

---

---

---

## Supplementary information

The submission carries three additional files. Each is cited in the text at the point where it is used.

**Additional file 1.** `supplementary_methods.pdf` (PDF, 0.2 MB).
*Supplementary Methods.* Sections S1–S14: cohort selection and the audit protocol, per-study
preprocessing and splits, the additive baseline definitions and applicability rules, the uncertainty
estimators and verdict criteria, the non-additive decomposition, the noise-floor and learning-curve
analyses, the post hoc condition-swap null, and extended notes on the main figures.

**Additional file 2.** `supplementary_figures.pdf` (PDF, 1.6 MB).
*Supplementary Figures S1–S12 with legends.* Per-study reproduction and additive-baseline comparisons,
applicability and coverage diagnostics, metric-disagreement and ablation panels, and sensitivity
analyses supporting the main figures.

**Additional file 3.** `supplementary_tables.xlsx` (XLSX, 0.2 MB).
*Supplementary Tables S1–S10.* The audit registry and cohort, reproduction outcomes, applicability by
condition, per-condition comparisons, the GenePert and TxPert factorial re-analyses, metric
disagreement counts, noise-floor estimates, learning-curve points, the condition-swap null, and the
claim–evidence table that ties every quantitative statement in the manuscript to a named output file.

## Abbreviations

CRISPRa: CRISPR activation; CRISPRi: CRISPR interference; CI: confidence interval; DE: differentially
expressed; FDR: false discovery rate; LLM: large language model; MSE: mean squared error; RBA:
retrospective benchmark audit; RMSE: root mean squared error; TOST: two one-sided tests.

## Declarations

**Ethics approval and consent to participate.** Not applicable. This study reanalyses publicly available
data and involves no new experiments on humans or animals, and no human participants, human material or
human data were collected by the author.

**Consent for publication.** Not applicable. This manuscript contains no data from any individual
person.

**Availability of data and materials.** All analysis code, notebooks, the pre-specified analysis plan,
per-study audit reports and numerical outputs generated in this study are available in the
rba-experiments repository, `https://github.com/kokitsuyuzaki/rba-experiments`. The primary dataset is
Norman2019, available in the Gene Expression Omnibus under accession GSE133344
(`https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE133344`). Additional analyses use Replogle2020
(GEO accession GSM4367984) and Wessels2023 (GEO accession GSE213957), the latter obtained through
scPerturb v1.4 (Zenodo, `https://doi.org/10.5281/zenodo.13350497`). No new data were generated.

**Competing interests.** The author declares that there are no competing interests.

**Funding.** This work was supported by JSPS KAKENHI (grant numbers 23K11312, 24K02011 and 24K21269) and
JST A-STEP (grant number JPMJTR25UJ). Neither funder had any role in the design of the study, in the
collection, analysis or interpretation of the data, or in writing the manuscript.

**Authors' contributions.** K.T. is the sole author. K.T. conceived and designed the study, performed
the audit and all analyses, prepared the figures and tables, and wrote the manuscript. K.T. read and
approved the final manuscript.

**Acknowledgements.** The author thanks the Data Science Core, and in particular Tomoyuki Nezu, for
providing the AWS computing environment used for this study.

**Use of generative AI and AI-assisted technologies.** ChatGPT (model 6.2 Sol) was used to draft the
analysis plan, review intermediate outputs and generate work instructions. Claude Code (several Claude
models, including Claude Opus 5) was used as a coding agent to implement environments, data handling,
reproductions, baselines, metrics, statistics, figures and reports. A separate language-model agent
reviewed the manuscript against the output files in a referee role before submission; that review is
not peer review and is not independent human verification. No AI system is an author. The author read
the full manuscript, approved the research direction, cohort selection and the principal decisions,
cross-checked the reported numbers and figures against the output files, read and verified the code,
and is fully responsible for the content, including its accuracy and integrity. The Methods section
states the scope of this use and of the author's verification in full.

