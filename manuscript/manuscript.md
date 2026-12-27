# Beyond Model Complexity: A Retrospective Benchmark Audit of Combinatorial Genetic Perturbation Prediction

[AUTHORS — to be completed]

[AFFILIATIONS — to be completed]

Correspondence: [EMAIL — to be completed]

---

## Abstract

Models that predict transcriptome-wide responses to combinations of genetic perturbations have
proliferated, but each is evaluated in a benchmark of its own design. We carried out a retrospective
benchmark audit of 17 such studies: rather than pooling the methods into one common comparison, we
reproduced each study's own benchmark and added the additive baselines it omitted under that study's own
split, preprocessing, expression space, evaluation genes and metric.

Seven studies reproduced with the official implementation and nine reproduced the published conclusion;
six satisfied both and five could not be audited. Adding the sum of observed single-gene effects and a
ridge main-effects model reversed the overall verdict in 7 and 10 of 17 studies, and no study's own
method was better overall than both baselines, though two were better on particular metrics. Far fewer
specific published claims ceased to be supported — 0 of 16 and 1 of 16, and that one not robust to a
stricter dependence assumption — because the additive baselines cannot be computed for the subgroups
these benchmarks emphasise. That gap is coverage, not performance.

Non-additive effects are not small (median ‖ε‖₂/‖δ_A+δ_B‖₂ = 0.430) and survive subtraction of the
expected cell-sampling error in all 131 combinations, yet none of 14 audited method variants predicts
them better than assuming they are zero. In the 3 studies whose error could be placed on the same scale,
cell-sampling error accounts for only 2.4–9.5% of the additive residual, and that floor, estimated
without biological replicates, is an underestimate.

Learning curves do not saturate, and the shape of perturbation coverage alone moves error by 7–17% at a
fixed number of training combinations. All 17 studies use one experiment as their primary data, so these
are 17 benchmark designs applied to one experiment rather than 17 independent validations. The results
argue for better baselines, better-specified evaluation and broader perturbation coverage.

---

## Introduction

Pooled single-cell CRISPR screens [@dixit_2016; @adamson_2016; @datlinger_2017] made it possible to read a transcriptome-wide response for each of
thousands of genetic perturbations in one experiment. Combinatorial screens, in which two perturbations are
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

**Cohort.** We audited 17 studies in two strata: an initial 11 [@cpa_lotfollahi_2023; @gears_roohani_2024; @attentionpert_bai_2024; @scgpt_cui_2024; @scfoundation_hao_2024; @genecompass_yang_2024; @aidocell_ho_2024; @scouter_zhu_2025; @sclong_bai_2026; @pertadapt_bai_2026; @txpert_wenkel_2025] and 6 added later as studies that explicitly evaluate multi-gene perturbations [@sclambda_wang_2024; @biolord_piran_2024; @genepert_chen_2024; @scgenept_istrate_2024; @scmamba2_zhao_2024; @samsvae_bereket_2023]. **The two strata were selected by different criteria and are reported separately throughout; we
do not treat the 17 as a random sample of the literature.** No study was dropped from the cohort: studies
that could not be run remain in every denominator, with the reason recorded (Fig. 1b), so no rate in this
paper is computed over "the studies that worked".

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
distinct preprocessing variants of this one experiment, reducible to 7 distinct contents (10 files and 8
contents including data prepared for comparator methods); we do not count these as 8 datasets. Two
further experiments (Replogle2020, K562 CRISPRi [@replogle_2020]; Wessels2023, THP-1 Cas13d
[@wessels_2023]) appear in this work only as
additional analyses, never as reproductions of a published benchmark.

Consequently, every aggregate below is a count over benchmark designs applied to one experiment, not a
count of independent biological evidence.

### 2. Reproducibility of published benchmarks

We separate two facts that are routinely merged into a single "reproduction rate": where the
code we ran came from (Fig. 2a) and whether the published conclusion held when we ran it (Fig. 2b).

**Provenance of the implementation.** Reproduced with the official implementation: 7/17 (GEARS,
AttentionPert, scFoundation, Scouter, scLAMBDA, scGenePT, SAMS-VAE). With minimal fixes to the official
implementation: 3/17 (CPA, scGPT, biolord). Reimplemented where code was unavailable: 2/17 (AIDO.Cell,
GenePert). Ran but could not reproduce: 1/17 (SC-MAMBA2). Could not run: 4/17 (GeneCompass, scLong,
PertAdapt, TxPert).

**Whether the conclusion reproduced.** Held: 9/17 (CPA, GEARS, scGPT, scFoundation, AIDO.Cell,
Scouter, scLAMBDA, scGenePT, SAMS-VAE). Held on one dataset only: 1/17 (GenePert — held on Norman2019,
not reproduced on Wessels2023). Partly held: 2/17 (AttentionPert, biolord). Did not hold: 1/17
(SC-MAMBA2). Undecidable because the study could not be run: 2/17 (GeneCompass, TxPert). Undecidable
because it was not run, on compute-cost grounds: 2/17 (scLong, PertAdapt).

**Both axes clean — official implementation and conclusion held — in 6/17 studies** (GEARS,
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

**Applicability is the central result of this section** (Fig. 2c). The additive baselines could be added to
at least one test condition in 17/17 studies, but to all test conditions in only 2/17 (CPA and
SAMS-VAE). At the level of test conditions the applicable fraction ranges from 12.1% (scGPT, 14 of 116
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
label agrees exactly with the observed singles (90/254/32 on the diagonal). **On train alone, 26 of those
90 conditions (28.9%) have one more missing single than the label implies**, because the second stage of
the GEARS split moves some training genes' singles into validation while the label is defined on the first
stage. Additive-Single is applicable to 64/90 on train and 90/90 on train+validation. We report all
results on the applicability level, not the label level.

**Three events, counted separately** (Fig. 2d). Because "an additive baseline scored better" and "the
paper's claim is overturned" are different statements, we count three events with their own denominators.

| Event | Additive-Single | Additive-Regression |
|---|---|---|
| **E1** the additive baseline beat the original method | **7 / 17** | **10 / 17** |
| **E2** best among the comparators this study could reproduce and evaluate | **9 / 17** | **10 / 17** |
| — of which: every original comparator was re-run | **4 / 17** | **4 / 17** |
| **E3 (strict)** the original superiority claim is no longer supported | **0 / 16** | **1 / 16** |
| **E3 (broad)** rank reversal within the auditable evaluation units | 6 / 16 | 9 / 16 |

Verdicts under the pre-specified criteria were: reversed 7 / no clear difference 2 / depends on the metric
3 / undecidable 5 for Additive-Single, and reversed 10 / no clear difference 1 / depends on the metric 1 /
undecidable 5 for Additive-Regression. *Superiority maintained* — the original method better overall — was
reached in no study for either baseline. A confidence interval containing zero is reported as "no clear
difference" and never as equivalence, since no equivalence margin was specified in advance.

**Where the original methods do win.** The paper-level verdict above is an aggregate, and reporting only
the aggregate would hide real wins. At the level of individual metrics within a study, the original method
is significantly better than an additive baseline in **2 of the 13 studies for which claim-level tables
could be built** (17 of 232 method × metric × scope rows). scLAMBDA is the clearest case: on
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

### 4. Limitations of evaluation metrics and ablation designs

We separate five phenomena that are easily conflated: M1 metrics measuring different aspects of
performance; M2 a metric not reflecting the performance the study claims; M3 implementation
problems in the evaluation function; M4 effects of undefined-value handling; M5 test information
entering training or model selection. M1 is not a defect, and we never use a change of rank alone as
evidence that a metric is inappropriate.

**M1 — ranks change with the metric, and that is expected** (Fig. 3d). Comparing ranks under each paper's
primary metric against ranks under other metrics and gene sets, 28,136 of 231,678 method pairs (12.1%)
reverse. This rate is computed over 16 of the 17 studies: TxPert could not be run, so no rank table exists
for it, and it is undecidable rather than zero. Restricting to the slice used for the per-study rates —
mean aggregation, subgroups pooled — the pooled rate is 5,497 of 48,567 pairs (11.3%), and the per-study
rate is above zero in all 16 studies for which it is defined. **Those 16 are not equivalent, and the
range has to be split accordingly: in 3 of them (GeneCompass, scLong, PertAdapt) the study's own method
could not be run, so the rank table contains only the additive baselines and the reference models, and
the rate measures how those reorder among themselves (2.2%–3.0%, pooled 2.7%). In the 13 packs that do
contain the study's own method the rate is 4.0%–29.2%, pooled 12.2% (5,374 of 44,025 pairs).** The claim
that metric choice reorders methods therefore rests on the 13, and the lower end of the range quoted for
all 16 comes from packs where no published method is being ranked. The metric that reverses
the most ranks has a clear interpretation: on effect-magnitude ratio, the **additive baselines
over-estimate effect size (1.08–1.37) while the original methods under-estimate it (0.81–0.99)**. The
additive baselines win on squared error; the original methods win on closeness to unit magnitude. Neither
metric is broken.

**M2 — some metrics do not reflect the claim, shown by pairing a synthetic diagnostic with a real
instance** (Fig. 3b). On a six-gene synthetic dataset with hand-checked expectations, raw Pearson
correlation gives 0.914 to a No-Change prediction and 0.582 to a prediction with every sign inverted. In
real data, **raw Pearson and raw R² fail to separate No-Change from the proposed method in all 13 studies
where they could be evaluated** (ratios 0.981–1.015), and in two (scFoundation, AIDO.Cell) No-Change scores
*better*. Raw Pearson is reported as a secondary metric in 7 of the 17 studies.

A second, sharper instance concerns degenerate evaluation genes: conditions in which every one of the
top-20 differential-expression genes has a true cell mean of exactly zero. Nine evaluation packs contain
such conditions, and in the 7 of those for which the study's own prediction exists, **No-Change achieves a
better MSE than the proposed method in 6** — by 11.3× for AIDO.Cell and 8.8× for scFoundation, and by
1.3–1.8× in the other four; only CPA is better than No-Change there. We exclude the two remaining packs
(GeneCompass, PertAdapt) from this count because neither study could be run, so neither has a prediction
of its own to compare; in those two packs No-Change beats the GEARS comparator by 34× and the additive
baselines respectively, which is a different statement. The original studies aggregated over these
conditions. The cause is the choice of DE list
(`rank_genes_groups_cov_all[:20]` vs `top_non_dropout_de_20`), not the gene space: on the same data and the
same conditions, swapping the list takes the count of degenerate conditions from 15 to 0 in a 19,264-gene
space and from 8 to 0 in a 5,045-gene space. Excluding these conditions changed no verdict in this audit.

Across all 8,624 combinations of study × subgroup × gene set × metric × aggregation statistic in which the
proposed method could be compared with No-Change, 2,267 (26.3%) met the pre-specified
non-discrimination criterion. The original studies' primary metrics — MSE or Pearson-delta on the top
differential-expression genes — do not meet it (ratios 0.11–0.66); on this criterion the primary metrics
discriminate where the secondary ones do not.

**M3 — differences in implementation and specification limit comparability.** Metrics sharing a name
differ in definition between studies; the aggregation order (mean of ratios vs ratio of means) is frequently
unrecorded, and it is not a detail: computing normalised MSE as a mean of ratios makes scFoundation (1.68)
and AIDO.Cell (1.82) *worse* than No-Change, while comparing mean MSEs on the same conditions makes them
better (0.193 vs 0.380 and 0.178 vs 0.380), because a few conditions with a very small No-Change MSE make
the ratio diverge. We do not decide which convention is correct; we report both.

The most striking case is that **GEARS's headline "normalised MSE" does not exist in the released
`cell-gears` package at all**: the numerator is in the inference module, but the normalisation is defined
only in the figure-generating notebook, so the released evaluation function alone does not reproduce the
published number.

**The same ambiguity caught us.** An earlier phase of this work
reported that it could not reproduce GEARS's normalised MSE from raw data and concluded that the
convention had never been recorded. Both statements were wrong: the convention was recorded, and the
published values reproduce to 0.33% (rounding) once the paper's own denominator — a constant, the
No-Perturb mean over all `combo_seen2` conditions — is used. The failure was in our recomputation, which
had both omitted that denominator from its candidate list and silently averaged two training-information
scopes. The verdict was unaffected. We record it because the same class of
ambiguity that an audit looks for in other work can occur in the audit itself; the superseded values and
the correction history are given in Supplementary Methods.

**M4 — undefined-value handling acts only on the baselines.** The GEARS-lineage metric code replaces a
non-computable Pearson correlation with zero before averaging (`if np.isnan(val): val = 0`). Scanning
the 31 located official implementations, 11 of 17 studies contain this substitution. Measuring who it
affects: in our 15 evaluation packs, a top-20 DE Pearson-delta is undefined **only for the reference models
(No-Change, No-Perturb, control) and for every one of their conditions** (107/107 for GEARS, 116/116 for
scGPT); it never occurs for a trained method. The substitution therefore pins the floor of the comparison
at "zero correlation", systematically and in one direction. GEARS's own Figure 2f normalises by the No-Perturb
model, so the model supplying the denominator is the sole target of the substitution.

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

**Ablations** (Fig. 3c). Across 11 pre-specified ablation items × 17 studies (187 cells), the single most
consistent gap concerns **the two components that are supposed to carry the ability to exceed an additive
model: removal of non-linearity has a reported result in 0 of the 16 applicable studies**, and removal
of the interaction term between perturbations in 2 of 10. Sixteen studies have a non-linear decoder and
none reports what its predictions look like when that decoder is made linear; CPA even ships runnable code
for the linear variant without publishing its result. **From the original results alone, it is therefore
not possible to tell whether the proposed architecture contributes to predicting non-additive effects.**
Where ablations were run, hyperparameters were re-tuned for the ablated model in only 1 of 14 studies,
which biases ablations towards showing that the removed component mattered.

**What the original studies called an additive baseline** (Fig. 3a). Counting is definition-dependent, so
we give both denominators: 6 of 17 studies placed an additive model among the comparators of their
benchmark, and 10 of 17 have something described as "additive" somewhere in the paper. Rather than
sorting the latter into "correct" and "wrong", we separate six situations, because they have different
consequences and only some are errors.

| What the baseline is | Studies | Consequence |
|---|---|---|
| Correctly defined as a sum of single-gene effects over the control | 3 (GEARS, Scouter, scGenePT) | Comparable to Additive-Single |
| Defined as the *average* of two single effects | 1 (CPA) | Systematically weaker than a sum |
| Additive in one space but not in expression space | 1 (GenePert) | A sum of *embeddings*, sub-additive in output space by a factor 1/√(2 + 2cos θ) |
| Additive in form but aggregating the observations differently | 1 (biolord) | Uses the observed mean of only one of two guide orientations, disagreeing with a true sum in all 64 observed–observed conditions |
| Additive in form but **extended** to unobserved perturbations by imputation | 1 (TxPert) | A global mean Δ replaces single perturbations absent from training; this is an extension, not an error, and we quantify it below |
| Definition not determinable from paper, supplement or released code | 3 (scGPT "LR", scLong "ALM", SAMS-VAE "naive linear") | **Not classified as mis-specified.** We state that we could not determine the definition, not that it is wrong |

So three of the ten are definitely not a sum of single effects in expression space, one is an
extension whose effect we measure, and three we simply cannot classify. GEARS's "naive additive" is
correctly defined but appears only in an extended-data figure, scored on the 20 genes that **deviate most
from an additive prediction** — the gene set least favourable to an additive model — so its disadvantage
there cannot be read as a general one. scLong's "ALM" deserves particular care: its reported MSE on the
same 18 conditions (0.135) differs from our Additive-Single (0.069) by about a factor of two, which tells
us the two are not the same quantity but not which one the paper computed.

**Additional ablations run in this audit.** We ran the three ablations that were feasible on CPU, with the
hypotheses and decision rules written down before the numbers were seen. Two of the three produced results
that cut against the simplest reading of our own findings, and we report them as prominently as the
rest.

*GenePert: separating a naming mismatch from test-set selection.* Two features of GenePert's released
pipeline — a mismatch in condition naming, and the selection of λ and model family on the test fold —
were separated in a 2 × 2 factorial design. The leakage changed the published numbers by exactly zero (paired interval [0, 0] for
the headline method): the nested cross-validation selects ridge with α = 0.1 in every fold, every variant
and both embeddings, identical to what test-fold selection chose, and not marginally so (the runner-up is
0.034–0.054 behind). The entire difference between the original procedure and the fully corrected one is
attributable to the condition-naming mismatch (+0.320 × 10⁻² RMSE; unpaired interval [−0.090, +0.750]).
The selection on test is real, but the inference that GenePert's reported performance was inflated by it
does not follow for this paper — λ sat at the edge of the candidate grid, where the choice is stable across folds.
The leakage did bite elsewhere in the same table: for the Train-mean row selected on RMSE, test-fold
selection is *worse* than nested selection (7.009 → 6.927, interval [−0.118, −0.047]). GenePert's
`interaction=True` option cannot be run as published (the feature matrix is ragged, and the public
driver never forwards the flag); with the minimal fix, it makes Norman2019 results worse (RMSE 3.768 →
3.941). Re-comparing on the corrected conditions, Additive-Regression still beats GenePert (3.459 vs
3.768; ΔRMSE −0.310 [−0.570, −0.084]), though the gene-cluster bootstrap interval crosses zero as it did
before. GenePert's strict E3 verdict is unchanged.

**This is the whole of the strict E3 count, so its fragility should be stated plainly.** The single
strict E3 positive in this audit is this GenePert comparison, and it is positive under the primary
estimator (paired bootstrap over test conditions, [−0.579, −0.090]) but not under the pre-specified
sensitivity analysis for gene-sharing dependence (gene-cluster bootstrap, [−0.989, +0.041]). The
analysis plan designates the paired bootstrap as the estimator and the gene-cluster bootstrap as a
sensitivity analysis (Supplementary Methods S4.2), and we did not change that rule after seeing the
result — but a reader should take "1 of 16" as a count that would become 0 of 16 under the stricter
dependence assumption, not as a robust finding. The direction of the headline result is unaffected,
because it is the *smallness* of the strict E3 count, not its being one rather than zero, that carries
the argument.

*TxPert: how far its additive baseline departs from a sum.* TxPert's "Additive Baseline" substitutes a global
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

*biolord: the one ablation that supports the original design.* biolord conditions its decoder on Gene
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

### 5. Magnitude and predictability of non-additive effects

**Magnitude** (Fig. 4a). With ε_AB = μ_AB − μ_A − μ_B + μ_0, the median ‖ε‖₂/‖δ_A+δ_B‖₂ is 0.430 on
the log1p scale, and 0.39–0.44 on all four expression scales tested; the conclusion is not a scale
artefact. Non-additive effects are not small. Nor are they accounted for by cell-sampling error alone: after
subtracting the expected contribution of that error, the estimated ‖ε‖² remains positive in **131 of 131
combinations** (123 of 125 in a second preprocessing). This is a statement about a point estimate in every
combination, not a per-combination significance test, and the noise it corrects for is the sampling
error of a finite number of cells from one pooled screen. Technical and batch-to-batch variation cannot be
estimated here, because Norman2019 contains no independent biological replicates, so the correction is a
lower bound on the noise and the residual ‖ε‖² is correspondingly an upper bound.

Two cautions follow from the geometry. First, the additive and non-additive parts are not orthogonal:
cos(δ_A+δ_B, ε) has median −0.420 and is negative in 72.5% of combinations, so ε typically *cancels*
additive effects (saturation), and ‖ε‖²/‖δ_A+δ_B‖² must not be read as a fraction of unexplained variance.
Second, on the top-20 DE genes that the original studies actually score, the ratio falls to 0.259:
**these benchmarks are conducted on the gene set where additivity holds best.**

**Predictability** (Fig. 4b). Scoring each method's predicted ε against the measured ε with a skill score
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
   against its *own* predicted single effects, wherever stored predictions allow — now in **12 of the 17
   studies**; the remaining five either have no stored predictions or would require GPU re-inference of
   training-side singles, which we did not run.

   This distinction matters, and one study settles how much (Fig. 4c). scLAMBDA is the only method for which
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
   Additive-Regression still reaches an ε R² of 0.56 (simulation with structure = none, 10,000 training
   combinations) and of 0.415 on average, 0.583 at most across 21 runs of a separate synthetic control.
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
in the earlier phase were correspondingly too narrow. Giving each combination one vote, the share of
variants with a positive ε R² is 7.9% [4.5, 11.8]. Dropping the ten most influential combinations changes
nothing. Clustering on genes, all 14 variants again have an upper bound below zero (pooled across
variants, −1.259 [−1.415, −1.119]). The result is not driven by a few genes; if anything the reverse, since
removing the genes that contribute most of ε makes the scores *worse* (−4.42 after removing the top 360).
The negative values come from excessive variation on the many genes where ε ≈ 0: on the 347 genes that
enter a top-20 DE list the pooled score is −0.496, against −2.676 on the other 4,698.

**We searched for conditions where the audited methods do predict ε, and found some.** Thirteen of the 14
variants have a positive ε R² in at least one condition, 22 of the 113 combinations have at least one
variant positive, and these concentrate on combinations containing CEBPE or CEBPB (for CEBPE+ZC3HAV1,
8 of 10 variants are positive). At gene level, **76 of 5,045 genes — carrying 23.6% of the total ε energy —
have a positive pooled R²**, many of them consistently across 9–14 variants (LST1 +0.40, AIF1 +0.48,
MSN +0.45, LMO4 +0.39). **What we searched for and did not find is any original method variant whose score
clears zero under combination clustering, gene clustering or influential-combination removal: zero of 14.**

**Low-rank structure, and what it does and does not imply** (Fig. 4d). The non-additive effect matrix is
low-rank: after correcting for the sampling noise in ε, the effective rank falls to a participation ratio
of 5.24 and n90 of 18 (from 8.12 and 46 uncorrected — the uncorrected estimate was inflated by
sampling error), whereas sparse and unstructured surrogates have participation ratios of 124–128, about
24 times higher than the corrected value. (This is a descriptive comparison over five repetitions, not a
formal test of low-rankness.)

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
subspace reaches 0.4954, a difference of 0.1337. The two numbers are related by an identity we verified:
0.2230 (the exact share outside gene-additivity) × 0.5995 (the share of that component a rank-10 estimator
actually recovers) = 0.1337. **So 13% is not "the part of ε that is not gene-additive"; it is the ~60% of
that part which a rank-10 shrinkage estimator recovers, with 8.93% left unrecovered.** The percentages
reported in earlier phases that did not sum to 100% were ratios taken over different denominators, and we
state each denominator explicitly.

**But low-rank is not bilinear, and approximability is not predictability.** At rank 10 the in-sample
variance captured is 0.833 (noise-corrected; 0.689 observed) and the cross-fit score 0.629, while the
**out-of-sample skill on unobserved pairs is +0.00164 — about 1/500 of the in-sample figure.** Over all 120
rank × λ settings the maximum out-of-sample ε R² is +0.0025 across all genes (+0.0062 on top-20 DE), even
when rank and λ are chosen on test. For an unobserved pair, the row coefficients are simply not
determined by the observed matrix, however low its rank. **We did not extrapolate how many combinations
would be needed to recover the 22.30% component, and we did not build a tensor-regression or low-rank
prediction model**; both are recorded as separate research questions.

### 6. Measurement noise and achievable prediction accuracy

**Reliability** (Fig. 5a). Splitting cells within each condition in half 100 times, mean expression itself
reproduces almost perfectly (r > 0.997), but subtracting the control collapses this: main effects reach
r = 0.906 and total effects 0.937 over all 5,045 genes, while ε reaches only 0.544, with a relative L2
error of 1.09 — the difference between two independent estimates of ε exceeds ε itself. **On the top-20 DE
genes, however, ε reaches 0.858**, i.e. ε is poorly measured per gene across the whole transcriptome but
adequately measured where these benchmarks score. The same reliability as a function of cells per
condition (Fig. 5b) shows main effects passing 0.9 at a few hundred cells, while ε over all genes is
still at 0.57 at 200 cells per condition — the quantity every non-additive method is built to predict
is the least reliably measured one.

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
0.03 of headroom), while on MSE they are 10–42× above the floor. Correlation is insensitive to
magnitude error; these two statements are not in conflict.

**An explicit limitation.** Norman2019 is a single pooled screen with **no independent biological
replicates**. Batch- and construct-level variation was below the detection limit (≤ 0.006) but could not be
separated. Cell split-half is not a biological replicate, so **this ceiling reflects cell sampling error
only and is optimistic.**

### 7. Learning curves and the importance of perturbation coverage

**No curve saturates** (Fig. 6b). In Norman2019, error decreases monotonically up to the maximum 91
training combinations, with the *last* interval no smaller than the previous one (60→91 combinations:
−6.0% to −9.2% over all genes, −10.4% to −15.2% on top-20 DE). The same holds in Replogle2020 (K562
CRISPRi; 20→25 combinations, −4.3% to −13.1%) and Wessels2023 (THP-1 Cas13d; 80→118, −3% to −5%), across
three experiments, two cell lines (K562 and THP-1) and three perturbation modalities (CRISPRa, CRISPRi
and Cas13d). Every published benchmark in this cohort therefore compares methods on the rising part of the
curve. Replogle2020 and Wessels2023 are additional analyses, not
reproductions; Replogle2020 has a training pool of only 25 combinations, so its intervals are wide, and
top-20 DE values must not be compared between the three datasets because their DE definitions differ.

**What the improvement actually is.** This is easy to misread. In the interaction model, **no interaction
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
1,000–3,000 training combinations. The null level is the benchmark here too: with ε exactly zero,
Additive-Regression reaches an ε R² of 0.533 at 1,000 training combinations and 0.56 at 10,000, so any
positive value below that is uninformative. The other winning settings are ε absorbable into main
effects, ε absent, high noise, or ε confined to very few pairs.

---

## Discussion

### Why do current models not beat an additive baseline?

We evaluated seven candidate explanations; **they are not mutually exclusive, and more than one is
supported.**

| Explanation | Verdict | Principal evidence |
|---|---|---|
| Non-additive effects are small | **Weakly supported only** | Median ‖ε‖₂/‖δ_A+δ_B‖₂ = 0.430; smaller (0.259) on the scored gene set but not small |
| Measurement noise prevents estimation | **Partly supported** | ε split-half r = 0.544 over all genes but 0.858 on top-20 DE; noise explains only 2.4–9.5% of the additive residual |
| Too few combinations | **Partly supported** | No curve saturates in three experiments; but 5–8× coverage produced no pair-specific learning |
| The models' hypothesis space | **Consistent with the data, not isolated** | ε is low-rank but not bilinear; the only models beating the zero-ε baseline carry no interaction term |
| Evaluation metrics | **Supported** | Ranks change with the metric in all 16 studies for which rank tables exist; raw Pearson cannot separate No-Change from the proposed method in 13/13 |
| Baseline selection | **Supported** | An additive comparator in 6/17 (10/17 by a looser definition); of those 10, 3 are demonstrably not a sum in expression space and 3 could not be classified |
| Missing ablations | **Supported** | Non-linearity removal reported in 0/16; interaction-term removal in 2/10; ablation-side re-tuning in 1/14 |

The sharpest way to state the finding is this: **the part of ε that current methods do capture is the part
that requires no interaction model at all.** A uniform saturation of additive effects by about 20% — one
scalar — reproduces as much of ε as any of the audited architectures, and the audited architectures'
characteristic error is to predict ε with the right shape and roughly twice the right magnitude.

### What this does not show

- It does not show that additive models are always best. The additive baselines lose on effect-magnitude
  calibration, they are inapplicable to the majority of the test conditions these benchmarks emphasise, and
  in simulation they are beaten whenever ε is genuinely bilinear and enough combinations are available.
- It does not show that complex models have no future value. **No audited study was tested on the
  regime where interaction could be learned**, because no available dataset reaches it.
- It does not show that more data will necessarily improve performance. Curves do not saturate, but the
  improvement observed within the measured range comes from better main-effect estimates, not from learning
  interactions.
- For 5 of 17 studies it shows nothing at all, because the original benchmark could not be reproduced.

### Recommendations

Table 2 lists what a benchmark of combinatorial perturbation prediction should report. Items 1–14 each
answer a defect measured in this audit, named in the evidence column. Item 15 is a recommendation we could
not verify, and is marked as such, because a checklist whose items are not traceable to an observed
failure is a matter of taste. Two of these recommendations follow from results reported above that are
otherwise easy to pass over: a metric whose normalisation lives only in plotting code is not reproducible
from the released evaluation function (item 9), and an ablation is uninformative unless the reader can
tell whether the ablated component is on the prediction path for the conditions being scored (item 4).

**Table 2 | Recommended reporting for benchmarks of combinatorial perturbation prediction.**

| # | Report this | Why — the defect observed in this audit |
|---|---|---|
| 1 | **Additive-Single and Additive-Regression as comparators**, separately, neither chosen on the test set | An additive comparison appears in 6/17 studies (10/17 under a looser definition); an additive baseline reversed the overall verdict in 7/17 and 10/17 |
| 2 | **Additive baselines defined as a sum in expression space**, with the control term and the aggregation written out | Of the 10 studies with an "additive" baseline, 3 are demonstrably not a sum of single effects in expression space and 3 more could not be classified at all from the paper, supplement or released code |
| 3 | **No-Change and Train Mean**, to locate the floor of each metric | Raw Pearson cannot separate No-Change from the proposed method in 13/13 studies where it could be computed; in 2, No-Change scores better |
| 4 | **Which prediction path each subgroup actually uses** | All four biolord ablations are bit-identical on `combo_seen2`, because that subgroup never reaches the ablated decoder: the verdict is insensitive to the component being tested |
| 5 | **The training-information scope** (train, or train + validation) | Moving GEARS's singles into validation changes the Additive-Single applicable set from 90/90 to 64/90 on the same split label |
| 6 | **The evaluation set re-aggregated identically** for the proposed method and every comparator | Where a baseline covers fewer conditions, comparing it against a method scored on all conditions changes the ranking |
| 7 | **Main effects and non-additive effects scored separately** | ε is 0.430 of the main effects in norm but the two do not add in norm (median cos = −0.420), so a single aggregate score hides which part failed |
| 8 | **More than one metric**, with the aspect each one measures stated | Ranks reverse between metrics in all 16 studies for which rank tables could be built (12.1% of 231,678 method pairs); this reflects metrics measuring different things rather than a defect, and is legible only if more than one is reported |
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

| Design | Unifies conditions? | Re-runs the computation? | Adds missing baselines? | Tests each paper's own claim? | Unit |
|---|---|---|---|---|---|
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
perturbation benchmarks on their original metrics, but from the authors' published result tables rather
than by re-running the computation, and takes benchmark studies rather than method papers as its unit
[@wang2026reliable]. The other applies pre-registered replication categories to three transcriptomic foundation
models, but under unified conditions, on single perturbations only, and without additive baselines
[@shoeibi2026prereg]. Neither performs the audit done here, and both arrive at conclusions consistent with it.

The audit has costs that a unified benchmark does not: it requires one environment per study, it inherits
every ambiguity in the original evaluation design, and its verdicts have narrow and unequal scope — in this
cohort, the additive comparison covered the full scope of the original claim in only 3 of 17 studies. It
also has a property a unified benchmark cannot have: it tests the claims that were actually published, in
the conditions in which they were published. We suggest the two designs be used together, and that the
scope of every audit verdict be reported as explicitly as its value.

---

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
the singular spectrum before and after noise correction.

**Noise ceiling.** 100 within-condition cell split-halves with the control also split; downsampling to
fixed cell counts; Spearman–Brown extrapolation with assumptions stated. **No biological replicates exist
in this dataset**; the ceiling is optimistic.

**Learning curves and coverage.** Training combinations subsampled on a ladder with 20 repetitions per
size and a fixed test set, checked against five alternative test sets. An experiment specified in advance held
combination count fixed and varied only coverage shape. **No extrapolation beyond the measured range was
performed.**

**Compute.** One NVIDIA L40S (48 GB), GPU jobs serialised by a global lock; 65 jobs, 259.9 GPU hours in
total; all analyses from the metric audit onwards used CPU only.

**Use of generative AI and coding agents.** The research direction, cohort approval and all
compute-intensive and irreversible decisions were made by the human author. A large language model was used
to draft the plan and review intermediate outputs; a coding agent implemented environments, data handling,
reproductions, baselines, metrics, statistics, figures and reports under permanent rules requiring sourced
statements, explicit "unconfirmed" markers, no post-hoc changes to criteria set in advance, and active
search for conditions where the additive baselines lose. Each quantitative statement in this manuscript is
tied to a named output file in a claim-evidence table in the repository, and an automated test suite
re-checks the figures, the supplementary tables and the principal counts against those files. That
re-checking is itself automated; it is not an independent human recomputation, and we do not claim one.
The errors it has caught — including two of this study's own, retracted above and in Supplementary
Methods — are recorded with their superseded values. The author read and is responsible for all content.

**Data and code availability.** All analysis code, notebooks, the pre-specified analysis plan, per-study audit
reports and numerical outputs: `https://github.com/kokitsuyuzaki/rba-experiments`. Primary data:
GEO GSE133344 (Norman2019). Additional analyses: Replogle2020 (GEO GSM4367984) and Wessels2023.
