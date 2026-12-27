# Supplementary Methods

*Retrospective benchmark audit of combinatorial genetic perturbation prediction*

All analysis code, the pre-specified analysis plan, per-paper audit reports and numerical outputs are in the
repository `kokitsuyuzaki/rba-experiments`. File paths below are repository-relative.
Pre-specified analysis plan: `docs/experiment_plan.md` (version v0.4.1; not deposited with an external pre-registration service — see S1). Permanent working rules: `CLAUDE.md`.

---

## S1. Study selection and audit cohort

### S1.1 Criteria

We audited published methods that (i) predict transcriptome-wide responses to **multi-gene** (≥ 2 gene)
perturbations, (ii) report a **quantitative** benchmark on at least one multi-gene perturbation dataset, and
(iii) make a comparative claim about their own method in that benchmark. Screening history and the
candidate pool are recorded in `docs/candidate_screening.md` and `docs/literature_audit.md`.

### S1.2 Cohort

The cohort has two strata that were defined at different times and **with different selection criteria**;
we therefore report them separately and do not pool them into a single "random sample of the literature".

- **Initial stratum (11 studies, papers 01–11)**: CPA, GEARS, AttentionPert, scGPT, scFoundation,
  GeneCompass, AIDO.Cell, Scouter, scLong, PertAdapt, TxPert.
- **Added stratum (6 studies, papers 12–17, added 2026-12-10)**: scLAMBDA, biolord, GenePert, scGenePT,
  SC-MAMBA2, SAMS-VAE. These were selected specifically as studies that evaluate multi-gene perturbations.

Full bibliographic records, target figures/tables, datasets, splits, primary metrics, original baselines
and code/data availability for all 17 studies are in `docs/audit_registry.tsv` (33 columns per study) and
in the per-study literature reviews `docs/literature/NN_*.md` and `docs/literature/candidates/C0x_*.md`.

**No study was removed from the cohort.** Studies that could not be run are retained in every denominator
with the reason recorded (S8).

**Version audited.** Each study was audited in the version current when the cohort was fixed, and that
version is the one cited in the text. One study has since appeared in a peer-reviewed journal: TxPert
was published in Nature Biotechnology on 2026-05-01 [@txpert_wenkel_2026], with a different title and
author order from the preprint we audited [@txpert_wenkel_2025]. **We have not compared the published
version's claims against the preprint's, so we do not transfer any verdict in this audit to it.** Both
records are in the bibliography, each noting the other.

---

## S2. Reproduction of the original benchmarks

### S2.1 Environment per study

Each study was reproduced in its **own conda environment** (`envs/<NN>_<Method>.yml`, locked to
`envs/<NN>_<Method>.lock.yml`), pinned to the original dependency versions where possible. Dependencies of
different studies were never merged into one environment. The GPU was a single NVIDIA L40S (48 GB,
compute capability 8.9); where a study pinned a CUDA version that cannot target 8.9, the minimal necessary
update was recorded as a deviation in `results/<NN>_<Method>/deviations.tsv` and the reproduction was **not**
classified as exact.

### S2.2 Data and splits

Shared raw data live in `/data/rba/raw/<source>/`; per-study preprocessed data and splits in
`/data/rba/processed/<NN>_<Method>/`. Download source URLs, checksums, sizes and dates are in
`results/<NN>_<Method>/provenance.tsv`.

**Perturbation counts in Norman2019.** The counts used throughout this paper — 105 single-gene and 131
two-gene perturbations, 73 genes appearing in a pair, 2.40% two-gene coverage (4.99% restricted to those 73
genes) — were recomputed for this audit from the authors' deposited identity file
(`GSE133344_filtered_cell_identities.csv.gz`), not taken from a preprocessed redistribution; the GEARS
version reproduces them exactly. They differ in presentation from the numbers in the original paper's text,
which reports 112 hit genes, 132 selected gene pairs and 287 perturbations. One of the 132 selected pairs is
absent from the deposited data (we could not determine why, and record it as unconfirmed), and the 287 count
is per construct rather than per gene set, since a single-gene perturbation is registered separately at each
guide position. We report the deposited-data counts because they are what every audited study's
preprocessing starts from.

Splits were regenerated with the original code, version and seed. **Per-study split directories were
mandatory** because different `cell-gears` versions write split files under identical names and silently
reuse an existing file. Split files record the data hash, code version, configuration and seed. For every
study we recorded how validation is used by the original method (early stopping / model selection /
merged into training), because this determines what information the additive baselines are allowed
(S3.1).

### S2.3 Classification of reproduction status — two axes, never merged

The categories specified in advance (`docs/experiment_plan.md` §6.2) were separated into two orthogonal axes,
because "the official code ran" and "the paper's conclusion reproduced" are different facts:

- **Axis A, provenance of the implementation**: reproduced with the official implementation /
  with minimal fixes to the official implementation / reimplemented where code was unavailable /
  re-evaluated from the authors' published predictions / compared against the authors' reported values only /
  ran but could not reproduce / could not run.
- **Axis B, whether the conclusion reproduced**: held / held on one dataset only / partly held /
  did not hold / undecidable (could not run) / undecidable (not run).

We do not report a single "reproduction rate". Where a combined statement is needed we give the
intersection explicitly, with both axis values named.

---

## S3. Additive baselines

Implemented once, as shared functions, in `scripts/rba_additive.py`; verified by `tests/test_additive.py`.
Per-study notebooks call these functions and **never modify them**.

### S3.1 Training-information scope

- **Primary analysis**: only conditions in the original **train** split, including the control.
- **Sensitivity analysis**: train + validation, reported separately, because original methods that select
  models on validation have had access to those expression values.
- **Test expression values are never used** for fitting, preprocessing parameters, means, variances, gene
  selection, normalisation factors or hyperparameter selection.
- Where the original evaluation code selects **evaluation genes** using information derived from all cells
  (e.g. a differential-expression list precomputed on the full dataset), the identical evaluation
  processing is applied to the additive baselines. This is evaluation-time use of test data, applied
  identically to all methods, and we do **not** call it leakage (S7).

### S3.2 Additive-Single

For a perturbation set P = {g₁, …, g_k} (k ≥ 2),

    ŷ(P) = ȳ_ctrl + Σ_{g∈P} ( ȳ_g − ȳ_ctrl )

where ȳ_g is the cell mean of single perturbation g and ȳ_ctrl the control mean, **both taken from the
training-information scope**. No free parameters.

**Applicability.** If any constituent single perturbation is absent from the training scope, the condition
is *not applicable* to Additive-Single. If no control is present in the training scope, the baseline is not
applicable at all (`no_control_in_training`). **The original split is never modified, and no arbitrary
value (e.g. zero effect for an unobserved gene) is imputed for inapplicable conditions.** Where we also
computed an imputed variant it is reported separately, under a different name, as a secondary analysis.

### S3.3 Additive-Regression

For every condition p in the training scope (control, single and multi), per output gene,

    ȳ_p = μ + Σ_{g∈p} β_g + ε_p ,     ŷ(P) = μ̂ + Σ_{g∈P} β̂_g

with **no interaction terms**. Estimation is ridge regression [@ridge_hoerl_1970] with an unpenalised intercept
(λ = 0 gives the minimum-norm least-squares solution); conditions are equally weighted (cell-count
weighting is a sensitivity analysis).

**λ selection** uses 5-fold cross-validation **inside the training scope only**. Folds are cut over
*multi-gene* conditions (control and singles are always on the fit side), matching the target task of
predicting unseen combinations. The loss is MSE over all output genes on held-out conditions — a fixed
loss, not the original metric, so that λ is not optimised per metric. Held-out conditions that are not
estimable from the fit side are excluded from the loss and the exclusion count recorded. With fewer than
two multi-gene conditions, CV is impossible and λ = 0 is used and recorded. **Test data are never used for
λ selection** (verified in Phase 1, Test 5).

**Applicability** is decided by *estimability*, not by whether each gene appears in training: the target
row x_P (intercept plus indicators) must lie in the row space of the training design matrix. Ridge with
λ > 0 returns a value for non-estimable combinations, but these are **not** counted as applicable;
applicability is judged on OLS estimability. Design-matrix rank and parameter count are recorded per study
and split.

### S3.4 Label orientation

By default perturbation labels are order-insensitive (A+B = B+A, `mode="set"`). Where the original method
distinguishes guide position or order, `mode="positional"` treats (gene, position) as distinct features.
In the GEARS version of Norman2019, 47 genes appear both as `A+ctrl` and `ctrl+A`; GEARS model input is
order-insensitive, so for fitting we pool both as single perturbations of the same gene, while evaluation
follows the original condition list, in which they are separate conditions. The shared function never
silently merges conditions that the selected mode distinguishes — this is enforced consistently across
fitting, prediction, applicability and leakage checks.

### S3.5 Representation space and output format

Predictions are produced in the expression space in which the original method is evaluated (e.g.
log1p-normalised values over 5,045 genes for the GEARS version of Norman2019). The shared functions change
no scaling or preprocessing. Where the original evaluation requires cell-level predictions, the predicted
shift is added to the *same* control cells that the original method is given; the conversion is documented
in the corresponding notebook.

### S3.6 Reference models (metric audit only; not part of the primary comparison)

**No-Change** returns the control mean. **Train Mean** returns the mean of all perturbed conditions in the
training scope. These are used to locate the floor and ceiling of each metric (S6), not as competing
methods.

### S3.7 Reporting rule for applicability

For every original evaluation unit (figure/table × subgroup × split/seed) we report: the number of test
conditions; the number applicable to each additive baseline; the applicable fraction; the accuracy on the
applicable subset **with the original method and the original comparators re-aggregated on exactly that
subset**; the values on all test conditions, stated separately; and the uncertainty of the difference (S4).
**A low applicable fraction is never a reason for exclusion**; only an applicable count of exactly zero is
reported as "additive comparison not possible". We never compare the original method's full-test reported
value against an additive value computed on a subset.

### S3.8 biolord

biolord's combination prediction is itself a sum of single effects in output space, i.e. structurally a
form of additive model. We nevertheless distinguish the **sum of model-estimated single effects**
(biolord) from the **sum of observed single effects** (Additive-Single) and did not assume they agree; the
original code uses observed means for singles present in train and decoder predictions otherwise. Whether
they agree was checked empirically.

---

## S4. Uncertainty

### S4.1 Hierarchy

For each original evaluation we recorded the nesting explicitly: split (different test condition sets),
seed (training randomness within a split), test condition (the evaluation unit within a split), and gene
sharing (dependence between pairs that share a perturbed gene; the same test pair can also appear in
several splits). **Confidence intervals that treat all observations as independent were not adopted
unconditionally.**

### S4.2 Estimators (chosen, and recorded in the notebook, *before* running the baseline audit)

1. **Paired differences** are the basis: Δ = M(A) − M(D) on the same split, same test condition set and
   same evaluation genes.
2. **≥ 3 splits**: the per-split aggregate difference Δ_s is the unit; a t interval across splits (seeds
   averaged within a split first). Test conditions recurring across splits are recorded.
3. **1–2 splits**: paired bootstrap [@bootstrap_efron_1979] over test conditions within a split (10,000 resamples), plus a
   **gene-cluster bootstrap** (resampling perturbed genes and admitting conditions whose constituent genes
   are all drawn, with multiplicity) as a sensitivity analysis for gene-sharing dependence.
4. **Seeds only**: reported as training-randomness variation, explicitly distinguished from test-condition
   sampling variation.
5. Where uncertainty cannot be adequately estimated (e.g. a handful of applicable conditions, no
   repetition), the constraint is stated and **no test-based conclusion is drawn**.

**What the gene-cluster bootstrap is and is not used for.** Rule 3 designates it a sensitivity analysis
for studies with one or two splits; it is not a decision rule, and no verdict in this paper was derived
from it. After the verdicts were fixed we nevertheless re-estimated every primary comparison under it,
including the studies with three or more splits for which rule 3 does not call for it, in order to report
how far the verdicts depend on the independence assumption (`results/phase7/verdict_robustness.tsv`,
Supplementary Table S4d). That re-estimation is post hoc relative to the plan and is reported as such.
Two properties of it must be read carefully. First, in the six studies whose reported estimator is
already a condition-level paired bootstrap (scGPT, scFoundation, AIDO.Cell, GenePert, scGenePT,
SC-MAMBA2), a *combination*-level bootstrap is the same estimand and differs only by Monte-Carlo error,
whereas in the six whose reported estimator is a t interval over splits it also changes the aggregation
unit — so a change there cannot be attributed to clustering alone. Second, condition-level clustering is
inert in the studies that contribute one observation per condition, because each condition is then its
own cluster; gene-level clustering is not inert in any of them, since conditions always share perturbed
genes.

### S4.3 Multiplicity

The metric and subgroup underlying the original claim were designated the **primary comparison** at the
top of each notebook, before any verdict. Everything else is secondary and flagged as not corrected for
multiplicity; Holm-corrected values [@holm_1979] are given alongside where relevant.

### S4.4 Equivalence is never claimed

A confidence interval containing zero is reported as "no clear difference" and **never as equivalence**.
No equivalence margin was specified in advance, so no two one-sided tests procedure [@tost_schuirmann_1987] was performed. Cell split-half differences are
technical sampling variation and were not used as a surrogate for a biological-replicate margin.

---

## S5. Claim audit

With M the metric oriented so that larger is better, A the original proposed method, B* the best original
comparator (at reproduced values) and D ∈ {Additive-Single, Additive-Regression} judged **separately**,
Δ_D = M(A) − M(D) is computed on D's applicable condition set.

Recorded per metric × subgroup × additive model: the rank of methods before and after adding the additive
baselines (point estimate; **rank reversal is recorded separately from significance**); the statistical
comparison (original significantly better / additive significantly better / no clear difference); the
absolute and relative difference with CI; the applicable fraction; and the values on all test conditions.

Verdicts: *superiority maintained* / *superiority reduced* / *no clear difference* / *reversed* /
*depends on the metric* / *undecidable (not reproducible)* / *undecidable (additive comparison impossible)* /
*undecidable (metric undefined for additive predictions)*. Verdicts are applied mechanically; interpretation
is recorded in a separate field. A win on a single metric is never taken to negate all of a paper's claims.

### S5.1 Three events, counted separately

Because "an additive baseline scored better" and "the paper's claim is overturned" are different
statements, three events are counted with their own denominators:

- **E1** — the additive baseline beat the original method (verdict = reversed). Denominator 17;
  undecidable studies stay in the denominator.
- **E2** — the additive baseline was best **among the comparator methods that this study could reproduce
  and evaluate**. Denominator 17. Per-study comparator inventories (how many of the original comparators
  were re-run by us, how many were taken from reported values, how many were unavailable) are in
  `results/phase6/e2_comparator_inventory.tsv`. **Where not all original comparators were re-run, E2 is not
  described as "best among all comparators".**
- **E3** — the original superiority claim is no longer supported. Denominator **16**: CPA (paper 01) makes
  no superiority claim on Norman2019 and is reported separately. E3 is given in two forms:
  - **strict**: the additive comparison covers the evaluation unit *and* metric on which the original claim
    was made, **and** the verdict is a reversal;
  - **broad**: the verdict is a reversal, irrespective of coverage. The broad form is described as
    *"rank reversal within the auditable evaluation units"* and **never** as the paper's overall claim
    being overturned.

---

## S6. Metric audit

### S6.0 Evaluation pack — the unit of every pack-level denominator

An **evaluation pack** is one study × one dataset × that study's own evaluation condition set (its split,
its subgroup definition and its control source). A pack may carry more than one evaluation gene list —
biolord and GeneCompass each carry two — and one study may contribute more than one pack: GenePert
contributes two, Norman2019 and Wessels2023. The cohort of 17 studies therefore yields **18 packs**, of
which **14 contain the study's own prediction** (GeneCompass, scLong, PertAdapt and TxPert do not). Which
packs enter which analysis depends on what that analysis needs, so the denominators differ and we give
both counts wherever they do: the rank-change analysis covers 17 packs from 16 studies (TxPert has no
rank table), the No-Change discrimination analysis 18 packs from 17 studies, the undefined-value and
degenerate-gene analyses the 14 packs that carry a top-20 DE gene list, and the degenerate-condition
evidence the 9 packs that contain such conditions. Pack-level and study-level counts are never pooled
into one rate. The full inventory is Supplementary Table S6c.

### S6.1 Inventory

Every metric used in the 17 studies was inventoried by family, evaluation unit, aggregation method,
stated rationale and gene set (`results/phase4/metric_audit/metric_inventory.tsv`, 104 rows). Metrics
sharing a name but differing in definition between studies were identified explicitly.

### S6.2 Synthetic diagnostics

A six-gene, integer-valued synthetic dataset with hand-checkable expectations
(ctrl = [10, 8, 6, 4, 2, 0], δA = [2, 0, −2, 0, 1, 0], δB = [0, 2, 0, −2, 0, 1], δC = [1, 1, 1, 1, 0, 0],
εAB = [1, −1, 0, 0, 0, 0], εBC = [0, 0, 2, 0, 0, 0]; train = {ctrl, A, B, C, A+C}, test = {A+B, B+C}) was
used to establish, by construction, which prediction errors each metric cannot detect. All 21 hand-checked
values matched (`synthetic_handchecks.tsv`).

### S6.3 Official evaluation functions

Official metric implementations were located for each study (`official_metric_impls.tsv`, 31 files) and
our independent implementations (`scripts/rba_metrics.py`) were cross-checked against them on identical
inputs. 42 comparisons across 11 studies agreed to < 1e-5 absolute difference.

> One cross-check initially appeared to fail: the scGPT verification subprocess wrote its outputs
> correctly and then segfaulted at interpreter exit (return code 139, reproducible with
> `CUDA_VISIBLE_DEVICES=""`). Because success was judged by return code, two rows were silently missing.
> Judging by output presence instead recovered all 42 comparisons. This is recorded as a verification
> defect of **our** audit in `docs/revision_notes.md`.

### S6.4 Five distinct phenomena

Findings are classified into five categories that we keep separate (`docs/phase6/metric_validity_taxonomy.md`):
**M1** metrics measuring different aspects of performance (not a defect); **M2** a metric not reflecting the
performance the study claims; **M3** implementation problems in the evaluation function; **M4** effects of
undefined-value handling; **M5** use of test data in training or model selection (a design defect, not a
metric defect).

**A change of rank under a different metric (M1) is never, by itself, treated as evidence that a metric is
inappropriate.** M2 claims are supported by pairing a synthetic diagnostic with a real-data instance of the
same failure.

### S6.5 Operationalisations specified in advance

- *Rank changes with the metric*: the rank under the original primary metric is compared pairwise against
  ranks under other metrics × gene sets; a pair counts if its order reverses at the point estimate.
- *A metric cannot discriminate*: No-Change scores ≥ 90% of the original method's score
  (`NoChange / A` for larger-is-better metrics, `A / NoChange` otherwise). `magnitude_ratio` has no
  orientation and is excluded; sign-discordant ratios are marked uninterpretable and excluded.
- *A metric favours or disfavours the additive baselines*: searched explicitly for metrics under which the
  additive baselines lose.

---

## S7. Evaluation-time use of test data vs leakage

These were recorded separately, as the analysis plan requires.

**Evaluation-time use (the original design; not called leakage).** Selection of evaluation genes from a
differential-expression list computed on all cells, including test cells, applies identically to every
method and is not used for prediction. Feature selection at dataset-construction time (e.g. 5,000 highly
variable genes chosen from all cells; the 5,045-gene GEARS preprocessing) likewise uses test cells but is
applied once, identically, to all methods; we record it as a fact and do not classify it as leakage.

**Leakage (test information entering training, feature selection or hyperparameter selection).**
Confirmed in one study (GenePert: no validation set; λ and model family selected on the test fold).
Suspected but unconfirmed in one study (SC-MAMBA2's distributed configuration evaluates test every five
epochs with no documented validation-based selection; because neither trained weights nor training logs
are public, whether the reported values came from that path **cannot be determined from outside**, and we
do not assert that they did). Searched for and **not found** in the remaining 15, although two of those
(GeneCompass, TxPert) have partly non-public training code and therefore could not be fully checked.

---

## S8. Studies that could not be audited

Five studies are undecidable and are **retained in every denominator**:

- non-public code, embeddings or knowledge graph: GeneCompass, TxPert;
- not run by user decision on compute cost: scLong (≈ 173–860 GPU h for one configuration),
  PertAdapt (≈ 97–485 GPU h);
- ran but reported values not reproduced: SC-MAMBA2.

**Every one of these reasons is a failure of reproduction and is unrelated to the performance of the
additive baselines.**

---

## S9. Non-additive effects

### S9.1 Definition

For a double perturbation A+B with condition means μ (pseudobulk cell means per gene),

    δ_A = μ_A − μ_0 ,   δ_B = μ_B − μ_0 ,   ε_AB = μ_AB − μ_A − μ_B + μ_0

ε_AB is exactly the residual of Additive-Single when the singles are observed without error.

### S9.2 Expression scales

Magnitudes were computed on four scales — log1p-normalised, linear CPM, sqrt CPM and raw counts — so that
the conclusion is not an artefact of one scale.

**The additive and non-additive parts do not decompose orthogonally**: ‖δ_A + δ_B‖² and ‖ε‖² do not sum to
the total, because cos(δ_A + δ_B, ε) is non-zero (median −0.420 on the log1p scale; negative in 72.5% of
combinations, i.e. ε typically *cancels* additive effects — saturation). Consequently
‖ε‖²/‖δ_A+δ_B‖² must **not** be read as "the fraction of variance unexplained by additivity".

### S9.3 Skill score for ε, and what it does and does not mean

For a model's predicted mean μ̂_AB, two residuals are defined:

- **(a) relative to observed single effects**: ε̂⁽ᵃ⁾ = μ̂_AB − (μ_0 + δ_A^obs + δ_B^obs)
- **(b) relative to the model's own predicted single effects**: ε̂⁽ᵇ⁾ = μ̂_AB − μ̂_A − μ̂_B + μ_0

and per condition `eps_r2 = 1 − ‖ε̂ − ε‖² / ‖ε‖²`, with paired bootstrap over conditions (10,000 resamples)
for 95% CIs.

> **The reference point of (a) is Additive-Single.** `eps_r2 < 0` therefore means *the model's double-
> perturbation prediction has larger error than Additive-Single*. It does **not**, on its own, establish
> that a model has learned nothing about gene–gene interaction. Where stored predictions permit, we report
> (b) alongside (a). Criterion (a) is the proper baseline only where both singles lie in the training
> scope; the primary judgement is restricted to those conditions, and conditions whose singles are outside
> training are tabulated separately as *oracle reference* (an evaluation device, not a prediction method).

Two null calibrations are used, because a positive correlation with ε can arise without any interaction
being learned: **No-Change** (μ̂_AB = μ_0, so ε̂⁽ᵃ⁾ = −(δ_A+δ_B), which correlates positively with ε because
cos(δ_A+δ_B, ε) < 0) and a **synthetic control with ε exactly zero**. A **condition-swap null** was also
computed.

**The condition-swap null used for the post hoc search (Results 5).** The search in Results 5 asks how
often a variant attains a positive ε R² on *some* condition or gene, and that question needs a null of its
own, built at the same unit as the search. Within each method variant, each evaluated row's predicted
residual is scored against the **observed** residual of a *different* condition — a derangement of that
variant's own rows, so no row keeps its own pairing — and the whole search is then recomputed on the
permuted pairing. 200 draws, seed 20261227. The scan set is the 968 method × condition rows that make up
the 14 variants, covering **113 unique perturbation combinations** over 5,045 genes; a combination
recurs across variants, so the 968 rows and the 113 combinations are different units and the counts over
them are reported separately. The set is the one `scripts/phase6/gene_unit.py` builds
(`model_eps_percondition.tsv.gz`, rows with `n_singles_in_train == 2`), not a new selection. Every variant
has at least two evaluated rows, so no variant is left with its observed pairing. Observed and null values
for each quantity the search reports are in Supplementary Table S7d. The null bounds a search over
conditions and genes; it is not a test of any single pre-specified condition, and the search itself was
post hoc. Counts for which no null draw reached the observed value are reported as "0 of 200 draws", not
as a p-value of zero: 200 draws bound the frequency only to within the resolution of 200 draws.

A diagnostic reference model **Additive-Scaled** (μ̂_AB = μ_0 + α(δ_A+δ_B), α estimated by least squares
from *training* doubles only) carries no gene–gene interaction term by construction and is used to show
which part of ε is predictable without interactions.

### S9.4 Units of aggregation

Studies, methods/model variants, datasets, unique perturbation combinations, and repeated splits/seeds are
counted **separately and never combined into one ratio**, because the same combinations are evaluated
repeatedly across methods and splits. Combination-level and gene-level sensitivity analyses, with clustered
uncertainty, are reported in `docs/phase6/nonadditive_units_sensitivity.md`.

### S9.5 Low-rank structure

The effective rank of ε was estimated from the singular value spectrum (participation ratio and n90),
before and after correcting for the sampling noise in ε (S10). Sparse and unstructured generative
processes were tested and rejected. The fraction of ε explained by projection onto the **gene-additive
subspace** (the span of per-gene main effects) and the fraction remaining in its orthogonal complement were
computed; the exact definition of each reported percentage — orthogonal-decomposition ratio versus
cross-validated score difference between shrinkage estimators — is stated in
`docs/phase6/lowrank_interpretation.md`, and both are reported.

> **Low-rank approximability of the matrix of observed combinations and predictability of unobserved
> combinations are different properties.** In-sample variance explained by a rank-r truncation and
> out-of-sample ε R² at the same rank are reported in the same table, and they differ by orders of
> magnitude: even with rank and λ chosen *on test*, out-of-sample ε R² does not exceed +0.0025. For an
> unobserved pair, the row coefficients are simply not determined by the observed matrix.
> **We did not develop a new tensor-regression or low-rank prediction model**; that is recorded as a
> separate research question, not pursued here.

---

## S10. Noise ceiling

### S10.1 Split-half reliability

Cells within each condition were randomly halved 100 times, and each quantity was computed from the two
independent pseudobulks (Pearson r, Lin's concordance correlation, relative L2 error). **Controls were
split as well**; sharing the control (or the singles) between halves inflates reliability, and that
inflation was quantified separately. Between-repetition SD was at most 0.012, so 100 repetitions suffice.

### S10.2 Cell number and estimation precision

Conditions were downsampled to fixed cell counts to obtain the dependence of reliability on cells per
condition, and a Spearman–Brown correction was used to extrapolate to the full cell count; the assumptions
of that correction are stated explicitly.

### S10.3 Biological replicates — an explicit limitation

Norman2019 is a single pooled screen with **no independent biological replicates**. Batch- and
construct-level variation was below the detection limit (≤ 0.006) but could not be separated.
**Cell split-half is not a biological replicate**: the noise ceiling therefore reflects cell sampling error
only and is **optimistic**.

### S10.4 Degenerate evaluation genes

In some conditions every one of the top-20 differential-expression genes has a true cell mean of exactly
zero. Where this happens, neither the noise floor nor any method's MSE is meaningful. The cause is the
**choice of DE list** (`rank_genes_groups_cov_all[:20]` vs `top_non_dropout_de_20`), not the gene space or
gene count: on the same h5ad and the same conditions, swapping the DE list takes the count of degenerate
conditions from 15 to 0 in the 19,264-gene space and from 8 to 0 in the 5,045-gene space. All conclusions
were re-derived with these conditions excluded.

---

## S11. Learning curves and coverage

### S11.1 Design

Training combinations were subsampled to a ladder of sizes with 20 repetitions per size, holding the test
set fixed; robustness to the choice of test set was checked over five alternative test sets with verified
cell disjointness.

### S11.2 What the improvement actually is

In the interaction-ridge model, **no interaction term of a training pair enters a test prediction** —
indicator variables for unobserved pairs are absent from the design matrix (verified in
`tests/test_interaction.py::test07`). Its improvement over Additive-Single therefore comes from
**re-estimating main effects using the double-perturbation data**, not from pair-specific interaction.
The direction of the prediction change confirms this (cosine 0.90–0.94 with a per-gene mean ε, in two
datasets independently). Two causes cannot be separated here and are recorded as unresolved: shrinkage of
sampling error in the single-perturbation pseudobulks, and absorption of the gene-additive component of ε
into re-parameterised main effects.

### S11.3 Coverage shape

An experiment specified in advance held the **number** of training combinations fixed and varied only the
**shape** of coverage (hub-concentrated / random / broad-and-thin). Because hub concentration and test-gene
coverage move two coverage measures in opposite directions and cannot be separated in Norman2019's pool of
91 combinations (collinearity −0.75 to −0.90), **only the sign of the coefficients is trustworthy, not
their magnitude**.

### S11.4 Additional datasets

Replogle2020 (K562 CRISPRi) and Wessels2023 (THP-1 Cas13d) were analysed as **additional analyses, not
reproductions of any original benchmark**. Values on the top-20 DE genes of the three datasets must not be
compared with one another, because the DE definitions differ. Replogle2020 has only 40 doubles and a
training pool of 25 combinations, so the largest ladder point is evaluated once per test set and the
intervals are wide.

### S11.5 Simulation

Synthetic data were generated under several structures for ε (gene-additive, bilinear low-rank, sparse,
unstructured, none) crossed with training size and noise level, with the decision rules fixed before any
numbers were inspected. **A positive ε R² does not establish that non-additive effects were learned**:
with ε exactly zero (noise only), Additive-Regression reaches ε R² of 0.415 on average and 0.583 at most
across the 21 runs of this control; the separate simulation grid of Results 7 gives 0.533 at 1,000 and
0.56 at 10,000 training combinations in a single run. This null level is used to
calibrate every positive ε R² reported.

**Extrapolation is not performed.** How many combinations would be needed to recover the component of ε
that lies outside the gene-additive subspace is outside the measured range and is left unresolved.

---

## S12. Compute environment

Single machine; NVIDIA L40S (48 GB) ×1; GPU jobs serialised through a global file lock
(`scripts/gpu_run.sh`, queue log `/data/rba/logs/gpu_queue.tsv`). Total GPU occupancy for the study:
65 jobs, 259.9 hours. Phase 4 onwards used **0 GPU hours** (CPU only). Conda environments under
`/data/conda/envs`; large data on a dedicated 2.9 TB volume.

The analyses in this study use NumPy [@numpy_harris_2020], SciPy [@scipy_virtanen_2020],
pandas [@pandas_mckinney_2010], scikit-learn [@sklearn_pedregosa_2011],
Matplotlib [@matplotlib_hunter_2007], Scanpy [@scanpy_wolf_2018] and AnnData [@anndata_virshup_2024].
The reproduced methods additionally require PyTorch [@pytorch_paszke_2019],
PyTorch Geometric [@pyg_fey_2019] and scvi-tools [@scvitools_gayoso_2022]; the exact version of every
package used for each study is recorded in that study's locked environment file in the repository.

When running several NumPy / SciPy processes in parallel, BLAS thread oversubscription slowed an identical
computation by more than 20× (49 min unfinished → 139 s with `OMP_NUM_THREADS=1`); all multi-process
analyses therefore set the BLAS thread environment variables to 1.

---

## S13. Use of generative AI and coding agents

This study was carried out with an explicit division of labour, recorded in `CLAUDE.md` §5.

- **The human author** decided the research direction, approved the cohort, approved or declined every
  compute-intensive experiment, and approved all changes with external or irreversible effects.
- **A large language model (ChatGPT)** was used to draft the research plan, review intermediate outputs,
  and generate the work instructions for each phase.
- **A coding agent (Claude Code, Claude Opus 5)** implemented the environments, data handling,
  reproductions, additive baselines, metrics, statistics, figures and reports, operating as one
  orchestrating agent with per-paper and per-phase subagents. The agent was bound by permanent rules
  including: do not fill unverifiable information by inference (write "unconfirmed" with the reason);
  attach a source (paper section / figure / table, or code file and function) to every factual statement;
  do not change criteria after seeing results; do not run experiments with a predetermined
  conclusion; report conditions where the additive baselines lose.

**Verification applied to agent output.** Each subagent's claims were checked file by file against the
artefacts on disk before being accepted. This caught, among others: a report describing report sections
and output tables that did not exist; a coverage bug in a method-name lookup that had silently dropped two
studies from two decision rules; and the segfault-masked verification gap described in S6.3. All such
corrections, with the superseded values, are recorded in `docs/revision_notes.md`.

The human author takes responsibility for the content of this manuscript.

---

## S14. Extended notes on the main figures

These notes carry the material that was previously in the main-figure legends. The legends were shortened
so that each one states what its panels show — axes, colours, symbols, units, denominators and
uncertainty — and no more. Nothing was deleted: every statement below was previously a legend sentence,
and each is also supported by the Results section that cites the figure. Numbers are those written to
`manuscript/tables/figure_source_data/`.

### S14.1 Figure 1

The two designs in panel (a) answer different questions: a conventional benchmark study discards each
paper's own evaluation condition and returns a single ranking, whereas the audit's verdicts are per paper
and are never pooled into one ranking. In panel (b), a paper that stalls stays in the denominator of every
later rate, so no rate in this study is computed over "the papers that worked". Additive baselines could be
added to at least one test condition in all 17 papers, but to *every* test condition in only 2 (01 CPA,
17 SAMS-VAE). In panel (c), the cohort covers one cell line and one perturbation modality and contains no
triple-or-higher perturbation; the 2.40% coverage figure is 5.0% when restricted to the 73 genes that
appear in a pair.

### S14.2 Figure 2

Only 6 of the 17 papers are clean on both reproduction axes (02 GEARS, 05 scFoundation, 08 Scouter,
12 scLAMBDA, 15 scGenePT, 17 SAMS-VAE). In panel (c), only 01 CPA and 17 SAMS-VAE reach 100% applicability;
04 scGPT reaches 12.1% (14 of 116 conditions). In panel (d), **E2 means "best among the comparators this
study could reproduce and evaluate", not "best among all comparators"**; the red-outlined subset is 01 CPA,
05 scFoundation, 13 biolord and 17 SAMS-VAE. E3 strict requires the superiority claim itself to be
overturned, whereas **E3 broad is a rank reversal within the auditable evaluation units only and is not
"the overall claim was overturned"**. Additive-Single and Additive-Regression are never selected on the
test set.

### S14.3 Figure 3

Of the ten papers with some "additive" baseline, three are a sum of single effects over the control
(02 GEARS, 08 Scouter, 15 scGenePT); three are demonstrably not a sum in expression space (01 CPA takes a
*mean*; 14 GenePert sums *embeddings*; 13 biolord uses one guide orientation only); one (11 TxPert) is a sum
extended by imputing single effects absent from training, which helps rather than weakens that baseline
(Results 4); and **three (04 scGPT, 09 scLong, 17 SAMS-VAE) could not be determined from the paper, its
supplement or its released code, and are therefore not counted as mis-specified.**

In panel (b), the raw-Pearson ratio is at least 0.98 in all 13 studies for which it could be computed
(0.98056 at lowest; 0.96 for raw R² on the same slice), and in 05 scFoundation and 07 AIDO.Cell No-Change is
the better of the two. **The slice is part of the claim: subgroups pooled, all genes, mean aggregation. On
the top-20 DE genes the same ratio falls to 0.83–0.95.** The papers' *primary* metrics (MSE or Pearson-delta
on the top-20 DE genes) are not affected by this failure.

In panel (c), **no paper ablated the component that creates the non-additivity its method is built to
capture** (0 of the 16 papers to which the item applies, 0 / 17 overall), and only 1 of 14 re-tuned
hyper-parameters per ablation.

In panel (d), the reversal rate is above zero in all 16 audited packs, from 29.2% (01 CPA) to 2.2%
(10 PertAdapt). Restricted to the per-paper slice the bars are drawn from (mean aggregation, pooled
subgroup) the pooled rate is 11.3% (5,497 of 48,567). 11 TxPert is absent from both denominators because it
could not be run, so the denominator is 16 papers (17 packs; 14 GenePert contributes one pack per dataset),
not 17 papers. In three further packs (06 GeneCompass, 09 scLong, 10 PertAdapt) the study's own method could
not be run either, so their bars rank the additive baselines, the reference models and — in 06 only — the
GEARS comparator against one another; these are the three lowest bars (2.19%–2.97%, pooled 2.71%). Over the
14 packs from the 13 studies whose own method is present the pooled rate is 12.21% and the range is
3.98%–29.20%. **This is M1 — the metrics measure different aspects of the prediction — and is not on its own
evidence that the papers' metrics are inappropriate.**

### S14.4 Figure 4

In panel (a), the median ‖ε‖₂ is 0.39–0.44 of the additive main effects on every scale, so the conclusion
does not depend on the normalisation. **The additive and non-additive parts do not add in norm**: the median
cos(δ_A+δ_B, ε) is −0.420 and 72.5% of combinations are negative, so ‖ε‖₂/‖δ_A+δ_B‖₂ must not be read as a
variance share.

In panel (b), **all 14 upper bounds stay below zero under both resampling schemes, but the clustered
intervals are up to 2.2× wider, so the previously reported intervals were too narrow.** Each combination
contributes 8.6 rows on average. In six variants (scGenePT's five annotation variants and the scGPT
checkpoint distributed with that study) the grey and blue bars are identical, because those variants have one
split, one run and 14 conditions, so every condition is already its own cluster and clustering is inert by
construction. The 14 variants are 7 distinct algorithms from 7 of the 17 studies and a single experiment;
these are separate denominators and are not pooled. biolord's score of ≈0 is structural — its combination
prediction is the sum of its own single predictions — and is not a measure of skill.

In panel (c), **where the constituent singles are absent from training the two reference points diverge
(−2.42 vs −0.22), so most of the negative score there is the model's own single-perturbation error rather
than its handling of interaction; where both singles are in training — the condition set every primary
verdict in this study rests on — the two agree.**

In panel (d), a rank-10 truncation captures 0.833 of the noise-corrected variance of the combinations it was
fitted on, while the best held-out score over the regularisation grid for unseen combinations is +0.00164,
about 1/500 of it. **That a matrix of known combinations is low-rank does not make unknown combinations
predictable.** The inset decomposition is 76.62% / 23.38% without the noise correction. The two shares sum to
100% by construction and are a decomposition of a measured matrix, **not** a cross-validated score; the
cross-validated quantity often quoted as "13%" is a different thing and is defined in Results 5.

### S14.5 Figure 5

In panel (a), the main effect δ_A reaches 0.906 over all 5,045 genes and the total combination effect 0.937,
but ε reaches only 0.544; on the top-20 DE genes ε improves to 0.858. The quantity every non-additive method
is built to predict is the least reliably measured one. In panel (b), main effects pass reliability 0.9 at a
few hundred cells per condition, while ε over all genes is still at 0.57 at 200 cells.

In panel (c), on MSE over the top-20 DE genes the additive models sit 10–42× above the noise floor, those
studies' own methods 44.6–51.7× and the GEARS baselines they compare against 53× and 121×, so no method is
close to the floor. On correlation, the same additive models already attain 96–97% of the reliability ceiling
on the top-20 DE genes (91–92% over all genes); that range comes from 2 studies (AttentionPert, scGPT), while
16 SC-MAMBA2 appears on this axis with its own method only (0.63–0.74 of the ceiling) and contributes no
additive value. **The two metrics therefore support opposite conclusions about how much room is left, and the
figure shows both.** A split-half of cells must not be read as reproducibility between biological replicates;
the true reproducibility between independent replicates would be lower, and the room left for improvement
correspondingly smaller (S10.3).

### S14.6 Figure 6

In panel (b), the three datasets are drawn in separate panels with separate axes and are not overlaid because
their DE definitions and gene spaces differ; for the same reason their top-20 DE numbers must not be compared
with one another and are not shown. In all three, Additive-Regression and Interaction-Ridge improve with more
combinations while Additive-Single, which uses only the single perturbations, is flat by construction; the
rank-1 low-rank model diverges at small training sizes.

In panel (c), a non-additive model wins only when the simulated ε has low-rank, sparse or dense random
structure *and* at least ~100 training combinations are available, and even then by at most 8.5%. **The dashed
line is the null level: with ε = 0 — pure noise, no non-additive effect at all — Additive-Regression still
reaches an ε R² of 0.56, because re-estimating the main effects from the combination data removes noise. A
positive R² on ε is therefore not evidence that non-additive structure was learned.**

In panel (d), concentrating the training pairs on a few hub genes costs 7–17% of the Additive-Single MSE
relative to spreading them thinly, at every training size, and random selection behaves like spreading.
**The hub and spread strategies move the two coverage statistics in opposite directions, so the two are not
separated by this design; only the sign of the coefficient is reliable, not its magnitude, and the figure must
not be read as attributing the effect to either statistic alone.**
