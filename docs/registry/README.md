# Audit registries

| ファイル | 単位 | 用途 |
|---|---|---|
| `../audit_registry.tsv` | 論文 | 論文単位の監査台帳（主台帳）。状態列: `phase`, `repro_status`, `baseline_audit_status`, `claim_verdict` |
| `paper_dataset.tsv` | 論文 × データセット | データ版・取得元・規模・取得状況 |
| `paper_figure.tsv` | 論文 × Figure/Table | 監査対象の図表、主張の根拠か、報告値の形式、各段階の状態 |
| `paper_split_metric.tsv` | 論文 × 図表 × 分割(seed) × 尺度 × サブグループ | 適用率、報告値、再現値、加法モデル 2 種の判定（別列） |

規則:
- 報告値（`reported_value`）と再現値（`reproduced_value`）は別列。
- Additive-Single と Additive-Regression の判定は別列（どちらか良い方を選ばない）。
- 状態値: `not_started` / `in_progress` / `done` / `blocked:<理由>`。判定値は `docs/experiment_plan.md` v0.2 §8.3 の語彙を使う。
- 候補論文（正式コホート外）は `../candidate_screening.md` で管理し、ここには入れない（承認後に追加）。
