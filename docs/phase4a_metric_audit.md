# Phase 4A 報告書 — Metric Audit（評価尺度の監査）

最終更新: 2026-12-22
事前登録: `docs/experiment_plan.md` v0.4 **§9.1（Phase 4 全体方針）・§9.2（Phase 4A）**。判定基準は実験前に固定されており、本報告書では変更していない。
Notebook: `notebooks/18_MetricAudit.ipynb`（kernel `rba-additive`、GPU 不使用、上から順に実行可能）
出力: `results/phase4/metric_audit/`（TSV・図・共通形式の予測値）。容量の大きい 7 ファイルは Notebook から直接 `.tsv.gz` で書き出す（統括の指示、2026-12-22）。
関連: `docs/phase2_report.md`（RQ1）, `docs/phase3_report.md`（RQ2/RQ3）, `docs/audits/NN_*.md`（17 本）

本報告書は計画 §9.1 の仮説 **H5（評価尺度・ベンチマーク設計が実際の予測性能を反映していない）** を検証する。
Metric Audit は**副解析**である。原著尺度による Phase 2/3 の結果を置き換えるものではなく、別尺度はすべて
感度解析として併記する（CLAUDE.md §2）。**本報告書は Claim Audit（§8 の判定）を更新しない**（理由は §9.1）。

---

## 1. 実施した作業

| 計画 §9.2 | 作業 | 状態 | 主な出力 |
|---|---|---|---|
| 1 | 17 論文 × 尺度 × 評価遺伝子 × 評価単位 × 集計方法 × 選定根拠の棚卸し | 完了 | `metric_inventory.tsv`（104 行） |
| 2 | 人工データによる 10 種類の予測の診断 + 手計算照合 | 完了 | `synthetic_diagnostics.tsv`, `synthetic_handchecks.tsv` |
| 2 | **公式評価関数と独自実装の数値照合** | 11 論文で実施（6 論文は実施不能、理由を §4 に記載） | `official_vs_own_crosscheck.tsv`, `official_metric_impls.tsv` |
| 3 | 実データの再評価（原著尺度 / 別尺度 / delta 限定 / 非加法的効果限定 / 摂動遺伝子の除外あり・なし） | 完了（18 pack） | `real_reevaluation.tsv.gz`, `nonadditive_only_*.tsv`, `perturbed_gene_exclusion.tsv` |
| 4 | §9.2.4 の 3 判定の機械的適用（加法モデルが不利になる尺度の探索を含む） | 完了 | `rank_changes.tsv.gz`, `nochange_discrimination.tsv.gz`, `additive_advantage_by_metric.tsv.gz` |
| 5 | test DEG による事後評価とリークの区別 | 完了 | 本報告書 §8 + `metric_inventory.tsv` の `de_source` 列 |
| 6 | 分布予測の扱い・分布予測ベースライン（副次解析） | 完了 | `synthetic_distribution_diagnostics.tsv`, `distribution_baseline_*.tsv` |
| 追加 | 退化した評価遺伝子（真値が全細胞ゼロ）の全 18 pack スキャン（統括所見 1） | 完了 | `degenerate_de_scan.tsv`, `degenerate_de_conditions.tsv`, `degenerate_de_nochange_evidence.tsv` |
| 追加 | 公式評価コードの NaN → 0 置換の棚卸し（統括所見 2） | 完了 | `nan_to_zero_implementations.tsv`, `nan_to_zero_affected_methods.tsv`, `metric_inventory.tsv` の `nan_to_zero_in_official_eval` 列 |
| 追加 | 非加法的効果の R² の帰無水準の併記（統括所見 3） | 完了 | `nonadditive_null_level.tsv` |
| 追加 | 02 ED Fig. 6a / 03 MSE(NAG) の評価遺伝子選択の再計算（統括判断 (1)） | 完了 | `nonadditive_gene_selection.tsv`, `nonadditive_gene_selection_per_condition.tsv` |
| 追加 | 退化条件 × サブグループの突合と Phase 3 Claim Audit への影響確認（統括依頼） | 完了 | `degenerate_de_subgroup_breakdown.tsv`, `degenerate_de_nondropout_19264.tsv` |
| 追加 | 主軸 `top_non_dropout_de_20` での 04/05/07/10/15/16 の再集計（統括判断 (2)(1)） | 完了 | `primary_axis_index.tsv`, `primary_axis_reaggregation.tsv`, `primary_axis_winner_comparison.tsv`, `de_axis/*.npz` |
| 訂正 | 提案手法判定のバグ修正（14 GenePert・15 scGenePT が判定 2・判定 3 の集計から脱落していた） | 完了（§6.2・§6.3・§5.2 の数値を更新） | `additive_advantage_by_metric.tsv.gz`, `nochange_discrimination.tsv.gz`, `perturbed_gene_exclusion.tsv` |

### 1.1 共通形式への予測値の書き出し

Phase 2/3 の保存済み予測を、**原著の発現空間・評価遺伝子のまま**、条件ごとの平均発現ベクトルとして
`results/phase4/metric_audit/preds/<NN>_<Method>.npz` に書き出した（18 ファイル = 17 論文 + 14 GenePert の Wessels データセット）。
各ファイルには実測条件平均、対照平均（train 範囲 / 評価用）、原著手法・原著比較手法・Additive-Single・Additive-Regression の
予測、適用可能フラグ、原著の Top-20 DE 遺伝子のインデックス、train 範囲の条件平均が入っている。
サイドカー `.json` に出典・split/seed・逸脱・未確認事項・Phase 3 との照合結果を記録した。

加法モデルは `scripts/rba_additive.py` を Phase 3 と同じ設定（主解析 = train のみ、`mode`、λ 選択）で再計算し、
**Phase 3 の条件別の値と一致することを全 pack で確認した**（最大絶対差 8e-17〜2.6e-6、float32 保存による丸めの範囲）。
原著手法側の予測も Phase 2/3 の尺度値と照合した（最大相対差 ≤3e-5）。詳細は各 `.json` の
`additive_recompute_check` / `model_prediction_check`、要約は `pack_consistency_checks.tsv`。

**原著の提案手法の予測が存在しない論文**（推測で埋めていない）:

| 論文 | 理由 |
|---|---|
| 06 GeneCompass | 事前学習済み埋め込みが非公開（2026-12-11 ユーザー判断）。比較手法 GEARS の予測のみ |
| 09 scLong | 本学習を実施していない（2026-12-16 ユーザー判断、1 run ≈173 GPU h）。No-Change と加法モデルのみ |
| 10 PertAdapt | 同上（seed1 ≈97 GPU h）。No-Change と加法モデルのみ |
| 11 TxPert | 実行不能（学習ループ・Norman 用設定が非公開）。原著の "General baseline" の予測のみ |

したがって §6・§7 の判定で「原著手法 vs 加法モデル」を評価できるのは **13 論文**（01, 02, 03, 04, 05, 07, 08, 12, 13, 14, 15, 16, 17。うち 14 は Norman と Wessels の 2 pack）である。

---

## 2. 棚卸しの結果（計画 §9.2.1）

`results/phase4/metric_audit/metric_inventory.tsv`（17 列 × 104 行）。1 行 = 1 論文の 1 尺度。
出典は論文の節・Figure/Table 番号と、公式コードのファイル名 + 関数名 + 行番号を全行に付した
（`source_code = unknown` は 104 行中 1 行のみ）。

### 2.1 尺度ファミリーの分布（論文単位）

| ファミリー | 論文数 | ファミリー | 論文数 |
|---|---|---|---|
| other（GI サブタイプの precision@k、Jaccard、誤方向数など） | 15 | normalized_mse | 4 |
| pearson_delta | 12 | spearman | 3 |
| mse | 10 | r2 / r2_delta / rmse / wasserstein / iwelbo | 各 1 |
| pearson（生発現） | 7 | | |
| gi_score | 6 | | |

### 2.2 評価単位と集計方法

- 評価単位: `condition_pseudobulk`（条件ごとの平均発現）が 71 行で支配的。細胞単位は 5 行、
  サブグループでプールするものが 4 行、残りは論文固有（摂動の順位付け、1 組合せ + その単独 2 条件、など）。
- 集計方法: mean 61 行、median 6 行、pooled 6 行、none 13 行、残りは論文固有の多段集計
  （例: 15 scGenePT「条件 → サブグループ → 学習 seed」、17 SAMS-VAE「細胞平均 → 参照 run との差 → 5 split の平均 ± SD」）。
- **集計方法の記述が論文本文にないものが多く、コードを読んで初めて確定した**（§2.4 の例を参照）。

### 2.3 尺度の選定根拠

**104 行中 85 行（82%）は、その尺度を選んだ理由が原著に明記されていない**（`paper_rationale = not_stated`）。
理由が明記されている 19 行の大半は「先行研究（GEARS）と同じ尺度を使う」という趣旨である。
例外として **04 scGPT の Supp. Table 9 は「生の Pearson は情報量が乏しい」と著者自身が明記している**。
にもかかわらず、scGPT の best epoch 選択は val の生発現 Pearson と Pearson_delta で行われている
（`docs/audits/04_scGPT.md` §9）。尺度の妥当性についての著者の認識が、モデル選択の実装に反映されていない例である。

### 2.4 同名尺度の定義差（計画が明示を求めた項目）

**(a) 「top-20 DE 遺伝子」は 4 種類ある。**

| 定義 | 使っている論文（主要尺度として） |
|---|---|
| `uns['top_non_dropout_de_20']`（dropout 遺伝子を除外） | 02 GEARS, 03 AttentionPert, 06 GeneCompass, 09 scLong |
| `uns['rank_genes_groups_cov_all'][:20]`（dropout 込み） | 04 scGPT, 05 scFoundation, 07 AIDO.Cell, 10 PertAdapt, 15 scGenePT, 16 SC-MAMBA2 |
| `uns['top_non_zero_de_20']` | 13 biolord |
| 上記から**摂動対象遺伝子を除いた 18–20 遺伝子** | 08 Scouter（`degs_all.pkl`） |
| 著者独自の 20 遺伝子リスト `uns['rank_genes_groups_cov']` | 01 CPA, 12 scLAMBDA |

**13 biolord では、同じ Figure の中で 2 種類が混在している**: biolord 自身の normalized MSE は
`top_non_zero_de_20`、比較手法 GEARS の `mse_de` は `rank_genes_groups_cov_all[:20]` で計算されている
（担当サブエージェントが両方の指標を再計算して確認。差は条件あたり最大 0.71/1.88）。
つまり原著の比較表は、手法ごとに異なる遺伝子集合の上で並べられている。
本監査では両方のインデックスを npz に収録し（`de20_idx` と `de20_idx_rank_genes_cov_all`）、
両方で再評価した（§6.4）。

**(b) normalized MSE の分母は「モデル」である。**
02 GEARS の Fig. 2f と 03 AttentionPert の rel-MSE(DE) は、**No-Perturb モデル（= 対照プロファイルを返すモデル）の MSE**
で割る。08 Scouter の NormMSE も No-Change 正規化、13 biolord は **GEARS の no-perturbation モデルのサブグループ平均 MSE**
で割る。いずれも「分散で割る」という通常の正規化ではない。
さらに 13 biolord は**平均の比（ratio of means）**であり、条件ごとの比の平均（mean of ratios）ではない。
この違いは結論を変えうる（§6.3）。一方 01 CPA の R² の分母は `y_true` の遺伝子間分散であり、別物である。

**(c) Pearson delta の delta の取り方。**
GEARS 系（02, 03, 04, 05, 06, 07, 09, 10, 13, 15, 16）は**全対照細胞の平均**を予測側・実測側の両方から引く。
11 TxPert は**バッチを合わせた対照**を引く（npz に `ctrl_eval_matched` として収録）。
12 scLAMBDA は `Model.ctrl_mean`（全対照細胞平均）、17 SAMS-VAE は ATE（平均処置効果）そのものを比較する。
予測側と実測側で同じ対照ベクトルを使う実装では、**MSE は対照の引き算に不変**であり、
`mse` と `mse_delta` は数値的に同一になる（本監査でも全 pack で一致した）。

**(d) 評価単位の違い。** 17 SAMS-VAE の ATE-Pearson は **摂動 × 遺伝子（33 × 5,000）を平坦化した 1 本の相関**であり、
条件ごとに相関を取って平均する他論文の Pearson とは別の統計量である。
03 AttentionPert の rel-MSE(DE) と 06 GeneCompass の Spearman もサブグループでプールする。
本監査では両方（条件別の平均・中央値と、平坦化プール）を計算し、`<尺度>__pooled_flat` として同じ順位表に並べた。

**(e) 同名「GI score」の定義差（加法モデルの評価に直結）。**
05 scFoundation の GI スコア（Fig. 5e）は、**単独摂動についても手法自身の予測値**を使って
二重摂動効果を単独効果に回帰する。純粋な加法予測ではこの回帰係数が設計上 (1,1) に固定されるため
magnitude ≡ √2 となり、PCC が定義できない。一方 08 Scouter の GI（SI Sec.3）は**単独摂動に実測値**を使うので退化しない。
**同じ名前の尺度が、一方では加法モデルに対して定義不能になる。** Phase 3 で 05 の C4 を
「判定不能（評価尺度が加法モデルに定義不能）」としたのはこの性質による。

**(f) 論文本文とコードの不一致。**
16 SC-MAMBA2 の Fig. 4a 凡例は「全 DE 遺伝子」と書いているが、コードは top-20 である。
14 GenePert の式 (4) の RMSE とコードの RMSE は一致しない。
06 GeneCompass の loss の記述（top20 MSE）と実装（GEARS の autofocus loss）も一致しない。
いずれも `metric_inventory.tsv` の `notes` に記録した。

---

## 3. 人工データによる診断（計画 §9.2.2）

出力: `synthetic_diagnostics.tsv`（26 行 = 2 test 条件 × 13 予測 × 全尺度、`__top3DE` 列付き）、
`synthetic_handchecks.tsv`（**手計算との照合 21 項目すべて一致**）。図: `figures/fig1_synthetic_metric_behaviour.{png,svg}`。

データ（整数なので期待値を手で検算できる。Notebook §2 に定義）:
ctrl = `[10, 8, 6, 4, 2, 0]`、δA = `[2, 0, −2, 0, 1, 0]`、δB = `[0, 2, 0, −2, 0, 1]`、δC = `[1, 1, 1, 1, 0, 0]`、
εAB = `[1, −1, 0, 0, 0, 0]`、εBC = `[0, 0, 2, 0, 0, 0]`。train = {ctrl, A, B, C, A+C}、test = {A+B, B+C}。

test 条件 A+B（真値 `[13, 9, 4, 2, 3, 1]`）での値:

| 予測 | MSE | 正規化 MSE | Pearson(生) | Pearson(delta) | R²(delta) | 向き一致率 | 効果の大きさ比 |
|---|---|---|---|---|---|---|---|
| 正解 | 0 | 0 | 1.000 | 1.000 | 1.000 | 1.00 | 1.00 |
| No-Change | 3.333 | **1.000** | **0.914** | 定義不能 | −0.034 | 0.00 | 0.00 |
| Train Mean | 1.807 | 0.542 | 0.953 | 0.902 | 0.439 | 0.83 | 0.35 |
| ランダム | 7.757 | 2.327 | 0.771 | −0.015 | −1.407 | 0.50 | 1.16 |
| 効果 0.5 倍 | 0.833 | 0.250 | 0.983 | **1.000** | 0.741 | 1.00 | 0.50 |
| 効果 2 倍 | 3.333 | **1.000** | 0.969 | **1.000** | −0.034 | 1.00 | 2.00 |
| 符号反転 | 13.333 | 4.000 | **0.582** | −1.000 | −3.138 | 0.00 | 1.00 |
| 主効果のみ（= 加法） | 0.333 | 0.100 | 0.991 | 0.947 | 0.897 | 1.00 | 0.95 |
| 非加法的効果のみ | 3.000 | 0.900 | 0.922 | 0.322 | 0.069 | 0.17 | 0.32 |
| 高発現 3 遺伝子のみ正解 | 1.000 | 0.300 | 0.974 | 0.830 | 0.690 | 0.50 | 0.84 |
| 低発現 3 遺伝子のみ正解 | 2.333 | 0.700 | 0.956 | 0.557 | 0.276 | 0.50 | 0.55 |
| Additive-Single | 0.333 | 0.100 | 0.991 | 0.947 | 0.897 | 1.00 | 0.95 |
| Additive-Regression | 0.333 | 0.100 | 0.991 | 0.947 | 0.897 | 1.00 | 0.95 |

1. **生の Pearson は摂動予測を評価できない。** 完全に符号が逆の予測でも 0.582、No-Change でも 0.914。
   わずか 6 遺伝子でこの値であり、遺伝子数が数千になると発現量の桁の広がりが支配的になりさらに 1 に近づく（§6.2 で実データ確認）。
2. **Pearson-delta は効果の大きさの誤りを検出できない。** 0.5 倍でも 2 倍でも 1.000。
   逆に正規化 MSE では「効果 2 倍」が **1.000 = No-Change とまったく同じ値**になる。
   すなわち「効果を 2 倍に過大評価する予測」と「何も予測しない予測」を正規化 MSE は区別できない。
   この 2 つを区別できるのは `magnitude_ratio`（0.5 / 2.0）だけである。
3. **No-Change は Pearson-delta が定義不能（NaN）**（差分の分散が 0）。相関系の尺度では No-Change を
   参照モデルとして使えないため、尺度の床を測るには MSE 系が必要である。
4. **加法モデル（主効果のみ）の誤差は、設計上ちょうど非加法的効果の分である**（MSE = 2/6、正規化 MSE = 0.1）。
   単独摂動が誤差なく観測されている人工データでは、Additive-Single・Additive-Regression は主効果のみの予測と厳密に一致した
   （Additive-Regression は λ = 0 が CV で選ばれ、デザイン行列がフルランクなので最小二乗解と一致）。
5. **高発現遺伝子だけを当てる予測は、低発現遺伝子だけを当てる予測より良く見える**（MSE 1.000 対 2.333）。
   MSE 系の尺度は発現量の大きい遺伝子に支配される。上位 DE 遺伝子に絞るとこの偏りはさらに強まる。

---

## 4. 公式評価関数と独自実装の照合（計画 §9.2.2）

### 4.1 公式実装の所在

`official_metric_impls.tsv`（`frag/<NN>_*_official_metric.json` を結合）。
17 論文で**合計 54 の公式実装を特定し、48 は実際に import して呼び出せることを確認した**（`importable = true`）。
6 件は import 不能（ノートブックのセル内、著者のハードコードされたパス、学習スクリプト内のインライン集計）。
**原著が報告している尺度のうち 47 件は、公開コードの中に実装を見つけられなかった**（`not_found`）。
代表例:
- 06 GeneCompass の deviation / 誤方向数 / Spearman（`plot_perturbation` は予測を pickle に落とすだけ）
- 12 scLAMBDA は**評価・作図コードが一切非公開**（Phase 3 が POT の `ot.emd2` で W2 を再実装）
- 16 SC-MAMBA2 の数値表（Supplement 未入手。図からの読み取り）
- 17 SAMS-VAE の Fig. 9 "naive linear model" の定義

### 4.2 数値照合

各論文の Conda 環境で公式関数を import して呼び出し、同じ入力（本監査の共通形式の条件平均）に対する値を
`scripts/rba_metrics.py` の独自実装と比較した。公式コードは読み取るのみで変更していない。
ヘルパーは `results/phase4/metric_audit/official_crosscheck.py`（Notebook が書き出す）。

**照合できた 11 論文（42 の尺度 × 論文の組合せ）はすべて一致した（最大絶対差 < 1e-5）。**

| 論文 | 環境 | 公式関数 | 照合した尺度 |
|---|---|---|---|
| 02 GEARS | rba-gears | `gears.inference.compute_metrics` | mse, mse_de, pearson, pearson_de |
| 03 AttentionPert | rba-attentionpert | `attnpert/inference.py: compute_metrics`（ファイルパス import） | 同上 |
| 04 scGPT | rba-scgpt | `scgpt.utils.compute_perturbation_metrics` | pearson, pearson_delta |
| 05 scFoundation | rba-scfoundation | fork `gears/inference.py: compute_metrics` | mse, mse_de, pearson, pearson_de |
| 06 GeneCompass | rba-genecompass | `geares`/`gears` `compute_metrics` | 同上 |
| 07 AIDO.Cell | rba-aido-cell | fork `compute_metrics` | 同上 |
| 09 scLong | rba-sclong | `gears_reduce.inference.compute_metrics` | 同上 |
| 10 PertAdapt | rba-pertadapt | fork `gears.inference.compute_metrics` | 同上 |
| 13 biolord | rba-biolord | `gears.inference.compute_metrics` | 同上 |
| 15 scGenePT | rba-scgenept | `gears.inference.compute_metrics` | 同上 |
| 16 SC-MAMBA2 | rba-sc-mamba2 | `gears.inference.compute_metrics` | 同上 |

最大絶対差は 1.5e-15〜1.8e-7 で、差の大半は npz の float32 保存に由来する。
**独自実装 `scripts/rba_metrics.py` の修正は不要だった**（`tests/` 53 件も合格。
`/data/conda/envs/rba-additive/bin/python -m pytest -q tests/`）。

**実行上の注意（記録）**: 04 scGPT の環境（`rba-scgpt`）では、照合用の子プロセスが
**TSV と完了 JSON を正しく書き出した後、インタプリタ終了時に segfault する**（返り値 139）。
再現性がある（`CUDA_VISIBLE_DEVICES=""` でも発生）ため、Notebook は成否を返り値ではなく
「完了 JSON が出力され、かつ TSV が存在するか」で判定するようにしてある
（返り値が非ゼロでも出力が完成した組合せは §4.4 のセルで別表として表示する）。
これを返り値だけで判定すると 04 scGPT の 2 行（pearson, pearson_delta）が照合表から欠落する。

**数値照合を実施しなかった 6 論文と理由**（推測で「一致」と書いていない）:

| 論文 | 理由 |
|---|---|
| 01 CPA | 公式 `cpa.api.API.evaluate_r2` は学習済みモデルオブジェクトを要求し、保存済み予測から呼べない。Phase 2 は公式経路で評価しており、本監査の予測は同じ `sklearn.metrics.r2_score` で照合済み（pack の `.json`、差 ≤2.7e-5） |
| 08 Scouter | 公式の集計が `Combine_Results.ipynb` のセル内にあり import できない（`importable = false`） |
| 11 TxPert | `gspp.metrics.pearson_delta` が AnnData と `pert` 引数を要求する。Phase 3 は原著の評価経路で加法予測を評価済み |
| 12 scLAMBDA | 原著に評価コードが存在しない |
| 14 GenePert | `GenePertExperiment.evaluate_performance_rowwise` が実験オブジェクトを要求する。Phase 2 は公式スクリプトを実行して照合済み |
| 17 SAMS-VAE | `eval.get_ate_metrics` が AnnData を要求する。Phase 3 は公式 `get_ate_metrics` に加法予測を差し込んで評価済み（`docs/audits/17_SAMS-VAE.md` §6） |

---

## 5. 実データの再評価（計画 §9.2.3）

18 pack × 条件 × 手法（原著手法・原著比較手法・Additive-Single・Additive-Regression・No-Change・Train Mean）×
4 つの評価遺伝子集合（`all` / `all_excl_perturbed` / `top20DE` / `top20DE_excl_perturbed`）×
12 の尺度 × 3 つの条件集合（全 test / Additive-Single 適用可能 / Additive-Regression 適用可能）×
2 つの集計（mean / median）+ 平坦化プール。

- 条件別の値: `real_reevaluation_per_condition.tsv.gz`（494,520 行）
- 集計値: `real_reevaluation.tsv.gz`（53,384 行。うち平坦化プールが 18,420 行）
- 順位: `metric_ranks.tsv.gz`（104,892 行）

参照モデル No-Change / Train Mean（計画 §5.3）を全 pack に追加した。
**原著尺度の値は Phase 2/3 と一致する**ことを確認済み（§1.1）。別尺度はすべて感度解析である。

### 5.1 非加法的効果限定の評価（`nonadditive_only_summary.tsv`）

Additive-Single が適用可能な条件に限り、目標 = y(P) − Additive-Single(P)（= 実測の非加法的効果 ε）、
予測 = 当該手法の予測 − Additive-Single(P) として評価した。
定義上、Additive-Single 自身の正規化 MSE は必ず 1.0、Pearson は定義不能（NaN）になる。

top-20 DE 遺伝子上の正規化 MSE（1 を下回れば「非加法的効果を予測できている」）:

| 論文 | 原著手法 | 原著手法の値 | Additive-Regression | n |
|---|---|---|---|---|
| 01 CPA | CPA | 6.14 | 0.89 | 131 |
| 02 GEARS | GEARS | 4.03 | 1.28 | 15 |
| 03 AttentionPert | AttentionPert | 1.63 | 0.68 | 14 |
| 04 scGPT | scGPT | 2.19（GEARS 3.40） | 0.67 | 14 |
| 05 scFoundation | scFoundation | 7.14（GEARS 4.99） | 0.68 | 9 |
| 06 GeneCompass | （GEARS のみ）4.83 | — | 1.29 | 15 |
| 07 AIDO.Cell | AIDO.Cell | 5.20（GEARS 10.90） | 0.68 | 9 |
| 08 Scouter | Scouter | 1.24 | 1.28 | 12 |
| 12 scLAMBDA | scLAMBDA | 3.04 | 0.73 | 17 |
| 13 biolord | biolord | 1.03 | 1.28 | 15 |
| 15 scGenePT | scGenePT_GO-all | 2.63（scGPT 3.55） | 0.67 | 14 |
| 16 SC-MAMBA2 | SC-MAMBA2 | 5.05 | 0.67 | 14 |

**非加法的効果に限ると、どの原著手法も正規化 MSE が 1 を下回らない**（最小は 13 biolord の 1.03、次いで 08 Scouter の 1.24）。
すなわち、どの手法も「非加法的効果はゼロである」と予測するより良い予測をしていない。
これは計画 §9.1 の **H4（現在の複雑なモデルが非加法的効果を学習できていない）を支持する所見**である。

**ただし 2 つの重要な留保がある（結論の過大解釈を避けるため明記する）**:
1. Additive-Regression が 1 を下回るのは「相互作用を学習したから」ではない。目標が Additive-Single を基準に
   定義されているため、**実測単独摂動平均のノイズを回帰で平滑化した分だけ**残差が減る。相互作用項は含んでいない（計画 §5.2）。
2. 非加法的効果に対する Pearson は、原著手法で 0.09–0.71、**No-Change でも 0.07–0.47 と正の値になる**。
   No-Change の残差は −(δA + δB) なので、非加法的効果が加法和と逆向き（部分加法性・飽和）であれば自動的に正の相関が出る。
   **「非加法的効果に対する相関が正」であることを「相互作用を捉えた」と読んではならない。**
3. **帰無水準（§7A.3）**: Phase 4E のシミュレーションでは、真の非加法的効果が**ちょうど 0** でも
   Additive-Regression の ε の R² が平均 0.415・最大 **0.583** に達する。この水準以下の正の相関・正の R² は、
   非加法的効果を学習した証拠にならない。本節で正規化 MSE を主指標にしたのはこのためである。

### 5.2 摂動対象遺伝子を含む場合と除外した場合

`perturbed_gene_exclusion.tsv`（5,328 行 = mean 2,664 + median 2,664。
§6.2 と同じ提案手法判定のバグ修正により 14 GenePert・15 scGenePT が加わって行数が増えた）。
**摂動対象遺伝子を評価から除くことで勝敗が変わったのは mean 集計で 12 件（0.5%）、median 集計を含めても 30 件（0.6%）** である。
該当は 07 AIDO.Cell の `magnitude_ratio`（top20DE で AIDO.Cell 1.044 → 除外時 1.103、Additive-Single 1.082 → 1.097。
1 に近いほうが勝ちなので勝者が入れ替わる）、12 scLAMBDA の `pearson_delta` / `spearman_delta`
（Additive-Single 0.952 → 0.958、scLAMBDA 0.952 → 0.964）、および median 集計での
02 GEARS `spearman_delta`・04 scGPT `magnitude_ratio`・07 AIDO.Cell `magnitude_ratio`・
14 GenePert `pearson_delta`・15 scGenePT `magnitude_ratio` である。差はいずれも 0.01–0.09 と小さい。
（修正前は 3,168 行・mean 6 件・計 14 件と報告していた。）
**摂動対象遺伝子の扱いは、本監査のコホートでは結論をほとんど変えない。**
なお 08 Scouter は原著の時点で DEG から摂動対象遺伝子を除いており（§2.4(a)）、この問題を回避している唯一の論文である。

---

## 6. §9.2.4 の 3 基準による判定

### 6.1 判定 1 — 「尺度に依存して順位が変わる」

> 原著尺度での順位と別尺度での順位が、点推定で入れ替わる。

原著の主要尺度（`primary_metric_mapping.tsv` の対応づけ）での順位を基準に、
別尺度 × 別の評価遺伝子集合での順位と比べ、**手法の対ごとに**順序が入れ替わるかを機械的に判定した。
`rank_changes.tsv.gz`（231,678 対）。

**全体で 28,136 対（12.1%）が入れ替わった。** 論文別（mean 集計・プールしたサブグループ・加法モデル適用可能な部分集合）:

| 論文 | 逆転率 | 論文 | 逆転率 |
|---|---|---|---|
| 01 CPA | 29.2% | 13 biolord | 7.2% |
| 05 scFoundation | 17.4% | 15 scGenePT | 6.8% |
| 08 Scouter | 15.1% | 14 GenePert | 5.7% |
| 07 AIDO.Cell | 14.4% | 17 SAMS-VAE | 5.2% |
| 12 scLAMBDA | 10.2% | 02 GEARS | 4.0% |
| 04 scGPT | 8.8% | 06 GeneCompass | 3.0% |
| 03 AttentionPert | 8.3% | 09 scLong | 2.8% |
| 16 SC-MAMBA2 | 7.7% | 10 PertAdapt | 2.2% |

**判定: 17 論文すべてで「尺度に依存して順位が変わる」に該当する**（逆転率 > 0）。
ただし逆転の大半は参照モデル（No-Change / Train Mean）や比較手法が絡む対であり、
原著手法と加法モデルの対に限った逆転は §6.2 に分けて示す（`rank_changes_additive_pairs.tsv.gz`、6,594 対）。

**逆転を最も多く引き起こす別尺度**は `magnitude_ratio`（効果の大きさ比）、`spearman_delta`、`pearson_raw`、
および平坦化プール版（`*__pooled_flat`）である。`magnitude_ratio` による逆転は解釈が明確で、
**加法モデルは効果の大きさを過大評価し（1.08–1.37）、原著手法は過小評価する（0.81–0.99）** 傾向がある。
MSE では加法モデルが勝つが「1 への近さ」では原著手法が勝つ、という構図である。

### 6.2 判定 3 — 「尺度が加法モデルに有利/不利」（加法モデルが不利になる尺度の探索）

> 加法モデルと原著手法の順位が、尺度の選択によって入れ替わる。**この項目は加法モデルが不利になる尺度の探索を含む。**

加法モデルの適用可能条件集合の上で（原著手法も同じ部分集合で再集計）、
**論文 × 加法モデル × 尺度 × 評価遺伝子集合の 2,520 通りを網羅的に探索した**（`additive_advantage_by_metric.tsv.gz`、
`agg_stat == "mean"` かつ `subgroup == "__pooled__"` の行）。
**加法モデルが負けたのは 510 通り（20.2%）**である。論文別（点推定、mean 集計）:

| 論文 | 加法モデル | 負けた尺度（抜粋） |
|---|---|---|
| 01 CPA | Single / Regression 両方 | r2_raw, r2_delta, spearman_delta, direction_concordance, frac_opposite_direction（各 5 尺度） |
| 03 AttentionPert | Single | magnitude_ratio |
| 04 scGPT | Single / Regression | magnitude_ratio |
| 07 AIDO.Cell | Single | magnitude_ratio |
| **08 Scouter** | **Single（15 尺度）** / Regression（5 尺度） | mse, mse_delta, normalized_mse_nochange, pearson_delta, spearman_delta, pearson_raw, magnitude_ratio ほか |
| 12 scLAMBDA | Single（6 尺度）/ Regression（2 尺度） | pearson_delta, spearman_delta, r2_delta, normalized_mse_nochange, direction_concordance |
| **13 biolord** | **Single（15 尺度）/ Regression（18 尺度）** | ほぼ全尺度（§6.4 の注意を参照） |
| **14 GenePert** | **Single（18 尺度）/ Regression（7 尺度）** | Single はほぼ全尺度（mse, rmse, mse_delta, normalized_mse_nochange, pearson_raw, pearson_delta, spearman_delta, r2_raw, r2_delta, direction_concordance, frac_opposite_direction, magnitude_ratio と pooled 版）。Regression は pooled 平坦化系 6 尺度と spearman_delta |
| 15 scGenePT | Single / Regression | magnitude_ratio |
| 16 SC-MAMBA2 | Single | magnitude_ratio |

**集計範囲の訂正（2026-12-22）**: この表と上の件数は、2026-12-22 に発見したバグを修正した後の値である。
提案手法の判定が pack の `.json` の `method` 名との**完全一致**だったため、
予測名が `GenePert_GPT-4` / `GenePert_GPT-3.5`（14）、`scGenePT_GO-all` / `scGenePT_NCBI+UniProt`（15）の
2 論文が、判定 3 と判定 2 の集計から**丸ごと抜け落ちていた**。
`is_proposed()` を「`method` 名と完全一致、または `<method 名>_<変種名>`」に修正し、変種ごとに比較するようにした
（追加 seed の予測は `split_aux()` で分離済みなのでここには入らない）。
**修正前: 1,512 通り中 189 通り（12.5%）・11 論文 → 修正後: 2,520 通り中 510 通り（20.2%）・13 論文。**
判定基準そのものは変更していない（計画 §9.2.4 のまま。網羅範囲の欠落を直しただけである）。
判定 2（§6.3）も同じ修正で対象論文が 11 → 13 本になった。

**加法モデルが不利になる尺度として明確に同定できたもの**:

1. **`magnitude_ratio`（効果の大きさ比、1 に近いほど良い）** — 8 論文（03, 04, 07, 08, 13, 14, 15, 16）で加法モデルが負ける。
   加法モデルは単独効果を足すため効果を過大評価し、深層モデルは平均へ縮小する。
   MSE では縮小のほうが不利だが、「1 への近さ」では過大評価のほうが不利になる。
2. **W2（2-Wasserstein、12 scLAMBDA の原著定義）** — §7 で詳述。決定論的な平均予測に構造的な不利を与える。
3. **GI スコア（05 scFoundation の定義）** — 純粋な加法予測に対して**定義できない**（§2.4(e)）。
4. **非加法的効果限定の評価** — Additive-Single の正規化 MSE は定義上 1.0、Pearson は定義不能。
   複雑なモデルが 1 を下回ればそこで必ず勝てる（本コホートでは下回った手法は無かった。§5.1）。
5. **評価遺伝子を「加法予測が外す遺伝子」で選ぶ尺度** — 02 GEARS の ED Fig. 6a（非加法遺伝子上の MSE）と
   03 AttentionPert の MSE(NAG) は、**素朴な加法予測からの乖離が大きい遺伝子を評価対象として選ぶ**。
   **§7A.4 で再計算した（統括判断 (1)）。** 同じ手法・同じ条件集合でも、評価遺伝子の選び方だけで
   Additive-Single の勝敗が逆転する（02: 0.0464 対 GEARS 0.1516 → 0.1205 対 0.0958）。
   Additive-Regression はどの選び方でも原著手法に勝つ。
6. **01 CPA における順位・向き系の尺度** — R²、Spearman-delta、向き一致率で CPA が加法モデルを上回る。
   CPA の評価は全 131 OOD 組合せ（適用率 100%）なので、部分集合による偏りはない。

**判定: 「尺度の選択によって加法モデルと原著手法の順位が入れ替わる」は 10 論文で成立する**
（01, 03, 04, 07, 08, 12, 13, 14, 15, 16）。残る 3 論文（02, 05, 17）では、
`additive_advantage_by_metric.tsv.gz` が探索した 12 尺度 × 4 遺伝子集合の範囲では加法モデルが勝った。
**ただし §7A.4 で原著の非加法遺伝子選択を再計算した結果、02 GEARS も Additive-Single に限れば逆転する**
（原著の主要尺度では Additive-Single が GEARS の 3.3 倍良いが、ED Fig. 6a の遺伝子選択では GEARS が勝つ）。
したがって**評価遺伝子の選び方まで含めると 11 論文**（01, 02, 03, 04, 07, 08, 12, 13, 14, 15, 16）で順位が入れ替わる。
とくに **14 GenePert は Additive-Single に対してほぼ全尺度で勝っている**（18 尺度）点が修正後に明らかになった
（Phase 3 の 14 の判定「評価尺度によって異なる（Single）/ 逆転（Regression）」と整合する）。
**加法モデルが有利になる尺度だけを選んだわけではないことを示すため、負けた 510 通りを
`additive_advantage_by_metric.tsv.gz` に、§7A.4 の全遺伝子集合を `nonadditive_gene_selection.tsv` に
すべて残している。**

### 6.3 判定 2 — 「尺度が性能を区別できない」

> No-Change 予測が当該尺度で、原著手法の値の 90% 以上のスコアを得る。

**操作化**（事前登録の基準を数値化したもの。基準自体は変更していない）: 大きいほど良い尺度は `NoChange / A`、
小さいほど良い尺度は `A / NoChange` を比とし、`>= 0.90` を該当とする。`magnitude_ratio` は向きが定義できないので対象外。
符号が異なり比が解釈できない場合は `ratio_interpretable = False` として判定から除く。
出力は `nochange_discrimination.tsv.gz`、図は `figures/fig2_nochange_ratio_by_metric.{png,svg}`。

**(a) 生の Pearson と生の R² は、全 13 論文で No-Change と原著手法を区別できない（該当率 100%）。**

サブグループ平均（全 test 条件・全遺伝子、`agg_stat = mean`、各論文の代表的な提案手法）:

| 論文 | 原著手法の pearson_raw（全遺伝子） | No-Change | 比 |
|---|---|---|---|
| 01 CPA | 0.9928 | 0.9829 | 0.990 |
| 02 GEARS | 0.9876 | 0.9793 | 0.992 |
| 03 AttentionPert | 0.9840 | 0.9820 | 0.998 |
| 04 scGPT | 0.9890 | 0.9820 | 0.993 |
| **05 scFoundation** | 0.9753 | **0.9883** | **1.013（No-Change のほうが良い）** |
| **07 AIDO.Cell** | 0.9733 | **0.9883** | **1.015（No-Change のほうが良い）** |
| 08 Scouter | 0.9891 | 0.9762 | 0.987 |
| 12 scLAMBDA | 0.9921 | 0.9848 | 0.993 |
| 13 biolord | 0.9893 | 0.9793 | 0.990 |
| 14 GenePert（GPT-4） | 0.9929 | 0.9736 | 0.981 |
| 15 scGenePT（GO-all） | 0.9888 | 0.9820 | 0.993 |
| 16 SC-MAMBA2 | 0.9860 | 0.9820 | 0.996 |
| 17 SAMS-VAE | 0.9926 | 0.9850 | 0.992 |

生の Pearson は 7 論文で副次尺度として報告されている（§2.1）。
人工データ（6 遺伝子で 0.914、§3）で予想されたとおり、遺伝子数が数千になると No-Change ですら 0.98 を超える。

**(b) 上位 DE 遺伝子に絞った MSE 系は区別できる。** 原著の主要尺度である `mse`（top-20 DE）では
比は 0.11–0.66 で、どの論文も該当しない（No-Change は原著手法より明確に悪い）。
**原著が上位 DE 遺伝子上の MSE / Pearson-delta を主要尺度に選んだこと自体は、この基準では妥当である。**

**(c) 集計方法（平均の比 vs 比の平均）で判定が反転する。**
`normalized_mse_nochange`（条件ごとに No-Change の MSE で割ってから平均 = mean of ratios）を
全 test 条件 × top-20 DE で計算すると、**05 scFoundation は 1.68、07 AIDO.Cell は 1.82** となり、
No-Change より悪い（該当）。同じ条件集合で MSE の平均を比べると 0.193 対 0.380、0.178 対 0.380 で
原著手法のほうが良い（非該当）。少数の条件で No-Change の MSE が極端に小さいと比が発散するためである。
13 biolord の原著定義は**平均の比**であり、この発散を避けている（§2.4(b)）。
**どちらが「正しい」かは事前に決められないが、論文間で定義が違うまま数値を並べてはならない。**

**(d) 退化した評価遺伝子による区別不能（§7A.1b）。** 上位 20 DE の真値がその条件で全細胞ゼロになる条件
（6 論文で 4–15 条件）に限ると、**8 pack 中 7 pack で No-Change が原著手法より良い MSE を得る**
（例: 06 GeneCompass で GEARS 0.0643 対 No-Change 0.0019 = 34 倍、07 AIDO.Cell で 11.3 倍）。
これは判定 2 のもっとも明確な事例である。原著もこの状態で集計していた（§7A.1c）。

**(e) NaN → 0 置換（§7A.2）。** 11 論文の公式評価コードは、計算不能な Pearson を 0 として平均に混ぜる。
本監査の 15 pack では、この置換の対象になるのは **No-Change / No-Perturb / Ctrl の参照モデルのみ（全条件）**
であり、学習済み手法では 1 件も起きない。比較の床だけが「相関 0」に固定される。

全体では、原著手法と No-Change を比べた 8,624 の組合せ（論文 × サブグループ × 遺伝子集合 × 尺度 × 集計統計量）のうち
**2,267（26.3%）が該当**した（mean 集計のみでは 4,312 中 1,151 = 26.7%）。
これは §6.2 と同じ「提案手法の判定が完全一致だった」バグの修正後の値である
（修正前は 11 論文・2,688 組合せ中 783 = 29% と報告していた。14 GenePert と 15 scGenePT が抜け落ちていた）。

### 6.4 判定に対する重要な留保

**本節の判定は Claim Audit（計画 §8）を更新しない。** 理由:

1. **本監査の pack は原著の split/seed を 1 つだけ使っている**（計画の抽出仕様どおり）。Phase 3 の判定は複数 split・
   複数 seed をまとめたものである。例として 13 biolord の seen2 では、Phase 3 の 5 split 集計で
   biolord 0.0964 / Additive-Regression 0.0674（加法が良い）だが、本監査の split 1 単独・mean of ratios では
   biolord 0.0770 / Additive-Regression 0.0917（biolord が良い）となる。
   **これは矛盾ではなく、集計範囲の違いである**（`results/13_biolord/normalized_mse_summary.tsv` と照合して確認）。
   §6.2 の「13 biolord でほぼ全尺度で加法が負ける」は split 1 のみの所見であり、Claim Audit の判定ではない。
2. **不確かさを付けていない。** §6 の判定はすべて点推定である（計画 §9.2.4 が「点推定で入れ替わる」と定めている）。
   信頼区間付きの判定は Phase 3 の `results/NN_*/claims*.tsv` にある。
3. **15 scGenePT・16 SC-MAMBA2 は代表 seed 1 本を使っている。** seed 感度解析（`seed_sensitivity.tsv`）では
   15 scGenePT の seen 2/2 Pearson ΔTop20 は 5 seed で 0.789–0.910 に分布し、scGPT と scGenePT の範囲は重なるが、
   加法モデル（0.967–0.970）はすべての seed の上にある。**seed の選択は加法モデルとの順位を変えない。**

---

## 7. 分布予測の扱い（計画 §9.2.6）

### 7.1 人工データ（低次元）

`synthetic_distribution_diagnostics.tsv`、図 `figures/fig4_w2_vs_mean_mse.{png,svg}`。
400 細胞 × 6 遺伝子、遺伝子ごとに独立な正規分布。

| 予測 | W2（遺伝子ごとの平均） | 条件平均の MSE |
|---|---|---|
| 正しい分布からの生成 | 0.181 | 0.0047 |
| 対照細胞 + 加法効果シフト | 0.214 | 0.0280 |
| 生成モデル（平均が 50% 過小） | 0.876 | 0.8705 |
| **決定論的予測（平均が厳密に正解）** | **1.301** | **6.7e-28** |
| 決定論的予測（加法モデルの平均） | 1.304 | 0.0071 |
| No-Change（対照細胞そのまま） | 1.694 | 3.2139 |

平均が**厳密に正しい**決定論的予測が、平均が 50% 過小な生成モデルより W2 で悪い（1.301 対 0.876）。
計画 §9.2.6 のとおり、決定論的な平均予測と生成モデルを W2 で無条件に比較してはならない。

### 7.2 実データ（12 scLAMBDA、副次解析）

12 scLAMBDA は細胞レベルの予測分布が保存されている唯一の論文である（条件あたり 100 細胞）。
原著定義の W2（√emd2、二乗ユークリッドコスト、5,044 遺伝子、n = m = 100。最適輸送は等サイズなので割当問題で厳密に解いた）で、
Additive-Single 適用可能な 17 条件（split seed 0）を評価した（`distribution_baseline_summary.tsv`）。

| 予測 | W2（原著定義） | W2（遺伝子ごと） | 条件平均の MSE |
|---|---|---|---|
| scLAMBDA（生成細胞） | 13.45 | 0.0781 | 0.00133 |
| 参照: 真の平均に一点集中（決定論的予測の下限） | 13.90 | 0.0921 | 0 |
| 決定論的: Additive-Regression の平均 | 14.03 | 0.0931 | 0.00077 |
| 決定論的: Additive-Single の平均 | 14.07 | 0.0933 | 0.00104 |
| **分布予測ベースライン: 対照細胞 + Additive-Regression のシフト** | **16.95** | **0.0476** | 0.00105 |
| 分布予測ベースライン: 対照細胞 + Additive-Single のシフト | 17.00 | 0.0482 | 0.00137 |
| No-Change（対照細胞そのまま） | 17.58 | 0.0523 | 0.00579 |
| 参考: **同じ条件の独立な実細胞 100 個**（Phase 3 で計算） | **≈17.6** | — | — |

**低次元の人工データとは逆の結果になった。** 5,044 次元では、正しい分散を持つ点群はむしろ真の点群から
L2 距離が遠くなる（次元の呪い）。その結果、**原著定義の W2 は分散を過小にした予測を有利にする**。

決定的な根拠は参照値である: **真の分布からの標本そのもの（同じ条件の独立な実細胞 100 個）が W2 ≈ 17.6 であり、
scLAMBDA の 13.4 より悪い**（`results/12_scLAMBDA/w2_reference_check.tsv` の `other_true_cells` 列、13 条件）。
17.6 より小さい W2 は、真の分布を正しく再現することでは達成できず、分散を過小にすることでしか達成できない。
また「真の平均に一点集中させた予測」（= 達成可能な最良の決定論的予測）でも 13.90 であり、
**scLAMBDA の 13.45 はこの下限を下回っている**。

したがって、計画 §9.2.6 が想定した「学習範囲の対照細胞の分布を加法的効果でシフトさせた分布予測ベースライン」は、
**この尺度では加法モデルを救わない**（16.95–17.00 で、決定論的な平均予測 14.03–14.07 より悪い）。
「加法モデルを分布予測に拡張すれば W2 の不利が解消する」という解釈は、本監査では**支持されなかった**。
一方、**遺伝子ごとの 1 次元 W2 では順位が完全に逆転し、分布予測ベースラインが最良（0.0476）になる。**
W2 の順位は、多変量で測るか遺伝子ごとに測るかで入れ替わる。

**この所見は、Phase 3 の 12 scLAMBDA の判定「W2 では優位性縮小（B\* の選び方では維持）」を否定するものではない。**
原著条件での判定はそのまま残し、本節は尺度の性質についての副解析である（`docs/audits/12_scLAMBDA.md` §6.3 の
較正結果と整合する）。

---

## 7A. 追加監査（統括からの所見 1–3、判断 (1)(2)、および退化条件の追加確認）

Notebook §7A。他フェーズの調査から回ってきた 3 件の所見と、統括判断 (1) の再計算を実施した。

### 7A.1 退化した評価遺伝子 — 上位 20 DE の真値が「その条件で全細胞ゼロ」になる条件

18 pack すべてを走査した（`degenerate_de_scan.tsv`、条件単位は `degenerate_de_conditions.tsv`）。
**これは DE 遺伝子リストの選び方そのものに起因し、同じデータでもリストを変えると消える。**

| pack | 評価遺伝子リスト | 遺伝子数 | 退化条件 / 評価条件 | 退化遺伝子上の対照平均 |
|---|---|---|---|---|
| 02 GEARS | `top_non_dropout_de_20` | 5,045 | **0 / 107** | — |
| 03 AttentionPert | `top_non_dropout_de_20` | 5,045 | **0 / 116** | — |
| 09 scLong | `top_non_dropout_de_20` | 5,045 | **0 / 116** | — |
| 13 biolord（自分の尺度） | `top_non_zero_de_20` | 5,045 | **0 / 107** | — |
| 08 Scouter | `degs_all`（摂動対象遺伝子を除外） | 5,045 | **0 / 47** | — |
| 12 scLAMBDA | 著者の 20 遺伝子リスト | 5,044 | **0 / 99** | — |
| 06 GeneCompass（本監査の評価に使った `de20_idx`） | `rank_genes_groups_cov_all[:20]` | 3,040 | 4 / 107 | 0.036–0.041 |
| 06 GeneCompass（原著の主要尺度 `mse_de` 側） | `top_non_dropout_de_20` | 3,040 | **0 / 107** | — |
| 13 biolord（比較手法 GEARS 側） | `rank_genes_groups_cov_all[:20]` | 5,045 | 6 / 107 | 0.010–0.045 |
| 04 scGPT | `rank_genes_groups_cov_all[:20]` | 5,045 | 8 / 116 | 0.010–0.045 |
| 15 scGenePT | 同上 | 5,045 | 8 / 116 | 0.010–0.045 |
| 16 SC-MAMBA2 | 同上 | 5,045 | 8 / 116 | 0.010–0.045 |
| 01 CPA | `rank_genes_groups_cov`（CPA 独自 20 遺伝子） | 5,000 | 11 / 131 | 0.014–0.036 |
| **05 scFoundation** | `rank_genes_groups_cov_all[:20]` | 19,264 | **15 / 109** | 0.015–0.103 |
| **07 AIDO.Cell** | 同上 | 19,264 | **15 / 109** | 0.015–0.103 |
| **10 PertAdapt** | 同上 | 19,264 | **15 / 109** | 0.015–0.103 |

**確認できた事実**:

**DE インデックスを持たない 4 pack**（11 TxPert / 14 GenePert × 2 / 17 SAMS-VAE）は、主要尺度が全遺伝子上の
Pearson-delta・RMSE・ATE-Pearson であり、上位 20 DE による評価を行わないため**本項の対象外**である（退化の有無は未確認）。

1. **統括の所見 1 を独立に再現した。** 05 scFoundation / 07 AIDO.Cell に加え、**10 PertAdapt でも同一の 15 条件**が退化する
   （3 論文とも scFoundation 版 19,264 遺伝子の h5ad を使い、同じ DE リストを参照するため）。
2. **退化を決めているのは遺伝子空間ではなく「どの DE リストを使うか」である（統括への訂正事項）。**
   統括からは Phase 4D の結果（`results/phase4/noise_ceiling/degenerate_de_check_gears.tsv`、全 236 条件で 0 件）に基づき
   「GEARS 空間で評価する論文（03, 04, 16 など）はこの問題の影響を受けない」との整理を受けた。
   しかし**同一 pack・同一の 5,045 遺伝子空間で 2 つの DE キーを直接比較すると結果が分かれる**:

   | DE キー（GEARS 版 Norman、5,045 遺伝子。04 scGPT の pack と配布 h5ad で照合） | 退化条件 |
   |---|---|
   | `uns['top_non_dropout_de_20']` | **0 / 116** |
   | `uns['rank_genes_groups_cov_all'][:20]` | **8 / 116** |

   同じ条件 `JUN+CEBPB` で、`rank_genes_groups_cov_all[:20]` の 20 遺伝子は真値（条件平均）の和が厳密に 0、
   `top_non_dropout_de_20` の 20 遺伝子は和が 25.6 である。
   **したがって、GEARS 空間でも `rank_genes_groups_cov_all[:20]` を使う 04 scGPT・15 scGenePT・16 SC-MAMBA2 は
   退化条件 8 件の影響を受ける。** Phase 4D の確認は `top_non_dropout_de_20` を見たものと解され、
   本監査の結果と矛盾しない（見ている DE リストが違う）。
   03 AttentionPert は `top_non_dropout_de_20` を使うため、統括の整理どおり影響を受けない。
3. **HVG 選択は退化を防がない。** 統括からの残課題（01 CPA 版・12 scLAMBDA 版・13 biolord 版・17 SAMS-VAE 版・
   10 PertAdapt 版）への回答:
   **01 CPA（5,000 HVG + 独自 20 遺伝子リスト）= 11 / 131 条件が退化**、12 scLAMBDA（5,044 遺伝子、著者リスト）= 0 件、
   13 biolord（`top_non_zero_de_20`）= 0 件（ただし比較手法 GEARS 側のリストでは 6 件）、
   10 PertAdapt（19,264 遺伝子）= 15 件、17 SAMS-VAE = 上位 20 DE を使わないため対象外。
   **HVG に絞っても、DE リストの作り方次第で退化は起きる**（01 CPA がその例）。
4. **退化を回避している評価遺伝子リストが存在する。** `top_non_dropout_de_20`（02/03/06/09。
   06 GeneCompass は原著の主要尺度 `mse_de` がこのリストを使うため退化 0 件だが、
   本監査が §4–§6 の再評価に用いた `de20_idx` は `rank_genes_groups_cov_all[:20]` であり 4 件退化する。
   pack には両方のインデックスが収録されている）、
   `top_non_zero_de_20`（13 自身）、`degs_all`（08）、12 scLAMBDA の著者リストは**退化条件 0 件**である。
   したがってこれは「データの問題」ではなく「`rank_genes_groups_cov_all` をそのまま上位 20 で切ったこと」の問題である。
   `top_non_dropout_de_20` は dropout 遺伝子を除くことで、`top_non_zero_de_20` は非ゼロ条件を課すことで、
   `degs_all` は摂動対象遺伝子を除くことで、それぞれ退化を回避している。
5. **13 biolord では退化が比較の非対称性を悪化させる。** §2.4(a) で記録した「手法ごとに異なる DE 集合」の帰結として、
   biolord 自身は退化 0 件の `top_non_zero_de_20`、比較手法 GEARS は退化 6 件の `rank_genes_groups_cov_all[:20]`
   で採点されている。
6. **遺伝子数が多いほど退化条件が増える。** 同じ `rank_genes_groups_cov_all[:20]` でも、
   19,264 遺伝子版（05/07/10）で 15 件、5,045 遺伝子版（04/15/16）で 8 件、
   3,040 遺伝子版（06 GeneCompass）で 4 件である。
   K562 で発現しない遺伝子を含む空間ほど、低発現遺伝子が上位 DE に入りやすい。
7. **退化は二値ではなく連続量である（Phase 4D の所見を引用）。** Phase 4D は 05/07 の 109 条件について
   上位 20 DE のうち全細胞ゼロの遺伝子数を数え、**半数以上がゼロの条件が 37 件**あることを示した
   （`results/phase4/noise_ceiling/degenerate_de_exclusion.tsv`, `docs/phase4d_noise_ceiling.md` §5.5。
   combo_seen2 でも `FOXA3+FOXL2` 20/20、`FOSB+CEBPE` 19/20、`FOXA1+FOXL2` 18/20、`DUSP9+SNAI1` 13/20）。
   本監査が数えたのは「20 遺伝子すべてが退化した条件」のみであり、**上表の退化条件数は下限である**。
8. **Phase 4D の除外前後の数値（引用）**: 退化条件を除くと、加法モデルの残差 MSE のうち測定ノイズで
   説明できる割合は **2.4–9.5% → 2.4–7.5%**（半数以上ゼロの条件も除くと 2.4–5.1%）に下がる
   （出典: `docs/phase4d_noise_ceiling.md` §5.5、`results/phase4/noise_ceiling/ceiling_summary_scfoundation_nondegenerate.tsv`）。
   **退化条件を含めた値が最も楽観的な上側の見積もりだった。** 本監査では再計算していない（4D の値をそのまま引用）。

### 7A.1b 判定 2 の決定的事例 — 退化条件で No-Change がほぼ満点を取る

真値が厳密に 0 なので、**ゼロに近い予測ほど MSE が小さくなる**。退化条件のみで上位 20 DE 上の MSE を計算した
（`degenerate_de_nochange_evidence.tsv`）:

| pack（評価遺伝子リスト） | 原著手法 | No-Change | 加法モデル | 退化条件で No-Change が原著手法を上回るか |
|---|---|---|---|---|
| 05 scFoundation | scFoundation **0.02477** | **0.00281** | Add-Single 0.00049 / Add-Reg 0.00047 | **はい（8.8 倍）** |
| 07 AIDO.Cell | AIDO.Cell **0.03183** | **0.00281** | Add-Single 0.00049 / Add-Reg 0.00047 | **はい（11.3 倍）** |
| 06 GeneCompass（GEARS のみ、`cov_all[:20]` 上） | GEARS **0.06427** | **0.00189** | — | **はい（34 倍）** |
| 13 biolord（GEARS 側リスト） | biolord 0.00272 | **0.00154** | — | **はい** |
| 16 SC-MAMBA2 | SC-MAMBA2 0.00167 | **0.00126** | — | **はい** |
| 04 scGPT | scGPT 0.00190 | **0.00126** | — | **はい** |
| 15 scGenePT | scGenePT_GO-all 0.00212 | **0.00126** | — | **はい** |
| 01 CPA | CPA **0.00001** | 0.00077 | Add-Single 0.00085 | いいえ（CPA が 76 倍良い） |

**8 pack 中 7 pack で、退化条件では No-Change が原著手法より良い。** 残る 01 CPA は逆方向の極端な例で、
CPA は退化条件でほぼ厳密にゼロを予測するため MSE 1.0e-5 という、他のどの条件でもありえない値を得る。
いずれの向きでも、**これらの条件で測られているのは予測性能ではなく「ゼロをどれだけゼロと出すか」である。**

集計値への寄与（全評価条件の上位 20 DE 上の平均 MSE、退化条件を除いたときの変化）:

| pack | 手法 | 全条件 | 退化除外 | 変化 |
|---|---|---|---|---|
| 05 scFoundation | scFoundation | 0.19301 | 0.21985 | **+13.9%** |
| 05 scFoundation | No-Change | 0.38048 | 0.44075 | +15.8% |
| 07 AIDO.Cell | AIDO.Cell | 0.17761 | 0.20087 | **+13.1%** |
| 01 CPA | CPA | 0.13292 | 0.14510 | +9.2% |
| 04 scGPT | scGPT | 0.18315 | 0.19658 | +7.3% |
| 15 scGenePT | scGenePT_GO-all | 0.18381 | 0.19726 | +7.3% |
| 16 SC-MAMBA2 | SC-MAMBA2 | 0.29613 | 0.31794 | +7.4% |
| 13 biolord | biolord（GEARS 側リスト） | 0.15009 | 0.15885 | +5.8% |
| 06 GeneCompass | GEARS | 0.18014 | 0.18464 | +2.5% |

05 scFoundation の値（0.19301 → 0.21985）は統括から提示された数値（0.1930 → 0.2199）と一致する。
**全手法が同じ方向に悪化するため、順位は変わらない**（統括の報告と同じ結論）。
影響するのは「報告値の絶対水準」と「原著の報告値との一致判定」である。

### 7A.1c 原著もこの状態で集計していた（記録）

統括から提示された根拠を記録する: 05 scFoundation の `Plot.ipynb` cell 68 の保存出力に、
**JUN+CEBPB・CEBPB+CEBPA・JUN+CEBPA の `pearson_de` が `0.000000`** と表示されている。
これは §7A.2 の NaN → 0 置換の結果であり、**原著の報告値自体がこれらの退化条件を含んでいる**ことを意味する。
本監査が「退化条件を除外した値」を主解析にしないのはこのためである（原著の集計を変えてしまう）。
除外した値は上表のとおり感度解析として併記する。

### 7A.1d 退化条件は Phase 3 の Claim Audit の判定を変えない（統括依頼の確認、2026-12-22）

§7A.1 の訂正（04 scGPT・15 scGenePT・16 SC-MAMBA2 も `rank_genes_groups_cov_all[:20]` を使うため
8 / 116 条件が退化する）を受け、統括からこの 3 本について
**退化条件を除外すると Phase 3 の Claim Audit の判定が変わるか**の確認を依頼された。
既存の予測値（`results/phase4/metric_audit/preds/`）の `subgroup` 配列で確認した結果を記録する
（出典: `degenerate_de_conditions.tsv` の `subgroup` 列。3 本とも同じ split・同じ 8 条件）。

| 退化条件 | 04 scGPT | 15 scGenePT | 16 SC-MAMBA2 |
|---|---|---|---|
| C3orf72+FOXL2 | combo_seen0 | combo_seen0 | Seen0 |
| CBL+UBASH3A | combo_seen1 | combo_seen1 | Seen1 |
| JUN+CEBPB | combo_seen1 | combo_seen1 | Seen1 |
| PLK4+STIL | combo_seen1 | combo_seen1 | Seen1 |
| ZBTB10+DLX2 | combo_seen1 | combo_seen1 | Seen1 |
| ZBTB10+SNAI1 | combo_seen1 | combo_seen1 | Seen1 |
| PLK4+ctrl | unseen_single | unseen_single | Single Unseen |
| ctrl+CDKN1B | unseen_single | unseen_single | Single Unseen |
| **combo_seen2（= Seen2）に入る件数** | **0 / 18** | **0 / 18** | **0 / 18** |

**結論: 判定に影響なし。** 3 本の Phase 3 Claim Audit の主要評価単位はいずれも combo_seen2 / Seen2 のみであり
（`docs/phase3_report.md` の claim audit 表: 04「combo_seen2・Pearson_delta (+de)」, 15「seen 2/2・Pearson ΔTop20」,
16「Seen2」）、退化 8 条件は combo_seen0 に 1 件・combo_seen1 に 5 件・unseen_single に 2 件で、
**combo_seen2 には 1 件も入らない**。したがって退化条件を除外しても 04・15 の「逆転」判定、
16 の「判定不能（再現不能）」判定はいずれも変化しない。再集計は行っていない（除外対象が 0 件のため不要）。

付記 3 点:
- **統括エージェントが独立に同じ突合を行っており（§12）、結果は一致する。**
  本節の `degenerate_de_subgroup_breakdown.tsv`（Notebook 生成、全 18 pack × 全 DE リスト）と
  統括の `degenerate_de_by_subgroup.tsv`（統括が `degenerate_de_conditions.tsv` から直接集計）を突合したところ、
  **両表で件数が食い違う行は 0 件**である（01 CPA のみ、サブグループ区分を持たないため
  統括の表では「区分なし 11 件」、本節の表では `subgroup` が `n/a` の 1 行として現れる形式差がある）。
  全 pack を対象とする広い表は §12 を参照されたい（05・07・10 は combo_seen2 に 1 件
  （`FOXA3+FOXL2`）が入るが、各論文担当の除外版計算により「逆転」判定は不変であることが §12.1 に記録されている）。
- 統括の依頼文では 3 本とも「逆転」判定とされていたが、`docs/phase3_report.md` の claim audit 表では
  **16 SC-MAMBA2 は「判定不能（再現不能）」**である（04・15 が「逆転」）。いずれにせよ結論は変わらない。
- 退化は combo_seen0 / combo_seen1 / unseen_single の集計値には影響する（§7A.1b の全条件平均 +7.3–7.4%）。
  Phase 3 の Claim Audit がこれらのサブグループを主要評価単位にしている論文
  （例: 02 GEARS の 0/2 unseen、07 AIDO.Cell の Table 4 の 0/2 Unseen 列）では影響しうる。
  07 については統括判断 (1) のとおり Phase 5 で感度解析として併記される（2/2 Unseen で −1.4% → +31.4%）。
  02 GEARS は `top_non_dropout_de_20` を使うため退化 0 件で影響しない。

### 7A.1e 19,264 遺伝子空間でも `top_non_dropout_de_20` なら退化しない（訂正の補強）

上の確認のついでに、§7A.1 の訂正（退化は遺伝子空間ではなく DE リストの作り方で決まる）を
19,264 遺伝子空間でも確かめた（`degenerate_de_nondropout_19264.tsv`）。
05/07/10 が使う h5ad の `uns` には `rank_genes_groups_cov_all` と `top_non_dropout_de_20` の**両方**が入っている
（`uns` のキー: `log1p`, `non_dropout_gene_idx`, `non_zeros_gene_idx`, `rank_genes_groups_cov_all`,
`top_non_dropout_de_20`, `top_non_zero_de_20`。
出典: `/data/rba/processed/05_scFoundation/data/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount.h5ad`）。

| pack（19,264 遺伝子） | `rank_genes_groups_cov_all[:20]`（原著が使用） | `top_non_dropout_de_20`（同じ h5ad 内に存在） |
|---|---|---|
| 05 scFoundation | **15 / 109 条件が退化** | **0 / 109** |
| 07 AIDO.Cell | **15 / 109 条件が退化** | **0 / 109** |
| 10 PertAdapt | **15 / 109 条件が退化** | **0 / 109** |

**同じ h5ad・同じ条件集合・同じ 19,264 遺伝子空間で、DE リストを差し替えるだけで退化が 15 件 → 0 件になる。**
5,045 遺伝子空間での同じ検証（04/15/16 で 8 件 → 0 件、§7A.1 の 2）と合わせて、
**退化の原因は遺伝子空間でも遺伝子数でもなく `rank_genes_groups_cov_all` をそのまま上位 20 で切ったことである**
という結論が 2 つの前処理版で独立に確認された。
§7A.1 の 6（「遺伝子数が多いほど退化条件が増える」）は `rank_genes_groups_cov_all[:20]` の内部でのみ成り立つ傾向であり、
リスト選択の効果の方が大きい。

### 7A.1f Phase 5 の共通軸（統括判断 (2)、2026-12-22）

統括の決定を記録する: **論文横断の共通軸は `top_non_dropout_de_20` を主、`rank_genes_groups_cov_all[:20]` を感度解析とする。**
この選択の根拠について、本報告書として明示しておくべき点が 3 つある。

1. **主軸を `top_non_dropout_de_20` にする理由は「各原著の主要尺度が実際にそのリストを使っているから」であり、
   「退化条件が少ないから」ではない。** 退化条件数（§7A.1）は選択の結果として付随する性質であって、
   選択の根拠ではない。結果を見てから軸を選んだという解釈を避けるため、この順序を明記する。
2. **`rank_genes_groups_cov_all[:20]` でしか得られない結果は、必ず感度解析として併記する。**
   具体的には 04 scGPT・15 scGenePT・16 SC-MAMBA2 の **8 / 116 条件の退化**（§7A.1）と、
   そこで No-Change が原著手法を上回ること（§7A.1b）は、このリストの下でのみ観測される。
   主軸では観測されないという理由でこれを落とすと、原著が実際に使った評価条件の問題点が消える。
3. **本報告書の §4–§6 の再評価は、04/05/06/07/10/13(GEARS 側)/15/16 の pack について
   `rank_genes_groups_cov_all[:20]`（pack の `de20_idx`）を使っている。**
   これは「各原著の主要尺度の定義をそのまま再現する」という §9.2.3 の方針に従った結果である
   （05/07/10 は原著がこのリストしか使わない）。
   統括の決定を受けても **§4–§6 は遡及的に再構築せず、このまま残す**。本節をもってその旨を明示的に注記する。
   横断比較の軸として `top_non_dropout_de_20` が必要になるのは Phase 5 の比較図である。
4. **主軸での再集計に必要な作業（Phase 5 への引き継ぎ）**: 共通形式の pack に収録済みの
   `top_non_dropout_de_20` インデックスは、02/03/09（`de20_idx`）と 06 GeneCompass（`de20_nondropout_idx`）のみである。
   04/05/07/10/15/16 の pack は `rank_genes_groups_cov_all[:20]` しか持たない。
   ただし **元データの h5ad には `top_non_dropout_de_20` が存在する**ため（§7A.1e で確認）、
   インデックスを再書き出しすれば主軸での再集計は可能である（CPU のみ、軽量）。
   本監査ではこの再書き出しと再集計は実施していない（§4–§6 を遡及的に再構築しない方針のため）。

### 7A.2 NaN → 0 置換の棚卸し（所見 2）

GEARS 系の `compute_metrics` は、定数ベクトル同士の Pearson が NaN になったとき **0 として平均に混ぜる**
（`if np.isnan(val): val = 0`）。相関値 0 は「無相関」であり「計算不能」ではない。両者を同じ 0 で表すと、
計算不能だった条件が「無相関だった」ものとして平均を押し下げる。

`official_metric_impls.tsv` が特定した公式実装ファイル 31 本を走査した（`nan_to_zero_implementations.tsv`）。
**置換を持つ論文は 11 本**:

| 論文 | ファイル | 置換の箇所数 |
|---|---|---|
| 02 GEARS | `site-packages/gears/inference.py` | 18 |
| 03 AttentionPert | `attnpert/inference.py` | 18 |
| 05 scFoundation | fork `GEARS/gears/inference.py` | 18 |
| 06 GeneCompass | `gears/inference.py` と fork `geares/inference.py` | 各 18 |
| 07 AIDO.Cell | fork `GEARS/gears/inference.py` | 18 |
| 09 scLong | `gears_reduce/inference.py` | 18 |
| 10 PertAdapt | fork `gears/inference.py` | 18 |
| 11 TxPert | `gspp/metrics.py` | 5 |
| 13 biolord | `gears/inference.py` + `utils_perturbations.py` | 18 + 4 |
| 15 scGenePT | `gears/inference.py` | 18 |
| 16 SC-MAMBA2 | `gears/inference.py` | 18 |

**置換を持たない論文**: 01 CPA（`sklearn.metrics.r2_score`）、04 scGPT（独自の `compute_perturbation_metrics`）、
08 Scouter、12 scLAMBDA（評価コード非公開）、14 GenePert、17 SAMS-VAE。
`metric_inventory.tsv` に派生列 `nan_to_zero_in_official_eval` を追加した（断片 `frag/*_inventory.tsv` は書き換えていない）。

**誰に効くのかを数値で確認した**（`nan_to_zero_affected_methods.tsv`）。本監査の 15 pack で
上位 20 DE 上の Pearson-delta が NaN になるのは、**No-Change / No-Perturb / Ctrl の参照モデルのみで、
しかも全条件**（例: 02 GEARS で 107/107、04 scGPT で 116/116）である。学習済み手法では 1 件も出ない。

- すなわちこの置換は、**比較の床（baseline）だけを「相関 0」に固定する**。
- とくに **02 GEARS の Fig. 2f は No-Perturb モデルの値で正規化する**ため、
  正規化の分母を与えるモデルがこの置換の唯一の対象になっている。
- 03 AttentionPert が報告する "Ctrl" ベースラインの Pearson-delta も同じ理由で 0 である。
- 本監査の独自実装は NaN を NaN のまま残し（`rba_metrics`）、集計時に除外している。
  §3 の人工データ表で No-Change の Pearson-delta を「定義不能」と書いているのはこのためである。

### 7A.3 非加法的効果の R² / 相関の帰無水準（所見 3）

Phase 4E は、真の非加法的効果が**ちょうど 0**（ノイズのみ、`structure = "none"`）の人工データを作っている
（`results/phase4/learning_curve/simulation_runs.tsv`、各モデル 21 run）。そこで到達した ε の R²:

| モデル | ε の R²（平均） | 同（最大） |
|---|---|---|
| Additive-Regression | **0.415** | **0.583** |
| interaction_knn | 0.331 | 0.543 |
| interaction_ridge | −0.406 | 0.446 |
| Additive-Single | −0.000 | 0.000 |
| lowrank_r1 / r3 / r10 | −0.021 / −0.010 / −0.010 | 0.011 / 0.047 / 0.057 |

**真の非加法的効果が存在しなくても ε の R² は 0.58 まで到達する。**
したがって §5.1 の「非加法的効果限定の評価」で正の相関・正の R² が出ても、
それだけでは非加法的効果を学習した証拠にならない。§5.1 の留保 1・2 はこの帰無水準によって裏づけられる。
本監査が §5.1 の主指標に **正規化 MSE**（Additive-Single を基準にした比）を使い、相関を副指標に留めたのは
この理由による。原著手法の正規化 MSE はいずれも 1 を下回っていない。

### 7A.4 「非加法的遺伝子」で評価する尺度の再計算（統括判断 (1)）

§6.2 の項目 5 で「構造的に加法モデルに不利」と分類した 2 尺度を、保存済み予測の上で再計算した
（`nonadditive_gene_selection.tsv`、条件単位は `nonadditive_gene_selection_per_condition.tsv`）。

**原著との逸脱（記録）**: 原著の ED Fig. 6a は leave-one-combo-out 学習の設定であり、
03 の MSE(NAG) は学習に無い単独摂動の実測も使う。本監査は保存済み予測がある simulation split 上で、
**両方の単独摂動が学習範囲にある条件（= Additive-Single 適用可能、02 は 15 条件 / 03 は 14 条件）に限って**計算した。
**原著の報告値とは直接比較できない。** 原著の主要尺度（上位 20 DE 上の MSE）を同じ条件集合で併記する。
δ_A・δ_B は実測の単独摂動平均であり、`rank_genes_groups_cov_all` の上位 200 遺伝子は配布 h5ad から読んでいる。

**02 GEARS（15 条件、上位 20 DE 上の MSE。小さいほど良い）**

| 評価遺伝子の選び方 | GEARS | Additive-Single | Additive-Regression | No-Change | 勝者 |
|---|---|---|---|---|---|
| 原著の主要尺度 `top_non_dropout_de_20` | 0.1516 | **0.0464** | 0.0497 | 0.6586 | Additive-Single |
| ED6a 式: 上位 200 DE 内で加法予測からの乖離 上位 20 | 0.1115 | **0.0977** | 0.0753 | 0.5232 | Additive-Single |
| **ED6a 式: 全 5,045 遺伝子で乖離 上位 20（原著の定義）** | **0.0958** | 0.1205 | 0.0872 | 0.4190 | **GEARS**（Add-Single に勝つ） |
| MSE(NAG) η = 0.25 | 0.0333 | **0.0239** | 0.0193 | 0.1100 | Additive-Single |
| **MSE(NAG) η = 0.50** | **0.0221** | 0.0296 | 0.0157 | 0.0637 | **GEARS** |
| **MSE(NAG) η = 0.75** | **0.0172** | 0.0259 | 0.0106 | 0.0253 | **GEARS** |

**03 AttentionPert（14 条件）**

| 評価遺伝子の選び方 | AttentionPert | Additive-Single | Additive-Regression | No-Change | 勝者 |
|---|---|---|---|---|---|
| 原著の主要尺度 `top_non_dropout_de_20` | 0.0680 | **0.0564** | 0.0264 | 0.4787 | Additive-Single |
| ED6a 式: 上位 200 DE 内で乖離 上位 20 | **0.0963** | 0.1061 | 0.0481 | 0.3257 | **AttentionPert** |
| **ED6a 式: 全遺伝子で乖離 上位 20** | **0.1095** | 0.1313 | 0.0608 | 0.2867 | **AttentionPert** |
| MSE(NAG) η = 0.25 | 0.0298 | **0.0229** | 0.0119 | 0.0615 | Additive-Single |
| MSE(NAG) η = 0.50 | 0.0306 | **0.0281** | 0.0138 | 0.0411 | Additive-Single |
| **MSE(NAG) η = 0.75** | 0.0301 | 0.0280 | 0.0129 | **0.0216** | Add-Reg（No-Change が原著手法・Add-Single の両方に勝つ） |

**確認できた事実**:

1. **評価遺伝子の選び方だけで、同じ手法・同じ条件集合の勝敗が逆転する。**
   02 GEARS では、原著の主要尺度で Additive-Single が GEARS の 3.3 倍良い（0.0464 対 0.1516）のに対し、
   ED Fig. 6a の遺伝子選択（全遺伝子から乖離上位 20）では GEARS が勝つ（0.0958 対 0.1205）。
   03 AttentionPert でも同様に逆転する（0.0564 対 0.0680 → 0.1313 対 0.1095）。
   **これは手法の性能差ではなく、評価遺伝子を「加法予測が最も外す遺伝子」で選んだことの帰結である。**
2. **選択の範囲（全遺伝子か、上位 200 DE 内か）でも結果が変わる。**
   02 では上位 200 DE 内に限ると Additive-Single が再び勝つ（0.0977 対 0.1115）。
   原著の ED Fig. 6a が全遺伝子から選んでいることが、逆転を生む直接の要因である。
3. **Additive-Regression はどの遺伝子選択でも原著手法に勝った**（02: 0.0497–0.0872、03: 0.0264–0.0608）。
   構造的な不利を受けるのは Additive-Single であり、加法モデル一般ではない。
   CLAUDE.md §2 のとおり、Additive-Single と Additive-Regression は個別に報告する。
4. **MSE(NAG) は η を上げるほど「効果が小さい遺伝子」を選び、判定が壊れる。**
   03 の η = 0.75 では **No-Change（0.0216）が AttentionPert（0.0301）と Additive-Single（0.0280）の両方に勝つ**。
   同じ条件で Train Mean（学習条件の平均）も 0.0129 で Additive-Regression（0.0129）と並ぶ。
   02 でも η = 0.75 で No-Perturb（0.0253）が Additive-Single（0.0259）に勝つ。
   **参照モデルが原著手法や加法モデルに勝つのだから、この尺度は性能を区別していない。**
   §9.2.4 の判定 2（尺度が性能を区別できない）に該当する。
5. したがって、**「加法モデルが不利になる尺度」は実在し、定量もできた**。
   ただしそれは Additive-Single に対してであり、その不利は「非加法的効果に限定した評価」の必然的な帰結
   （§5.1 の定義上 Additive-Single は ε を 0 と予測する）であって、不正な尺度というより
   **「何を測っているかの明示が無いまま総合性能の根拠として提示されている」**点が問題である。

### 7A.5 主軸（`top_non_dropout_de_20`）での再集計（統括指示、2026-12-22）

統括判断 (2) により共通軸が `top_non_dropout_de_20`（主軸）に定まったため、
pack に `rank_genes_groups_cov_all[:20]` しか持たない 6 本（04/05/07/10/15/16）について、
**原著の h5ad から主軸のインデックスを追加書き出しして再集計した**。

#### 7A.5.1 インデックスの追加書き出し（`primary_axis_index.tsv`）

既存の `de20_idx`（原著の軸）は一切変更していない。主軸のインデックスはサイドカーとして
`results/phase4/metric_audit/de_axis/<pack>__top_non_dropout_de_20.npz` に追加した
（pack の npz を書き換えると Phase 2/3 の再現性が損なわれるため）。各 npz のキーは
`de20_nondropout_idx`（条件 × 20、欠損は −1）、`conditions`、`source_h5ad`、`id_type`。

| pack | 由来 h5ad | 識別子 | 対応できた条件 | 主軸での退化条件 |
|---|---|---|---|---|
| 04 scGPT | `/data/rba/processed/04_scGPT/norman/perturb_processed.h5ad` | `var/gene_id`（Ensembl ID） | 116 / 116 | **0** |
| 15 scGenePT | `/data/rba/processed/15_scGenePT/data/norman/perturb_processed.h5ad` | 同上 | 116 / 116 | **0** |
| 16 SC-MAMBA2 | `/data/rba/processed/16_SC-MAMBA2/data/norman/perturb_processed.h5ad` | 同上 | 116 / 116 | **0** |
| 05 scFoundation | `/data/rba/processed/05_scFoundation/data/gse133344_.../perturb_processed.h5ad` | `var/_index`（遺伝子記号） | 109 / 109 | **0** |
| 07 AIDO.Cell | `/data/rba/processed/07_AIDO.Cell/data/gse133344_.../perturb_processed.h5ad` | 同上 | 109 / 109 | **0** |
| 10 PertAdapt | `/data/rba/processed/10_PertAdapt/data/gse133344_.../perturb_processed.h5ad` | 同上 | 109 / 109 | **0** |

h5ad の `var` の並びが pack の `genes` と一致することを assert で確認している
（04/15/16 は `var/gene_name` がカテゴリコードのため `var/__categories/gene_name` で復号して照合した）。
全条件で 20 遺伝子が揃い、**主軸では 6 本すべて退化条件 0 件**である。

#### 7A.5.2 再集計の結果（`primary_axis_reaggregation.tsv` / `primary_axis_winner_comparison.tsv`）

同じ予測値・同じ条件集合・同じ尺度で、軸だけを入れ替えて再集計した
（尺度は `mse` と `pearson_delta` の両方、集計範囲は全条件と Additive-Single 適用可能条件のみ、
サブグループは ALL と各サブグループ。724 行）。
**原著の軸の値が主、主軸の値が感度解析**である（計画 §9.2.3）。

各原著の主要尺度・主要サブグループ（combo_seen2 / Seen2）・Additive-Single 適用可能条件のみ:

| pack（主要尺度） | 原著手法 | 原著の軸: 原著手法 / 加法 | 主軸: 原著手法 / 加法 | 勝者（両軸） |
|---|---|---|---|---|
| 04 scGPT（Pearson_delta top20DE） | scGPT | 0.9139 / **0.9670**（Single）・**0.9700**（Reg） | 0.9141 / **0.9674**・**0.9703** | 加法（不変） |
| 15 scGenePT（同上） | scGenePT_GO-all | 0.8883 / **0.9670**・**0.9700** | 0.8895 / **0.9674**・**0.9703** | 加法（不変） |
| 15 scGenePT（同上） | scGenePT_NCBI+UniProt | 0.8781 / 同上 | 0.8795 / 同上 | 加法（不変） |
| 16 SC-MAMBA2（同上） | SC-MAMBA2 | 0.7469 / **0.9670**・**0.9700** | 0.7441 / **0.9674**・**0.9703** | 加法（不変） |
| 05 scFoundation（MSE top20DE） | scFoundation | 0.0784 / **0.0321**・**0.0184** | 0.1149 / **0.0415**・**0.0273** | 加法（不変） |
| 07 AIDO.Cell（同上） | AIDO.Cell | 0.0780 / **0.0321**・**0.0184** | 0.1158 / **0.0415**・**0.0273** | 加法（不変） |

**勝敗が軸の入れ替えで変わった組合せは 96 中 0 件である。**
（10 PertAdapt は Phase 2/3 で本体が未学習のため提案手法の予測が無く、参照モデルと加法モデルのみ再集計した。
軸を替えても Additive-Regression 0.0191 → 0.0279、Additive-Single 0.0332 → 0.0425、
No-Change 0.3805 → 0.4948 で、順序は不変である。）

#### 7A.5.3 絶対水準は大きく動く（全条件・全サブグループでの平均）

勝敗は不変だが、**報告値の絶対水準は軸によって大きく変わる**。尺度によって向きが異なる:

| pack | 尺度 | 原著手法: 原著の軸 → 主軸 | Additive-Single: 原著の軸 → 主軸 |
|---|---|---|---|
| 04 scGPT | pearson_delta | 0.6943 → 0.7678（**+10.6%**） | 0.96699 → 0.96735（+0.04%） |
| 15 scGenePT | pearson_delta | 0.7017 → 0.7391（+5.3%） | 同上 |
| 16 SC-MAMBA2 | pearson_delta | 0.5272 → 0.5708（+8.3%） | 同上 |
| 05 scFoundation | mse | 0.1930 → 0.2524（**+30.8%** 悪化） | 0.0321 → 0.0415（+28.9% 悪化） |
| 07 AIDO.Cell | mse | 0.1776 → 0.2231（+25.6% 悪化） | 同上 |
| 10 PertAdapt | mse | （未学習） | 0.0332 → 0.0425（+28.2% 悪化） |

- **Pearson_delta では原著手法が主軸で +3.8〜+10.6% 改善し、加法モデルはほぼ変わらない（+0.03%）。**
  つまり原著の軸（`cov_all[:20]`）は、原著手法にとって**不利な**軸だった。
  それでも差は埋まらず（最小でも 0.889 対 0.967）、勝敗は変わらない。
- **MSE ではすべての手法が 25〜48% 悪化する**（主軸は dropout 遺伝子を除くため、値の大きい遺伝子が残る）。
  悪化幅は Additive-Regression が最大（+48.3%）だが、それでも最良のままである。
- 16 SC-MAMBA2 の Pearson_delta は**どちらの軸でも Train Mean（0.580 → 0.665）を下回る**
  （0.527 → 0.571）。§6.3 の判定 2 に該当する所見であり、軸の選択では解消しない。

#### 7A.5.4 留保

- 各 pack は単一の split・seed である（§6.4 と同じ留保）。したがって本節も Phase 3 の Claim Audit を更新しない。
- 本節の作業中に、**共通関数 `is_proposed()` が提案手法を pack の `.json` の `method` 名との完全一致で
  判定していたため、14 GenePert（`GenePert_GPT-4` / `GPT-3.5`）と 15 scGenePT（`scGenePT_GO-all` /
  `NCBI+UniProt`）が §6.2 の判定 3 と §6.3 の判定 2 の集計から丸ごと抜けていたことが判明した。**
  前方一致に修正して全体を再実行し、§6.2・§6.3 の数値を更新した（詳細は §6.2 の「集計範囲の訂正」）。
  判定基準は変更していない。判定 1（§6.1、231,678 対中 28,136 対が逆転）は `is_proposed()` を使わないため不変である。
- 10 PertAdapt の提案手法は未学習のため、主軸での原著手法との比較は**実施不能**である（§9.1 と同じ理由）。

## 8. test DEG による事後的評価とリークの区別（計画 §9.2.5）

計画の要求どおり、**「評価時にのみ test の実測を使う」（原著の設計、リークではない）**と
**「学習・特徴選択・ハイパーパラメータ選択に test を使う」（リーク）**を区別して記録した。

### 8.1 評価時のみの test 情報の利用（原著の設計。リークとは呼ばない）

`metric_inventory.tsv` の `de_source` 列: 104 行中 35 行が `precomputed_rank_genes_groups`（著者が全データで
事前計算した DE リスト）、19 行が `test_observed`（評価時に test の実測から決める）、46 行が `n/a`、4 行が `unknown`。

- GEARS 系の全論文（02, 03, 04, 05, 06, 07, 09, 10, 13, 15, 16）と 01 CPA・08 Scouter・12 scLAMBDA は、
  **test 細胞を含む全データで計算された DE 遺伝子リスト**を評価対象遺伝子の選択に使う。
  これは全手法に同一に適用され、予測には使われない（各 `docs/audits/NN_*.md` で確認済み）。
  加法モデルにも同じ遺伝子集合を使った。
- 05 scFoundation の `frac_in_range_45_55` は、test 細胞の分位点（q45/q55）を評価基準に使う。
  これも評価時のみの利用である。
- 02 GEARS の ED Fig. 6a（非加法遺伝子）と 05 Fig. 5f の synergy top-20 重なりは、
  **test の実測から評価対象を選ぶ**ため `de_source = test_observed` に分類した。

**データ構築時の特徴選択**（5,000 HVG を全細胞から選ぶ: 01 CPA, 12 scLAMBDA, 14 GenePert, 17 SAMS-VAE、
および GEARS 前処理の 5,045 遺伝子）は test 細胞の発現を使っているが、データセットの構築段階で
全手法に共通に適用されるものである。本監査では「リーク」とは分類せず、事実として記録するにとどめる。

### 8.2 学習・モデル選択での test 情報の利用（リーク）

**確認できたもの（1 論文）**:

- **14 GenePert**: validation が存在せず、**λ（0.1 / 1 / 10）とモデル族（ridge / kNN / mean / median）を
  test fold の指標で選んでいる**（`utils.get_best_overall_mse_corr`、fold 平均）。さらに RMSE と相関で
  別々に選び、Table 3 は**相関で選んだモデルの RMSE** を 2 重摂動サブセットで再集計したものである
  （`docs/audits/14_GenePert.md` §4、`scripts/papers/14_GenePert/` で再現済み）。
  選ばれた λ は Norman・Wessels とも 0.1 = 候補格子の端である。
  **これは評価時の test 情報利用ではなく、モデル選択での test 情報利用（リーク）である。**

  > **【2026-12-27 追記（Phase 6 C2）】このリークは、本論文の報告値を数値的には変えていない。**
  > 入れ子 CV（内側 fold で λ とモデル族を選び、外側 fold で評価）で再計算したところ、
  > **原著手続きとの差は厳密に 0**（対応つき CI [0, 0]）であった。内側 CV が全 fold・全変種・両埋め込みで
  > ridge α = 0.1 を選び、原著が test fold で選んだものと完全に一致したためである（2 位との差は 0.034–0.054 で
  > 僅差ではない。λ 格子 {0.1, 1, 10} の端が選ばれており、fold 間で安定している）。
  > **リークの存在は確定したままだが、「リークのおかげで GenePert が過大評価されていた」という読み方は
  > 本論文では成り立たない。** ただし同じ表の別の行では逆向きに効いている: Train mean 行（RMSE 基準）では
  > **test fold 選択のほうが悪い**（7.009 → 入れ子 6.927、CI [−0.118, −0.047]）。
  > 詳細は `docs/phase6/ablation_c2_genepert.md`、数値は `results/phase6/14_GenePert/factor_contributions_norman.tsv`。
  > なお原著手続きと「完全に修正した手続き」の差（RMSE +0.320 × 10⁻²）は、**100% が条件名ずれに由来する**。
  Phase 3 では原著どおりに再現したうえで、加法モデルには train 内部 CV のみを使った。
  それでも Additive-Regression が RMSE で上回っている（3.46 対 3.73）。

**疑い（未確認。断定しない）— 1 論文**:

- **16 SC-MAMBA2** の `[DDP]` 設定: validation による選択を行わず、**5 epoch ごとに test を評価する**
  （`docs/audits/16_SC-MAMBA2.md` §4、L500–579。30 epoch、val による選択の記述なし）。
  **原著の報告値がこの経路由来かどうかは確認できない。確認できない理由は、学習済み重みと学習ログが
  いずれも非公開であり、著者の報告値をどの checkpoint から得たかを外部から特定する手段が無いためである。**
  **「報告値が test による選択に由来する」とは断定していない。**
- **これは Phase 2 の「実行したが報告値を再現できなかった」判定とは別の事象である**（統括指示、2026-12-22）。
  Phase 2 で再現したのは `[PS]` 設定（val の生発現 Pearson で best model を選ぶ、epochs = 1）であり、
  報告値を再現できなかった（`docs/phase2_report.md` §5）。再現失敗の原因が `[DDP]` 経路にあるのか、
  前処理・ハイパーパラメータの不一致にあるのかは切り分けられていない。
  したがって「再現失敗」と「リークの疑い」は独立の未確認事項として分けて記録する。

**それ以外の 15 論文では、学習・モデル選択への test 情報の流入を探索したが見つからなかった。**
いずれも validation によるモデル選択（early stopping / best epoch / checkpoint 選択）である
（01, 02, 03, 04, 05, 06, 07, 09, 10, 12, 13, 15, 17 は各 `docs/audits/NN_*.md` の「validation の使われ方」節で確認。
08 Scouter と 11 TxPert は該当記述を確認済み）。
ただし **06 GeneCompass と 11 TxPert は学習コードの一部が非公開**であり、完全な確認はできていない。

---

## 9. 未確認事項と未実施事項

### 9.1 未確認（推測で補完していない）

1. **09 scLong の Pearson キー**: Fig. 2b / SI Table 1 が `pearson_delta_top20_de_non_dropout` か別のキーかを
   値で確認できない（No-Change の Pearson が数値誤差のみで 0 になるため）。
2. **16 SC-MAMBA2 の報告値の由来**（§8.2）および報告値を再現できない原因。
3. **06 GeneCompass の評価集合**（E1/E2/摂動別 leave-out のどれか）、deviation の摂動間集計方法、Spearman の点集合。
4. **07 AIDO.Cell の Table 4 の列とサブグループの対応**。
5. **12 scLAMBDA の split seed**（0–9 と仮定）、GI の回帰法。原著に評価コードが無いため、W2 と PCC の
   細部（二乗ユークリッドコスト、top-20 DEG の取り方）は Phase 3 の仮定のままである。
6. **各論文の発現値の正規化定数**（target sum）。多くの論文で記載がなく、配布データから逆算できない。
7. **17 SAMS-VAE の Fig. 9 "naive linear model" の定義**（公開コードに該当実装なし）。
8. **01 CPA の "top 100 DEGs" という図キャプション**と、配布データに入っている 20 遺伝子リストの不一致。

### 9.2 未実施（実施しなかった理由を明記）

1. ~~02 GEARS の ED Fig. 6a / 03 AttentionPert の MSE(NAG) の再計算~~ → **§7A.4 で実施済み（統括判断 (1)）。**
   ただし原著の `GEARS_misc/paper/Ext_Fig_6a.ipynb` と `result_process/NA_analysis.py` は実行していない
   （前者は leave-one-combo-out 学習を必要とし、GPU なしでは再学習できない）。
   本監査の値は simulation split 上の再実装であり、**原著の報告値とは直接比較できない**。
2. **GI スコア系尺度の再評価**（05, 08, 12 の 6 論文分）。定義が論文ごとに大きく異なり、
   05 の定義では加法モデルに定義不能である（§2.4(e)）。Phase 3 で「判定不能」と記録済みのため再掲にとどめた。
3. **17 SAMS-VAE の Relative IWELBO**。決定論的な加法予測に定義できない（尤度を持たない）。
   計画 §9.2.6 の「分布予測ベースライン」を SAMS-VAE の評価空間（HVG カウント）に拡張すれば
   IWELBO を定義できる可能性があるが、生成分布の仮定を加法モデルに追加することになり、
   「原著手法がアクセスできない情報を与えない」という原則との整合を別途検討する必要がある。未実施。
4. **11 TxPert の "Experimental reproducibility"**。これは**細胞の split-half 再現性**であり、
   独立な生物学的レプリケート間の再現性ではない（CLAUDE.md §2）。混同を避けるため、本監査では
   予測手法として扱わず（`pred__` キーに入れず）、ノイズ上限としても使っていない。Phase 4D の対象である。
5. **信頼区間**。§6 の判定はすべて点推定である（計画 §9.2.4 の定義どおり）。
6. **12 scLAMBDA 以外の分布予測**。細胞レベルの予測が共通形式に書き出せたのは 12 のみで、
   他論文は条件平均しか保存されていない。17 SAMS-VAE は細胞レベルの生成が可能だが、
   原著の ATE 評価が平均に対するものなので実施しなかった。

---

## 10. 統括の判断事項（2026-12-22 回答済み）と残る確認事項

Phase 4A から挙げた 6 件は 2026-12-22 に統括から回答を得た（commit 42f6264）。対応状況:

| # | 内容 | 統括の回答 | 本報告書での対応 |
|---|---|---|---|
| (1) | 02 ED Fig. 6a・03 MSE(NAG) の再計算 | **4A で実施**（4C ではない） | **§7A.4 で実施。** 評価遺伝子の選び方だけで Additive-Single の勝敗が逆転することを定量した |
| (2) | 出力パスの不一致 | 実配置を正とし、統括側で計画 §9.2.1 の記述を訂正 | 本報告書側の対応は不要（記載のみ） |
| (3) | 判定 2 の比の操作化 | 採用。ただし「平均の比 / 比の平均」で 05・07 の判定が反転する点を併記 | §6.3(c) に記載済み。Phase 5 への引き継ぎ事項として §11 に再掲 |
| (4) | 14 GenePert のリーク | Phase 5 の独立項目にする | §8.2 に**確認済み 1 件**として根拠つきで記載済み |
| (5) | 16 SC-MAMBA2 の疑い | 報告する。ただし「疑い・未確認」と明記し、Phase 2 の再現失敗とは別事象として分ける | §8.2 を改訂（下記） |
| (6) | 大きい TSV の扱い | 統括側で gzip 済み。Notebook も `.tsv.gz` に直接書くこと | Notebook の 7 ファイルの書き出しを `compression="gzip"` に変更済み |

### 10.1 退化した評価遺伝子に関する 3 件（2026-12-22 回答済み、commit 8efaa75）

| # | 挙げた事項 | 統括の回答 | 本報告書での対応 |
|---|---|---|---|
| (1) | 退化条件を Phase 5 でどう扱うか | **Phase 5 で感度解析として併記する**（原著の条件が主解析、除外版が副次）。07 AIDO.Cell の 2/2 Unseen −1.4% → +31.4% を Phase 5 の表に明記 | §7A.1b の除外前後の値がそのまま引き継がれる。本報告書側の追加作業は不要 |
| (2) | 論文横断の共通軸をどちらにするか | **`top_non_dropout_de_20` を主軸、`rank_genes_groups_cov_all[:20]` を感度解析** | **§7A.1f を新設。** 主軸選択の根拠（「各原著の主要尺度が実際に使うリストだから」であって「退化が少ないから」ではない）、感度解析の併記義務、§4–§6 が `cov_all[:20]` を使っている旨の明示的な注記を記載した |
| (3) | §7A.1 の訂正の反映範囲 | **分担**: 本報告書の訂正本文は 4A が書く。`docs/phase4d_noise_ceiling.md` §5.5 は 4D 担当へ、`docs/audits/0{4,15,16}_*.md` は各論文担当へ統括から依頼する | §7A.1 の 2 に訂正本文を記載済み。**4D の報告書と各論文の監査票には本エージェントは一切手を加えていない**（統括の分担指示に従う） |
| (4) | 退化条件除外が Phase 3 Claim Audit の判定を変えるか（統括からの追加依頼） | — | **§7A.1d で確認。04/15/16 の combo_seen2 (Seen2) に退化条件は 0 件のため「判定に影響なし」。** 基準の変更も再集計も行っていない。統括の独立集計（§12）と件数が完全に一致することも確認済み |

なお §12 は統括エージェントが独立に追記した節であり、本エージェントは内容を変更していない
（重複していた見出し番号「## 10」を「## 12」に改め、付録を末尾に移した編集のみ行った）。
§12 の冒頭に記録されている「担当エージェントの最終報告には §9.3–§9.5 と 2 本の TSV が作成済みと
書かれていたが実際には作成されていなかった」という指摘は事実である。
現在は Notebook（`18_MetricAudit.ipynb` の §7A.1d / §7A.1e セル）から
`degenerate_de_subgroup_breakdown.tsv` と `degenerate_de_nondropout_19264.tsv` を実際に生成し、
本報告書の節番号も §7A.1d / §7A.1e に修正した（§9.3–§9.5 という節は存在しない）。

### 10.2 主軸での再集計・原著コード再実行に関する 3 件（2026-12-22 回答済み、commit ff8987e）

| # | 挙げた事項 | 統括の回答 | 本報告書での対応 |
|---|---|---|---|
| (1) | 主軸（`top_non_dropout_de_20`）での 04/05/07/10/15/16 の再集計を誰が行うか | **4A で実施する**（h5ad から主軸のインデックスを pack に追加、既存の値は消さない。原著尺度を主、主軸を感度解析として併記。10 PertAdapt は参照・加法モデルのみで可。CPU のみ・BLAS スレッドを 1 に固定して並列） | **§7A.5 で実施。** サイドカー npz 6 本と TSV 3 本を追加。既存の `de20_idx` は不変。**勝敗は 96 組合せすべてで不変** |
| (2) | §7A.4 を原著コードで再実行するか | **実施しない**（GPU と leave-one-combo-out 再学習が必要）。「原著コードでの再実行は未実施であり、原著値と直接比較できない」という留保を明記したまま残す | §7A.4 の留保をそのまま維持した（削除・緩和していない） |
| (3) | 05/07/10 の combo_seen2 の退化条件 `FOXA3+FOXL2` を再計算するか | **再計算不要**（各論文担当の結果を引用したままで正しい） | §7A.1d の記述を維持（§12.1 を引用） |

**この作業中に発見した追加のバグ（基準の変更ではない）**: §6.2・§6.3 の提案手法判定が完全一致だったため、
14 GenePert と 15 scGenePT が判定 3・判定 2 の集計から抜け落ちていた。修正して再実行し、
**判定 3: 1,512 中 189（12.5%）・11 論文 → 2,520 中 510（20.2%）・13 論文**、
**判定 2: 2,688 中 783（29%）・11 論文 → 8,624 中 2,267（26.3%）・13 論文**に更新した。
順位が入れ替わる論文は 8 本 → **10 本**（評価遺伝子の選び方を含めると 9 本 → **11 本**）になった。

### 残る確認事項（統括の判断が必要）

1. **なし（2026-12-22 時点）。** §10.1・§10.2 の 7 件はすべて回答済みである。
   §7A.4 の原著コードでの再実行は統括判断により**実施しない**と決まった（留保を明記したまま維持）。
   主軸での再集計は §7A.5 で完了した。

## 11. 次の作業の提案

1. **Phase 5 への引き継ぎ（統括回答 (3) に対応）**: 判定 2 を使う際は、
   **正規化 MSE の分母が「平均の比（ratio of means）」か「条件ごとの比の平均（mean of ratios）」かで
   05 scFoundation・07 AIDO.Cell の判定が反転する**ことを必ず併記する（§6.3(c)）。
   mean of ratios では両者とも No-Change より悪い（1.68 / 1.82）が、ratio of means では原著手法が良い。
   13 biolord は原著の定義が ratio of means であり、他の GEARS 系は mean of ratios である。
2. **Phase 5 の「データリーケージやコード上の問題」の独立項目（統括回答 (4)）**:
   14 GenePert（確認済み、§8.2）と 16 SC-MAMBA2（疑い・未確認、§8.2）を分けて記載する。
   加えて、11 論文の **NaN → 0 置換**（§7A.2）と **退化した評価遺伝子**（§7A.1）を
   「コード上の問題」として独立に立てることを提案する。いずれも特定の手法に有利ではなく、
   **参照モデル（床）の値を人為的に動かす**という共通の性質を持つ。
3. Phase 4C（主効果と非加法的効果の定量化）に、本監査の `nonadditive_only_*.tsv` と
   共通形式の予測値 `results/phase4/metric_audit/preds/` をそのまま引き渡す（18 pack、原著の発現空間のまま）。
   §5.1 の「どの原著手法も非加法的効果に対して正規化 MSE < 1 を達成していない」という所見は H4 の中心的な証拠であり、
   Phase 4C で split・seed をまたいで確認されたい。**その際 §7A.3 の帰無水準（ε の R² は真値 0 でも 0.58 に達する）を
   必ず併記すること。**
4. Phase 4D（Noise Ceiling）では、11 TxPert の split-half を生物学的再現性と混同しないこと（§9.2 の 4）。
   また §7A.1 の退化条件は「ノイズ上限の推定」にも影響する（真値が 0 の条件では split-half の一致が自明になる）。
5. Phase 5 では、§2.4 の「同名尺度の定義差」の表と §7A.1 の「評価遺伝子リスト別の退化条件数」の表を、
   論文横断の比較表に付す注記として使うことを提案する。
   とくに 13 biolord の「手法ごとに異なる DE 遺伝子集合で比較している」点（しかも片方だけが退化条件を含む）は、
   原著のベンチマーク設計上の問題として独立に記録する価値がある。

## 12. 退化条件 × サブグループの突合（統括エージェントによる独立確認、2026-12-22）

本節は統括エージェントが `degenerate_de_conditions.tsv` から直接集計したものである
（担当エージェントの最終報告には §9.3–§9.5 と 2 本の TSV が作成済みと書かれていたが、
実際には作成されていなかった。報告と成果物の不一致として記録する。本節の数値は統括が再計算した）。

出力: `results/phase4/metric_audit/degenerate_de_by_subgroup.tsv`

| pack | DE リスト | combo_seen0 | combo_seen1 | combo_seen2 | unseen_single | 計 |
|---|---|---|---|---|---|---|
| 01 CPA | de20_idx | — | — | — | — | **11（サブグループ区分なし）** |
| 04 scGPT | de20_idx | 1 | 5 | **0** | 2 | 8 |
| 05 scFoundation | de20_idx | 3 | 11 | **1** | 0 | 15 |
| 06 GeneCompass | de20_idx | 2 | 2 | **0** | 0 | 4 |
| 07 AIDO.Cell | de20_idx | 3 | 11 | **1** | 0 | 15 |
| 10 PertAdapt | de20_idx | 3 | 11 | **1** | 0 | 15 |
| 13 biolord | cov_all[:20]（比較手法側） | 2 | 3 | **0** | 1 | 6 |
| 15 scGenePT | de20_idx | 1 | 5 | **0** | 2 | 8 |
| 16 SC-MAMBA2 | de20_idx | 1 (Seen0) | 5 (Seen1) | **0 (Seen2)** | 2 | 8 |

### 12.1 Claim Audit への影響（確認済み）
- **04 scGPT・15 scGenePT・16 SC-MAMBA2**: 退化条件は combo_seen2 に **0 件**。
  3 本の Claim Audit はいずれも combo_seen2（14–18 条件）に対する判定なので、
  除外しても n・Δ・CI は変わらない。**判定に影響なし。**
- **05 scFoundation・07 AIDO.Cell**: combo_seen2 に 1 件（`FOXA3+FOXL2`）。両論文の担当が
  除外版を計算済みで、**「逆転」判定は不変**（`results/0{5,7}_*/degenerate_de_*.tsv`）。
- **06 GeneCompass・10 PertAdapt**: Claim Audit はもともと「判定不能」であり、影響しない。
- **13 biolord**: 退化は比較手法（GEARS）側の DE リストのみ。seen2 に 0 件のため判定に影響なし。

### 12.2 01 CPA（解決済み、2026-12-22）
**01 CPA の 11 条件はサブグループ区分を持たず、Claim Audit の分析集合（OOD 組合せ 131 件）に
含まれている。** 17 論文で唯一、退化条件が判定対象の内側にある。01 CPA 担当が除外版を計算した
（`results/01_CPA/degenerate_excluded_*.tsv`、`docs/audits/01_CPA.md` §10）。

- **判定は変わらない**: 131 → 120 件に絞り全手法を同一部分集合で再集計しても、
  主解析（中央値集計）の Δ は Additive-Single −0.059 [−0.081, −0.037] → −0.061 [−0.080, −0.043]、
  Additive-Regression −0.069 → −0.071 で、いずれも「逆転」のまま。副解析も不変。
- **退化の向きが他論文と逆である**: 真値が定数 0 のとき `r2_score` は 0 か 1 しか返さない。
  CPA は 4 条件（FOSB+CEBPB, FOXL2+HOXB9, PLK4+STIL, ZBTB10+SNAI1）で R²=1.0 を得ており、
  linear・random・加法 2 種は 11 件すべて 0.0 である。**この退化は CPA に有利に働いていた**
  （05・07 では全手法のスコアを一様に良く見せる方向だった）。CPA が厳密な 0 を出せるのは
  ReLU デコーダによると推測されるが、デコーダ出力は未確認。
- **副次的な所見**: 退化条件を除くと、原著自身の比較手法 `linear` が CPA を有意に上回るようになる
  （Δ −0.019 [−0.034, −0.004]）。131 件では有意差がなかった。

### 12.3 再現値と報告値の一致判定への影響
Claim Audit の判定と異なり、**報告値との一致判定には影響がある**。確認済みの例:
- 07 AIDO.Cell の 2/2 Unseen: 報告値との差 −1.4% → **+31.4%**（退化条件を除外した場合）
- 05 scFoundation の all_test `mse_de`: scFoundation 0.1930 → 0.2199、GEARS 0.2322 → 0.2681

Phase 5 では原著条件（退化条件を含む）を主、除外版を感度解析として併記する。

## 付録: 出力ファイル一覧

`results/phase4/metric_audit/` 以下（容量の大きい 7 ファイルは `.tsv.gz`）:

| ファイル | 内容 |
|---|---|
| `metric_inventory.tsv` | 棚卸し（17 列 + 派生列 `nan_to_zero_in_official_eval` × 104 行）。計画 §9.2.1・§7A.2 |
| `official_metric_impls.tsv` | 公式評価関数の所在と import 可否（54 実装 + 47 件の not_found） |
| `official_vs_own_crosscheck.tsv` | 公式関数と独自実装の数値照合（11 論文 42 件、全件一致） |
| `official_crosscheck.py` | 上記の照合を各論文環境で実行するヘルパー（Notebook が書き出す） |
| `synthetic_diagnostics.tsv` | 人工データ × 13 予測 × 全尺度。計画 §9.2.2 |
| `synthetic_handchecks.tsv` | 手計算との照合 21 項目 |
| `synthetic_distribution_diagnostics.tsv` | 分布予測の人工データ診断（W2） |
| `real_reevaluation.tsv.gz` | 実データの集計値（53,384 行。平坦化プール含む）。計画 §9.2.3 |
| `real_reevaluation_per_condition.tsv.gz` | 同、条件別（494,520 行） |
| `metric_ranks.tsv.gz` | 尺度ごとの手法順位（104,892 行） |
| `rank_changes.tsv.gz` | 判定 1（231,678 対、うち 28,136 対が逆転） |
| `rank_changes_additive_pairs.tsv.gz` | 加法モデルが関わる順位逆転（6,594 対） |
| `nochange_discrimination.tsv.gz` | 判定 2（No-Change 比） |
| `additive_advantage_by_metric.tsv.gz` | 判定 3（加法モデルが負ける尺度の網羅的探索） |
| `perturbed_gene_exclusion.tsv` | 摂動対象遺伝子の除外あり/なしの比較 |
| `nonadditive_only_per_condition.tsv.gz` / `nonadditive_only_summary.tsv` | 非加法的効果限定の評価 |
| `nonadditive_null_level.tsv` | ε の R² の帰無水準（Phase 4E の `structure="none"` から引用）。§7A.3 |
| `degenerate_de_scan.tsv` | 退化した評価遺伝子の全 18 pack スキャン。§7A.1 |
| `degenerate_de_conditions.tsv` | 同、退化条件の明細（条件名・細胞数・対照平均） |
| `degenerate_de_nochange_evidence.tsv` | 退化条件での No-Change と原著手法の比較。§7A.1b |
| `degenerate_de_subgroup_breakdown.tsv` | 退化条件のサブグループ内訳（combo_seen2 に何件入るか）。§7A.1d |
| `degenerate_de_nondropout_19264.tsv` | 19,264 遺伝子空間で `top_non_dropout_de_20` を使った場合の退化条件数。§7A.1e |
| `primary_axis_index.tsv` | 主軸 `top_non_dropout_de_20` のインデックス追加書き出しの結果（6 pack、対応条件数・識別子・退化 0 件）。§7A.5.1 |
| `primary_axis_reaggregation.tsv` | 原著の軸と主軸で同じ予測を再集計した長形式（724 行）。§7A.5.2 |
| `primary_axis_winner_comparison.tsv` | 原著手法 vs 加法モデルの勝敗を両軸で比較（96 組合せ、変化 0 件）。§7A.5.2 |
| `de_axis/<pack>__top_non_dropout_de_20.npz` | 主軸のインデックス本体（6 本。キー: `de20_nondropout_idx`, `conditions`, `source_h5ad`, `id_type`）。pack の npz は変更していない |
| `degenerate_de_by_subgroup.tsv` | 同じ突合を統括エージェントが独立に集計したもの（本 Notebook の出力ではない）。§12。`degenerate_de_subgroup_breakdown.tsv` と件数は一致 |
| `nan_to_zero_implementations.tsv` | 公式評価コードの NaN → 0 置換の所在（31 ファイル走査、11 論文で検出）。§7A.2 |
| `nan_to_zero_affected_methods.tsv` | 置換が実際に効く手法と条件数（参照モデルのみ）。§7A.2 |
| `nonadditive_gene_selection.tsv` / `nonadditive_gene_selection_per_condition.tsv` | 02 ED Fig. 6a / 03 MSE(NAG) の評価遺伝子選択の再計算。§7A.4 |
| `distribution_baseline_per_condition.tsv` / `distribution_baseline_summary.tsv` | 分布予測ベースライン（12 scLAMBDA） |
| `seed_sensitivity.tsv` | 代表 seed と他 seed の比較（15, 16, 06） |
| `primary_metric_mapping.tsv` | 原著の主要尺度と共通実装の対応づけ |
| `pack_consistency_checks.tsv` | 各 pack の Phase 2/3 との照合結果の要約 |
| `preds/<NN>_<Method>.npz` + `.json` | 共通形式の予測値（18 pack）と出典・逸脱・未確認事項 |
| `frag/` | 論文別サブエージェントが書いた断片（inventory 17、official_metric 17） |
| `figures/fig1_synthetic_metric_behaviour.{png,svg}` | 人工データでの尺度の挙動 |
| `figures/fig2_nochange_ratio_by_metric.{png,svg}` | 判定 2（No-Change 比の尺度別分布） |
| `figures/fig3_additive_loses_by_metric.{png,svg}` | 判定 3（加法モデルが負ける割合の尺度別ヒートマップ） |
| `figures/fig4_w2_vs_mean_mse.{png,svg}` | W2 と条件平均 MSE の乖離 |

---
