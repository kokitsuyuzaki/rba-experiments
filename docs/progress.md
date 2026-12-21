# Progress

最終更新: 2026-12-21

| Phase | 状態 | 報告書 |
|---|---|---|
| 0 研究計画・文献監査 | 完了（レビュー済み） | `docs/phase0_report.md`, `docs/revision_notes.md` |
| 1 計画改訂・候補調査・環境構築・テンプレート・加法モデル検証・GEARS 分割確認 | 完了（レビュー済み） | `docs/phase1_report.md` |
| 2 原著ベンチマーク再現 | **完了（レビュー待ち）** | `docs/phase2_report.md` |
| 3 Baseline Audit・暫定 Claim Audit | **完了（レビュー待ち）** | `docs/phase3_report.md` |
| 4 Metric / Ablation Audit | 実施しない（本指示の範囲外） | — |
| 5 統合解析 | 未着手（ユーザー判断待ち） | — |

## 現在の状況
- 実験計画 **v0.3**（ユーザー指示により確定）。17 論文すべてで Phase 2/3 を完了。
- 論文別の状態は `docs/progress_table.md`（`scripts/update_progress.py` が `results/*/status.json` から自動生成）。全 17 本が「Baseline Audit 完了」以上、実行中ジョブ 0。
- GPU ジョブは全完了。最終ジョブは 2026-12-21T08:40:07Z の `15_scGenePT/full_scgenept_ncbi+uniprot_gpt_s12`（rc=0）。
- GPU 占有時間の実績: 65 ジョブ・**259.9 時間**（内訳は `docs/phase2_report.md` §2）。

## 完了事項
- 再現（RQ1）: 公式実装による再現 7 本、最小限の修正による再現 3 本、独自再実装 2 本、実行したが再現できなかった 1 本、実行不能 4 本（`docs/phase2_report.md` §3）。
- Baseline Audit（RQ2）: 全 17 本で Additive-Single / Additive-Regression を算出。全テスト条件に適用できたのは 01 CPA と 17 SAMS-VAE のみ（`docs/phase3_report.md` §2）。
- 暫定 Claim Audit（RQ3）: Single は 逆転 7・明確な差なし 2・評価尺度によって異なる 3・判定不能 5。Regression は 逆転 10・明確な差なし 1・評価尺度によって異なる 1・判定不能 5（`docs/phase3_report.md` §3.1）。

## 未解決事項
- `docs/phase2_report.md` §6 の未確認事項 6 件（07 の GEARS 組合せ列の乖離、15 の公開 scGPT checkpoint、02 の Fig.2f コード版、06 の評価集合、16 の再現失敗の原因、03 の補助ファイルの同一性）。
- 判定不能 5 本（06, 09, 10, 11, 16）は再現が成立していないことによる。分母 17 から除外していない。

## 次に必要な判断
`docs/phase3_report.md` §7。要点:
1. Phase 4 / Phase 5 を実施するか。
2. 追加計算で解消しうる未確認事項 2 件（07 ≈2.2 GPU h、16 ≈27 GPU h）を実施するか。
3. AWS 費用の後始末（EBS 縮小 → S3 退避 → インスタンス終了）に着手してよいか。各操作は実施時に改めて承認が必要。

## 論文別状況
`docs/progress_table.md`、`docs/audits/NN_<Method>.md`、`results/NN_<Method>/status.json`。

## GPU キュー
なし（`/data/rba/logs/gpu_queue.tsv` の最終行は 2026-12-21T08:40:07Z の END rc=0）。

## データ配置
| パス | 内容 |
|---|---|
| `/data/rba/raw/` | 共有の生データ（GEARS 版 Norman ほか各論文の配布データ） |
| `/data/rba/processed/<NN_Method>/` | 論文別の前処理済みデータ・分割 |
| `/data/rba/models/` | 公開重み |
| `/data/rba/runs/<NN_Method>/` | 学習・予測結果 |
| `/data/rba/logs/` | GPU キュー記録とジョブログ |

使用量: `/data` 350 GB / 2.9 TB（13%、2026-12-21 時点）。
