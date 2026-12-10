# rba-experiments

Reproducible experiments for **Retrospective Benchmark Audit (RBA)**: auditing the original benchmarks of
multi-gene (combinatorial) perturbation transcriptome-prediction methods against additive baselines.

RBA is *not* a unified benchmark. For each audited paper we
1. reproduce the paper's **own** benchmark (its data, preprocessing, split, metrics, baselines, aggregation),
2. add **Additive-Single** and **Additive-Regression** baselines under exactly those conditions,
3. judge whether the paper's superiority claims survive (Claim Audit), and
4. examine metrics and ablations as secondary analyses.

Starting point: Ahlmann-Eltze, Huber & Anders (2025) *Nature Methods*, https://doi.org/10.1038/s41592-025-02772-6.
The goal is not to show that additive models always win; methods that beat additive baselines are equally important results.

## Audit cohort (17 papers: 11 initial + 6 added on 2026-12-10)

| ID | Method | Cohort | Notebook | Literature audit | Phase 2/3 audit |
|---|---|---|---|---|---|
| 01 | CPA | initial | `notebooks/01_CPA.ipynb` | [docs/literature/01_CPA.md](docs/literature/01_CPA.md) | [docs/audits/01_CPA.md](docs/audits/01_CPA.md) |
| 02 | GEARS | initial | `notebooks/02_GEARS.ipynb` | [docs/literature/02_GEARS.md](docs/literature/02_GEARS.md) | [docs/audits/02_GEARS.md](docs/audits/02_GEARS.md) |
| 03 | AttentionPert | initial | `notebooks/03_AttentionPert.ipynb` | [docs/literature/03_AttentionPert.md](docs/literature/03_AttentionPert.md) | [docs/audits/03_AttentionPert.md](docs/audits/03_AttentionPert.md) |
| 04 | scGPT | initial | `notebooks/04_scGPT.ipynb` | [docs/literature/04_scGPT.md](docs/literature/04_scGPT.md) | [docs/audits/04_scGPT.md](docs/audits/04_scGPT.md) |
| 05 | scFoundation | initial | `notebooks/05_scFoundation.ipynb` | [docs/literature/05_scFoundation.md](docs/literature/05_scFoundation.md) | [docs/audits/05_scFoundation.md](docs/audits/05_scFoundation.md) |
| 06 | GeneCompass | initial | `notebooks/06_GeneCompass.ipynb` | [docs/literature/06_GeneCompass.md](docs/literature/06_GeneCompass.md) | [docs/audits/06_GeneCompass.md](docs/audits/06_GeneCompass.md) |
| 07 | AIDO.Cell | initial | `notebooks/07_AIDO.Cell.ipynb` | [docs/literature/07_AIDO.Cell.md](docs/literature/07_AIDO.Cell.md) | [docs/audits/07_AIDO.Cell.md](docs/audits/07_AIDO.Cell.md) |
| 08 | Scouter | initial | `notebooks/08_Scouter.ipynb` | [docs/literature/08_Scouter.md](docs/literature/08_Scouter.md) | [docs/audits/08_Scouter.md](docs/audits/08_Scouter.md) |
| 09 | scLong | initial | `notebooks/09_scLong.ipynb` | [docs/literature/09_scLong.md](docs/literature/09_scLong.md) | [docs/audits/09_scLong.md](docs/audits/09_scLong.md) |
| 10 | PertAdapt | initial | `notebooks/10_PertAdapt.ipynb` | [docs/literature/10_PertAdapt.md](docs/literature/10_PertAdapt.md) | [docs/audits/10_PertAdapt.md](docs/audits/10_PertAdapt.md) |
| 11 | TxPert | initial | `notebooks/11_TxPert.ipynb` | [docs/literature/11_TxPert.md](docs/literature/11_TxPert.md) | [docs/audits/11_TxPert.md](docs/audits/11_TxPert.md) |
| 12 | scLAMBDA | added | `notebooks/12_scLAMBDA.ipynb` | [docs/literature/candidates/C01_scLAMBDA.md](docs/literature/candidates/C01_scLAMBDA.md) | [docs/audits/12_scLAMBDA.md](docs/audits/12_scLAMBDA.md) |
| 13 | biolord | added | `notebooks/13_biolord.ipynb` | [docs/literature/candidates/C02_biolord.md](docs/literature/candidates/C02_biolord.md) | [docs/audits/13_biolord.md](docs/audits/13_biolord.md) |
| 14 | GenePert | added | `notebooks/14_GenePert.ipynb` | [docs/literature/candidates/C04_GenePert.md](docs/literature/candidates/C04_GenePert.md) | [docs/audits/14_GenePert.md](docs/audits/14_GenePert.md) |
| 15 | scGenePT | added | `notebooks/15_scGenePT.ipynb` | [docs/literature/candidates/C06_scGenePT.md](docs/literature/candidates/C06_scGenePT.md) | [docs/audits/15_scGenePT.md](docs/audits/15_scGenePT.md) |
| 16 | SC-MAMBA2 | added | `notebooks/16_SC-MAMBA2.ipynb` | [docs/literature/candidates/C05_SC-MAMBA2.md](docs/literature/candidates/C05_SC-MAMBA2.md) | [docs/audits/16_SC-MAMBA2.md](docs/audits/16_SC-MAMBA2.md) |
| 17 | SAMS-VAE | added | `notebooks/17_SAMS-VAE.ipynb` | [docs/literature/candidates/C07_SAMS-VAE.md](docs/literature/candidates/C07_SAMS-VAE.md) | [docs/audits/17_SAMS-VAE.md](docs/audits/17_SAMS-VAE.md) |

Per-paper notebooks: template `templates/RBA.ipynb`; additive-model validation `notebooks/00_additive_validation.ipynb`.

## Status

Current phase: **Phase 2 (reproduction) and Phase 3 (Baseline Audit), run per paper.** Live status: [docs/progress_table.md](docs/progress_table.md).
See [docs/progress.md](docs/progress.md), [docs/phase2_report.md](docs/phase2_report.md), [docs/phase3_report.md](docs/phase3_report.md).

## Key documents

- [CLAUDE.md](CLAUDE.md) — persistent working rules for Claude Code (read first)
- [docs/experiment_plan.md](docs/experiment_plan.md) — research plan, pre-registered baselines and decision criteria
- [docs/literature_audit.md](docs/literature_audit.md) — cross-paper summary of the literature audit
- [docs/audit_registry.tsv](docs/audit_registry.tsv) — audit ledger (one row per paper)
- [docs/resource_plan.md](docs/resource_plan.md) — compute environment, storage and scheduling plan
- [docs/phase0_report.md](docs/phase0_report.md) — Phase 0 work report

## Layout

```
docs/        plans, reports, literature audits, audit registry
templates/   common notebook template (Phase 1)
envs/        one conda env YAML per method (Phase 1+)
notebooks/   one notebook per audited paper (Phase 1+)
scripts/     minimal helpers called from notebooks
data/ models/ results/   local only (git-ignored except small result tables)
```

Large data, model weights and checkpoints are never committed.
