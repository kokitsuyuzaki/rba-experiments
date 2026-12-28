# A Retrospective Benchmark Audit of Combinatorial Genetic Perturbation Prediction

Koki Tsuyuzaki^1,2^ (ORCID: 0000-0003-3797-2148)

^1^ Data Science Core, Chiba University, 1-8-1 Inohana, Chuo, Chiba, Chiba 260-8670, Japan.

^2^ Omics AI Research Team, Advanced General Intelligence in Science Program (AGIS), TRIP Headquarters, RIKEN, 2-1 Hirosawa, Wako, Saitama 351-0198, Japan.

**Corresponding author:** Koki Tsuyuzaki (koki.tsuyuzaki@gmail.com)

---

## Abstract

**Background.** When two genes are perturbed at once, how does a cell's transcriptome change? One of the
simplest predictions is to add up the changes each gene produces on its own. Dozens of machine-learning
models now predict such responses, each introduced with its own benchmark; most
left the simple sum out. We asked how far their conclusions hold once it is put back in.

**Results.** We audited 17 studies, rebuilding each benchmark — its data, its
training/test split, its scored genes and accuracy measure — and adding two predictions from
single-gene effects alone: the two measured single-gene changes summed, and a sum of per-gene
effects re-estimated from the training conditions. Five could not be rebuilt, and count against the audit. Of the 17, the measured sum beat the study's own method in 7, the re-estimated
one in 10. The papers' specific superiority statements almost all stood (0 and 1 of 16):
they mostly concern test conditions whose single-gene changes were never measured, where no sum can be
formed. None of 14 method versions predicted the part of a combined response left
unexplained by the single responses better than assuming it away — although it is not small, a median
43% of the summed single effects.

**Conclusions.** Where a simple additive prediction could be formed, no audited method beat it. The
sentences these papers wrote survive; the rankings behind them do not. All 17 benchmarks also rest on
one experiment, whose noise and sparse pair coverage limit what it can show.

## Keywords

Benchmarking; Combinatorial genetic perturbation; Perturb-seq; Additive baseline; Gene interaction;
Single-cell transcriptomics; Reproducibility; Research on research

---

## Background

Pooled single-cell CRISPR screens read out a transcriptome-wide response for each of tens to hundreds of
genetic perturbations in a single experiment [@dixit_2016; @adamson_2016; @datlinger_2017]. Combinatorial
screens, in which two perturbations are delivered to the same cell, extend this to pairs of genes, and one
such screen — the Norman2019 CRISPRa screen in K562 cells, with 105 single-gene and 131 two-gene
perturbations [@norman_2019] — has become the reference dataset for a harder task: predicting the response
to a pair that was never measured.

Predicting it is only interesting if the answer is not already obvious. The obvious answer is that the two
genes act independently, so that the change produced by perturbing both is the sum of the changes each
produces alone. A model earns its place only by beating that sum. Many such models now exist — graph- and
knowledge-base-informed perturbation models, single-cell foundation models fine-tuned for perturbation
response, models conditioned on gene-description text, and latent-variable models of perturbation effects
— and each is introduced with a benchmark showing that it outperforms the relevant prior work. Most of
those benchmarks do not include the sum.

Whether this reported progress is real has already been questioned. The most direct precedent gathers
several of these models onto common data with a common split and a common score, and finds simple
baselines competitive [@ahlmanneltze_2025]. That answers the question "which method is most accurate under
these conditions?" It cannot answer a second question, which is the one a reader of any individual paper
has: was that paper's own conclusion, reached with the data, the competing methods and the accuracy
measure that paper chose, correct? Replacing those choices replaces the claim being tested. If a claim
then fails, the method may be weaker than reported or the conditions may simply be different ones, and
there is no way to tell which; if it holds, nothing has been learned about whether the original comparison
was sound.

We therefore left each paper's choices in place. For each of 17 studies we reproduced the benchmark as
published — the same data and preprocessing, the same division of conditions into training and test, the
same genes scored and the same accuracy measure — and changed one thing only: we added two predictions
built from single-gene effects, given no information the original method did not have. We then examined
the benchmarks themselves: what the accuracy measures can and cannot detect, how models were selected,
which components were ablated, how large the departure from additivity actually is, how much of it the
measurement noise could even permit a model to see, and how the amount and arrangement of training data
limit what is learnable. We take the design from a reanalysis of recommender-system benchmarks that kept
each paper's own evaluation procedure and added the baselines those papers had omitted
[@dacrema2019progress], and we call it a retrospective benchmark audit: its unit is a published benchmark
rather than a method, and it preserves the differences between papers instead of removing them. Related
designs — reproducibility and replication studies, benchmarking guidelines that already recommend simple
baselines [@weber2019guidelines], clinical-trial reanalyses that report what fraction of conclusions change
[@ebrahim2014reanalyses], and measurements of self-assessment bias [@buchka2021optimistic] — are set out in
the Discussion.

What we add is the application of this design to combinatorial perturbation prediction, across 17 studies,
under criteria written down in advance. This is not a study built to make additive predictions win:
conditions under which they lose were looked for deliberately, and are reported below whether or not they
were found.

---

## Results

### 1. Seventeen benchmarks, one experiment

A conventional benchmark study gathers methods into one common evaluation and reports a ranking. This
audit does the opposite: it keeps the evaluation each paper chose and adds to it only what was missing
(Fig. 1a). The two designs answer different questions, and the audit is not a substitute for a unified
benchmark.

Before any of its results can be read, one property of the cohort has to be stated. Every one of the 17
studies evaluates on the same experiment: the Norman2019 CRISPRa screen in K562 cells (Gene Expression
Omnibus accession GSE133344) [@norman_2019]. Across the whole cohort there is one cell line, one way of
perturbing genes, and not a single condition in which three or more genes are perturbed together
(Fig. 1c). Only 2.40% of the gene pairs that could be formed from the screen's 105 single-gene
perturbations were actually measured in it — 5.0% among the 73 genes that appear in some pair (Fig. 6a) —
so the task these models are set is to generalise from a very thin sample of the space they are asked to
predict.

Seventeen benchmarks on one experiment are not seventeen independent tests, and they are not even
seventeen independent designs. Grouping the studies by the version of the data they preprocess, the
family of code that generates their train/test split, and their primary accuracy measure leaves 10
distinct combinations; the single most common design — one particular preprocessing, split and
correlation measure on 20 differentially expressed genes — accounts for four studies on its own
(Supplementary Tables S1b, S1c). Twelve of the 17 generate their splits with code inherited from one
earlier study, and ten run that study's released evaluation code. The variation this audit preserves is
real, but it sits on a small number of shared pipelines. Every total reported below is therefore a count
of benchmark designs applied to one experiment, not a count of independent biological evidence.

Two further experiments (Replogle2020, K562 CRISPRi [@replogle_2020]; Wessels2023, THP-1 Cas13d
[@wessels_2023]) enter this work only as additional analyses, never as reproductions of a published
benchmark. One study, GenePert, claims Wessels2023 alongside Norman2019; our failure to reproduce it
there is reported below, but every verdict about additive predictions is scoped to Norman2019 alone.

No study was dropped. The five that could not be reproduced stay in the denominator of every total, with
the reason recorded (Fig. 1b). Some individual quantities can only be computed for a subset — a study's
squared error can be set against the measurement-noise floor only where both exist on the same conditions,
for instance — and wherever that happens we name the studies the number covers and do not report the
result as an audit-wide rate.

<!-- FIGURE 1 -->

### 2. What reproduced, and what did not

A single "reproduction rate" merges two different facts, so we report them separately: where the code we
ran came from (Fig. 2a), and whether the published conclusion held when we ran it (Fig. 2b).

On the first, 7 of the 17 studies ran on their official implementation unmodified (GEARS, AttentionPert,
scFoundation, Scouter, scLAMBDA, scGenePT, SAMS-VAE) and 3 more needed only minimal fixes to it (CPA,
scGPT, biolord). Two had to be reimplemented because no code was released (AIDO.Cell, GenePert). One ran
but did not return the published values (SC-MAMBA2). Four could not be run at all (GeneCompass, scLong,
PertAdapt, TxPert). On the second, the published conclusion held in 9 studies, held on one of the study's
two datasets in 1 (GenePert, which held on Norman2019 but was not reproduced on Wessels2023), held partly
in 2 (AttentionPert, biolord), and did not hold in 1 (SC-MAMBA2); 4 are undecidable, two because the study
could not be run (GeneCompass, TxPert) and two because we did not run it, on compute cost (scLong,
PertAdapt). Only 6 of the 17 are clean on both counts at once — official implementation and conclusion
held (GEARS, scFoundation, Scouter, scLAMBDA, scGenePT, SAMS-VAE) — and that intersection, rather than
either count alone, is what "reproduced" means here (Supplementary Tables S2a–S2c).

Five studies could therefore not be audited at all: non-public code, embeddings or knowledge graph
(GeneCompass, TxPert); a single configuration costing an estimated 97–860 GPU hours, which we did not
spend (scLong, PertAdapt); and values that did not reproduce, with 8 of 10 reported numbers falling
outside the range of three training seeds (SC-MAMBA2). In each case the obstacle is reproduction and not
the performance of any additive prediction, so for these five the audit reaches no conclusion — but they
remain in every denominator below.

Reproduction also took per-study effort that is itself worth reporting: each study needed its own pinned
software environment, and in several cases the normalisation behind a headline number was defined only in
a figure-drawing script rather than in the evaluation code the authors released (Results 4).

### 3. Adding the two additive predictions

The first prediction, which we call **Additive-Single**, takes the measured average response to each of
the two genes perturbed alone, adds the two together, and adds the result to the average unperturbed cell.
It has no free parameters and nothing to fit; by construction it asserts that the two genes do not
interact. The second, **Additive-Regression**, does not take the single-gene responses as given: it
estimates one effect per gene by ridge regression from every condition in the study's training data,
multi-gene conditions included, with no term for any interaction between genes. Because it re-estimates
the per-gene effects from combinations as well as singles, it can absorb into them whatever part of the
departure from additivity behaves like a per-gene effect, so it does not assert that genes never interact
— only that nothing pair-specific is needed. The two are kept apart throughout and judged as independent
competitors; we never report whichever happened to score better as "the additive model".

Two further predictions appear repeatedly below as reference points. **No-Change** predicts the
unperturbed average for every condition, that is, no effect at all; the same prediction is called
No-Perturb in one widely reused codebase, where it supplies the denominator of a normalised squared
error, and Ctrl in the released evaluation code. **Train Mean** predicts the average over the training
conditions. Where we quote a study's own table we keep that study's name, so all four names appear below
even though there are only two predictions.

**Where an additive prediction can be formed at all.** Additive-Single needs the unperturbed cells and
both of the two genes' single-gene responses to lie inside the study's training data. In the splits most
of these studies use, that restricts it to test combinations in which both constituent genes were also
perturbed singly during training — we call these *both-singles-observed* conditions. The subgroups these
benchmarks emphasise most, in which one or both of the single perturbations is deliberately withheld,
therefore lie outside what this prediction can be formed from using only the training data the original
method was given. That is a property of the split, not a claim that no additive model could ever reach an
unseen gene: a model with gene-level side information might, and one audited method's sum of gene
embeddings is an attempt at exactly that.

Additive-Regression is limited differently, by whether each gene's effect is identified by the training
design at all; a gene's effect can in principle be recovered from combinations containing it even if the
gene was never perturbed alone. In this cohort the two sets nonetheless coincide in 16 of 17 studies,
because splits that withhold a single perturbation usually withhold its combinations too. The one
exception is Scouter, where Additive-Regression additionally reaches 44 of 48 conditions with one single
observed and 4 of 6 with neither. Additive-Regression reverses more verdicts than Additive-Single not
because it applies more widely but because it is the more accurate of the two where both apply.

At least one test condition admitted an additive prediction in all 17 studies, and every test condition
did so in only 2 (CPA and SAMS-VAE); the applicable fraction of a study's own test set ranges from 12.1%
(scGPT, 14 of 116 conditions) to 100% (Fig. 2c, Supplementary Table S3). We do not average that fraction
across studies, since the denominator differs in each. Applicability is a property of the split alone; an
actual comparison additionally needs the study's own predictions, which exist for the 12 studies that
could be reproduced. Where a prediction could not be formed we imputed nothing — in particular not "no
effect" for an unobserved gene — and excluded the condition, re-aggregating the original method over
exactly the conditions that remained. Which conditions those are depends on whether the study's validation
set counts as training information: on the training split alone, Additive-Single can be formed for 64 of
90 both-singles-observed conditions across five splits, and on training plus validation for all 90, because
the split procedure moves some genes' single perturbations into validation. All results below are reported
at the level of where a prediction can actually be formed, not at the level of the split's own labels.

**Three events, counted separately** (Fig. 2d, Table 1, Supplementary Tables S4a–S4c). "An additive
prediction scored better" and "the paper's claim is overturned" are different statements, so we count
three events, each against its own denominator.

**Table 1 | The three events, each with its own denominator.**

| Event | Additive-Single | Additive-Regression |
|:--------------------------------------------------------|:----------------------|:----------------------|
| **E1** the additive prediction beat the original method | **7 / 17** | **10 / 17** |
| **E2** best among the comparators this study could reproduce and evaluate | **9 / 17** | **10 / 17** |
| — of which: every original comparator was re-run | **4 / 17** | **4 / 17** |
| **E3 (strict)** the original superiority claim is no longer supported | **0 / 16** | **1 / 16** |
| **E3 (broad)** rank reversal within the auditable evaluation units | 6 / 16 | 9 / 16 |

In every row the five studies that could not be reproduced are counted in the denominator and never in
the numerator: for those five no additive comparison exists, and a "no" means "not demonstrated" rather
than "the original method won". The E3 rows have denominator 16 rather than 17 because CPA makes no
superiority claim on Norman2019. Under the criteria fixed in advance, Additive-Single reversed the
verdict in 7 studies, left no clear difference in 2, gave a metric-dependent result in 3 and was
undecidable in 5; for Additive-Regression the counts were 10, 1, 1 and 5. *Superiority maintained* — the
original method better overall — was reached in no study for either prediction. An interval containing
zero is reported as "no clear difference" and never as equivalence, because no equivalence margin was
set in advance.

Each of these verdicts rests on between 9 and 131 applicable conditions per study (median 54 distinct
perturbation combinations; fewest for scFoundation and AIDO.Cell with 9, most for CPA with 131). Because
the same perturbed genes recur across conditions, we re-estimated every primary comparison with a paired
bootstrap over combinations and again with a bootstrap that resamples whole clusters of genes, which the
analysis plan designates as a sensitivity analysis for this dependence. That could be done for 12 of the
17 studies; SAMS-VAE, whose primary measure is one correlation over a flattened condition-by-gene matrix,
does not decompose by condition without new inference. The gene-cluster intervals are a median 1.8 times
wider than the primary ones (range 0.8–3.3 times, excluding one extreme case), and under them the interval
crosses zero for scFoundation, biolord (Additive-Regression only) and GenePert. Had that sensitivity
interval been used as the decision rule rather than as a sensitivity analysis (Supplementary Methods S4.2),
E1 would fall from 7 and 10 of 17 to at most 6 and 7 of 17, and strict E3 from 1 to 0 of 16. Every one of
those movements weakens the additive predictions rather than strengthening them. We did not change the
rule after seeing them, and the verdicts above are the ones the plan specifies (Supplementary Table S4d).

**Where the original methods do win.** A paper-level verdict is an aggregate, and reporting only the
aggregate would hide real wins. Taking individual accuracy measures within a study, the original method is
clearly better than an additive prediction in 2 of the 13 studies for which claim-level tables could be
built (17 of 232 method-by-measure-by-scope rows; Supplementary Table S4a). scLAMBDA is the clearest case:
on a distributional distance between predicted and observed expression it beats both additive predictions
on highly variable genes (13.26 against 16.84–16.89) and on differentially expressed genes, and also on
two components of a genetic-interaction error, with every interval excluding zero. Its verdict is
"depends on the measure" rather than "reversed", because it loses on correlation and wins on
distributional distance, and the two measure different things (Results 4). GenePert is the second case:
on root-mean-square error over double perturbations it beats Additive-Single (3.73 against 4.16, interval
[0.05, 0.79]), though not Additive-Regression. AttentionPert also receives a measure-dependent verdict
against Additive-Single, but there the dependence is between "reversed" and "no clear difference", not a
win. These are the conditions under which the additive predictions lose, and we looked for them
deliberately.

Three points of scope qualify Table 1. First, E2 reads "best among the comparators this study could
reproduce and evaluate", and only 4 of 17 studies had every comparator the paper listed re-run (CPA,
scFoundation, biolord, SAMS-VAE); having them all does not mean having many, since scFoundation and
biolord list one comparator each. Second, E3 broad is a rank reversal within the evaluation units we could
audit, never the paper's overall claim being overturned, and the whole gap between strict and broad —
0 against 6, and 1 against 9 — comes from coverage: the additive comparison reaches only part of the
evaluation on which the original claim rested. It covered the full scope of that claim in 3 of 17 studies
(Scouter, scLAMBDA, GenePert); in 8 the evaluation unit or the accuracy measure is narrower than the
claim; in 5 the study is undecidable; and 1 (CPA) claims no superiority. Third, two studies need separate
statements. GenePert is the only strict E3 yes, and that verdict covers only the Norman2019 conditions we
could evaluate; the paper also claims Wessels2023, which we could approach only through a reconstructed
dataset that may differ from the authors' and which we did not reproduce, so we do not say that GenePert's
overall claim is overturned. CPA sits outside the E3 denominator because it claims no superiority on
Norman2019 — it reports its own linear baseline as "on par" — and our result is that the position it
described as on-par becomes "CPA is worse" once the sum of single effects is included, the linear baseline
it used being the average rather than the sum of the two single effects.

Split by stratum, reversals were 5 of 11 (initial) and 2 of 6 (added) for Additive-Single, and 6 of 11 and
4 of 6 for Additive-Regression. This difference was not tested, and the two strata were selected by
different criteria.

<!-- FIGURE 2 -->

### 4. What the accuracy measures can and cannot detect

A benchmark's verdict depends on how accuracy is measured, and five distinct things can go wrong with
that, which are easily conflated: different measures capture different aspects of performance; a measure
may not reflect the performance a study claims; the code that computes it may be flawed; values the
measure cannot define may be handled in a way that favours some predictions; and information from the
test set may enter training or model selection. The first of these is not a defect, and we never treat a
change of rank on its own as evidence that a measure is inappropriate.

**Ranks change with the measure, and that is expected** (Fig. 3d, Supplementary Table S6). Comparing the
order of methods under each paper's primary measure against their order under other measures and gene
sets, 28,136 of 231,678 pairs of methods (12.1%) swap places. TxPert could not be run, so no such table
exists for it and the rate is undecidable rather than zero, leaving 16 studies. The per-study rate is
above zero in every one of those 16, but the 16 are not equivalent and the range has to be split
accordingly. For 3 of them the study's own method could not be run, so what reorders there is only the
additive predictions, the reference points and in one case a single comparator: 2.19–2.97%. Where the
study's own method is present the rate is 3.98–29.20% (pooled 12.21%, 5,374 of 44,025 pairs). The claim
that the choice of measure reorders a study's own method against its comparators therefore rests on those
13 studies, and the bottom of the range quoted for all 16 comes from studies whose own method is absent.
The measure that reorders the most has a clear interpretation: scored on how large the predicted
expression changes are, the additive predictions overshoot (1.08–1.37 times the observed magnitude) while
the original methods undershoot (0.81–0.99). The additive predictions win on squared error; the original
methods win on getting the magnitude right. Neither measure is broken.

**Some measures do not reflect the claim they are used for** (Fig. 3b). Correlation between predicted and
observed expression, taken over all genes without subtracting the unperturbed level, is one of them. On a
six-gene synthetic dataset with hand-checked expectations it gives 0.914 to the No-Change prediction,
which asserts that nothing happened, and 0.582 to a prediction with every sign inverted. In real data it
fails to separate No-Change from the proposed method in all 13 studies where it could be computed: the
ratio of the two scores runs from 0.981 to 1.016, and in two studies (scFoundation, AIDO.Cell) No-Change
scores better. Raw R² behaves the same way (0.961–1.046). Both statements apply to that particular way of
computing the score — over all genes, without subtracting the control. Across every combination of
measure, subgroup, gene set and aggregation the ratio runs from 0.50 to 1.06 (Supplementary Table S6b);
on the 20 most differentially expressed genes the same raw correlation ratio falls to 0.83–0.95. So what
fails to discriminate is this raw, all-gene form of the measure, not correlation in general. It is
reported as a secondary measure in 7 of the 17 studies.

A sharper instance concerns the genes a study chooses to score. In some test conditions every one of the
20 genes selected as most differentially expressed has a true average expression of exactly zero, so
there is nothing to predict. Nine evaluation sets contain such conditions, and in the 7 of those where
the study's own prediction exists, No-Change achieves a better squared error than the proposed method in
6 — by factors of 11.3 for AIDO.Cell and 8.8 for scFoundation, and 1.3–1.8 in four others; only CPA beats
No-Change there. (The two remaining sets belong to studies that could not be run, so they have no
prediction of their own to compare.) These conditions were averaged into the reported scores, and no
original report mentions them. The cause is which list of differentially expressed genes is used: one
such list ranks genes by differential expression across all cells, the other first removes genes whose
counts are almost all zero. On the same data and the same conditions, switching from the first to the
second takes the number of these empty conditions from 15 to 0 in a 19,264-gene space and from 8 to 0 in
a 5,045-gene space. Excluding them changed no verdict in this audit.

Across all 8,624 combinations of study, subgroup, gene set, measure and aggregation in which the proposed
method could be set against No-Change, 2,267 (26.3%) met the non-discrimination criterion set in advance;
restricting to the 6,700 combinations in which the ratio is interpretable at all gives 33.8%. The studies'
own primary measures do not meet it: where the primary measure appears in this table the ratio runs from
0.07 to 0.77, lowest on both-singles-observed conditions and highest on conditions with an unseen single
perturbation. On this criterion the primary measures discriminate where the secondary ones do not.

**Measures sharing a name are not the same measure.** Definitions differ between studies, and the order
of aggregation — averaging ratios of errors, or taking the ratio of average errors — is frequently
unrecorded. It is not a detail. Averaging the ratios makes scFoundation (1.68) and AIDO.Cell (1.82)
*worse* than No-Change; comparing average errors on the same conditions makes them better (0.193 against
0.380, and 0.178 against 0.380), because a few conditions with a very small No-Change error make the
ratio diverge. We do not decide which convention is correct, and report both. The clearest case is the
normalised squared error that one widely reused study reports as its headline number: the numerator is
computed in the released evaluation code, but the normalisation is defined only in the notebook that draws
the figures, so the released evaluation code alone does not reproduce the published value.

The same ambiguity caught us. An earlier phase of this work reported that it could not reproduce that
normalised error from raw data and concluded that the convention had never been recorded. Both statements
were wrong: the convention was recorded, and the published values reproduce to within 0.33%, which is
rounding, once the paper's own denominator is used — a single constant, the No-Perturb error averaged over
all both-singles-observed conditions. Our recomputation had omitted that denominator from its candidates
and had silently averaged two different definitions of training information. No verdict was affected. We
record it because the same class of ambiguity an audit looks for elsewhere can occur in the audit itself;
the superseded values are in Supplementary Methods.

**Undefined values are replaced in a way that touches only the reference predictions.** One widely
inherited piece of evaluation code replaces a correlation it cannot compute with zero before averaging,
and does so only for correlation measures, never for squared error. Of the 31 official implementations we
located, those belonging to 11 of the 17 studies contain it. Measuring whom it affects: in the 14
evaluation sets that score 20 differentially expressed genes, the correlation in question is undefined
*only* for the reference predictions — No-Change, No-Perturb and the control — and for every one of their
conditions (107 of 107 for GEARS, 116 of 116 for scGPT, at least 47 of 47 for Scouter). It never occurs
for a trained method.

How much this moved any published number cannot be determined in either direction, and we say so rather
than implying it is large. Because every affected condition is undefined, dropping them instead of
substituting leaves the reference prediction with no score at all rather than a worse one, so there is no
"without substitution" value to compare against. And the headline figure most often quoted from this
lineage is a ratio of squared errors, which the substitution does not touch: with and without it, GEARS
scores 0.220115, Additive-Single 0.078104, Additive-Regression 0.059194 and No-Perturb 1.050367. The
substitution does replace "undefined" with "zero correlation" for the reference predictions, in one
direction and for every affected condition, but we could not identify a published number that it moved.

**Test information entering model selection** is a property of the experimental design rather than of the
measure. It is confirmed in one study: GenePert has no validation set and chooses both its
regularisation strength and its model family on the test fold, separately for squared error and for
correlation. It is suspected but not confirmed in one more: SC-MAMBA2's distributed configuration
evaluates the test set every five epochs with no documented validation-based selection, but since
neither weights nor logs are public we cannot determine from outside whether the reported numbers came
from that path, and we do not assert that they did. We looked in the remaining 15 and did not find it,
with the caveat that two of those have partly non-public training code. We distinguish all of this from
the use of test data at evaluation time — selecting the genes to be scored from a differential-expression
list computed over all cells — which is the original design in most of these studies and applies
identically to every method, including ours. We record that as a fact and do not call it leakage.

**Ablations** (Fig. 3c, Supplementary Table S5). Eleven ablation items across 17 studies give 187 cells,
of which 39 do not apply to the architecture in question, leaving 148; 2 of those could not be determined.
The most consistent gap concerns exactly the two components that are supposed to carry the ability to
beat an additive prediction. Removal of the non-linearity has a reported result in 0 of the 16 studies it
applies to, and removal of the term that couples two perturbations in 2 of 10. Sixteen studies have a
non-linear decoder and none reports what its predictions look like with that decoder made linear; runnable
code for the linear variant sits in CPA's public repository, but no result from it is reported. No
reported number in any of these studies separates the contribution of the non-linear or interaction
component from the rest of the architecture. Where ablations were run, the hyperparameters were re-tuned
for the ablated model in only 1 of 14 studies, which biases an ablation towards showing that the removed
component mattered.

**What the original studies called an additive baseline** (Fig. 3a). Counting depends on the definition,
so we give both: 6 of 17 studies placed an additive model among the comparators of their benchmark, and
10 of 17 describe something as "additive" somewhere in the paper. Rather than sorting the latter into
right and wrong, we separate six situations, because they have different consequences and only some are
errors.

**Table 2 | What the original studies called an additive baseline.**

| What the baseline is | Studies | Consequence |
|:------------------------------|:----------------|:------------------------------------------------------|
| Correctly defined as a sum of single-gene effects over the control | 3 (GEARS, Scouter, scGenePT) | Comparable to Additive-Single |
| Defined as the *average* of two single effects | 1 (CPA) | Systematically weaker than a sum |
| Additive in one space but not in expression space | 1 (GenePert) | A sum of *embeddings*, sub-additive in output space |
| Additive in form but aggregating the observations differently | 1 (biolord) | Uses the observed mean of only one of two guide orientations, disagreeing with a true sum in all 64 observed–observed conditions |
| Additive in form but **extended** to unobserved perturbations by imputation | 1 (TxPert) | A global mean change replaces single perturbations absent from training; an extension, not an error, and quantified below |
| Definition not determinable from paper, supplement or released code | 3 (scGPT, scLong, SAMS-VAE) | Not classified as mis-specified: we state that we could not determine the definition, not that it is wrong |

So three of the ten are definitely not a sum of single effects in expression space, one is an extension
whose effect we measure, and three cannot be classified at all. GEARS's additive baseline is correctly
defined but appears only in an extended-data figure, scored on the 20 genes that deviate most from an
additive prediction — a reasonable choice for displaying non-additive behaviour, but not a gene set from
which a general disadvantage of an additive model can be read. scLong's deserves particular care: its
reported squared error on the same 18 conditions (0.135) differs from our Additive-Single (0.069) by
about a factor of two, which tells us the two are not the same quantity but not which one the paper
computed.

**Additional ablations run in this audit.** We ran the three ablations that were feasible on CPU, with
hypotheses and decision rules written down before the numbers were seen. Two of the three cut against the
simplest reading of our own findings, and we report them as prominently as the rest.

*GenePert: a naming mismatch, not the selection on test* (Supplementary Table S5c). Two features of
GenePert's released pipeline — a mismatch in how conditions are named, and the choice of regularisation
and model family on the test fold — were separated in a two-by-two design. The selection on test changed
the published numbers by exactly zero (paired interval [0, 0] for the headline method): nested
cross-validation picks ridge with a penalty of 0.1 in every fold, every variant and both embeddings,
identical to what test-fold selection chose, and not marginally so: the runner-up is 0.034–0.054 behind. The entire
difference between the original procedure and the fully corrected one is attributable to the naming
mismatch (+0.0032 in root-mean-square error; unpaired interval [−0.0009, +0.0075]; all such values here
are on the same scale as the 3.73 and 4.16 above). The selection on test is real, but the inference that
it inflated GenePert's reported performance does not follow for this paper, because the chosen value sat
at the edge of the candidate range, where the choice is stable across folds. The same selection did bite
elsewhere in the same table: for the Train Mean row selected on squared error, choosing on the test fold
gives a *worse* error than nested selection — 7.009 against 6.927, a difference of −0.082 (nested minus
test-fold; interval [−0.118, −0.047]; lower is better). GenePert's option for interaction terms cannot be
run as published, and with the minimal fix needed to run it the Norman2019 results get worse (3.768 to
3.941). Re-comparing on the corrected conditions, Additive-Regression still beats GenePert (3.459 against
3.768; difference −0.310 [−0.570, −0.084]), though the gene-cluster interval crosses zero as before.
GenePert's strict E3 verdict is unchanged.

This single comparison is the whole of the strict E3 count, so its fragility should be stated plainly: it
is positive under the primary estimator (paired bootstrap over test conditions, [−0.579, −0.090]) but not
under the gene-cluster bootstrap ([−0.989, +0.041]). "1 of 16" should be read as a count that would become
0 of 16 under that stricter assumption. What carries the argument is that the count is small, not that it
is one rather than zero.

*TxPert: how far its additive baseline departs from a sum* (Supplementary Table S5d). TxPert's additive
baseline substitutes a global mean change for single perturbations missing from training. It is purely
additive in only 11.4% of test conditions (64 of 561), and in two of the three panels of the paper's
combination figure not a single prediction is additive at all. Scoring only the conditions in which no
substitution occurs raises the baseline's correlation on both-singles-observed conditions from 0.8673 ±
0.0342 to 0.9176 ± 0.0139 (difference −0.0502, interval [−0.0938, −0.0067]). That comparison changes the
set of conditions as well as the imputation rule, and must not be read as the effect of the substitution:
the substituted conditions are the harder ones, so dropping them raises the score whatever is imputed. The
difference is also split-dependent (1 to 10 substituted conditions per split), and in one split 92% of
the gap comes from three conditions sharing a single gene. The comparison that does isolate the
imputation rule points the other way: setting the published substitution against imputing zero shows the
substitution *helps* the baseline rather than weakening it (+0.0431 [+0.0147, +0.0715] over all doubles;
sign undetermined on both-singles-observed conditions alone, +0.0211 [−0.0161, +0.0583]). The departure
from a pure sum is real, but it did not disadvantage the baseline. TxPert's verdict remains undecidable,
because none of its predictions could be recovered, and this ablation adds interpretation rather than a
verdict. We also note that where no substitution occurs, TxPert's additive baseline and our
Additive-Single return the same prediction (difference 3 × 10⁻⁸ over all 561 conditions), so even a
successful reproduction of TxPert would not produce the comparison its benchmark implies.

*biolord: the one ablation that supports the original design* (Supplementary Table S5b). biolord conditions
its decoder on Gene Ontology features. We removed those features; randomised them, keeping the exact
multiset of feature rows and destroying only which gene each row belongs to; and replaced the non-linear
decoder with a linear map — 11 runs of five splits each, with the unablated control reproducing the
earlier run exactly.

The features matter. Removing them degrades the normalised squared error by 12–81% in the three subgroups
whose predictions actually pass through the decoder (0.576 to 0.837 where neither single was observed,
0.723 to 0.860 for unseen single perturbations), with the paired condition-level interval excluding zero
in 6 of 6 runs; under the stricter split-level criterion the evidence is conclusive in 3 of 12 cells and
suggestive in the rest. Randomising the features is consistently worse than removing them (0.901 and
0.939), approaching the No-Change prediction: a wrong gene-to-annotation mapping is more harmful than
none. This is a result in the original study's favour, and we report it as such. Replacing the non-linear
decoder with a linear map produced no clear degradation (0.652, 0.751; for unseen single perturbations
the paired interval contains zero in 3 of 3 runs, and the change is within the variation between model
seeds) — we do not call that equivalence, since no margin was set in advance. It is the first actual
execution of the non-linearity ablation that 0 of the 16 applicable studies had performed.

Two things follow for the audit as a whole. biolord's verdict is strictly unchanged: on the conditions
where the additive comparison is made — both-singles-observed, 64 condition-splits — biolord's prediction
*is* the sum of the observed single means, so all four ablations give identical results (0.0964, against
Additive-Single 0.0906, Additive-Regression 0.0674, GEARS 0.2387). An ablation can therefore leave a
verdict untouched because the ablated component takes no part in the conditions being scored, rather than
because it does not matter. And in the 26 both-singles-observed conditions that *do* use the decoder, the
original biolord (0.485) is worse than GEARS (0.389), while removing the features *improves* the point
estimate (0.462).

<!-- FIGURE 3 -->

### 5. How large the departure from additivity is, and whether anything predicts it

Everything above compares whole predictions. This section isolates the quantity that a model has to get
right in order to beat an additive prediction at all. Write $\mu_{AB}$ for the average expression profile
of cells in which genes A and B were both perturbed, $\mu_A$ and $\mu_B$ for the averages when each was
perturbed alone, and $\mu_0$ for unperturbed cells; each is a vector with one entry per scored gene. The
change a single perturbation produces is $\delta_A = \mu_A - \mu_0$. If the two genes acted
independently, perturbing both would change expression by $\delta_A + \delta_B$. What is left over,

$$\varepsilon_{AB} \;=\; \mu_{AB} - \mu_A - \mu_B + \mu_0 ,$$

is the non-additive part — again one value per gene, positive where the pair does more than the two
singles together and negative where it does less. Additive-Single is exactly the prediction that
$\varepsilon_{AB}$ is zero. Below, $\lVert v \rVert_2$ is the length of a vector $v$ over the scored
genes, so $\lVert \varepsilon \rVert_2 / \lVert \delta_A + \delta_B \rVert_2$ compares the size of the
non-additive part with the size of the additive one.

**It is not small** (Fig. 4a). The median of that ratio is 0.430 on the logarithmic scale these studies
work in, and 0.39–0.44 on all four expression scales we tested, so the conclusion is not an artefact of
scale. Nor is it explained by the randomness of sampling a finite number of cells: after subtracting the
contribution that randomness is expected to make, the estimated $\lVert \varepsilon \rVert^2$ stays
positive in all 131 combinations (123 of 125 in a second preprocessing of the same data). That is a
statement about a point estimate in every combination, not a significance test for each one, and the
noise it corrects for is only the sampling of cells from one pooled screen, so the correction is a lower
bound on the noise and the remainder an upper bound on $\varepsilon$ (Results 6).

Two cautions follow from the geometry. The additive and non-additive parts are not at right angles:
$\cos(\delta_A + \delta_B, \varepsilon)$ has median $-0.420$ and is negative in 72.5% of combinations, so
$\varepsilon$ typically *cancels* part of the additive effect, as saturation would. Its squared ratio must
therefore not be read as a fraction of unexplained variance. And on the 20 differentially expressed genes
these studies actually score, the ratio falls to 0.259 against 0.430 over all 5,045 genes.

**Nothing audited predicts it** (Fig. 4b, Supplementary Tables S7a–S7b). We scored each method's implied
non-additive part against the measured one, using a skill score whose zero point is the prediction that it
is absent — that is, Additive-Single. All 14 audited method variants have a 95% confidence interval lying
entirely below zero: none predicts the non-additive component better than assuming there is none.
Additive-Regression is not the zero point of this score, since it re-estimates the per-gene effects and so
implies a non-zero non-additive part; it can and does score above zero. The 14 variants come from 7 of
the 17 studies; the other 10 either kept no recoverable predictions or were not run. The failure is
specific rather than diffuse: the predicted non-additive part has roughly the right shape but is 1.4 to
2.1 times too large (magnitude ratio 1.38–2.06, correlation with the measured part 0.29–0.53), and it is
the overshoot that destroys the squared error.

Three constraints on reading that result are essential, and we impose all three.

First, **the reference point is Additive-Single**, so a negative score means a model's prediction for the
pair is worse than the sum of the *observed* single effects. It does not by itself show that a model has
learned nothing about interaction, because part of its error may lie in its own single-gene predictions.
We therefore also scored each model against its own predicted singles wherever stored predictions allowed
— in 12 of the 17 studies, but on unequal condition sets, and the inequality falls exactly where it
matters. In 7 of those 12 (GEARS, AttentionPert, scGPT, Scouter, biolord, scGenePT, SC-MAMBA2) this second
score exists only for conditions in which neither single was observed (4–34 per study), and not for the
both-singles-observed conditions on which the primary verdicts of this audit rest, because only test-side
predictions were stored and recovering the training-side singles would need GPU re-inference that we did
not run. For scFoundation and AIDO.Cell the score rests on the 10 combinations whose own singles are in
the test set, and for GenePert on the 2–4 combinations per fold whose singles fall in the same fold. Only
scLAMBDA, which stored predictions for all 234 conditions, and SAMS-VAE, which stored all 236 perturbation
effects, cover the conditions the primary verdicts rest on; the remaining five studies stored no
predictions at all.

One study settles how much this matters (Fig. 4c, Supplementary Table S7c). scLAMBDA is the only method
for which all 234 conditions are stored, so both reference points can be computed on identical conditions.
Where the constituent singles are *not* in training the two diverge sharply ($-2.42$ against $-0.22$):
most of the negative score there comes from the model's own single-perturbation error rather than from its
handling of interaction. Where both singles are in training — the conditions the primary judgement rests
on — the two agree ($-0.166$ [$-0.318$, $-0.028$] against $-0.197$ [$-0.334$, $-0.068$]). The main result
is therefore not an artefact of the reference point. One verdict does soften: for scGPT the own-single
score with clustered uncertainty gives [$-0.839$, $+0.080$], no clear difference rather than a negative
score. biolord's own-single score is exactly zero, but structurally so — its combination prediction *is*
the sum of its own single predictions — and is not a measure of skill.

Second, **a positive correlation with the measured non-additive part is not evidence of skill.**
No-Change, which predicts nothing at all, attains a correlation of 0.329 with it, precisely because
$\varepsilon$ tends to oppose the additive effect; and on synthetic data in which the non-additive part is
exactly zero, Additive-Regression still reaches a positive R² against it. The improvement comes entirely
from using the double-perturbation data to shrink the sampling error in the single-perturbation averages.
Every positive value below is calibrated against such a null. Two distinct nulls are quoted in this paper
and must not be merged: in the simulation grid a single run with 10,000 training combinations gives 0.56
and one with 1,000 gives 0.533, whereas a separate synthetic control of 21 runs has mean 0.415 and maximum
0.583.

Third, **the only predictions that beat the zero baseline carry no interaction term at all.**
Additive-Regression ($+0.145$ [0.093, 0.193]) and a diagnostic model that simply shrinks the additive
prediction by a constant factor, $\mu_0 + \alpha(\delta_A + \delta_B)$ with $\alpha \approx 0.80$
($+0.143$ [0.103, 0.181]), are the only ones whose intervals exclude zero. The part of the non-additive
effect that is currently predictable is therefore "additive effects are uniformly about 20% too large",
not anything specific to a pair of genes.

**What the 14 counts, and what repeats inside it.** The 14 are method *variants*. Behind them are 7
distinct algorithms (GEARS and scGPT each appear twice, from different studies' environments), 7 of the
17 studies, one experiment, a single preprocessing of it, 113 unique perturbation combinations (86.3% of
Norman2019's 131), 69 genes, 23 splits, 70 runs and 968 method-by-condition rows — which are not 968
independent samples, since each combination contributes 8.6 rows on average. We therefore repeated the
analysis with uncertainty clustered on the unit that actually repeats. Clustering on combinations, all 14
variants still have an upper bound below zero, but the intervals widen by up to 2.2 times, so those
reported in an earlier phase of this work were correspondingly too narrow. The widening is confined to the
variants that have repeats to cluster: in 6 of the 14 there is one split, one run and 14 conditions, so
each condition is its own cluster and the clustered interval is numerically identical to the unclustered
one (Supplementary Table S7b). Giving each combination one vote, the share of variants with a positive
score is 7.9% [4.5, 11.8], and dropping the ten most influential combinations changes nothing. Clustering
on genes instead, all 14 again have an upper bound below zero (pooled, $-1.259$ [$-1.415$, $-1.119$]). The
result is not driven by a few genes; if anything the reverse, since removing the genes carrying most of
the non-additive effect makes the scores *worse* ($-4.42$ after removing the top 360). The negative values
come from excessive variation on the many genes where that effect is near zero: on the 347 genes entering
some top-20 list the pooled score is $-0.496$, against $-2.676$ on the other 4,698.

**We searched for conditions in which the audited methods do predict it, and one of the two counts from
that search does not clear its own null.** Thirteen of the 14 variants have a positive score in at least
one condition, and 23 of the 113 combinations have at least one variant positive. Under a null in which
each variant's predicted non-additive part is scored against the observed part of a *different* condition
(200 draws), the expected counts are 5.68 ± 1.44 variants and 27.59 ± 3.32 combinations. The variant count
clears the null — 13 exceeds all 200 draws, the largest of which is 11 — while the combination count does
not: 187 of the 200 draws give 23 or more, so 23 of 113 is if anything below chance. The *concentration*
of the positives does exceed the null (5.22 positive method-by-condition rows per positive combination
against 1.41 ± 0.13), and they cluster on combinations containing CEBPE or CEBPB; for CEBPE with ZC3HAV1,
8 of 10 variants are positive. The gene-level result clears the null by the widest margin: 76 of 5,045
genes, carrying 23.6% of the total non-additive signal, have a positive pooled R², against none at all in
any of the 200 null draws (Supplementary Table S7d), many of them consistently across 9–14 variants
(LST1 $+0.40$, AIF1 $+0.48$, MSN $+0.45$, LMO4 $+0.39$). What we searched for and did not find is any
original method variant whose score clears zero under combination clustering, gene clustering or removal
of influential combinations: zero of 14.

**The non-additive effects have structure, and structure is not predictability** (Fig. 4d). Arrange the
measured non-additive effects as a matrix with one row per combination and one column per gene. That
matrix is low-rank: after correcting for sampling noise its effective rank falls to a participation ratio
of 5.24, with 18 components needed for 90% of the signal (from 8.12 and 46 uncorrected — the uncorrected
estimate was inflated by that noise), whereas sparse and unstructured surrogate matrices have
participation ratios of 124–128, about 24 times the corrected real value. (This is a descriptive
comparison, five repetitions per surrogate and twenty cell split-halves for the real matrix, not a formal
test.)

Part of that structure is reproducible from per-gene contributions and part is not, and the two can be
separated exactly. Let the matrix have 131 rows, one per combination, and let a second matrix record
which of the 73 perturbed genes each combination contains. Combinations that are sums of per-gene
contributions span a 71-dimensional subspace of the 131-dimensional space of combinations — note that
this is a subspace of *combinations*, not of expression profiles. Projecting onto it,
77.70% ± 0.15 of the noise-corrected non-additive signal lies inside and 22.30% ± 0.15 outside
(76.62% and 23.38% uncorrected; an isotropic null would put 54.20% = 71/131 inside). The two shares sum
to 100% by construction. The part lying outside is itself low-rank (participation ratio 4.63), so what is
not reproducible from per-gene contributions is real and structured rather than noise.

A figure of about 13% is widely quoted for this. It is a different quantity and must not be substituted
for the 22.30%: it is a cross-validated difference between two shrinkage estimators. A rank-10 truncation
of the matrix reaches an R² of 0.6291 against the measured non-additive effects, while projecting that
same truncation onto the per-gene subspace reaches 0.4954, a difference of 0.1337. The two are related by
an identity we verified non-circularly, each component's recovery being estimated inside its own subspace
with its own denominator (0.638 ± 0.037 for the per-gene part, 0.600 ± 0.046 for its complement, ± over
20 cell split-halves × 2 fit/evaluate directions): $0.2230 \times 0.5995 = 0.1337$ reproduces the score
difference and $0.7770 \times 0.6376 = 0.4954$ the cross-fitted score of the projected truncation, each to
within $4 \times 10^{-5}$. So 13% is not the part of the non-additive effect that per-gene contributions
cannot reproduce; it is the roughly 60% of that part which a rank-10 shrinkage estimator recovers, with
8.93% left unrecovered. Percentages reported in earlier phases that did not sum to 100% were ratios over
different denominators, and we now state each denominator.

Being low-rank, however, is not the same as being bilinear, and being approximable is not being
predictable (Supplementary Table S8). At rank 10 the in-sample variance captured is 0.833
(noise-corrected; 0.689 observed) and the cross-fitted score 0.629, while the out-of-sample skill on
*unobserved* pairs is $+0.00164$, about one five-hundredth of the in-sample figure. Over all 120
combinations of rank and regularisation the best out-of-sample score is $+0.0025$ across all genes
($+0.0062$ on the top-20 list), even when rank and regularisation are chosen on the test set. For a pair
that was never observed, that row of the matrix is simply not determined by the rows that were, however
low the rank. We did not extrapolate how many combinations would be needed to recover the 22.30%
component, and we did not build a tensor-regression or low-rank prediction model; both are recorded as
separate questions.

<!-- FIGURE 4 -->

### 6. How much of the remaining error measurement noise can explain

A prediction cannot be more accurate than the data it is scored against. We therefore asked how reliably
each quantity in the previous section is measured at all, by splitting the cells of each condition into
two random halves 100 times and comparing the two halves' estimates (Fig. 5a, Supplementary Figure 8).

Average expression itself is measured almost perfectly (correlation above 0.997 between halves), but
subtracting the unperturbed average collapses this, because the difference of two noisy numbers is
noisier than either. Single-gene changes reach 0.906 and the total change of a combination 0.937 over all
5,045 genes, while the non-additive part reaches only 0.544, with a relative error of 1.09 — the
difference between two independent estimates of it exceeds the quantity itself. On the 20 differentially
expressed genes these benchmarks score, however, the non-additive part reaches 0.858. So it is poorly
measured per gene across the transcriptome and adequately measured exactly where these benchmarks look.
As a function of how many cells each condition has (Fig. 5b), single-gene changes pass a reliability of
0.9 at a few hundred cells, while the non-additive part over all genes is still at 0.57 at 200 cells per
condition.

**Sampling noise does not account for the error that remains** (Fig. 5c, Supplementary Table S9). This
comparison needs a study's squared error recomputed on exactly the conditions the noise floor is defined
for, which was possible for 3 of the 17 studies (AttentionPert, scFoundation, AIDO.Cell); the ranges here
are the spread over those three and not an audit-wide rate. In them the additive predictions' residual
error sits 10 to 42 times above the estimated floor, and cell-sampling noise accounts for only 2.4–9.5%
of it. Those three studies' own methods sit further from the floor still (44.6–51.7 times), as do the
baselines they compare against (53 and 121 times). Excluding the conditions with nothing to predict
(Results 4) strengthens this: the noise-explained fraction falls to 2.4–7.5% and no condition remains
below the floor. Since an additive prediction's residual *is* the non-additive effect, the gap between it
and the floor is not explained by how many cells were sequenced. Two cautions attach. The floor is
estimated by splitting the cells of a single pooled screen, so it omits technical and batch variation
entirely and understates the true noise. And signal above a noise floor need not be predictable: whether
it can be predicted for conditions never observed is a separate question, which Results 5 answers
negatively for every method audited here.

Which accuracy measure is used changes this picture, and the difference has to be stated. On correlation
measures the additive predictions already reach 91–97% of the estimated ceiling — 96–97% on the top-20
differentially expressed genes, leaving about 0.03 of headroom, and 91–92% over all genes — while on
squared error they sit 10 to 42 times above the floor. That correlation range comes from the 2 studies in
which an additive prediction could be placed against the ceiling (AttentionPert, scGPT); SC-MAMBA2 appears
on the correlation axis of Fig. 5c with its own method only (0.63–0.74 of the ceiling) and contributes no
additive value. Correlation is insensitive to errors of magnitude, so the two statements are not in
conflict.

**Every reliability figure here is optimistic, and one limitation explains why.** Norman2019 is a single
pooled screen with no independent biological replicates. We could not detect batch- or construct-level
variation above cell-sampling noise, which we report as a measured bound rather than as an absence:
splitting each condition's cells by sequencing batch instead of at random changes the median correlation
between halves by at most 0.011 (range $-0.011$ to $+0.003$ across quantity, gene set and partition size,
largest for the non-additive part and smallest for mean expression), and splitting by guide construct by
at most 0.002. On the relative-error statistic a batch component does become visible where sampling noise
is smallest: for the unperturbed average, with about 3,600 cells on each side, the batch split's relative
error is 1.97 times the cell-count-matched random split's. These are differences in a correlation and in
a ratio of vector lengths respectively, both estimated within one screen, so they cannot separate batch
from biological variation. A split-half of cells is not a biological replicate, and the ceiling reported
here therefore reflects cell-sampling noise alone.

<!-- FIGURE 5 -->

### 7. How much the amount and the arrangement of training data matter

**No learning curve has flattened** (Fig. 6b). In Norman2019, error falls monotonically up to the largest
training set the data allow, 91 combinations, and the final step of the ladder reduces it by no less than
the step before (from 60 to 91 combinations: 6.0–9.2% over all genes, 10.4–15.2% on the top-20
differentially expressed genes). The same holds in Replogle2020 (K562 CRISPRi; 20 to 25 combinations,
4.3–13.1%) and Wessels2023 (THP-1 Cas13d; 80 to 118, 3–5%) — three experiments, two cell lines and three
ways of perturbing genes. No study in this cohort trains on more combinations than the largest size on
this ladder, so every published comparison in the cohort is made on the rising part of the curve.
Replogle2020 and Wessels2023 are additional analyses rather than reproductions; Replogle2020 has a
training pool of only 25 combinations, so its intervals are wide; and the top-20 values must not be
compared between the three datasets, whose lists of differentially expressed genes are defined
differently.

**What the extra data actually buys is not interaction.** In the regression model with interaction terms,
no interaction term of an observed training pair ever enters a prediction for a test pair, because the
test pair's own term is absent from the design. The improvement comes instead from re-estimating the
per-gene effects using the double-perturbation data, which the direction of the change in the predictions
confirms (cosine 0.90–0.94 with a per-gene average non-additive effect, in two datasets independently).
Two contributions to that improvement cannot be separated here and are recorded as unresolved: shrinking
the sampling error in the single-perturbation estimates, and absorbing the per-gene part of the
non-additive effect into re-parameterised per-gene effects.

**The arrangement of the training pairs matters, not only how many there are** (Fig. 6d). Holding the
number of training combinations fixed and varying only which pairs they are moves squared error by 7–17%
— comparable to multiplying the number of combinations by 1.5 — with a consistent sign in all 32
comparisons and statistical significance in 24. Coverage concentrated on a few hub genes is the worst
arrangement at every one of the four sizes tested; broad-and-thin coverage and random coverage are close
to each other, random being marginally better at the two smallest sizes, so we claim the ordering only
against hub concentration and not between the other two. What matters is whether a test condition's
perturbed genes appear in *any* training pair, not how many pairs each gene has. None of the 17 studies
reports that quantity, although it strongly affects how hard their benchmark is. One limitation
constrains the result: hub concentration and test-gene coverage move in opposite directions and cannot be
separated within Norman2019's pool of 91 combinations (their correlation is $-0.75$ to $-0.90$), so only
the sign of the coefficients is trustworthy, not the magnitude.

**More data alone is not the answer either** (Fig. 6c). The hypothesis set down in advance, that
concentrating coverage would make a low-rank interaction model learnable, was not supported: the score on
the non-additive part reached at most $+0.0007$ against a threshold of $+0.05$ fixed beforehand.
Increasing coverage five- to eightfold produced no learning of anything pair-specific. In simulation,
complex models beat additive ones in 24 of 111 settings, and only one of those corresponds to learning
interaction as such: a genuinely bilinear low-rank non-additive effect together with 1,000–3,000 training
combinations. That range is where this simulation's non-additive models begin to win; it is an
order-of-magnitude guide to a necessary condition under the simulated generative process, not a
prediction of how many combinations a real experiment would need. The null level governs here too: with
the non-additive effect set to exactly zero, Additive-Regression still reaches a score of 0.533 at 1,000
training combinations and 0.56 at 10,000, so any positive value below that is uninformative. The other
winning settings are ones in which the non-additive effect is absorbable into per-gene effects, absent
altogether, swamped by noise, or confined to very few pairs.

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

The second finding concerns the quantity these models exist to predict. The departure from additivity is
not small — a median 43% of the summed single-gene effects over all genes — yet none of the 14 audited
method variants predicts it better than the prediction that it is zero, and the one manipulation that
does improve on that prediction, scaling the additive prediction down by a fixed 20%, contains no
interaction term at all. The models are not failing to capture a subtle interaction; on this data they
are not capturing interaction in any measurable sense.

### Why current models do not beat an additive prediction

Seven explanations are available, they are not mutually exclusive, and more than one is supported by what
we measured (Table 3). Three of them we can set aside, at least as complete answers. That the departure
from additivity is *too small to matter* is weakly supported at best: it is 43% of the summed single
effects over all genes and still 26% on the genes these benchmarks actually score. That *measurement
noise* makes it unestimable is partly true — it is far less reliably measured than single-gene effects —
but cell-sampling noise accounts for only 2.4–9.5% of the error an additive prediction leaves behind, in
the three studies that could be put on a common scale. That there are *too few combinations* is also only
partly true: no learning curve has flattened, yet increasing coverage five- to eightfold produced no
pair-specific learning, so scarcity alone does not explain the result. A fourth, that the *architectures
are mis-matched* to the structure of the effect, is consistent with our finding that the effect is
low-rank but not bilinear; we did not isolate it as a cause.

The remaining three are supported directly. The *choice of accuracy measure* determines the ranking: the
order of methods changes with it in all 16 studies for which the comparison could be made. The *choice of
baseline* determines the verdict: a correctly defined additive comparator appears in a minority of the
cohort. And *missing ablations* mean no reported number in any of these studies separates the component
responsible for non-additivity from the rest of the architecture, so the original reports cannot say
whether that component contributes anything.

**Table 3 | Seven candidate explanations. The verdict column is our overall judgement, not a
pre-specified decision rule; the pre-specified rules govern the evidence column only.**

| Explanation | Verdict | Principal evidence |
|:-------------------------|:----------------------|:-----------------------------------------------------|
| The departure from additivity is small | **Weakly supported only** | A median 43% of the summed single-gene effects; smaller (26%) on the scored genes, but not small |
| Measurement noise prevents estimation | **Partly supported** | Reliability between cell half-samples 0.544 over all genes but 0.858 on the scored genes; noise explains only 2.4–9.5% of the error an additive prediction leaves |
| Too few combinations | **Partly supported** | No curve has flattened in three experiments; but a five- to eightfold increase in coverage produced no pair-specific learning |
| The architectures are mis-matched | **Consistent with the data, not isolated** | The effect is low-rank but not bilinear; the only predictions beating the zero baseline carry no interaction term |
| The accuracy measure decides the ranking | **Supported** | The order of methods changes with the measure in all 16 studies where it could be compared; raw all-gene correlation cannot separate No-Change from the proposed method in 13 of 13 |
| The baseline decides the verdict | **Supported** | An additive comparator in 6 of 17 (10 of 17 under a looser definition); of those 10, 3 are demonstrably not a sum in expression space and 3 could not be classified |
| Missing ablations | **Supported** | Removal of the non-linearity reported in 0 of 16; of the interaction term in 2 of 10; re-tuning for the ablated model in 1 of 14 |

The sharpest statement of the finding is that the part of the departure from additivity which current
methods do capture is the part that needs no interaction model at all. One scalar — a uniform shrinkage
of additive effects by about 20% — reproduces more of it ($+0.143$) than any audited architecture, all 14
of which score below zero, and the architectures' characteristic error is to predict it with roughly the
right shape and about twice the right magnitude.

Four observations from the Results bear on this. They are interpretations rather than measurements, so we
state them here. These benchmarks score the 20 most differentially expressed genes, which of the two gene
sets we measured is the one where the departure from additivity is relatively *smaller* (26% against 43%)
— so they are scored where non-additivity matters least of the two. The quantity every non-additive
method is built to predict is also the least reliably measured one (0.544 between cell half-samples over
all genes, against 0.906 for single-gene effects). No study in this cohort trains on more combinations
than the largest size on our ladder, and no curve has flattened there, so every published comparison in
the cohort is made on the rising part of the curve. And because no reported number separates the
non-linear or interaction component from the rest of the architecture, the original results alone cannot
say whether that component contributes to predicting non-additive effects.

### Recommendations

Table 4 lists what a benchmark of combinatorial perturbation prediction should report. Items 1–14 each answer
a defect measured in this audit, named in the evidence column. Item 15 is a recommendation we could not
verify and is marked as such, because a checklist whose items are not traceable to an observed failure is
a matter of taste.

**Table 4 | Recommended reporting for benchmarks of combinatorial perturbation prediction (items 1–8 of 15).**

| # | Report this | Why — the defect observed in this audit |
|:-----|:----------------------------------------|:-------------------------------------------------------|
| 1 | **Additive-Single and Additive-Regression as comparators**, separately, neither chosen on the test set | An additive comparison appears in 6 of 17 studies (10 of 17 under a looser definition); an additive prediction reversed the overall verdict in 7 and 10 of 17 |
| 2 | **Additive baselines defined as a sum in expression space**, with the control term and the aggregation written out | Of the 10 studies with an "additive" baseline, 3 are demonstrably not a sum of single effects in expression space and 3 more could not be classified at all from the paper, supplement or released code |
| 3 | **No-Change and Train Mean**, to locate the floor of each measure | Raw all-gene correlation cannot separate No-Change from the proposed method in 13 of 13 studies where it could be computed; in 2, No-Change scores better |
| 4 | **Which prediction path each subgroup actually uses** | All four biolord ablations give identical results on both-singles-observed conditions, because that subgroup never reaches the ablated decoder: the verdict is insensitive to the component being tested |
| 5 | **What counts as training information** (training split, or training plus validation) | Moving some single perturbations into validation changes the conditions where Additive-Single can be formed from 90 of 90 to 64 of 90, under the same split label |
| 6 | **The evaluation set re-aggregated identically** for the proposed method and every comparator | Where a baseline covers fewer conditions, comparing it against a method scored on all conditions changes the ranking |
| 7 | **Single-gene effects and the departure from additivity scored separately** | The departure is 43% of the summed single-gene effects in size, but the two partly cancel (median cosine −0.420), so one aggregate score hides which part failed |
| 8 | **More than one accuracy measure**, with the aspect each one captures stated | The order of methods changes between measures in all 16 studies where it could be compared (12.1% of 231,678 method pairs); this reflects measures capturing different things rather than a defect, and is legible only if more than one is reported |

**Table 4 (continued) | Recommended reporting for benchmarks of combinatorial perturbation prediction (items 9–15 of 15).**

| # | Report this | Why — the defect observed in this audit |
|:-----|:----------------------------------------|:-------------------------------------------------------|
| 9 | **Which genes are scored, and how that list was built** | Switching from a list ranked by differential expression across all cells to one that first removes near-zero genes takes the conditions with nothing to predict — every scored gene having a true mean of exactly zero — from 15 to 0. A measure whose normalisation is defined only in figure-drawing code is likewise not reproducible from the released evaluation code |
| 10 | **An ablation of the component that generates non-additivity** | Removal of the non-linearity has a reported result in 0 of the 16 applicable studies; removal of the interaction term in 2 of 10 |
| 11 | **Hyperparameters re-tuned for each ablated model** | Done in 1 of 14 studies; reusing the full model's settings biases the ablation towards showing the removed component mattered |
| 12 | **Nested cross-validation or an independent validation set** for every model and hyperparameter choice | One study selects its reported model on the test set. Here the leakage changed the published numbers by exactly zero — but that could only be established by re-running it, not assumed |
| 13 | **Combination and gene coverage**, including the fraction of test conditions whose perturbed genes appear in some training pair | That fraction, not the raw number of training combinations, is what tracks performance; Norman2019 observes 2.40% of the pairs its genes could form |
| 14 | **A learning curve**, and **released data, code, configurations and trained weights** | No curve has flattened in any of three experiments, so a single training-set size cannot show whether a method is data-limited; and only 7 of 17 studies ran on their official implementation unmodified, while 4 could not be run at all |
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

We make no claim of novelty for the design or the name, and state the prior art. Preserving each paper's
conditions *and* adding the omitted baselines is exactly what Ferrari Dacrema et al. did for recommender
systems in 2019; "benchmark audit" is already in use in AI evaluation; and "retrospective benchmark" is
used in biomedicine to mean evaluation on historical data, which is a reason to define the term wherever
it appears. A phrase search of Europe PMC and arXiv returned no prior use of "retrospective benchmark
audit" as the name of a study design, but it did not cover Scopus, Web of Science or arXiv full text, so
that is a negative search result and not a demonstration of novelty.

Two recent works overlap and should be read alongside this one. One re-scores published perturbation
benchmarks on their original measures, using the authors' published per-perturbation results rather than
re-running the models, and takes benchmark studies rather than method papers as its unit
[@wang2026reliable]. The other applies pre-registered replication categories to three transcriptomic
foundation models, but under unified conditions, on single perturbations only, and without additive
baselines [@shoeibi2026prereg]. Neither performs the audit done here, and both reach conclusions
consistent with it.

What this design has that a unified benchmark cannot is that it tests the claims that were actually
published, in the conditions in which they were published. It also has costs a unified benchmark does
not, set out below. The two are best used together, and the scope of every audit verdict should be
reported as explicitly as its value.

### Limitations

**One experiment, and no independent replication.** All 17 studies evaluate on Norman2019, a single
K562 CRISPRa experiment. Seventeen is a count of benchmark designs, not of independent validations, and
those designs are themselves concentrated on a small number of shared preprocessing pipelines and splits
(Results 1). Errors in those shared pipelines, and peculiarities of this one cell
line, perturbation modality and guide library, propagate to every verdict here, and no triple-or-higher
perturbation appears anywhere in the cohort. Repeating this audit on a second combinatorial experiment
is the necessary next step, and nothing here anticipates its result.

**No biological replicates, so every reliability figure is optimistic.** The noise floor and the ceiling
in Results 6 come from random split-halves of cells within one experiment, which capture cell-sampling
variation alone. A split-half is not a substitute for an independent replicate, so the ceiling holds only
under the assumption that estimation error is uncorrelated across cells and shrinks in proportion to
their number. This is also why item 15 of Table 4 is marked as recommended but not verified here.

**Five of seventeen studies could not be audited**, because their benchmarks could not be reproduced.
Keeping them in every denominator with the reason recorded makes the rates reported here conservative
rather than selective, but for those five the audit shows nothing at all. The cohort was also assembled
in two strata by different criteria and is not a random sample of the literature.

**Where an additive prediction cannot be formed, no verdict is drawn.** Additive-Single needs both
constituent single perturbations in the training data, so it is mostly confined to both-singles-observed
conditions and not to the subgroups several of these benchmarks emphasise; the additive comparison
covered the full scope of the original claim in only 3 of 17 studies. Every restricted comparison here
names its denominator, and none should be read as an audit-wide rate.

**What the audit does not show.** It does not show that additive models are always best: they get the
magnitude of the response wrong, cannot be formed for most of the test conditions these benchmarks
emphasise, and lose in simulation whenever the departure from additivity is genuinely bilinear and enough
combinations are available. It does not show that complex models have no future value, since no audited
study was tested in the regime where interaction could be learned. And it does not show that more data
will necessarily help: no curve has flattened, but the improvement seen within the measured range comes
from better single-gene estimates, not from learning interactions.

**Estimation, and the costs of the design.** Intervals use the estimator pre-specified for each situation:
a t interval across splits where there are at least three, a paired bootstrap over conditions where there
are one or two. The gene-cluster bootstrap is reported throughout as a sensitivity analysis and never as
the primary estimator; the principal finding survives it, and where a verdict does not, we say so. The
search in Results 5 for conditions in which the audited methods do predict the non-additive part was
carried out after the fact and is labelled as such. The design itself costs one software environment per
study, inherits every ambiguity in the original evaluation rather than resolving it, and yields verdicts
of narrow and unequal scope.

**Generalisability.** Every quantity here is specific to combinatorial transcriptome prediction on this
dataset. We do not claim that the pattern — a reversible overall verdict alongside intact specific claims
— holds in other benchmarking literatures, only that the design that detects it is transferable.

---

## Conclusions

Across 17 published benchmarks reproduced in the conditions in which they were published, adding the
simple additive predictions those benchmarks had left out reverses the overall verdict in 7 and 10 of the
17 studies, while 0 and 1 of 16 specific published claims of superiority cease to be supported. The
headline ranking is the fragile part; what decides whether it survives is the scope it was drawn on —
which conditions, which accuracy measure, which competing methods. Wherever an additive prediction could
be formed at all, no audited method was more accurate than both of them, and none of 14 audited method
variants predicted the departure from additivity better than the prediction that there is none, even
though that departure is not small.

Two practical consequences follow. A benchmark of combinatorial perturbation prediction that omits an
additive comparison cannot establish that a model has learned anything about gene interaction, whatever
correlation it reports; Table 4 lists what would make such a claim checkable. And the gap this audit
found between overturned verdicts and surviving claims shows that re-benchmarking methods under common
conditions and auditing each paper's own benchmark answer different questions, the second being the one
that bears on what a paper actually claimed. We do not claim that additive predictions are good models of
combinatorial perturbation. They are the comparison these benchmarks should have contained, and on this
evidence they have not yet been surpassed.

---

## Methods

See Supplementary Methods for full detail; this section states what is necessary to interpret the results.

**Pre-specified analysis plan.** The cohort, additive-baseline definitions, applicability rules,
uncertainty estimators and verdict criteria were fixed in a versioned plan
before any baseline was computed, and were not changed after results were seen. The later analyses
(metrics, ablations, non-additive effects, noise, learning curves) were added to that plan — with their
decision thresholds — before the corresponding analyses were run, and are distinguished in the plan's
revision history from the criteria set at the outset. The plan was not deposited with an external
pre-registration service; we therefore describe it as pre-specified and documented before the
corresponding analyses, not as a pre-registration. Version history: v0.2 (verdict criteria), v0.4.1
(later analyses).

**Audit design.** For each study we (i) kept the evaluation conditions the paper chose, (ii) reproduced its
benchmark, (iii) added the additive predictions that were missing, under those same conditions, (iv)
examined the accuracy measures, the model selection and the ablations, and (v) asked how far the paper's
own claim is reproduced and still supported. Verdict criteria were fixed in advance (above) and the scope
of each verdict is reported with it.

**Study selection.** Studies predicting transcriptome-wide responses to perturbations of two or more genes
that report a quantitative multi-gene benchmark and make a comparative claim. The cohort was assembled in
two strata: an initial 11 studies [@cpa_lotfollahi_2023; @gears_roohani_2024; @attentionpert_bai_2024;
@scgpt_cui_2024; @scfoundation_hao_2024; @genecompass_yang_2024; @aidocell_ho_2024; @scouter_zhu_2026;
@sclong_bai_2026; @pertadapt_bai_2026; @txpert_wenkel_2025], and 6 added later under a criterion requiring
explicit evaluation of multi-gene perturbations [@sclambda_wang_2024; @biolord_piran_2024;
@genepert_chen_2024; @scgenept_istrate_2024; @scmamba2_zhao_2024; @samsvae_bereket_2023]. Because the two
strata were selected at different times by different criteria, they are reported separately wherever they
are compared, and the 17 are not treated as a random sample of the literature. No study was removed
(Supplementary Tables S1, S1b).

**Reproduction.** One pinned conda environment per study; splits regenerated with the original code,
version and seed, in per-study directories; deviations recorded per study. Reproduction status classified
on two orthogonal axes (implementation provenance; whether the conclusion reproduced), never merged into a
single rate.

**The two additive predictions.** Additive-Single: the control mean plus the sum of the single-gene
effects observed within the training data; no free parameters; it cannot be formed where either
constituent single perturbation, or the control, lies outside the training data, and nothing is imputed
in its place. Additive-Regression: one effect per gene, fitted by ridge regression with an unpenalised
intercept and no interaction terms, the regularisation strength chosen by 5-fold cross-validation inside
the training data only, with folds cut over multi-gene conditions and a fixed all-gene squared-error loss;
whether it can be formed for a given condition is decided by whether that condition's row is estimable
from the training design. Both are computed in the study's own expression space, evaluated by the study's
own evaluation code, and judged separately as independent methods.

**What the additive predictions may see.** Only the original training split (primary analysis) or training
plus validation (sensitivity analysis, reported separately). Test expression is never used for fitting,
preprocessing parameters, gene selection, normalisation or hyperparameter selection. Where the original
evaluation selects the genes to score using information derived from all cells, the identical processing is
applied to the additive predictions.

**Uncertainty.** Paired differences on identical conditions and genes; t intervals across splits where at
least three splits exist, paired bootstrap over conditions (10,000 resamples) otherwise, plus a gene-cluster
bootstrap as a sensitivity analysis for pairs sharing a gene. Seed-only repetition is reported as training
randomness, distinct from test-condition sampling. Primary comparisons designated before any verdict;
everything else flagged as uncorrected for multiplicity. Equivalence is never claimed; no equivalence
margin was pre-specified.

**The departure from additivity.** Defined as $\varepsilon_{AB} = \mu_{AB} - \mu_A - \mu_B + \mu_0$ on
pseudobulk condition means (Results 5), computed on four expression scales. Skill scores take
Additive-Single as their zero point, with nulls from No-Change, from a permutation that scores each
prediction against a different condition, and from synthetic data in which the departure is exactly zero.
Effective rank is estimated from the singular spectrum before and after noise correction. The
noise-corrected spectrum contains negative eigenvalues amounting to 3.2% of the sum of the positive ones;
these are clipped to zero before the participation ratio, the 90% component count and the
cumulative-variance curve are computed, which is why that curve reaches 0.968 rather than 1 at full rank.
The ± on the 77.70% / 22.30% split is the standard deviation over 20 cell split-half repetitions, that is,
cell-sampling variability alone and not uncertainty about the projection itself.

**Noise ceiling.** Cells within each condition were split into two random halves 100 times, the control
condition included, and also downsampled to fixed cell counts. The ceiling is an upper bound on the
correlation an exact prediction could attain given the noise in the measurement it is scored against, not
a correlation between half-samples. For a condition $c$ and a set of scored genes $S$, let
$\sigma^2_{c,g}$ be the sampling variance of the full-cell mean of gene $g$ in that condition, estimated
as a quarter of the mean squared difference between the two half-sample estimates over the 100
repetitions, and let $d_c = \mu_c - \mu_0$ be the condition mean after subtracting the control. Writing
$V_c$ for the variance of $d_c$ across the scored genes and $N_c$ for the average of
$\sigma^2_{c,g} + \sigma^2_{\mathrm{ctrl},g}$ over the same genes, the ceiling is

$$\rho_{\max}(c,S) \;=\; \sqrt{\max\!\left(0,\; \frac{V_c - N_c}{V_c}\right)} .$$

In words, it is the fraction of the observed spread across genes that is not attributable to sampling
noise in the condition mean or in the control. Figure 5c reports this quantity and Figure 5a the raw
correlation between half-samples; a third estimator, the Spearman–Brown extrapolation, is tabulated
separately in Supplementary Table S9 and used in no figure. The squared-error floor in Figure 5c is the
average of $\sigma^2_{c,g}$ over the scored genes, in expression space, because the studies compare
predicted and observed absolute means rather than changes; the corresponding floor for changes,
$\sigma^2_c + \sigma^2_{\mathrm{ctrl}}$, is tabulated alongside it. Both rest on the assumption that
estimation error is uncorrelated across cells and shrinks in proportion to the number of cells. This
dataset contains no biological replicates, so the ceiling is optimistic.

**Learning curves and coverage.** Training combinations subsampled on a ladder with 20 repetitions per
size and a fixed test set, checked against five alternative test sets. An experiment specified in advance
held the number of combinations fixed and varied only which pairs they were. No extrapolation beyond the
measured range was performed.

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
response are in the repository. That review is not peer review and is not independent human
verification. The author read the full manuscript, approved the research direction, cohort selection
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

