# Phase 7 — 分母・スライス・推定量の再集計（査読指摘 Mo-2〜Mo-7, M-6, M-7）

- 作業日: 2026-12-27
- 担当: Phase 7 サブエージェント（CPU のみ。新規の GPU 計算・AWS 操作・データ削除は行っていない）
- 対象: `docs/phase7/referee_review.md` §6 の B 表のうち、既存の中間生成物から再集計すれば足りる項目と、
  既存ファイルから値を拾うだけの項目（T1〜T8）。
- 使用環境: `/data/conda/envs/rba-additive/bin/python`（`-I`、`OMP_NUM_THREADS=1` ほか 1 スレッド固定）
- **`manuscript/` は一切編集していない。`results/phase5/` も書き換えていない**
  （読む場合は `/tmp/claude-1000/s/183012991968/scratchpad/r2/phase5/` のコピーを使った）。
- スクリプト:
  - `scripts/phase7/denominator_recompute.py`（T1, T2, T3, T5）
  - `scripts/phase7/posthoc_null_expectation.py`（T4）
  - `scripts/phase7/reported_values_check.py`（T6, T7, T8）
- 出力:
  - `results/phase7/nochange_discrimination_by_slice.tsv`（T1）
  - `results/phase7/evaluation_pack_inventory.tsv`（T2）
  - `results/phase7/nan_to_zero_impact.tsv`（T3）
  - `results/phase7/posthoc_positive_null_expectation.tsv`（T4）
  - `results/phase7/benchmark_design_crosstab.tsv`, `benchmark_design_distinct_counts.tsv`,
    `benchmark_design_distinct_groups.tsv`（T5）
  - `results/phase7/lowrank_reported_values_check.tsv`（T6）
  - `results/phase7/batch_construct_variation_definition.tsv`（T7）
  - `results/phase7/noise_ceiling_estimand.tsv`（T8）

## 結論の要約（8 件すべて計算できた。ただし 2 件は「本文の数値を再現できない」が結論）

| 課題 | 結果 |
|---|---|
| T1 Mo-3 | 計算できた。本文の「0.981–1.015」は `pearson_raw` のみ・Fig 3b と同じスライスの値。`r2_raw` を入れると 0.9607–1.0461、全スライスでは **0.5013–1.0614**。Fig 3b 凡例の「≥ 0.98 in all 13 packs」は当該スライスでは正しい（最小 0.98056） |
| T2 Mo-2 | 計算できた。pack 数は 18 / 17 / 9 / 14 / 14 とファイルごとに異なる。本文の「15 evaluation packs」は**どのファイルの pack 数とも一致しない**（`nan_to_zero_affected_methods.tsv` の 15 **行**＝14 pack の取り違えと考えられる） |
| T3 Mo-4 | 計算できた。**GEARS Fig. 2f の正規化 MSE に対する置換の影響は厳密に 0**（置換は `m != 'mse'` の分岐内にしかない）。Pearson-delta 側は「置換なし」の値が数として存在しない（全条件 NaN）ので差を作れない |
| T4 Mo-7 | 計算できた（条件スワップ帰無を走査と同じ単位で作り直した。既計算のものは手法ごとのスカラー 1 個しか保存されていない）。遺伝子別の 76 は帰無期待値 0.0 で頑健。**一方「113 組合せ中 22（実測 23）」は帰無期待値 27.6 ± 3.3 で、偶然より少ない** |
| T5 M-7 | 計算できた。**distinct (前処理内容, 分割生成系, 主要尺度) = 10**（17 ではない） |
| T6 M-6b,c | 計算できた。負固有値の寄与 3.16%、±0.15 は 20 回の split-half 反復の SD、R²_∥ = 0.638 ± 0.037 / R²_⊥ = 0.600 ± 0.046、恒等式は循環ではなく独立に一致（差 3.6e-5） |
| T7 Mo-6 | 定義は実装から確定できた（median Pearson r の差）。しかし **「≤ 0.006」は実測の上限と一致しない**（全スライスの最大 \|Δr\| = 0.0114、Phase 4D 報告書自身の記載は 0.0097）。0.006 の出所は 2 候補あり、いずれも未確認 |
| T8 Mo-5 | 計算できた。Fig 5c 右の「ceiling」は **split-half 相関でも Spearman–Brown 補正値でもなく**、分散分解によるモーメント型の減衰上限 √(信頼性) |

---

## T1 — Mo-3: No-Change 識別比のスライス別再提示

### 実施内容
`results/phase4/metric_audit/nochange_discrimination.tsv.gz`（32,576 行）を
**指標 × subgroup × gene set × 集計統計量**ごとに再集計し、比（No-Change ÷ 提案手法に揃えた向き）の
min / median / max と pack 数・論文数を出した。出力 `results/phase7/nochange_discrimination_by_slice.tsv`
（全 1,286 スライス）。

### 方法
- 対象行は `is_proposed_method == True`（＝ No-Change 対「その論文自身の手法」）。
- `ratio_interpretable == False` の行（`r2_delta` など符号が変わりうる量）は除外した。
- `ratio` の向きは尺度ごとに揃えられていることを検算した：
  誤差系（`mse`, `rmse`, `mse_delta`, `normalized_mse_nochange`）は `value_target / value_nochange`、
  相関系（`pearson_raw`, `r2_raw` ほか）は `value_nochange / value_target`。
  どちらも **`ratio < 1` = 提案手法のほうが良い、`≈ 1` = 区別できない、`> 1` = No-Change のほうが良い**。
- subgroup は論文ごとにラベルが違うので、`__pooled__` / 個別ラベル / 全ラベル一括（`ALL_OWN_SUBGROUPS`）/
  両方（`POOLED+OWN`）の 4 つの scope で集計した。

### 実測値（主要スライスのみ。全体は TSV）

| 指標 | subgroup | gene set | 集計 | n_rows | pack | 論文 | min | median | max | ratio<0.90 の行数 |
|---|---|---|---|---|---|---|---|---|---|---|
| pearson_raw | pooled | all | mean | 20 | 14 | 13 | **0.9806** | 0.9921 | **1.0158** | 0 |
| pearson_raw | pooled | all | median | 20 | 14 | 13 | 0.9826 | 0.9930 | 1.0168 | 0 |
| pearson_raw | own（全ラベル） | all | mean | 57 | 11 | 11 | 0.9692 | 0.9930 | 1.0197 | 0 |
| pearson_raw | pooled | top20DE | mean | 15 | 11 | 11 | 0.8313 | 0.9020 | 0.9472 | 7 |
| pearson_raw | own（全ラベル） | top20DE | mean | 56 | 10 | 10 | 0.5500 | 0.8813 | 0.9890 | 33 |
| r2_raw | pooled | all | mean | 20 | 14 | 13 | **0.9607** | 0.9841 | **1.0461** | 0 |
| r2_raw | pooled | all | median | 20 | 14 | 13 | 0.9652 | 0.9859 | 1.0463 | 0 |
| r2_raw | own（全ラベル） | all | mean | 57 | 11 | 11 | 0.9374 | 0.9870 | 1.0539 | 0 |
| r2_raw | pooled | top20DE | mean | 12 | 8 | 8 | 0.5896 | 0.7052 | 0.7771 | 12 |
| r2_raw | own（全ラベル） | top20DE | mean | 50 | 10 | 10 | 0.5013 | 0.6645 | 0.9794 | 45 |

- `pearson_raw` と `r2_raw` の**全スライスを通した範囲は 0.5013–1.0614**
  （最小: r2_raw / top20DE / mean、最大: r2_raw / all_excl_perturbed / median）。査読者の「0.50–1.06」と一致。
- **本文の「0.981–1.015」が一致するのは `pearson_raw` だけ**であり、しかも値は Fig 3b のレシピ
  （論文自身の subgroup 平均、無い場合 `__pooled__`）に一致する。pooled のみのスライスでは 0.9806–1.0158
  （丸めると 0.981–1.016）で、本文の上端 1.015 は Fig 3b 側の値である。

### Fig 3b 凡例「the ratio is at least 0.98 in all 13 packs」の検証
`scripts/phase6/make_figures.py` L717–760 のレシピ（`metric=pearson_raw`, `gene_set=all`,
`agg_stat=mean`、代表手法 1 つ、論文自身の subgroup の平均、無い場合 `__pooled__`）を再現した
（`t1_fig3b_check()`）。13 pack の比は 0.98056（14 GenePert）〜1.01535（07 AIDO.Cell）で、
**凡例の「≥ 0.98」はこのスライスでは正しい**。
図から落ちている 14 番目の pack（`14_GenePert_wessels`）も同じ `__pooled__` 行を参照するため値は同一
（0.98056）で、14 pack にしても「≥ 0.98」は保たれる。
ただし **`r2_raw` では同じレシピの pooled 最小が 0.9607** なので、「≥ 0.98」は raw Pearson 限定の記述である。

### 本文の修正案（英語）
> In real data, **raw Pearson correlation fails to separate No-Change from the proposed method in all
> 13 studies (14 evaluation packs) where it could be evaluated** — ratios 0.981–1.016 with subgroups
> pooled over all genes under mean aggregation (0.981–1.015 when the ratio is averaged over each
> paper's own subgroups, as plotted in Fig. 3b), and in two (scFoundation, AIDO.Cell) No-Change scores
> *better*. Raw R² behaves the same way on the same slice (0.961–1.046). **Both statements are
> slice-specific: across all metric × subgroup × gene-set × aggregation slices the ratio ranges from
> 0.50 to 1.06, so the failure to discriminate is a property of these raw, all-gene metrics and not of
> every slice** (Supplementary Table; `results/phase7/nochange_discrimination_by_slice.tsv`).

Fig 3b 凡例は "the ratio is at least 0.98 in all 13 packs" → "the raw-Pearson ratio is at least 0.98 in
all 13 packs (0.96 for raw R² on the same slice)" に改める。

### 計算できなかったこと・未確認事項
なし。全スライスを再集計できた。

---

## T2 — Mo-2: evaluation pack の定義と分母の棚卸し

### 実施内容
4 ファイル（`nochange_discrimination.tsv.gz`, `rank_changes.tsv.gz`,
`degenerate_de_nochange_evidence.tsv`, `metric_inventory.tsv`）に加えて
`degenerate_de_scan.tsv`, `nan_to_zero_affected_methods.tsv`, `pack_consistency_checks.tsv`,
`primary_metric_mapping.tsv`, `results/phase4/learning_curve/dataset_variants.tsv` を突き合わせ、
pack ごとに paper_id・データセット・前処理版・主要尺度・subgroup ラベル・手法集合・提案手法の有無を
実測した。出力 `results/phase7/evaluation_pack_inventory.tsv`（18 行）。

### 実測値

| ファイル | pack 数 | 論文数 | 欠けている論文 |
|---|---|---|---|
| `nochange_discrimination.tsv.gz` | **18** | 17 | なし（14 GenePert が norman/wessels の 2 pack） |
| `rank_changes.tsv.gz` | **17** | 16 | 11 TxPert |
| `degenerate_de_nochange_evidence.tsv` | **9** | 9 | 02,03,08,09,11,12,14,17 |
| `degenerate_de_scan.tsv`（de20_idx を持つ pack） | **14** | 14 | 11 TxPert, 14 GenePert×2, 17 SAMS-VAE |
| `nan_to_zero_affected_methods.tsv` | **14**（15 **行**） | 14 | 同上 |
| `metric_inventory.tsv` | （pack 列なし）論文 17 | 17 | — |
| 提案手法を含む pack（`nochange_discrimination`） | **14** | 13 | 06, 09, 10, 11 |

pack の操作的定義は **「論文 × データセット × その論文の評価条件一式（分割・subgroup 定義・評価遺伝子集合）」**
でデータと整合する。根拠:
- 14 GenePert だけが 2 pack（`14_GenePert` = Norman2019、`14_GenePert_wessels` = Wessels2023）で、
  「論文 × データセット」の積になっている。
- 13 biolord は 1 pack のまま `de20_idx`（原著の `top_non_zero_de_20`）と
  `de20_idx_rank_genes_cov_all`（比較手法側）の 2 つの評価遺伝子集合を持つ
  （`degenerate_de_scan.tsv`）。すなわち pack は評価遺伝子集合より粗い単位である。
- 06 GeneCompass も 1 pack で `de20_idx` と `de20_nondropout_idx` の 2 つを持つ。

### 本文の各分母の判定

| 本文の表現 | 実測 | 判定 |
|---|---|---|
| "Nine evaluation packs contain such conditions, and in the 7 of those ... in 6"（現行 301–303 行） | 9 pack / 提案手法あり 7 pack / No-Change が良いのは 6（CPA のみ逆） | **正しい**（Phase 7 の訂正で M-1 は解消済み） |
| "in our 15 evaluation packs"（344 行） | **どのファイルの pack 数とも一致しない。** `nan_to_zero_affected_methods.tsv` は 15 行だが 14 pack（03 AttentionPert が Ctrl と NoChange の 2 行を持つため）。走査の母集団は `de20_idx` を持つ 14 pack（`notebooks/18_MetricAudit.ipynb` cell 65 の `for pk, p in packs.items(): de = p.get("de20_idx"); if de is None: continue`） | **誤り。14 pack / 14 論文が正しい** |
| "all 13 studies where they could be evaluated"（288 行）/ Fig 3b "all 13 packs" | 提案手法を含むのは 14 pack / 13 論文 | **studies と packs の混用。「13 studies (14 packs)」が正しい** |
| Fig 3d "all 16 audited packs" | `rank_changes` は 17 pack / 16 論文 | **「16 studies (17 packs)」が正しい** |
| "all 16 studies"（本文 279 行） | 16 論文（11 TxPert が rank 表に無い） | **正しい** |

### 本文の修正案（英語）
Supplementary Methods に定義を 1 文置く:
> **Evaluation pack.** One study × one dataset × that study's own evaluation condition set (its split,
> its subgroup definition and its control source). A pack may carry more than one evaluation gene list
> (13 biolord and 06 GeneCompass each carry two), and one study may contribute more than one pack
> (14 GenePert contributes two: Norman2019 and Wessels2023). The cohort of 17 studies yields 18 packs,
> of which 14 contain the study's own prediction.

本文 344 行は "in our 15 evaluation packs" → "**in the 14 packs that carry a top-20 DE gene list**" に改める。
各分母は "N studies / M packs" の形で両方書く。

### 計算できなかったこと・未確認事項
- `metric_inventory.tsv` は pack 列を持たず論文単位なので、pack への対応づけは paper_id 経由の推定に留まる
  （1 論文 1 pack の 16 論文については一意、14 GenePert のみ 2 pack に分かれる）。
- 「15」の本当の出所は**未確認**。行数 15 の取り違えが最も整合するが、原稿執筆時の意図は確認できない。

---

## T3 — Mo-4: NaN→0 置換の影響の定量

### 実施内容
`nan_to_zero_implementations.tsv`, `nan_to_zero_affected_methods.tsv`,
`results/02_GEARS/fig2f_reproduction.tsv`, `fig2f_per_seed.tsv`,
`results/phase5/t13b_02gears_normalised_mse_variants.tsv`（scratchpad のコピー）,
`results/phase6/02_GEARS/final_values.json` を読み、置換あり／なしの値を作れるかを判定した。
出力 `results/phase7/nan_to_zero_impact.tsv`。

### 方法と決定的な事実
`/data/conda/envs/rba-gears/lib/python3.10/site-packages/gears/inference.py` の
18 箇所の `if np.isnan(val): val = 0` を 1 箇所ずつ読んだ（L85–91, L99–105, L211–223, L340–357,
L465–477, L536–548, L554–566, L571–583, L587–600, L604–617）。
**すべてが `if m == 'pearson'`（`compute_metrics`、L86）または `if m != 'mse'`（他の 5 関数）の分岐の内側にある。**
MSE は `else` 分岐で計算され、置換を通らない:

```
# gears/inference.py L340-354 (non_dropout_analysis)
for m, fct in metric2fct.items():
    if m != 'mse':
        ...
        if np.isnan(val):
            val = 0
        pert_metric[pert][m + '_top20_de_non_dropout'] = val
    else:
        val = fct(... - ctrl ..., ... - ctrl ...)
        pert_metric[pert][m + '_top20_de_non_dropout'] = val   # ← 置換なし
```

GEARS Fig. 2f は分子・分母ともに `mse_top20_de_non_dropout`（MSE）である
（`results/phase6/02_GEARS/final_values.json` の `adopted_convention`：
評価遺伝子 `adata.uns['top_non_dropout_de_20']`、分母 = 全 `combo_seen2` 条件の No-Perturb 平均という
定数 0.647798）。したがって **置換は Fig. 2f の正規化 MSE を動かしえない**。

### 実測値

| 対象 | 置換あり | 置換なし | 差 | 計算可否 |
|---|---|---|---|---|
| 02 GEARS Fig. 2f 正規化 MSE — GEARS | 0.220115 | 0.220115 | **0.000000** | 可 |
| 同 — Additive-Single | 0.078104 | 0.078104 | **0.000000** | 可 |
| 同 — Additive-Regression | 0.059194 | 0.059194 | **0.000000** | 可 |
| 同 — No-Perturb（分母を与えるモデル） | 1.050367 | 1.050367 | **0.000000** | 可 |
| 各 pack の top-20 DE Pearson-delta（参照モデル） | 0.0 | 定義不能 | 作れない | 不可 |

Pearson-delta 側は `nan_to_zero_affected_methods.tsv` の 15 行すべてで `n_nan == n_conditions`
（01 CPA 131/131、02 GEARS 107/107、03 AttentionPert Ctrl 116/116 と NoChange 116/116、04 scGPT 116/116、
05 scFoundation 109/109、06 GeneCompass 107/107、07 AIDO.Cell 109/109、08 Scouter 47/47、
09 scLong 116/116、10 PertAdapt 109/109、12 scLAMBDA 99/99、13 biolord 107/107、15 scGenePT 116/116、
16 SC-MAMBA2 116/116）。NaN を除外すると平均を取る条件が 1 件も残らないので、
**「置換なし」の値は数として存在せず、差を作れない**。
すなわち置換は「定義不能」を「相関 0」に変える操作であり、その大きさは「定義不能 → 0.0」としか書けない。

なお 03 AttentionPert が**論文に報告している** Ctrl の ρΔ は全 5,045 遺伝子版で、
再現値 −0.00006（float32 の丸め誤差に由来する微小な相関、`docs/audits/03_AttentionPert.md` L75–76）であり、
NaN ではない。したがってこの置換で動いた**公表値**は、本監査の範囲では 1 つも特定できていない。

### 本文の修正案（英語）
> **M4 — undefined-value handling acts only on the baselines.** The GEARS-lineage metric code replaces a
> non-computable Pearson correlation with zero before averaging (`if np.isnan(val): val = 0`), and the
> substitution is gated to the correlation metrics: in `gears/inference.py` every occurrence sits inside
> an `if m != 'mse'` branch, so MSE is never substituted. Scanning the 31 located official
> implementations, 11 of 17 studies contain the substitution. Measuring who it affects: in the 14 packs
> that carry a top-20 DE gene list, a top-20 DE Pearson-delta is undefined **only for the reference
> models (No-Change, No-Perturb, control) and for every one of their conditions** (107/107 for GEARS,
> 116/116 for scGPT); it never occurs for a trained method. The substitution therefore replaces an
> undefined value with "zero correlation" for the baselines only, systematically and in one direction.
> **Its size on any published number is not quantifiable in either direction: without the substitution
> the baselines' top-20 DE Pearson-delta has no value at all (every condition is undefined), and
> GEARS's own Figure 2f is normalised MSE, which the substitution does not touch (difference exactly
> zero; `results/phase7/nan_to_zero_impact.tsv`).**

**原稿の "GEARS's own Figure 2f normalises by the No-Perturb model, so the model supplying the denominator
is the sole target of the substitution."（336–338 行）は削除するか、上のように機構を明示して書き換える必要がある。**
現在の文は、置換が Fig. 2f の値を動かすと読める。
また Mo-11-5 が指摘する "pins the floor of the comparison at 'zero correlation', systematically and in one
direction."（334–336 行）は、尺度を Pearson 系に限ったうえでなら事実記述として維持できる。

### 計算できなかったこと・未確認事項
- 置換が実際に動かした**公表値**の特定: できていない。Pearson-delta 系の公表値のうち、
  参照モデル（No-Change / No-Perturb / Ctrl）の top-20 DE 値を表に載せている論文を網羅的に確認していない。
  本作業では 03 AttentionPert のみ確認し、同論文の公表値は全遺伝子版で影響外であることを確かめた。

---

## T4 — Mo-7: 事後探索の陽性数に対する帰無期待値

### 実施内容
`results/phase6/nonadditive/g1_gene_by_variant_r2.tsv.gz`, `g2_gene_level_pooled.tsv.gz`,
`t8_positive_eps_r2_search.tsv`, `t9_top_positive_rows.tsv`,
`results/phase4/metric_audit/nonadditive_null_level.tsv`,
`manuscript/supplementary_methods.md` S9.3 を確認したうえで、
**条件スワップ帰無を走査と同じ単位で作り直した**。出力 `results/phase7/posthoc_positive_null_expectation.tsv`。

### 既計算の帰無が使えなかった理由（重要）
S9.3 は "A condition-swap null was also computed." と書くが、保存されているのは
`results/phase4/nonadditive/model_eps_percondition.tsv.gz` の
**`eps_pearson_permnull_mean` という列 1 本だけ**である。その実体は
`notebooks/20_NonAdditiveEffect.ipynb` cell 39 の `eval_eps()` 末尾:

```
if len(cand) > 2:
    perm = []
    for _ in range(20):
        sh = list(cand); rng.shuffle(sh)
        for c, c2 in zip(cand, sh):
            if c2 == c: continue
            a_, b_ = eo[c2], ep[c]
            if a_.std() > 0 and b_.std() > 0:
                perm.append(np.corrcoef(a_, b_)[0, 1])
    T["eps_pearson_permnull_mean"] = float(np.mean(perm)) if perm else np.nan
```

すなわち (i) **R² ではなく Pearson 相関**、(ii) 条件ごとではなく **run ごとのスカラー 1 個**、
(iii) 遺伝子方向には一切分解されていない。Results 5 の走査（遺伝子別 pooled R²・手法×条件別 eps_r2）に
そのまま当てはめることはできない。
`nonadditive_null_level.tsv`（ε = 0 合成対照）も、原著手法については合成データでの再学習が必要なため
`additive_regression` / `additive_single` / `interaction_*` / `lowrank_*` の 7 行しか持たず
（`docs/phase4c_nonadditive_effect.md` L424）、走査の帰無には使えない。

### 方法（新たに作った帰無。GPU 不要・CPU のみ）
`scripts/phase6/gene_unit.py` の `pred_loader` をそのまま再利用し（読み取りのみ）、評価対象を
`model_eps_percondition.tsv.gz` の `n_singles_in_train == 2` かつ 14 変種に限った
**968 行（手法×split×条件）・113 ユニーク組合せ・5,045 遺伝子**で残差を作り直した。
観測の走査結果が保存値と一致することを確認した（遺伝子 76、ε エネルギー 23.58%、pooled R² −1.2587 =
`g5_gene_bootstrap_overall.json` と一致）。

帰無: 各変種内で評価行の **予測残差 ε̂ はそのままに、比較相手の観測残差を別条件のものに入れ替える**
（固定点なしの順列 = derangement）。
`SSE_null[g] = Σ_c (ε̂_c[g] − ε_obs[π(c)][g])²`, `SST_null[g] = Σ_c ε_obs[π(c)][g]²`。
200 回。乱数種 20261227。1 行しか持たない変種は入れ替え不能だが、本走査には該当なし。

### 実測値

| 走査の量 | 観測 | 帰無 平均 ± SD | 帰無 95% 区間 | 帰無 ≥ 観測 の割合 |
|---|---|---|---|---|
| pooled ε R² > 0 の遺伝子数（/5,045） | **76** | **0.00 ± 0.00** | [0, 0] | 0/200 |
| その遺伝子が担う ε エネルギー比 | 0.2358 | 0.0000 ± 0.0000 | [0, 0] | 0/200 |
| eps_r2 > 0 の 手法×条件 行数（/968） | **120** | **38.79 ± 5.06** | [30.0, 50.0] | 0/200 |
| 少なくとも 1 変種が正の組合せ数（/113） | **23** | **27.59 ± 3.32** | [21.0, 34.0] | **187/200 (93.5%)** |
| 少なくとも 1 条件で正の変種数（/14） | **13** | **5.68 ± 1.44** | [3, 9] | 0/200 |
| 陽性組合せあたりの陽性行数（集中度） | **5.22** | **1.41 ± 0.13** | [1.19, 1.67] | 0/200 |
| 全遺伝子 pooled ε R² | −1.2587 | −2.0493 ± 0.0182 | [−2.087, −2.016] | 0/200 |

### 解釈（仮説に反する部分も含めてそのまま書く）
1. **遺伝子別の 76 遺伝子は偶然では説明できない。** 帰無では 200 回すべてで 0 遺伝子であり、
   観測の 76（ε エネルギーの 23.6%）は帰無水準から明確に離れている。原稿の主張を支持する。
2. **「113 組合せ中 22（実測 23）」は、偶然の期待値より少ない。** 帰無期待値は 27.6 ± 3.3 で、
   200 回中 187 回（93.5%）が 23 以上になる。
   **「22 of the 113 combinations have at least one variant positive」は、条件特異的な予測能力の証拠として
   提示できない。** 組合せ数ではなく**集中度**（陽性組合せあたりの陽性行数 5.22 対帰無 1.41）が
   帰無から離れている量である。
3. **【Phase 7c 訂正】**「14 変種中 13 が少なくとも 1 条件で正」は帰無（5.68 ± 1.44）より多く、
   **帰無試行 200 回のすべてを上回る**（帰無の最大値は 11、`frac_null_ge_observed` = 0.0）。
   本項は当初「帰無でも平均 5.7 変種が正になる（＝走査の自由度だけで半数近くが『どこかで正』になる）」と
   だけ書いており、観測の 13 が帰無分布の外にあることを述べていなかった。
   これが原稿の「neither count exceeds chance」という誤りの出所である（`docs/phase7/final_correction.md`）。
   正しくは、**帰無を超えないのは組合せ数だけ**であり、変種数・集中度・陽性遺伝子数はいずれも超える。
4. 副次的な実測の食い違い: 本文は「22 of the 113」と書くが、
   `model_eps_percondition.tsv.gz` から直接数えた**陽性組合せ数は 23**
   （`t8_positive_eps_r2_search.tsv` の `n_cond_positive` の和ではなく、組合せのユニーク数）。

### 本文の修正案（英語）
> **We searched for conditions where the audited methods do predict ε, and found some, but the search
> needs its own null.** Thirteen of the 14 variants have a positive ε R² in at least one condition and
> **23** of the 113 combinations have at least one variant positive; under a condition-swap null
> (each variant's predicted residual scored against the observed residual of a different condition,
> 200 draws) the expected counts are 5.7 ± 1.4 variants and **27.6 ± 3.3 combinations**, so neither
> count exceeds chance — **the number of positive combinations is in fact below it.** What does exceed
> chance is the concentration (5.22 positive rows per positive combination against 1.41 ± 0.13) and,
> decisively, the gene-level result:

**【Phase 7c 訂正】上の修正案の「so neither count exceeds chance」は誤りである。**
変種数 13 は帰無試行 200 回すべて（最大 11）を上回る。帰無を超えないのは組合せ数だけである。
原稿に採用された最終的な文言は `docs/phase7/final_correction.md` を参照。以下は当時の案をそのまま残したもの。

> （続き） **76 of 5,045 genes — carrying 23.6% of the total ε energy — have
> a positive pooled R², against 0 genes in all 200 null draws** (Supplementary Table;
> `results/phase7/posthoc_positive_null_expectation.tsv`).

### 計算できなかったこと・未確認事項
- ε = 0 合成対照の帰無を原著手法について作ることは、合成データでの再学習（GPU）が必要なので実施していない
  （方針どおり）。本作業の帰無は条件スワップのみである。
- 条件スワップ帰無は「ε̂ が条件特異的かどうか」を測る帰無であり、「ノイズ平滑化だけで正になるか」は測らない。
  両者は別の帰無であり、後者は ε = 0 合成対照でしか作れない。

---

## T5 — M-7: ベンチマーク設計の独立性クロス表

### 実施内容
`docs/audit_registry.tsv`, `results/phase4/learning_curve/dataset_inventory.tsv` /
`dataset_variants.tsv`, `results/phase5/t12b_norman_preprocessing_concentration.tsv`（scratchpad コピー）,
`primary_metric_mapping.tsv`, `metric_inventory.tsv`, `official_metric_impls.tsv`,
`nan_to_zero_implementations.tsv`, `nochange_discrimination.tsv.gz`（subgroup ラベル）, `docs/audits/*.md`
から、論文 × (前処理変種, 分割生成コード/版, subgroup 定義, 主要尺度, 評価関数実装) のクロス表を作った。
出力 `results/phase7/benchmark_design_crosstab.tsv`（17 行 × 18 列）、
`benchmark_design_distinct_counts.tsv`、`benchmark_design_distinct_groups.tsv`。

分割生成コード/版は `docs/audits/*.md` から人手で転記し、行番号を `split_generator_source` 列に記録した
（推測はしていない）。

### 実測値 — クロス表（要約）

| 論文 | 主データ前処理（内容群） | 分割生成系 | 分割生成コード/版（出典） | 主要尺度（写像） | 評価関数が gears/inference.py | NaN→0 箇所数 |
|---|---|---|---|---|---|---|
| 01 CPA | Norman2019/CPA | 論文固有 | 著者 notebook `Norman19.ipynb` cell 49 → h5ad obs split2–14（seed なし、再生成不能）（01_CPA.md L40–41） | r2_raw / top20DE | no | 0 |
| 02 GEARS | N-GEARS | GEARS DataSplitter | cell-gears 0.1.1（02_GEARS.md L50） | mse / top20DE | **yes** | 18 |
| 03 AttentionPert | N-GEARS | GEARS DataSplitter | 同梱 DataSplitter（GEARS 0.0.x 系、GO フィルタなし）（03_AttentionPert.md L52–53） | mse / top20DE | **yes** | 18 |
| 04 scGPT | N-GEARS | GEARS DataSplitter | cell-gears 0.0.2（04_scGPT.md L13, L38） | pearson_delta / top20DE | no | 0 |
| 05 scFoundation | N-scFound | GEARS DataSplitter | fork 同梱 DataSplitter（fork version.py 0.0.2 + 改変）（05_scFoundation.md L54, L154） | mse / top20DE | **yes** | 18 |
| 06 GeneCompass | Norman2019/GeneCompass(3040) | GEARS DataSplitter | 同梱 `geares`（version.py 0.0.3 改変）（06_GeneCompass.md L72–73） | mse / top20DE | **yes** | 36 |
| 07 AIDO.Cell | N-scFound | GEARS DataSplitter | scFoundation fork DataSplitter（07_AIDO.Cell.md L26, L49） | mse / top20DE | **yes** | 18 |
| 08 Scouter | N-GEARS | 論文固有 | Scouter `subgroup()`（主）。GEARS 分割は追加解析（08_Scouter.md L39–40） | normalized_mse_nochange / top20DE | no | 0 |
| 09 scLong | N-GEARS | GEARS DataSplitter | 同梱 fork `GEARS/gears_reduce`（0.0.2、GO フィルタなし）（09_scLong.md L24, L41） | mse / top20DE | **yes** | 18 |
| 10 PertAdapt | N-scFound | GEARS DataSplitter | 公式 `gears/data_utils.py DataSplitter.split_data`（10_PertAdapt.md L43） | mse / top20DE | **yes** | 18 |
| 11 TxPert | N-GEARS | GEARS DataSplitter | cell-gears 0.1.2（11_TxPert.md L39） | pearson_delta / top20DE | no | 5 |
| 12 scLAMBDA | Norman2019/scLAMBDA | 著者による GEARS 方式の再実装 | `sclambda.utils.data_split`（12_scLAMBDA.md L47） | pearson_delta / all | no | 0 |
| 13 biolord | Norman2019/biolord | GEARS DataSplitter | GEARS git aa1e003（13_biolord.md L34, L57） | normalized_mse_nochange / top20DE | **yes** | 22 |
| 14 GenePert | N-GEARS | 論文固有 | `KFold(n_splits=5, shuffle=True, random_state=2024)`（14_GenePert.md L32） | rmse / all | no | 0 |
| 15 scGenePT | N-GEARS | GEARS DataSplitter | cell-gears 0.0.2（15_scGenePT.md L51） | pearson_delta / top20DE | **yes** | 18 |
| 16 SC-MAMBA2 | N-GEARS | GEARS DataSplitter | cell-gears 0.0.2（16_SC-MAMBA2.md L48） | pearson_delta / top20DE | **yes** | 18 |
| 17 SAMS-VAE | Norman2019/scPerturb | 論文固有 | `NormanOODCombinationDataModule._get_split_labels`（17_SAMS-VAE.md L58, L62） | pearson_delta / all | no | 0 |

subgroup 定義の実測（`nochange_discrimination.tsv.gz` のラベル）:
- GEARS 系 4 分類をそのまま使うが **ラベル表記が論文ごとに違う**:
  `combo_seen0/1/2 + unseen_single`（02, 05, 07, 10, 13）、`Seen0/1/2 + Single Unseen`（16）、
  `Seen 0/2, Seen 1/2, Seen 2/2, Seen 0/1`（03, 09, 15）、`seen0/1/2 + single`（04, 08, 12）。
- 14 GenePert と 17 SAMS-VAE は seen0/1/2 の subgroup を持たない（分割方式が違うため）。
- 01 CPA, 06 GeneCompass, 11 TxPert は `__pooled__` のみ。

### 実測値 — distinct 設計数

| 定義 | 粒度 | n |
|---|---|---|
| コホートの論文数 | — | 17 |
| 独立した実験（データセット） | — | **1**（Norman2019。Wessels2023 は 14 GenePert の追加解析のみ） |
| 主データの前処理版（ファイル） | file | 8 |
| 主データの前処理内容群 | 内容一致（バーコード・nnz・X 総和） | 7 |
| 分割生成系 | coarse | **3**（GEARS DataSplitter 12 本 / 論文固有 4 本 / GEARS 方式の再実装 1 本） |
| 分割生成コード+版 文字列 | fine | 15 |
| 主要尺度（写像後） | 尺度族 | 5 |
| （主要尺度, 遺伝子集合） | 尺度族 | 6 |
| **(前処理内容群, 分割生成系, 主要尺度)** | **coarse** | **10** |
| (前処理内容群, 分割生成コード+版, 主要尺度+遺伝子集合) | fine | 15 |
| 公式評価コードが gears/inference.py | — | 10 |
| GEARS 系 NaN→0 置換を含む | — | 11 |

10 組の内訳（`benchmark_design_distinct_groups.tsv`）:

| 前処理内容群 | 分割生成系 | 主要尺度 | 論文 |
|---|---|---|---|
| N-GEARS | GEARS DataSplitter | mse | 02, 03, 09 |
| N-GEARS | GEARS DataSplitter | pearson_delta | 04, 11, 15, 16 |
| N-GEARS | 論文固有 | normalized_mse_nochange | 08 |
| N-GEARS | 論文固有 | rmse | 14 |
| N-scFound | GEARS DataSplitter | mse | 05, 07, 10 |
| Norman2019/CPA | 論文固有 | r2_raw | 01 |
| Norman2019/GeneCompass(3040) | GEARS DataSplitter | mse | 06 |
| Norman2019/biolord | GEARS DataSplitter | normalized_mse_nochange | 13 |
| Norman2019/scLAMBDA | GEARS 方式の再実装 | pearson_delta | 12 |
| Norman2019/scPerturb | 論文固有 | pearson_delta | 17 |

### 本文の修正案（英語）
> Results 1: "17 benchmark designs applied to one experiment" → **"17 published benchmarks that reduce
> to 10 distinct (preprocessing content, split generator, primary metric) designs applied to one
> experiment: one dataset, 7 distinct preprocessing contents in 8 files, 3 split-generator families
> (12 of the 17 call a GEARS-lineage `DataSplitter`), and 5 distinct primary metrics. The largest
> single design — GEARS preprocessing, GEARS split, Pearson-delta — covers 4 studies
> (Supplementary Table; `results/phase7/benchmark_design_crosstab.tsv`)."**

Discussion の説明評価表と Table 2 の根拠列は「/17」のままでよいが、
**「17 は設計の数ではなく論文の数であり、設計としては 10 に帰着する」という 1 文を Results 1 に置く**こと。

### 計算できなかったこと・未確認事項
- 「subgroup 定義」は**ラベル表記**の違いしか機械的に確認できていない。
  同じ `combo_seen2` が論文間で同一の条件集合を指すかは、cell-gears の版・GO フィルタの有無で異なる
  （`docs/gears_split_check.md` §5 のとおり、同じ「seed 1」でも 9/43/19/36 と 9/52/18/37 に分かれる）。
  クロス表の `split_generator_code_version` 列がこの違いを担っている。
- 01 CPA の分割は seed なしで再生成不能（`docs/audits/01_CPA.md` L40）。
  「分割生成コード/版」は著者 notebook の記録に依存する。
- 03 AttentionPert の同梱 DataSplitter の正確な cell-gears 版は**未確認**
  （`envs` には 0.0.4 が記載されるが、分割コードは同梱版を使うため版番号と一致する保証がない。
  `docs/audits/03_AttentionPert.md` L30）。

---

## T6 — M-6(b)(c): 低ランク解析の未記載数値の確認

出力 `results/phase7/lowrank_reported_values_check.tsv`。

| 項目 | 実測値 | 根拠（ファイル / コード行） |
|---|---|---|
| ノイズ補正後スペクトルの負固有値の寄与 | **neg_frac = 0.0315507（3.16%）**。定義は **−Σ(負の固有値)/Σ(正の固有値)**（個数比ではない） | `results/phase6/lowrank/lowrank_component_spectra.tsv` 行 `eps_true(noise corrected)`; `results/phase4/learning_curve/eps_structure_vs_simulation.tsv` |
| 0 への切り詰めの実装箇所 | `scripts/phase6/lowrank_orthogonal_decomposition.py` **L67** `pos = np.clip(ev, 0, None)`（定義コメント L62–66、neg_frac 算出 L78）。同一定義が `notebooks/22_LearningCurve.ipynb` cell 75 L25–42 にもある。in-sample 累積寄与率は別に **L227** `ev_true[ev_true > 0].sum()` で正規化 | 同上 |
| 77.70% ± 0.15 の ± | `sd_proj_frac = 0.00150734`（＝0.15 パーセントポイント）。**20 回の細胞 split-half 反復**（`/data/rba/processed/phase4c/eps_splithalf_lognorm.npz` の `EA`, `EB` は shape (20, 131, 5045)）にわたる `frac_r = <Π EA_r, EB_r>/<EA_r, EB_r>` の標本 SD（ddof=1） | `lowrank_orthogonal_decomposition.tsv`; 生成コード L117–132 |
| ノイズ補正後 / 観測の取り違え | 補正後 proj_frac = **0.776968**（77.70%）、観測 pseudobulk = **0.766200**（76.62%）、split-half 平均の観測 = 0.766118 | `lowrank_orthogonal_decomposition.tsv`; 生成コード L108–132 |
| R²_∥ / R²_⊥（rank-10） | **R²_∥ = 0.637610 ± 0.036816、R²_⊥ = 0.599510 ± 0.045758**、perp_share = 0.223032 ± 0.001488。± は 20 反復 × 2 方向（fit/evaluate の入れ替え）= 40 値の SD | `lowrank_component_recovery.tsv`; 生成コード L164–186 |
| 恒等式 0.7770 × 0.6376 = 0.4954 の照合 | **一致する**。proj_frac × R²_∥ = 0.4954026 に対し `r2_svd_then_gene_additive_mean(k=10)` = 0.4954390（差 3.6e-5）。直交側も perp_frac × R²_⊥ = 0.1337099 に対し `diff_mean(k=10)` = 0.1336960（差 1.4e-5） | `lowrank_crossfit_scorediff.tsv` |
| 恒等式は循環か | **循環ではない**。R²_∥ と R²_⊥ は部分空間ごとに**独立の分母**（`den_par = <Π EA, Π EB>`, `den_perp = <EA_⊥, EB_⊥>`）で推定されており、0.5995 を 0.1337/0.2230 として定義してはいない（生成コード L174–186） | 同上 |
| 参加比 5.24 / 8.12 とサロゲート 124–128 | 実データ補正後 **PR = 5.24304**、観測 **8.11349**。サロゲート（観測＝信号＋同量のノイズ）: sparse 0.5 = 127.594、sparse 0.9 = 127.298、sparse 0.99 = 123.819、random = 127.656。真成分のみ: 127.568 / 127.034 / 121.117 / 127.668。**反復数はサロゲート 5 回、実データ split-half 20 回** | `eps_structure_vs_simulation.tsv`; `notebooks/22_LearningCurve.ipynb` cell 75 `main()`（`for rep in range(5)`） |
| 比 | 補正後実データ基準 **23.62–24.35 倍**。同条件どうし（補正後実データ 対 サロゲート真成分）では **23.10–24.35 倍**。未補正実データ 8.11 基準では 15.26–15.73 倍 | 同上 |
| 部分空間の次元 | rank(M) = **71**（numpy `matrix_rank` も 71、trace(Π) = 71.0）、71/131 = **0.541985**。等方帰無参照の射影比は 0.541989（5 回） | `lowrank_verification.json`; `lowrank_orthogonal_decomposition.tsv` |
| in-sample 累積寄与率が 1 にならない | rank 131 の行は **0.968449**（負固有値を分子から外し、分母は正固有値和のため） | `lowrank_insample_spectrum.tsv`; 生成コード L220–229 |

### 本文の修正案（英語）
Methods（または S9.5）に 1 文:
> The noise-corrected spectrum contains negative eigenvalues contributing 3.2% of the positive
> eigenvalue sum (−Σλ⁻ / Σλ⁺ = 0.0316); these are clipped to zero before the participation ratio, n90
> and the cumulative-variance curve are computed
> (`scripts/phase6/lowrank_orthogonal_decomposition.py` L67), which is why the cumulative curve reaches
> 0.968 rather than 1 at full rank. **The ± on 77.70% is the standard deviation over the 20 cell
> split-half repetitions, i.e. cell-sampling variability only.**

Results 5 / Table S8 に 1 文:
> The two recovery fractions are estimated independently inside each subspace, each with its own
> unbiased denominator: a rank-10 estimator recovers R²_∥ = 0.638 ± 0.037 of the gene-additive component
> and R²_⊥ = 0.600 ± 0.046 of its orthogonal complement (± over 20 split-half repetitions × 2
> fit/evaluate directions). The identity therefore checks out on both sides: 0.7770 × 0.6376 = 0.4954
> reproduces the cross-fitted `svd_then_gene_additive` score and 0.2230 × 0.5995 = 0.1337 reproduces the
> score difference, so neither number is defined as the ratio of the other.

Fig 4d 凡例: "77.70% of ε lies in the gene-additive space ... a decomposition of the observed matrix"
→ **"77.70% of the noise-corrected ‖ε‖² (76.62% of the observed ‖ε‖²) lies in the gene-additive subspace
of combinations"**。

参加比の比較（537–540 行、Supplementary Figure 6 凡例）は現行の "about 24 times higher" で正しいが、
**比べている 2 つの量が片方だけノイズ補正されていることを 1 節書き添える**のが正確:
"…surrogates have participation ratios of 124–128 **before noise correction** (121–128 for their
noise-free component), about 24 times the corrected real value of 5.24 (five repetitions per surrogate,
twenty for the real split-half)."

### 計算できなかったこと・未確認事項
なし（すべて保存済みファイルから確定できた）。

---

## T7 — Mo-6: バッチ・構築物変動「≤ 0.006」の定義

出力 `results/phase7/batch_construct_variation_definition.tsv`。

### 推定量の定義（実装から確定。1 文）
**Δr = 「同一条件の 2 つの条件平均推定値を、互いに素な 10x gemgroup 集合から作ったときの Pearson 相関の
（条件 × 分割にわたる）中央値」から「同じ条件・同じ片側細胞数でランダムに細胞を 2 分割したときの同じ中央値」
を引いた差であり、単位は Pearson 相関係数（無次元、−1〜1）である。すなわち分散比でも L2 比でもなく
「相関の差」である。**

- 実装: `notebooks/21_NoiseCeiling.ipynb` cell 24 `paired_group_rep` / `run_batch`
  （4 vs 4 の均衡分割 35 通り＋1 vs 1 の 28 対、条件ごとに片側細胞数を一致させる）、
  cell 5 `summarize_paired`（`delta_pearson_<a>_minus_<b>`、および別統計量
  `ratio_rel_l2_<a>_over_<b>` = 相対 L2 の**比**）。
- 構築物側は cell 24 `run_orientation`（`X+ctrl` 対 `ctrl+X`、47 遺伝子、片側中央値 258 細胞）。

### 実測値

| 集計範囲 | 最大 \|Δr\| | 判定 |
|---|---|---|
| `batch_vs_random.tsv` 全 22 スライス | **0.011364**（epsilon, top-20 DE, 1 vs 1）。Δr の範囲 −0.011364〜+0.002604 | **「≤ 0.006」を再現しない** |
| `docs/phase4d_noise_ceiling.md` §3.2 の表（L174–182, gene_set = all、バッチ 7 行） | **0.009739**（epsilon, 全遺伝子, 4 vs 4）。報告書自身の記載は「−0.0097〜+0.0026」 | **「≤ 0.006」を再現しない** |
| `construct_vs_random.tsv` 全 4 行 | 0.002414（main_effect, top-20 DE） | 構築物側のみなら ≤ 0.006 は成立 |

0.006 の出所の候補（いずれも**未確認**）:
- **候補 A**: epsilon・全遺伝子・1 vs 1 の Δr = −0.006126（丸めると 0.006）。ただし 1 スライスの値であり
  上限ではない（同じ量の 4 vs 4 は 0.0097、top-20 DE は 0.0114）。
- **候補 B**: `docs/phase4d_noise_ceiling.md` §3.1 L128 の**対照共有**による ε 再現性の押し上げ +0.006
  （0.544 → 0.550）。これはバッチ・構築物変動ではなく「対照推定値を両半分で共有した場合の過大評価」という
  **別の解析**である（`results/phase4/noise_ceiling/control_sharing.tsv`,
  `notebooks/21_NoiseCeiling.ipynb` cell 5 `control_sharing_table`）。

### 本文の修正案（英語）
> Batch- and construct-level variation was not detectable above cell-sampling error: splitting the cells
> of each condition by 10x gemgroup rather than at random changes the median split-half Pearson
> correlation by at most **0.011** (range −0.011 to +0.003 over quantity × gene set × partition size;
> largest for ε, smallest for mean expression), and splitting by guide construct by at most 0.002.
> **On the relative-L2 statistic a small batch component is visible where sampling error is smallest:
> for the control mean (≈3,600 cells per side) the batch split's relative L2 is 1.97× the
> cell-count-matched random split's.** These are correlation differences and an L2 ratio respectively,
> both estimated from the same screen, so they cannot separate batch from biological variation.

**注意: 現行の「≤ 0.006」はどの集計範囲とも一致しないので、そのまま残してはならない。**

### 計算できなかったこと・未確認事項
- 0.006 がどの量を指していたかは**未確認**。上の 2 候補のいずれかだが、原稿執筆時の参照先を特定できない。

---

## T8 — Mo-5: ノイズ天井の estimand

出力 `results/phase7/noise_ceiling_estimand.tsv`。

### Fig 5c 右が出している量（実装から確定）
`scripts/phase6/make_figures.py` L844–855（panel c の出典）と L982–1010（`ax_c2` は
`100 × ratio_value_over_floor` を描く）、ならびに `notebooks/21_NoiseCeiling.ipynb` cell 42
`ceiling_vs_methods`（`cl = float(c['pearson_ceiling_delta'])`, `ratio_to_floor = value / cl`）より、
Fig 5c 右の「ceiling」は `ceiling_per_combo.tsv` の **`pearson_ceiling_delta`** を
共通条件部分集合で平均したものである（実際に使われている値は 0.979567 / 0.981983 / 0.983769（全遺伝子）、
0.997419 / 0.997858 / 0.998006（top-20 DE））。

### estimand（数式）
`notebooks/21_NoiseCeiling.ipynb` cell 31 `noise_variance` と `ceiling_table` より:

- σ²_{c,g} = E_reps[(a_{c,g} − b_{c,g})²] / 4
  （a, b は同一条件の 2 つの細胞 split-half 平均、100 反復。半分は細胞数が半分なので分散は 2 倍、
  よって全細胞平均の分散は差の二乗の 1/4。**誤差が細胞数に反比例し無相関である**という仮定に依存する）
- d_c = μ_c − μ_0（対照中心化した条件平均）
- reliability(c, S) = max(0, (Var_{g∈S}[d_c] − mean_{g∈S}[σ²_{c,g} + σ²_{ctrl,g}]) / Var_{g∈S}[d_c])
  （Var_g は遺伝子方向の標本分散、ddof = 1）
- **ρ_max(c, S) = √(reliability(c, S))**

すなわち **分散分解（モーメント法）による減衰上限**であり、
**split-half 相関そのものでも、Spearman–Brown 補正後の split-half 相関でもない。**

### 補正前／補正後のどちらが図に出ているか
- **Fig 5a** が出しているのは**生の split-half 相関**（`splithalf_summary.tsv`, `ctrl_mode = split`。
  全効果・全遺伝子で 0.9369、ε・全遺伝子で 0.5436）。
- **Spearman–Brown は別の推定量**として `spearman_brown.tsv` に保存されている:
  r_half → reliability_SB = 2r/(1+r) → ceiling_SB = √reliability_SB
  （全効果・全遺伝子: 0.9369 → 0.9674 → **0.9836**、ε・全遺伝子: 0.5436 → 0.7043 → **0.8392**）。
  **Fig 5c はこれを使っていない。**
- Fig 5c が使うモーメント型の天井は、同じ量（全効果・全遺伝子）で **0.9828**。
  SB 型の 0.9836 と数値は近いが、別の推定量である。

参考: Fig 5c 左の MSE 床は **発現空間の床** `mse_floor_expr(c, S) = mean_{g∈S} σ²_{c,g}`
（原著の `mse_de` が予測平均と実測平均を直接比べるため、対照項を含まない。
delta 空間の床 σ²_c + σ²_ctrl は `floor_delta_space` 列に別に保存されている）。

### 本文の修正案（英語）
Methods（S10）に estimand を式で置く:
> **Noise ceiling.** For condition *c* and gene set *S*, let σ²_{c,g} be the sampling variance of the
> full-cell condition mean, estimated from random cell split-halves as
> σ²_{c,g} = E[(a_{c,g} − b_{c,g})²]/4 over 100 repetitions. With d_c = μ_c − μ_0 the control-centred
> condition mean, the attainable correlation is
> ρ_max(c,S) = √( max(0, (Var_{g∈S}[d_c] − mean_{g∈S}[σ²_{c,g} + σ²_{ctrl,g}]) / Var_{g∈S}[d_c]) ),
> i.e. the classical attenuation bound with reliability obtained from a variance decomposition.
> **Figure 5c reports this quantity, not a split-half correlation and not a Spearman–Brown
> extrapolation of one; Figure 5a reports the raw split-half correlation, and the Spearman–Brown
> extrapolation is given separately in Supplementary Table S9.** The MSE floor of Figure 5c (left) is
> mean_{g∈S} σ²_{c,g} in expression space, because the studies' `mse_de` compares predicted and
> observed absolute means; the delta-space floor σ²_c + σ²_ctrl is tabulated alongside it.
> Both rest on the assumption that the estimation error is uncorrelated across cells and scales as 1/n.

あわせて M-2 のとおり、Fig 5c 右の分母が **3 本（03 AttentionPert, 04 scGPT, 16 SC-MAMBA2）** であること
（左の MSE 側は 03, 05, 07 の 3 本）を凡例と本文に明記する。
加法ベースラインの到達率の実測は **91.3–92.4%（全遺伝子 Pearson-delta）**、
**96.4–97.2%（top-20 DE Pearson-delta）**、MSE 側の床比は **10.5–41.7 倍**、
ノイズ寄与率 **2.40–9.50%**（いずれも `scope = common_subset`）。

### 計算できなかったこと・未確認事項
- Spearman–Brown 補正が S10.2 のどの記述に対応するかは確認したが、
  **原稿のどの図・どの数値が SB 補正後の値を引用しているのかは未確認**（本文に SB 由来の数値が
  入っている箇所を網羅的に照合していない）。Fig 5c については SB を使っていないことを確定した。

---

## ユーザーの判断が必要な事項

1. **T3 の帰結**: 原稿 336–338 行（GEARS Fig. 2f と NaN→0 置換を結びつける文）は、機構として成立しない。
   削除するか書き換えるかの判断が必要。
2. **T4 の帰結**: 「113 組合せ中 22」は帰無期待値（27.6）より少ない。
   この数値を本文から落とすか、帰無期待値を併記して「偶然を超えない」と書くかの判断が必要。
   遺伝子別の 76 は帰無 0 で頑健なので、こちらを主たる証拠に据えるのが素直である。
3. **T7 の帰結**: 「≤ 0.006」の出所が特定できない。実測の上限 0.011 に差し替えるのが安全だが、
   原稿執筆時の意図が別にあるなら確認が必要。
4. **T4 の副次所見**: 本文の「22」は実測 23。どちらを採るか（走査の単位の定義）を確定する必要がある。

## 次の作業の提案（本作業の範囲外）

- M-4（最優先）: 全 17 本の主要判定を gene-cluster / combination-cluster ブートストラップで再集計する。
  本作業では扱っていない。
- M-5b: Table S4a への「判定に用いた条件数」「subgroup」列の追加。
- M-1 の波及: "X of Y packs" 型の全表現を `results/phase7/evaluation_pack_inventory.tsv` で突き合わせる
  （本作業で分母の実測値は揃った）。
