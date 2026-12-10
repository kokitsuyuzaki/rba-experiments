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

## Audit cohort (initial)

| ID | Method | Notebook | Literature audit |
|---|---|---|---|
| 01 | CPA | `notebooks/CPA.ipynb` | [docs/literature/01_CPA.md](docs/literature/01_CPA.md) |
| 02 | GEARS | `notebooks/GEARS.ipynb` | [docs/literature/02_GEARS.md](docs/literature/02_GEARS.md) |
| 03 | AttentionPert | `notebooks/AttentionPert.ipynb` | [docs/literature/03_AttentionPert.md](docs/literature/03_AttentionPert.md) |
| 04 | scGPT | `notebooks/scGPT.ipynb` | [docs/literature/04_scGPT.md](docs/literature/04_scGPT.md) |
| 05 | scFoundation | `notebooks/scFoundation.ipynb` | [docs/literature/05_scFoundation.md](docs/literature/05_scFoundation.md) |
| 06 | GeneCompass | `notebooks/GeneCompass.ipynb` | [docs/literature/06_GeneCompass.md](docs/literature/06_GeneCompass.md) |
| 07 | AIDO.Cell | `notebooks/AIDO.Cell.ipynb` | [docs/literature/07_AIDO.Cell.md](docs/literature/07_AIDO.Cell.md) |
| 08 | Scouter | `notebooks/Scouter.ipynb` | [docs/literature/08_Scouter.md](docs/literature/08_Scouter.md) |
| 09 | scLong | `notebooks/scLong.ipynb` | [docs/literature/09_scLong.md](docs/literature/09_scLong.md) |
| 10 | PertAdapt | `notebooks/PertAdapt.ipynb` | [docs/literature/10_PertAdapt.md](docs/literature/10_PertAdapt.md) |
| 11 | TxPert | `notebooks/TxPert.ipynb` | [docs/literature/11_TxPert.md](docs/literature/11_TxPert.md) |

Per-paper notebooks are created from Phase 2 onward (template: `templates/RBA.ipynb`; validation: `notebooks/00_additive_validation.ipynb`).

## Status

Current phase: **Phase 1 (plan v0.2, candidate screening, environment, template, additive-model validation, GEARS split check) — completed; awaiting user review.**
See [docs/progress.md](docs/progress.md) and [docs/phase1_report.md](docs/phase1_report.md).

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
