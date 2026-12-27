# Progress

最終更新: 2026-12-27（Phase 7）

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
| 5 統合解析 | **完了（レビュー済み）** | `docs/phase5_report.md`, `notebooks/24_IntegratedAnalysis.ipynb` |
| 6 最終検証・論文化 | 完了（レビュー済み） | `docs/phase6_final_report.md`, `docs/phase6/*.md`, `manuscript/` |
| 7 投稿前最終修正 | **完了（レビュー待ち）** | `docs/phase7_final_report.md`, `docs/phase7/*`, `docs/journal_candidates.md` |

## 現在の状況
- 実験計画 **v0.4.1**（Phase 4 の事前登録を §9.1–§9.6 に追加済み）。17 論文すべてで Phase 2–7 を完了。
- **Phase 7 完了（2026-12-27）**。ChatGPT が指摘した 9 項目（§2.1–§2.9）の修正、原稿のブラッシュアップ、
  Main Figure 1–6 の目視確認と修正、Supplementary Figures 18 枚の選定、書誌 65 件の照合、
  投稿先候補 6 誌の調査、投稿用ファイル一式（docx / pdf / xlsx / supplementary_figures.pdf）の作成を行った。
  報告は `docs/phase7_final_report.md`、訂正履歴は `docs/revision_notes.md` §M。**ChatGPT のレビュー待ち。**
- **Phase 7 では新たな大規模計算・モデル開発を行っていない。** 追加 GPU 時間 0。
  実行したのは `notebooks/18_MetricAudit.ipynb` の CPU 再実行のみ。
- **投稿は実行していない。投稿先も確定していない。**
- 論文別の状態は `docs/progress_table.md`（`scripts/update_progress.py` が `results/*/status.json` から自動生成）。全 17 本が「Baseline Audit 完了」以上、実行中ジョブ 0。
- GPU ジョブは全完了。最終ジョブは 2026-12-21T08:40:07Z の `15_scGenePT/full_scgenept_ncbi+uniprot_gpt_s12`（rc=0）。
- GPU 占有時間の実績: 65 ジョブ・**259.9 時間**（内訳は `docs/phase2_report.md` §2）。

## 完了事項
- 再現（RQ1）: 公式実装による再現 7 本、最小限の修正による再現 3 本、独自再実装 2 本、実行したが再現できなかった 1 本、実行不能 4 本（`docs/phase2_report.md` §3）。
- Baseline Audit（RQ2）: 全 17 本で Additive-Single / Additive-Regression を算出。全テスト条件に適用できたのは 01 CPA と 17 SAMS-VAE のみ（`docs/phase3_report.md` §2）。
- 暫定 Claim Audit（RQ3）: Single は 逆転 7・明確な差なし 2・評価尺度によって異なる 3・判定不能 5。Regression は 逆転 10・明確な差なし 1・評価尺度によって異なる 1・判定不能 5（`docs/phase3_report.md` §3.1）。
- Phase 4A–4E: 評価尺度・ablation・非加法的効果・ノイズ上限・学習曲線の監査を完了。5 仮説のうち **H4（複雑なモデルが非加法的効果を学習できていない）と H5（評価設計が性能を反映していない）を支持**、H2・H3 を部分的に支持（`docs/phase5_report.md` §6.4）。
- Phase 5（統合解析）: 3 事象を分けて集計。**E1 原著手法より加法モデルが良い = Single 7/17・Regression 10/17、E2 = 9/17・10/17、E3 原著の主張が覆った（厳格）= 0/16・1/16**（広義では 6/16・9/16）。原著の主張の範囲を加法比較が覆えたのは **3/17 本**のみ（`docs/phase5_report.md` §4.8–§4.9）。
  **【Phase 6 で修正】E2 は「全比較手法中で最良」ではなく「本研究が再現・評価できた比較手法群の中で最良」である。原著の比較手法を全件再実行したのは 4/17 のみ**（`docs/phase6/e2_scope.md`）。
- Phase 6（最終検証・論文化）: **追加実験 C1–C3 を実施。3 件とも Claim Audit の判定を変えなかった。**
  **C1 は本研究で唯一、原著の設計を支持した**（13 biolord の GO 特徴は効いている。乱数化は除去より悪い。
  非線形性の除去では明確な劣化が確認できず、これは Phase 4B 項目 07 の実測 1 件目）。
  **C2 は 14 GenePert のモデル選択リーケージが報告値を数値的に変えていなかったことを示した**（対応つき CI [0,0]）。
  **C3 は 11 TxPert の代替がベースラインをむしろ助けていたことを示した**（事前の想定と逆向き）。

## 未解決事項
- `docs/phase2_report.md` §6 の未確認事項 6 件（07 の GEARS 組合せ列の乖離、15 の公開 scGPT checkpoint、02 の Fig.2f コード版、06 の評価集合、16 の再現失敗の原因、03 の補助ファイルの同一性）。
- 判定不能 5 本（06, 09, 10, 11, 16）は再現が成立していないことによる。分母 17 から除外していない。
- ~~Phase 5 で見つかった本研究自身の記載の食い違い 2 件~~ → **Phase 6 §3.1 で解決。②「02 GEARS の正規化 MSE を再現できない」は本研究の再計算の誤りであり、旧報告値 0.220115 / 0.078104 / 0.059194 は正しかった。この主張は撤回した**（`docs/revision_notes.md` §E、`docs/phase6/gears_normalized_mse.md`）。
- U10（遺伝子加法では表せない成分）→ **Phase 6 §3.4 で定量を確定。「約 13%」は縮約推定量間の交差評価スコア差であり、厳密な直交分解は 77.70% / 22.30% である**。両者は恒等式 0.2230 × 0.5995 = 0.1337 で結ばれる。**新規モデルの開発には着手していない**（CLAUDE.md §1）。
- **Phase 4C の CI が狭すぎた**（Phase 6 §3.3）: 組合せをクラスタとすると CI 幅が最大 2.2 倍になる。主要所見（14/14 変種で CI 上限 < 0）は保たれる。
- **GPU を要する Notebook の通し再実行は依然として未実施**（指示により実施しない範囲）。
  静的検査は実施済み: 24 本すべてでコードセルが構文上有効、実行順が上から下、kernel が記録されている。
  ~~`notebooks/18_MetricAudit.ipynb` の DE 軸セル 3 件が未実行~~
  → **Phase 7 で CPU 再実行して解決**（`docs/phase7/notebook_rerun.md`）。
  再実行前後で `rank_changes.tsv.gz` ほかの**非圧縮内容のハッシュが一致**し、原稿の数値
  （231,678 行・16 論文・12.14%・11.32%）は変わらなかった。
- ~~`docs/literature_audit.md` §7 の書誌 2 件（Systema・scELMo の出版年）が Crossref と不一致~~
  → **Phase 7 で照合・修正**（`docs/phase7/references_fixes.md`）。

## 次に必要な判断
`docs/phase7_final_report.md` §8。要点:

1. **投稿先の決定。** `docs/journal_candidates.md` に 6 誌（+ 参考 1 誌）を調査した。
   **本段階では確定しておらず、特定誌に合わせた大幅な変更も行っていない。**
   最大の障害は語数: 本文約 10,300 語に対し Nature Methods の Analysis は 3,000 語（裁量 5,000 語）。
   語数制限の無い Genome Biology / PLOS Computational Biology / eLife なら圧縮は不要。
2. **出版社サイトの自動取得が広く拒否された**ため（nature.com・biomedcentral.com は 503、
   cell.com・plos.org は 403）、Nature 系・BMC 系の情報は Wayback Machine のスナップショット
   （出版社自身のページ、日付併記）に依拠している。投稿前に本人による一次確認が必要。
3. **著者名・所属・謝辞・利益相反・Funding はプレースホルダーのまま。** 記入が必要。
4. **Abstract が 295 語**で、指示の目安 250 語をやや超えている。さらに削るか、
   語数制限の緩い誌を選ぶかの判断。
5. AWS 費用の後始末（EBS 縮小 → S3 退避 → インスタンス終了）に着手してよいか。
   **各操作は実施時に改めて承認が必要**（memory: rba-aws-cost-exit-plan）。

### Phase 6 からの持ち越しで Phase 7 中に解決したもの
- 題名は候補 2 を採用（Phase 7 指示で維持が確認された）。
- RBA という名称は維持（Phase 7 指示で確認）。**研究形式そのものの新規性は主張しない**ことを本文に反映した。
- 書誌 2 件（Systema・scELMo）は Phase 7 で照合・修正した。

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
