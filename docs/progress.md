# Progress

最終更新: 2026-12-26

| Phase | 状態 | 報告書 |
|---|---|---|
| 0 研究計画・文献監査 | 完了（レビュー済み） | `docs/phase0_report.md`, `docs/revision_notes.md` |
| 1 計画改訂・候補調査・環境構築・テンプレート・加法モデル検証・GEARS 分割確認 | 完了（レビュー済み） | `docs/phase1_report.md` |
| 2 原著ベンチマーク再現 | **完了（レビュー待ち）** | `docs/phase2_report.md` |
| 3 Baseline Audit・暫定 Claim Audit | **完了（レビュー待ち）** | `docs/phase3_report.md` |
| 4A Metric Audit | **完了（レビュー待ち）** | `docs/phase4a_metric_audit.md`, `notebooks/18_MetricAudit.ipynb` |
| 4B Ablation Audit | **完了（レビュー待ち）** | `docs/phase4b_ablation_audit.md`, `docs/phase4/ablation_*.md` |
| 4C 非加法的効果の定量 | **完了（レビュー待ち）** | `docs/phase4c_nonadditive_effect.md`, `notebooks/20_NonAdditiveEffect.ipynb` |
| 4D Noise Ceiling Audit | **完了（レビュー待ち）** | `docs/phase4d_noise_ceiling.md`, `notebooks/21_NoiseCeiling.ipynb` |
| 4E Learning Curve・シミュレーション | **完了（レビュー待ち）** | `docs/phase4e_learning_curve.md`, `notebooks/22_LearningCurve.ipynb`, `notebooks/23_Simulation.ipynb` |
| 5 統合解析 | **完了（レビュー待ち）** | `docs/phase5_report.md`, `notebooks/24_IntegratedAnalysis.ipynb` |

## 現在の状況
- 実験計画 **v0.4.1**（Phase 4 の事前登録を §9.1–§9.6 に追加済み）。17 論文すべてで Phase 2–5 を完了。
- **Phase 5 完了（2026-12-26）**。集計は `results/phase5/`（台帳 1 本 + 集計表 17 本 + 図 5 枚の PNG/SVG）、
  集計関数は `scripts/rba_phase5.py`、検証は `tests/test_phase5.py`（23 件）。`pytest -q tests/` は **76 passed**。
- Phase 4 以降で新たに使用した GPU は **0 時間**（すべて CPU）。
- 論文別の状態は `docs/progress_table.md`（`scripts/update_progress.py` が `results/*/status.json` から自動生成）。全 17 本が「Baseline Audit 完了」以上、実行中ジョブ 0。
- GPU ジョブは全完了。最終ジョブは 2026-12-21T08:40:07Z の `15_scGenePT/full_scgenept_ncbi+uniprot_gpt_s12`（rc=0）。
- GPU 占有時間の実績: 65 ジョブ・**259.9 時間**（内訳は `docs/phase2_report.md` §2）。

## 完了事項
- 再現（RQ1）: 公式実装による再現 7 本、最小限の修正による再現 3 本、独自再実装 2 本、実行したが再現できなかった 1 本、実行不能 4 本（`docs/phase2_report.md` §3）。
- Baseline Audit（RQ2）: 全 17 本で Additive-Single / Additive-Regression を算出。全テスト条件に適用できたのは 01 CPA と 17 SAMS-VAE のみ（`docs/phase3_report.md` §2）。
- 暫定 Claim Audit（RQ3）: Single は 逆転 7・明確な差なし 2・評価尺度によって異なる 3・判定不能 5。Regression は 逆転 10・明確な差なし 1・評価尺度によって異なる 1・判定不能 5（`docs/phase3_report.md` §3.1）。
- Phase 4A–4E: 評価尺度・ablation・非加法的効果・ノイズ上限・学習曲線の監査を完了。5 仮説のうち **H4（複雑なモデルが非加法的効果を学習できていない）と H5（評価設計が性能を反映していない）を支持**、H2・H3 を部分的に支持（`docs/phase5_report.md` §6.4）。
- Phase 5（統合解析）: 3 事象を分けて集計。**E1 原著手法より加法モデルが良い = Single 7/17・Regression 10/17、E2 全比較手法中で最良 = 9/17・10/17、E3 原著の主張が覆った（厳格）= 0/16・1/16**（広義では 6/16・9/16）。原著の主張の範囲を加法比較が覆えたのは **3/17 本**のみ（`docs/phase5_report.md` §4.8–§4.9）。

## 未解決事項
- `docs/phase2_report.md` §6 の未確認事項 6 件（07 の GEARS 組合せ列の乖離、15 の公開 scGPT checkpoint、02 の Fig.2f コード版、06 の評価集合、16 の再現失敗の原因、03 の補助ファイルの同一性）。
- 判定不能 5 本（06, 09, 10, 11, 16）は再現が成立していないことによる。分母 17 から除外していない。
- Phase 5 で見つかった本研究自身の記載の食い違い 2 件（`docs/phase5_report.md` §8.1）: ① `docs/phase3_report.md` §3 の 02 GEARS の評価単位の記載誤り（判定は combo_seen2 上。判定自体は不変）、② 同 §4 の 02 GEARS の正規化 MSE を元データから厳密に再現できない（規約が未記録。10% 水準では一致、5% 水準では不一致。**判定には影響しない**）。
- Phase 4E から引き継いだ未確認事項 U9–U12（`results/phase5/t15_unresolved_u9_u12.tsv`）。とくに U10（遺伝子加法では表せない低ランク成分 約 13%）は外挿せず、研究候補として記録するにとどめている。

## 次に必要な判断
`docs/phase5_report.md` §11。要点:
1. E3（原著の主張が覆った）を厳格版・広義版のどちらを主として書くか（統括の推奨は両方の併記を維持）。
2. GPU を要する未実施項目を実施するか（09・10 の本学習 ≈97–860 GPU h、Ablation Audit の追加実行 推論のみ 24–26 GPU h / 再学習 25–30 GPU h、§7A.4 の原著コード再実行）。統括の推奨は **CPU のみの 3 件（計 1 時間未満）だけを実施し、GPU 項目は見送る**。
3. U10 の約 13% の低ランク成分を研究候補として記録するにとどめる方針でよいか（新規モデルの開発は CLAUDE.md §1 の禁止事項）。
4. AWS 費用の後始末（EBS 縮小 → S3 退避 → インスタンス終了）に着手してよいか。各操作は実施時に改めて承認が必要。

論文本文の執筆には着手していない（2026-12-19 の指示に従い ChatGPT のレビュー後に進める）。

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
