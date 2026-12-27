# Phase 6 — 主図 Figure 1, 2, 3, 5, 6 の作成記録

作成日: 2026-12-27
担当: 主図作成サブエージェント（CPU のみ、GPU 不使用）
生成コード: `scripts/phase6/make_figures.py`（figure ごとの関数。`--fig 1|2|3|5|6|all`）
実行環境: `/data/conda/envs/rba-additive/bin/python`、matplotlib のみ（seaborn 不使用）

**Figure 4（非加法的効果）は別エージェントの担当であり、本作業では作成していない。**

---

## 0. 共通仕様と自己検証

| 項目 | 内容 |
|---|---|
| 出力形式 | `manuscript/figures/fig{1,2,3,5,6}.{png,svg,pdf}`（PNG は `dpi=600`） |
| 図幅 | **すべて 180 mm 固定**。`bbox_inches="tight"` は使わず、`save()` 内で `width <= 180 mm` を `assert` している（tight bbox では figure 外のテキストに応じて幅が 245 mm まで膨らむため） |
| 図高 | fig1 142 mm / fig2 168 mm / fig3 176 mm / fig5 152 mm / fig6 200 mm |
| フォント | 本文 7 pt、軸ラベル 7 pt、目盛 6.5 pt、注記 4.9–6.4 pt（いずれも 6–8 pt 相当の範囲） |
| 言語 | すべて英語（日本語フォントが環境に無い） |
| 配色 | Okabe-Ito の色覚多様性対応パレット（`#0072B2` 青 / `#E69F00` 橙 / `#009E73` 緑 / `#CC79A7` 紫 / `#56B4E9` 空 / `#D55E00` 朱 / `#F0E442` 黄 / 灰）。**赤緑の対比だけに依存しない**ため、すべての棒にハッチ（`//`, `..`, `xx`, `\\`）を、すべての折れ線に異なるマーカーを併用した。グレースケール印刷でも区別できる |
| ソースデータ | `manuscript/tables/figure_source_data/fig<N>_<panel>.tsv`（全 20 ファイル）。図に描いた値をそのまま書き出している |

### 0.1 数値の自己検証

**図に描いた数値を新たに計算していない。** 唯一の算術は (a) `"71/71・44/48・4/6"` 形式の適用可能性文字列の分解、
(b) `rank_changes.tsv.gz` / `nochange_discrimination.tsv.gz` からの再集計（フィルタは `docs/phase4a_metric_audit.md`
§6.1・§6.3 に記載されたもの）、(c) 表示用のパーセント化、の 3 つのみ。

書き出したソースデータ TSV と元 TSV を突き合わせる検証スクリプトを一時ディレクトリで実行し、
**50 項目すべてが一致**することを確認した（スクリプト自体は成果物ではないので `scripts/` には置いていない）。
主な確認項目:

- `fig2_c.tsv` の `single_pct` が `t04b_applicability_per_paper.tsv` の `applicable_fraction_single_pct` と
  一致すること（16 論文、許容差 0.06 pt）。コード内でも `assert` している。
- `fig2_d.tsv` の E1/E2/E3 の分子・分母が `t10_three_events.tsv` と完全一致すること（8 セル）。
- `fig3_d.tsv` の論文別逆転率が `docs/phase4a_metric_audit.md` §6.1 の表 16 行と小数第 1 位まで一致すること。
  全体値も 28,136 / 231,678 = 12.1% と一致。
- `fig5_c.tsv` の比が `ceiling_vs_methods_summary.tsv`（`scope=common_subset`）と一致し、
  加法モデル 10.5–41.7 倍、相関 96.4–97.2% になること。
- `fig6_b.tsv` の 108 行すべてが 3 つの学習曲線 TSV と一致すること。
- `fig6_d1.tsv` の hub−spread が Additive-Single MSE の 7.1–17.4% になること。

---

## 1. Figure 1 — RBA の概念図

### パネル構成

| パネル | 内容 | 元データ |
|---|---|---|
| a | 通常の benchmark study と RBA の対比（**新規作図**、matplotlib の矩形・矢印のみ） | なし（模式図）。箱の文言を `fig1_a.tsv` に記録 |
| b | 17 論文の監査フロー 6 段階と各段階の通過本数（**新規作図**） | `results/phase5/t02a_reproduction_implementation_axis.tsv`, `t02b_reproduction_conclusion_axis.tsv`, `t04a_additive_added_paper_level.tsv`, `t07_verdicts.tsv`, `results/phase4/ablation_audit/ablation_inventory_all.tsv`, `results/phase4/metric_audit/rank_changes.tsv.gz` |
| c | データの集中（17 論文 → 1 実験） | `results/phase5/t12a_units_hierarchy.tsv`, `t12b_norman_preprocessing_concentration.tsv`, `results/phase4/learning_curve/coverage_comparison.tsv` |

パネル b の段階と通過本数（すべて分母 17）:
1. 文献選択 17（初期 11 + 追加 6）
2. 原著コード実行 13（4 本が実行不能: 06, 09, 10, 11）
3. 原著の結論の再現 12（維持 9 + 一部維持 2 + Norman のみ 1。1 本が再現不能: 16。4 本が判定不能）
4. 加法ベースライン追加 17（1 条件以上）／**全テスト条件は 2 本のみ（01, 17）**
5. 尺度監査 16（11 TxPert は `rank_changes.tsv.gz` に無い）／アブレーション監査 17
6. 判定到達 Single 12・Regression 12（5 本が判定不能: 06, 09, 10, 11, 16）

### 英語キャプション案

> **Figure 1 | What a Retrospective Benchmark Audit is, and how concentrated the field it audits is.**
> **(a)** A conventional benchmark study collects several methods onto one common dataset, one common split and
> one common metric, and returns a single ranking; each paper's own evaluation condition is discarded.
> A Retrospective Benchmark Audit instead preserves each paper's own data, split and metric, adds the baselines
> that were missing from that paper — here Additive-Single and Additive-Regression — and asks, separately for
> every paper, whether that paper's own claim is still supported. The two designs answer different questions and
> the audit's verdicts are per paper, never pooled into one ranking.
> **(b)** Flow of the 17-paper audit cohort. Numbers are the papers carried forward at each stage; the red text
> gives what stalled there. A paper that stalls stays in the denominator of every later rate, so no rate in this
> study is computed over "the papers that worked". Additive baselines could be added to at least one test
> condition in all 17 papers, but to *every* test condition in only 2 (01 CPA, 17 SAMS-VAE).
> **(c)** All 17 audited papers use the same primary experiment: Norman2019 (K562, CRISPRa, GEO GSE133344).
> The cohort covers one cell line and one perturbation modality, contains no triple-or-higher perturbation, and
> observes only 2.40% of the gene pairs that its 105 single-perturbation genes could in principle form. The 17
> papers nevertheless preprocess that one experiment into 8 versions of which 7 differ in content; the most
> common version (the GEARS preprocessing) is shared by 9 of the 17 papers.

### 作図上の判断

- パネル a・b は数値を持たない模式図なので、箱の文言を `fig1_a.tsv` に、段階ごとの通過本数を `fig1_b.tsv` に
  それぞれテキスト／数値として書き出し、図と対応づけられるようにした。
- パネル c は既存図 `results/phase5/figures/fig5_dataset_concentration.png` の内容を踏襲した横棒グラフだが、
  「ペア被覆 2.40%」と「GEARS 前処理 9/17」を注記として追加した（既存図には無い）。

---

## 2. Figure 2 — 再現性とベースライン監査

### パネル構成

| パネル | 内容 | 元データ |
|---|---|---|
| a | 実装の由来（軸 A）7 区分 | `results/phase5/t02a_reproduction_implementation_axis.tsv` |
| b | 結論の再現（軸 B）6 区分 ＋ 「両軸 clean は 6/17」の注記 | `results/phase5/t02b_reproduction_conclusion_axis.tsv`, `t02c_reproduction_cross.tsv` |
| c | 加法モデルの適用可能割合（論文別・条件レベル、Single と Regression を別々の棒で） | `results/phase5/t04b_applicability_per_paper.tsv` |
| d | 3 事象 E1 / E2（＋内数）/ E3（厳格版・広義版） | `results/phase5/t10_three_events.tsv`, `results/phase6/e2_comparator_inventory.tsv` |

### 英語キャプション案

> **Figure 2 | Reproduction on two axes, where the additive baselines could be applied, and the three events.**
> **(a, b)** The two reproduction axes are reported separately and are **not** collapsed into a single
> "reproduction rate": axis A records the provenance of the implementation this study actually ran, axis B records
> whether the paper's own conclusion was reproduced. Only 6 of the 17 papers are clean on both axes
> (02 GEARS, 05 scFoundation, 08 Scouter, 12 scLAMBDA, 15 scGenePT, 17 SAMS-VAE). Denominator 17 throughout.
> **(c)** Fraction of each paper's own test conditions to which the additive baselines could be applied, shown
> per paper and **never averaged across papers**, because each paper's denominator is a different set of
> conditions. 02 GEARS is marked NA: its applicable set is 9–15 conditions per split, so the denominator itself
> varies between splits. Only 01 CPA and 17 SAMS-VAE reach 100%; 04 scGPT reaches 12%.
> **(d)** The three events, each with its own denominator. E1 and E2 have denominator 17; E3 has denominator 16,
> because 01 CPA made no superiority claim on Norman. **E2 means "best among the comparators this study could
> reproduce and evaluate", not "best among all comparators"**; the red-outlined bars are the subset in which every
> comparator the paper listed was re-run (01 CPA, 05 scFoundation, 13 biolord, 17 SAMS-VAE), which is 4 / 17 for
> both additive models. E3 strict requires the superiority claim itself to be overturned; **E3 broad is a rank
> reversal within the auditable evaluation units only and is not "the overall claim was overturned"**.
> Additive-Single and Additive-Regression are shown as separate bars throughout; neither is selected on the test set.

### 作図上の判断

- パネル a と b を**別パネルに分け**、「両軸 clean = 6/17（02, 05, 08, 12, 15, 17）」を 2 パネルの間の
  黄色の注記ボックスに置いた。1 本の再現成功率にまとめていない。
- パネル c は論文間平均を一切取っていない。02 GEARS は 0 の棒を描かず赤字 "NA" を置き、理由をパネル下の
  脚注に書いた。Additive-Regression の割合は `n_applicable_regression` 列を同じ規則で分解して算出し
  （例 08 Scouter は `71/71・44/48・4/6` → 119/125 = 95.2%）、Single 側が公開列と一致することを `assert` した。
- パネル d では E2 の内数（全比較手法を再実行したうえでの最良 = 4/17）を**朱色の太枠**で示した。
  E3 は厳格版と広義版を並べ、分母 16 を各棒の上の "n/16" 表記とタイトルの両方に明示した。

---

## 3. Figure 3 — ベンチマーク設計の監査

### パネル構成

| パネル | 内容 | 元データ |
|---|---|---|
| a | 原著の加法ベースラインの定義（正しい / 取り違え / 未特定 / 比較なし）を **2 つの分母（6/17 と 10/17）**で | `results/phase5/t03a_original_additive_comparison.tsv`, `t03b_additive_baseline_definition.tsv` |
| b | M2 の実データ再現例（No-Change ÷ 原著手法、`pearson_raw`・全遺伝子、論文別） | `results/phase4/metric_audit/nochange_discrimination.tsv.gz` |
| c | アブレーション 11 項目の実施率 | `results/phase4/ablation_audit/ablation_item_summary.tsv` |
| d | 尺度による順位逆転率（論文別）＋全体値 | `results/phase4/metric_audit/rank_changes.tsv.gz` |

パネル a の内訳（`members` 列の論文番号集合から計算。合計は常に 17）:

| 定義 | 正しく加法 | 取り違え | 未特定 | 比較なし |
|---|---|---|---|---|
| 結果付きで加法比較を報告した（6/17） | 2（02, 08） | 3（01, 09, 11） | 1（17） | 11 |
| 何らかの「加法的」基準を持つ（10/17） | 3（02, 08, 15） | 5（01, 09, 11, 13, 14） | 2（04, 17） | 7 |

### 英語キャプション案

> **Figure 3 | Three recurring defects in the benchmark designs themselves.**
> **(a)** Whether each paper had an additive baseline, and whether that baseline was actually defined additively.
> **The count depends on the definition used — 6 / 17 papers report an additive comparison with results, while
> 10 / 17 have some "additive" baseline somewhere in the paper — and both denominators are shown.** Under either
> definition, more papers mis-specify the baseline (3 and 5 respectively, e.g. a *mean* rather than a *sum* of the
> two single-perturbation profiles) than define it correctly (2 and 3).
> **(b)** Raw Pearson correlation over all genes cannot separate a No-Change prediction from the paper's own
> method: the ratio is at least 0.98 in all 13 packs for which it could be computed, far above the pre-registered
> 0.90 threshold, and in 05 scFoundation and 07 AIDO.Cell No-Change is the better of the two. This is defect M2.
> The papers' *primary* metrics (MSE or Pearson-delta on the top-20 DE genes) are not affected by this failure.
> **(c)** Eleven ablation items across the 17 papers, as a fraction of the papers each item applies to.
> **No paper ablated the component that creates the non-additivity its method is built to capture
> (0 of the 16 papers to which the item applies, 0 / 17 overall)**, and only 1 of 14 re-tuned hyper-parameters
> per ablation.
> **(d)** Fraction of method pairs whose order reverses when the paper's primary metric is replaced by another
> metric. The rate is above zero in all 16 audited packs, from 29.2% (01 CPA) to 2.2% (10 PertAdapt); pooled over
> all 231,678 pairs it is 12.1% (28,136 pairs). **This is M1 — the metrics measure different aspects of the
> prediction — and is not on its own evidence that the papers' metrics are inappropriate.**

### 作図上の判断

- パネル a は 2 つの分母を**並置した積み上げ棒**にし、どちらか一方だけを出すことを避けた。
- パネル b の集計は `docs/phase4a_metric_audit.md` §6.3 の記述（「サブグループ平均、`agg_stat = mean`、
  各論文の代表的な提案手法」）をそのまま実装した。サブグループ行を持たない 01 CPA と 14 GenePert のみ
  `__pooled__` 行を使った（この 2 パックには `__pooled__` 以外の行が存在しない）。
- パネル c は 0% の項目（i07）が最も目立つよう、朱色・太字・ハッチ `xx`・軸ラベルの色変更で強調し、
  並び順を実施率の昇順にして最下段に置いた。
- パネル d のフィルタは `agg_stat='mean'`、`subgroup='__pooled__'`、`condition_subset` は 3 値すべてをプール。
  この組合せのみが §6.1 の表 16 行と小数第 1 位まで完全一致する（他の組合せは一致しない）。

---

## 4. Figure 5 — 測定ノイズと予測性能の上限

### パネル構成

| パネル | 内容 | 元データ |
|---|---|---|
| a | split-half 再現性（主効果 δA / 全効果 / 非加法的効果 ε × 全遺伝子 / 上位 20 DE） | `results/phase4/noise_ceiling/splithalf_summary.tsv`（`ctrl_mode = 'split'`） |
| b | 細胞数と推定精度（ダウンサンプリング） | `results/phase4/noise_ceiling/downsample_summary.tsv`（`comparison = 'indep_half'`） |
| c（左） | ノイズ床に対する MSE 比（対数軸） | `results/phase4/noise_ceiling/ceiling_vs_methods_summary.tsv`（`scope = 'common_subset'`） |
| c（右） | 相関の上限到達率（%） | 同上 |

パネル a の値（`ctrl_mode='split'`、中央値、誤差棒は 5–95 パーセンタイル）:
主効果 δA 0.906（全遺伝子）/ 0.992（上位 20 DE）、全効果 0.937 / 0.995、ε 0.544 / 0.858。

パネル c の値（`common_subset`）: 加法モデルはノイズ床の 10.5–41.7 倍、
原著手法は 44.6–51.7 倍、GEARS ベースラインは 53.1–121.5 倍（両者あわせて 45–122 倍）、
Ctrl 参照は 354.6 倍。上位 20 DE の Pearson-delta では加法モデルが上限の 96.4–97.2%。

### 英語キャプション案

> **Figure 5 | Measurement noise, and the ceiling it places on predictive performance.**
> **(a)** Split-half reliability of three quantities estimated from the same cells (median Pearson across 131
> combination or 105 single conditions; bars are the 5th–95th percentiles). The main effect δA reaches 0.906 over
> all 5,045 genes and the total combination effect 0.937, but the non-additive effect ε reaches only 0.544; on the
> top-20 DE genes ε improves to 0.858. The quantity every non-additive method is built to predict is the least
> reliably measured one.
> **(b)** The same reliability as a function of the number of cells per condition. Main effects pass reliability
> 0.9 at a few hundred cells per condition, while ε over all genes is still at 0.57 at 200 cells.
> **(c)** Where the methods sit relative to that noise. On MSE over the top-20 DE genes (left, log axis) the
> additive models sit 10–42× above the noise floor and the papers' own methods and the GEARS baselines 45–122×,
> so no method is close to the floor. On correlation (right) the same additive models already attain 96–97% of
> the reliability ceiling on the top-20 DE genes (92% over all genes). **The two metrics therefore support
> opposite conclusions about how much room is left, and the figure shows both.**
> **Norman2019 contains no independent biological replicates. The floor and the ceiling shown here were computed
> by splitting the cells of a single experiment, so they reflect cell-sampling error only and are optimistic:
> the true reproducibility between independent replicates would be lower, and the room left for improvement
> correspondingly smaller.** A split-half of cells must not be read as reproducibility between biological
> replicates.

### 作図上の判断

- パネル a は `ctrl_mode='split'`（対照も半分に分ける、最も保守的な分割）を採った。`shared_ctrl_singles` や
  `shared_half` は ε の値が高く出る（0.748 / 0.549）ので、主解析の数値（0.544）と混ぜないため使っていない。
- パネル b は `indep_half`（独立した 2 つの半標本どうし）を採った。`vs_full` は全体と部分の比較で値が
  楽観的に出るため使っていない。この選択をパネルの軸ラベルに明記した。
- パネル c は **MSE と相関を左右に分け**、MSE 側は対数軸でノイズ床 = 1.0 の水平線を、相関側は上限 = 100% の
  水平線を引いた。これにより「MSE では遠い／相関では近い」という結論の食い違いが図から読める。
- 「原著手法 45–122 倍」の上限 121.5 倍は **07 AIDO.Cell の比較手法 GEARS** の値であり、原著手法そのもの
  （AIDO.Cell+GEARS 44.6 倍）ではない。そのため凡例で「paper's own method」と「GEARS baseline」を分け、
  タイトルを "the papers' own methods **and the GEARS baselines**, 45–122×" とした（§7 の未確認事項 3 を参照）。

---

## 5. Figure 6 — データ拡充の必要性

### パネル構成

| パネル | 内容 | 元データ |
|---|---|---|
| a | 実データの組合せ被覆（棒）＋ 被覆の内訳表 | `results/phase4/learning_curve/coverage_comparison.tsv` |
| b | 3 実験の学習曲線（**横並びの 3 サブパネル**、対数 y 軸） | `learning_curve_summary.tsv`, `replogle_learning_curve_summary.tsv`, `wessels_learning_curve_summary.tsv` |
| c（左） | シミュレーション: 生成過程 × 学習組合せ数のヒートマップ、複雑なモデルが勝った条件に `*` | `simulation_winner_by_structure.tsv` |
| c（右） | ε の R²（生成過程別）＋ **ε = 0 の帰無水準の線** | 同上 |
| d（左） | 被覆の形（hub / random / spread）と MSE | `coverage_shape_hub_vs_spread.tsv` |
| d（右） | hub と spread が 2 つの被覆指標を逆向きに動かすこと | `coverage_shape_design.tsv`, `coverage_shape_mechanism.tsv` |

被覆（パネル a）: Norman2019 2.40%（105 遺伝子 / 131 組合せ / 理論 5,460 ペア）、
Replogle2020 4.43%（43 / 40 / 903）、Wessels2023 41.80%（28 / 158 / 378）。

### 英語キャプション案

> **Figure 6 | What more data would and would not buy.**
> **(a)** Observed combination coverage in the three datasets used in this study. Norman2019 — the primary dataset
> of all 17 audited papers — observes 2.40% of the gene pairs its single-perturbation genes could form, against
> 4.43% for Replogle2020 and 41.80% for Wessels2023.
> **(b)** Learning curves against the number of training combinations, on all genes. **The three datasets are
> drawn in three separate panels with separate axes and are not overlaid**, because their DE definitions and gene
> spaces differ; for the same reason their top-20 DE numbers must not be compared with one another and are not
> shown. In all three, Additive-Regression and Interaction-Ridge improve with more combinations while
> Additive-Single, which uses only the single perturbations, is flat by construction; the rank-1 low-rank model
> diverges at small training sizes.
> **(c)** Simulation. Left: percentage by which the best of seven models beats Additive-Single in MSE, for each
> generative process and training size; an asterisk marks the cells where the winner is a non-additive model.
> A non-additive model wins only when the simulated ε has low-rank, sparse or dense random structure *and* at
> least ~100 training combinations are available, and even then by at most 8.5%. Right: the best R² attained on ε.
> **The dashed line is the null level: with ε = 0 — pure noise, no non-additive effect at all — Additive-Regression
> still reaches an ε R² of 0.56, because re-estimating the main effects from the combination data removes noise.
> A positive R² on ε is therefore not evidence that non-additive structure was learned.**
> **(d)** The shape of the coverage, with the number of training combinations held fixed. Left: concentrating the
> training pairs on a few hub genes costs 7–17% of the Additive-Single MSE relative to spreading them thinly, at
> every training size, and random selection behaves like spreading. Right: why only the sign of that effect can be
> trusted. **The hub and spread strategies move the two coverage statistics — the fraction of test genes seen in a
> training pair and the maximum number of pairs per gene — in opposite directions (r = −0.75 to −0.90 between the
> two predictors), so the two are not separated by this design; only the sign of the coefficient is reliable, not
> its magnitude, and the figure must not be read as attributing the effect to either statistic alone.**

### 作図上の判断

- **パネル b は「横並びの 3 サブパネル」を選んだ**（同じ軸に重ねていない）。各サブパネルは独立した y 軸を持ち、
  対数軸にした（低ランクモデルが小サンプルで 2 桁発散するため、線形軸では他の曲線が潰れる）。
  上位 20 DE の値は 1 つも描いていない（3 データセットで DE の定義が異なるため）。この方針をパネル b の
  上部に英文で明記した。
- パネル c は「どの条件で複雑なモデルが勝ったか」をヒートマップ＋`*` で示し、ε の R² は別の小パネルに分けた。
  **帰無水準の線は `simulation_winner_by_structure.tsv` の `structure='none'`, `n_train_combos=10000` の
  `best_eps_r2` = 0.5615 を使い、図中に「null level 0.56」と表示した**（§7 の未確認事項 1 を参照）。
- パネル d 左の % 表示は `hub_minus_spread / Additive-Single の MSE`（= 1.69×10⁻³）であり、
  `docs/phase4e_learning_curve.md` §11.4 の 7〜17% と同じ定義。95% CI が 0 を含まない場合に `*` を付けた
  （4 サイズすべてで該当）。
- パネル d 左のタイトルは "spread ≈ random, both better than hub" とした。`spread > random > hub` と
  書かなかった理由は §7 の未確認事項 2 を参照。

---

## 6. 作成したファイル一覧

```
manuscript/figures/fig1.{png,svg,pdf}   180 × 142 mm
manuscript/figures/fig2.{png,svg,pdf}   180 × 168 mm
manuscript/figures/fig3.{png,svg,pdf}   180 × 176 mm
manuscript/figures/fig5.{png,svg,pdf}   180 × 152 mm
manuscript/figures/fig6.{png,svg,pdf}   180 × 200 mm

manuscript/tables/figure_source_data/
  fig1_a.tsv  fig1_b.tsv  fig1_c.tsv
  fig2_a.tsv  fig2_b.tsv  fig2_c.tsv  fig2_d.tsv
  fig3_a.tsv  fig3_b.tsv  fig3_c.tsv  fig3_d.tsv
  fig5_a.tsv  fig5_b.tsv  fig5_c.tsv
  fig6_a.tsv  fig6_b.tsv  fig6_c1.tsv fig6_c2.tsv fig6_d1.tsv fig6_d2.tsv

scripts/phase6/make_figures.py
```

既存ファイル（`results/phase4/`, `results/phase5/`, `docs/` の既存報告書、
`scripts/phase6/` の他エージェントのファイル）は**一切変更していない**。

---

## 7. 未確認事項・指示との相違点

1. **ε = 0 の帰無水準は 0.58 ではなく 0.56 である。**
   指示には「Additive-Regression が ε R² 0.58 に達する」とあったが、
   `results/phase4/learning_curve/simulation_winner_by_structure.tsv` の `structure='none'` 行の最大値は
   **0.5615**（`n_train_combos=10000`）であり、`docs/phase4e_learning_curve.md` §3.3・§5 も一貫して
   **0.56** と書いている。図には TSV の値（0.56）を入れた。0.58 の出所は確認できなかった。

2. **`spread > random > hub` は厳密には成立しない。**
   `coverage_shape_hub_vs_spread.tsv`（Additive-Regression・全遺伝子・MSE）では、
   n=10 で random 1.610×10⁻³ < spread 1.645×10⁻³、n=40 で random 1.404×10⁻³ < spread 1.408×10⁻³ であり、
   **random がわずかに spread より良い**。`docs/phase4e_learning_curve.md` §11.4 も
   「random は 32 比較すべてで spread とほぼ一致した……悪いのは集中のほうである」と書いている。
   そこで図のタイトルを **"spread ≈ random, both better than hub"** とし、
   「hub が 4 サイズすべてで最悪」という成立する主張のみを述べた。判断の変更が必要なら指示を請う。

3. **「原著手法が 45–122 倍」の 122 倍は原著手法ではなく比較手法 GEARS の値である。**
   `ceiling_vs_methods_summary.tsv`（`common_subset`）では、原著手法は AttentionPert 51.7 倍、
   scFoundation 44.8 倍、AIDO.Cell+GEARS 44.6 倍の **44.6–51.7 倍**で、121.5 倍は 07 AIDO.Cell の
   比較手法 GEARS、53.1 倍は 05 scFoundation の GEARS baseline である。
   `docs/phase4d_noise_ceiling.md` §8 も内訳としては「AttentionPert 52 倍、scFoundation 45 倍、
   AIDO.Cell 45 倍、GEARS 53–121 倍」と書いたうえで、まとめでは「原著手法は……45–122 倍」としている。
   図では凡例を 2 分し（paper's own method / GEARS baseline）、タイトルを
   "the papers' own methods **and the GEARS baselines**, 45–122×" とした。

4. **Figure 3b の 2 論文で `docs/phase4a_metric_audit.md` §6.3 の表と小数第 4 位がずれる。**
   TSV から §6.3 の手順（サブグループ平均）で再計算すると 08 Scouter 0.9888（報告書は 0.9891）、
   13 biolord 0.9895（報告書は 0.9893）となる。他の 11 論文は報告書と一致する。
   図とソースデータには**TSV から再計算した値**を入れた。差は 0.0003 以内で結論（比 ≥ 0.98、13/13 該当）には
   影響しないが、報告書の表の丸め／転記の経緯は確認できていない。

5. **尺度監査の分母は 16 論文である。** `rank_changes.tsv.gz` に 11 TxPert の行が無い
   （`paper_id` は 1–10, 12–17）。TxPert は実行不能（`t02a`）なので整合的だが、
   06 GeneCompass・09 scLong・10 PertAdapt は実行不能／未実行でも行があるため、
   TxPert だけが欠けている理由は本作業では確認していない。図とキャプションでは「16 audited packs」と書いた。

6. **Figure 4 は作成していない**（別エージェントの担当）。`docs/manuscript_outline.md` §8 の Fig 4 の行は
   そのまま残してある。

7. **キャプションは「案」である。** 本文との整合（節番号、手法名の表記ゆれ、引用）は統括エージェントの
   確認が必要。とくに Figure 2d の E2 / E3 の文言は `docs/phase6/e2_scope.md` の表現と突き合わせること。

8. **Figure 1 パネル a・b は模式図であり、数値の出典を持たない要素（箱と矢印の配置）を含む。**
   箱の文言は `fig1_a.tsv` に記録したが、「通常の benchmark study」の描写自体は本研究の主張であって
   特定の論文の引用ではない。本文で裏づける必要がある。

---

## 8. Figure 4 — 非加法的効果（統括エージェント作成、2026-12-27）

作成コード: `scripts/phase6/make_figure4.py`（`make_figures.py` のスタイル定義を import して再利用）。
出力: `manuscript/figures/fig4.{png,svg,pdf}`（180 × 195 mm、PNG は dpi=600）。
ソースデータ: `manuscript/tables/figure_source_data/fig4_{a,b,c,d}.tsv`。

### パネル構成

| パネル | 内容 | 出典 TSV |
|---|---|---|
| a | ‖ε‖₂/‖δ_A+δ_B‖₂ の分布（4 前処理スケール、131 組合せ） | `results/phase4/nonadditive/effect_table_norman_gears_all_scales.tsv`, `scale_dependence_summary.tsv` |
| b | 14 変種の ε スキルスコア。行クラスタ CI（灰）と組合せクラスタ CI（青）を並置 | `results/phase6/nonadditive/t1_variant_units_and_cluster_ci.tsv` |
| c | 12 scLAMBDA の (a) 実測単独基準 対 (b) モデル自身の単独基準、train 内単独数別 | `results/phase6/nonadditive/o4_sclambda_a_vs_b.tsv` |
| d | 低ランク性の in-sample 対 out-of-sample、および直交分解 77.70 / 22.30% | `results/phase6/lowrank/lowrank_insample_vs_outofsample.tsv`, `lowrank_orthogonal_decomposition.tsv` |

### 作図上の判断

- **パネル a は 4 スケールすべてを描画した**（lognorm / raw counts / linear cpm / sqrt cpm）。
  中央値が 0.390–0.440 とスケールにほとんど依らないことがこのパネルの主張であり、
  1 スケールだけを示すと「前処理の選び方に依存する」という反論に答えられない。
  cos < 0 の事実を注記し、**この比を分散の寄与率として読まないよう**明示した。
- **パネル b は新旧 2 種類の CI を必ず並べた。** 主要所見（14/14）が保たれたことと、
  **以前報告した CI が狭すぎたこと**の両方を 1 枚で読めるようにするためである。
  分母の数え分け（14 変種 = 7 アルゴリズム = 7/17 論文 = 1 実験）をパネル内に明記した。
- **パネル c は scLAMBDA のみ**を描いた。(a) と (b) を**同一条件集合**で比較できるのはこの手法だけであり、
  他手法を並べると条件集合の違いと基準の違いが交絡する。
- **パネル d は 3 本の線（in-sample / cross-fit / held-out）を同一軸に描いた。** 「約 13%」という
  縮約推定量間のスコア差と、直交分解による 22.30% という成分比率を**別物として**注記し、
  直交分解が交差検証スコアではないことを図中に明記した。
- `assert (src["eps_r2_hi_cluster"] < 0).all()` をコードに埋め、キャプションの「14/14」が
  データと食い違ったまま出力されない状態にした。

### 未確認事項

- パネル a の 4 スケールは GEARS 版 Norman の 1 前処理系列から派生したものであり、
  **8 種類ある論文間の前処理差とは別の軸**である（Phase 4C §6.7）。
- パネル c の train/val 条件の行は描画していない（判定の根拠となる評価単位ではないため）。
  値は `results/phase6/nonadditive/o4_sclambda_a_vs_b.tsv` に残っている。
