# Phase 4A 報告書 — Metric Audit（評価尺度の監査）

最終更新: 2026-12-22
事前登録: `docs/experiment_plan.md` v0.4 **§9.1（Phase 4 全体方針）・§9.2（Phase 4A）**。判定基準は実験前に固定されており、本報告書では変更していない。
Notebook: `notebooks/18_MetricAudit.ipynb`（kernel `rba-additive`、GPU 不使用、上から順に実行可能）
出力: `results/phase4/metric_audit/`（TSV・図・共通形式の予測値）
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
| 3 | 実データの再評価（原著尺度 / 別尺度 / delta 限定 / 非加法的効果限定 / 摂動遺伝子の除外あり・なし） | 完了（18 pack） | `real_reevaluation.tsv`, `nonadditive_only_*.tsv`, `perturbed_gene_exclusion.tsv` |
| 4 | §9.2.4 の 3 判定の機械的適用（加法モデルが不利になる尺度の探索を含む） | 完了 | `rank_changes.tsv`, `nochange_discrimination.tsv`, `additive_advantage_by_metric.tsv` |
| 5 | test DEG による事後評価とリークの区別 | 完了 | 本報告書 §8 + `metric_inventory.tsv` の `de_source` 列 |
| 6 | 分布予測の扱い・分布予測ベースライン（副次解析） | 完了 | `synthetic_distribution_diagnostics.tsv`, `distribution_baseline_*.tsv` |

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
**独自実装 `scripts/rba_metrics.py` の修正は不要だった**（`tests/` 51 件も合格。`python -m pytest -q tests/`）。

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
- 集計値: `real_reevaluation.tsv`（53,384 行。うち平坦化プールが 18,420 行）
- 順位: `metric_ranks.tsv`（104,892 行）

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

### 5.2 摂動対象遺伝子を含む場合と除外した場合

`perturbed_gene_exclusion.tsv`（3,168 行 = mean 1,584 + median 1,584）。
**摂動対象遺伝子を評価から除くことで勝敗が変わったのは mean 集計で 6 件（0.4%）、median 集計を含めても 14 件（0.4%）** である。
該当は 07 AIDO.Cell の `magnitude_ratio`（top20DE で AIDO.Cell 1.044 → 除外時 1.103、Additive-Single 1.082 → 1.097。
1 に近いほうが勝ちなので勝者が入れ替わる）、12 scLAMBDA の `pearson_delta` / `spearman_delta`
（Additive-Single 0.952 → 0.958、scLAMBDA 0.952 → 0.964）、および median 集計での
02 GEARS `spearman_delta`・04 scGPT `magnitude_ratio` である。差はいずれも 0.01–0.09 と小さい。
**摂動対象遺伝子の扱いは、本監査のコホートでは結論をほとんど変えない。**
なお 08 Scouter は原著の時点で DEG から摂動対象遺伝子を除いており（§2.4(a)）、この問題を回避している唯一の論文である。

---

## 6. §9.2.4 の 3 基準による判定

### 6.1 判定 1 — 「尺度に依存して順位が変わる」

> 原著尺度での順位と別尺度での順位が、点推定で入れ替わる。

原著の主要尺度（`primary_metric_mapping.tsv` の対応づけ）での順位を基準に、
別尺度 × 別の評価遺伝子集合での順位と比べ、**手法の対ごとに**順序が入れ替わるかを機械的に判定した。
`rank_changes.tsv`（231,678 対）。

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
原著手法と加法モデルの対に限った逆転は §6.2 に分けて示す（`rank_changes_additive_pairs.tsv`、6,594 対）。

**逆転を最も多く引き起こす別尺度**は `magnitude_ratio`（効果の大きさ比）、`spearman_delta`、`pearson_raw`、
および平坦化プール版（`*__pooled_flat`）である。`magnitude_ratio` による逆転は解釈が明確で、
**加法モデルは効果の大きさを過大評価し（1.08–1.37）、原著手法は過小評価する（0.81–0.99）** 傾向がある。
MSE では加法モデルが勝つが「1 への近さ」では原著手法が勝つ、という構図である。

### 6.2 判定 3 — 「尺度が加法モデルに有利/不利」（加法モデルが不利になる尺度の探索）

> 加法モデルと原著手法の順位が、尺度の選択によって入れ替わる。**この項目は加法モデルが不利になる尺度の探索を含む。**

加法モデルの適用可能条件集合の上で（原著手法も同じ部分集合で再集計）、
**論文 × 加法モデル × 尺度 × 評価遺伝子集合の 1,512 通りを網羅的に探索した**（`additive_advantage_by_metric.tsv`）。
**加法モデルが負けたのは 189 通り（12.5%）**である。論文別（点推定、mean 集計）:

| 論文 | 加法モデル | 負けた尺度（抜粋） |
|---|---|---|
| 01 CPA | Single / Regression 両方 | r2_raw, r2_delta, spearman_delta, direction_concordance, frac_opposite_direction（各 5 尺度） |
| 03 AttentionPert | Single | magnitude_ratio |
| 04 scGPT | Single / Regression | magnitude_ratio |
| 07 AIDO.Cell | Single | magnitude_ratio |
| **08 Scouter** | **Single（15 尺度）** / Regression（5 尺度） | mse, mse_delta, normalized_mse_nochange, pearson_delta, spearman_delta, pearson_raw, magnitude_ratio ほか |
| 12 scLAMBDA | Single（6 尺度）/ Regression（2 尺度） | pearson_delta, spearman_delta, r2_delta, normalized_mse_nochange, direction_concordance |
| **13 biolord** | **Single（15 尺度）/ Regression（18 尺度）** | ほぼ全尺度（§6.4 の注意を参照） |
| 16 SC-MAMBA2 | Single | magnitude_ratio |

**加法モデルが不利になる尺度として明確に同定できたもの**:

1. **`magnitude_ratio`（効果の大きさ比、1 に近いほど良い）** — 7 論文で加法モデルが負ける。
   加法モデルは単独効果を足すため効果を過大評価し、深層モデルは平均へ縮小する。
   MSE では縮小のほうが不利だが、「1 への近さ」では過大評価のほうが不利になる。
2. **W2（2-Wasserstein、12 scLAMBDA の原著定義）** — §7 で詳述。決定論的な平均予測に構造的な不利を与える。
3. **GI スコア（05 scFoundation の定義）** — 純粋な加法予測に対して**定義できない**（§2.4(e)）。
4. **非加法的効果限定の評価** — Additive-Single の正規化 MSE は定義上 1.0、Pearson は定義不能。
   複雑なモデルが 1 を下回ればそこで必ず勝てる（本コホートでは下回った手法は無かった。§5.1）。
5. **評価遺伝子を「加法予測が外す遺伝子」で選ぶ尺度** — 02 GEARS の ED Fig. 6a（非加法遺伝子上の MSE）と
   03 AttentionPert の MSE(NAG) は、**素朴な加法予測からの乖離が大きい遺伝子を評価対象として選ぶ**。
   構造的に加法モデルに不利な設計であり、原著の尺度としてすでに存在する
   （`metric_inventory.tsv` の `notes`）。本監査ではこの 2 尺度を再計算していない（§9.2 の未実施事項）。
6. **01 CPA における順位・向き系の尺度** — R²、Spearman-delta、向き一致率で CPA が加法モデルを上回る。
   CPA の評価は全 131 OOD 組合せ（適用率 100%）なので、部分集合による偏りはない。

**判定: 「尺度の選択によって加法モデルと原著手法の順位が入れ替わる」は 8 論文で成立する**
（01, 03, 04, 07, 08, 12, 13, 16）。残る 5 論文（02, 05, 14, 15, 17）では、探索した全尺度で加法モデルが勝った。
**加法モデルが有利になる尺度だけを選んだわけではないことを示すため、負けた 189 通りを `additive_advantage_by_metric.tsv` に
すべて残している。**

### 6.3 判定 2 — 「尺度が性能を区別できない」

> No-Change 予測が当該尺度で、原著手法の値の 90% 以上のスコアを得る。

**操作化**（事前登録の基準を数値化したもの。基準自体は変更していない）: 大きいほど良い尺度は `NoChange / A`、
小さいほど良い尺度は `A / NoChange` を比とし、`>= 0.90` を該当とする。`magnitude_ratio` は向きが定義できないので対象外。
符号が異なり比が解釈できない場合は `ratio_interpretable = False` として判定から除く。
出力は `nochange_discrimination.tsv`、図は `figures/fig2_nochange_ratio_by_metric.{png,svg}`。

**(a) 生の Pearson と生の R² は、全 11 論文で No-Change と原著手法を区別できない（該当率 100%）。**

| 論文 | 原著手法の pearson_raw（全遺伝子） | No-Change | 比 |
|---|---|---|---|
| 01 CPA | 0.9928 | 0.9829 | 0.990 |
| 02 GEARS | 0.9874 | 0.9794 | 0.992 |
| 03 AttentionPert | 0.9846 | 0.9813 | 0.997 |
| 04 scGPT | 0.9887 | 0.9813 | 0.992 |
| **05 scFoundation** | 0.9753 | **0.9886** | **1.014（No-Change のほうが良い）** |
| **07 AIDO.Cell** | 0.9732 | **0.9886** | **1.016（No-Change のほうが良い）** |
| 08 Scouter | 0.9904 | 0.9811 | 0.991 |
| 12 scLAMBDA | 0.9925 | 0.9854 | 0.993 |
| 13 biolord | 0.9887 | 0.9794 | 0.991 |
| 16 SC-MAMBA2 | 0.9853 | 0.9813 | 0.996 |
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

全体では 2,688 の（論文 × サブグループ × 遺伝子集合 × 尺度 × 比較対象）の組合せのうち 783（29%）が該当した。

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
  Phase 3 では原著どおりに再現したうえで、加法モデルには train 内部 CV のみを使った。
  それでも Additive-Regression が RMSE で上回っている（3.46 対 3.73）。

**疑いがあるが確認できないもの（1 論文、未確認）**:

- **16 SC-MAMBA2** の `[DDP]` 設定: validation による選択を行わず、**5 epoch ごとに test を評価する**
  （`docs/audits/16_SC-MAMBA2.md` §4、L500–579）。原著の報告値がこの経路由来かどうかは、
  重み・ログが非公開のため確認できない。本監査が再現したのは `[PS]` 設定（val の生発現 Pearson で best model を選ぶ、
  epochs = 1）であり、報告値を再現できなかった（`docs/phase2_report.md` §5）。
  **「報告値が test による選択に由来する」とは断定していない。**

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

1. **02 GEARS の ED Fig. 6a（非加法遺伝子上の MSE）と 03 AttentionPert の MSE(NAG) の再計算。**
   §6.2 の 5 で「構造的に加法モデルに不利な尺度」として同定したが、評価遺伝子の選び方（条件ごとに
   素朴加法予測からの乖離が大きい上位 20 遺伝子）を原著コードから完全に特定できておらず、
   `result_process/NA_analysis.py` も未実行である。**この 2 尺度での加法モデルの不利は定量化していない。**
   Phase 4C（主効果と非加法的効果の定量化）で扱うのが適切と考える。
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

## 10. ユーザー／統括の判断が必要な事項

1. **§9.2.1 の 2 尺度（02 ED Fig. 6a、03 MSE(NAG)）を Phase 4C で再計算するか。**
   「加法モデルが構造的に不利になる尺度」の最有力候補であり、計画 §9.2.4 が明示的に探索を求めている項目である。
   原著コードの実行（CPU のみ、GPU 不要）が必要。
2. **出力パスの差異**: 計画 §9.2.1 は `results/phase4/metric_inventory.tsv` と書いているが、
   統括の指示に従い `results/phase4/metric_audit/metric_inventory.tsv` に置いた。Phase 5 の集計時に参照先を統一されたい。
3. **判定 2 の操作化**（§6.3 の比の定義）は、事前登録の文言「No-Change が原著手法の値の 90% 以上のスコア」を
   数値化したものである。基準そのものは変更していないが、Phase 5 でこの操作化を採用してよいか確認されたい。
4. **14 GenePert のモデル選択リーク（§8.2）** を Phase 5 の集計項目（RQ5: 原著の比較手法・分割・
   アブレーションが十分だったか）に明示的な行として立てるかどうか。
5. **16 SC-MAMBA2 の `[DDP]` 経路での test 評価（§8.2）** を「リークの疑い（未確認）」として
   Phase 5 で報告するかどうか。断定できる材料は無い。
6. **出力の容量**: `results/phase4/metric_audit/` の TSV 合計は 80 MB、うち `rank_changes.tsv` が 48 MB、
   `metric_ranks.tsv` が 11 MB である（共通形式の予測値 `preds/` 541 MB は `.gitignore` の `*.npz` により除外済み）。
   commit 前にこの 2 ファイルを gzip するか、`rank_changes_additive_pairs.tsv`（1.5 MB）のみを残すかを判断されたい。
   本サブエージェントは commit を行っていないため、現状はそのまま置いてある。

---

## 11. 次の作業の提案

1. Phase 4C（主効果と非加法的効果の定量化）に、本監査の `nonadditive_only_*.tsv` と
   共通形式の予測値 `results/phase4/metric_audit/preds/` をそのまま引き渡す（18 pack、原著の発現空間のまま）。
   §5.1 の「どの原著手法も非加法的効果に対して正規化 MSE < 1 を達成していない」という所見は H4 の中心的な証拠であり、
   Phase 4C で split・seed をまたいで確認されたい。
2. Phase 4D（Noise Ceiling）では、11 TxPert の split-half を生物学的再現性と混同しないこと（§9.2 の 4）。
3. Phase 5 では、§2.4 の「同名尺度の定義差」の表を、論文横断の比較表に付す注記として使うことを提案する。
   とくに 13 biolord の「手法ごとに異なる DE 遺伝子集合で比較している」点は、原著のベンチマーク設計上の
   問題として独立に記録する価値がある。

---

## 付録: 出力ファイル一覧

`results/phase4/metric_audit/` 以下:

| ファイル | 内容 |
|---|---|
| `metric_inventory.tsv` | 棚卸し（17 列 × 104 行）。計画 §9.2.1 |
| `official_metric_impls.tsv` | 公式評価関数の所在と import 可否（54 実装 + 47 件の not_found） |
| `official_vs_own_crosscheck.tsv` | 公式関数と独自実装の数値照合（11 論文 42 件、全件一致） |
| `official_crosscheck.py` | 上記の照合を各論文環境で実行するヘルパー（Notebook が書き出す） |
| `synthetic_diagnostics.tsv` | 人工データ × 13 予測 × 全尺度。計画 §9.2.2 |
| `synthetic_handchecks.tsv` | 手計算との照合 21 項目 |
| `synthetic_distribution_diagnostics.tsv` | 分布予測の人工データ診断（W2） |
| `real_reevaluation.tsv` | 実データの集計値（53,384 行。平坦化プール含む）。計画 §9.2.3 |
| `real_reevaluation_per_condition.tsv.gz` | 同、条件別（494,520 行） |
| `metric_ranks.tsv` | 尺度ごとの手法順位（104,892 行） |
| `rank_changes.tsv` | 判定 1（231,678 対、うち 28,136 対が逆転） |
| `rank_changes_additive_pairs.tsv` | 加法モデルが関わる順位逆転（6,594 対） |
| `nochange_discrimination.tsv` | 判定 2（No-Change 比） |
| `additive_advantage_by_metric.tsv` | 判定 3（加法モデルが負ける尺度の網羅的探索） |
| `perturbed_gene_exclusion.tsv` | 摂動対象遺伝子の除外あり/なしの比較 |
| `nonadditive_only_per_condition.tsv` / `nonadditive_only_summary.tsv` | 非加法的効果限定の評価 |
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
