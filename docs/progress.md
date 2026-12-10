# Progress

最終更新: 2026-12-10

| Phase | 状態 | 報告書 |
|---|---|---|
| 0 研究計画・文献監査 | 完了（レビュー済み、修正は Phase 1 で実施） | `docs/phase0_report.md`, `docs/revision_notes.md` |
| 1 計画改訂・候補調査・環境構築・テンプレート・加法モデル検証・GEARS 分割確認 | **完了（レビュー待ち）** | `docs/phase1_report.md` |
| 2 原著ベンチマーク再現 | 未着手（承認待ち） | — |
| 3 Baseline Audit | 未着手 | — |
| 4 Metric / Ablation Audit | 未着手 | — |
| 5 統合解析 | 未着手 | — |

## 現在の状況
- experiment_plan **v0.2**（ユーザー承認待ち）。
- 環境: `/data`（2.9TB EBS）マウント済み、NVIDIA 620-server ドライバ導入済み（L40S 認識）、Miniforge と共通環境 4 つ。
- 加法モデル共通関数 `scripts/rba_additive.py`、合成データテスト 9/9 合格。
- GEARS 版 Norman を取得し、cell-gears 0.1.2 で分割を検証（`docs/gears_split_check.md`）。
- 追加候補 6 件を完全監査、採否はユーザー判断待ち（`docs/candidate_screening.md`）。

## 次に必要な判断
`docs/phase1_report.md` §11。

## 論文別状況
`docs/audit_registry.tsv`（全 11 本: phase=1, repro_status=not_started）。補助台帳は `docs/registry/`。

## GPU キュー
なし。

## データ配置
| パス | 内容 |
|---|---|
| `/data/rba/raw/gears/` | GEARS 版 Norman（Dataverse 6154020）、gene2go_all.pkl、essential_all_data_pert_genes.pkl |
| `/data/rba/processed/phase1_gears_split_cellgears0.1.2/splits/` | Phase 1 で生成した cell-gears 0.1.2 の分割 pkl（seed 1–5） |
