# 模擬査読コメントへの対応表（Phase 7 最終改訂）

- 対象の査読報告: `docs/phase7/referee_review.md`（2026-12-27、独立サブエージェントによる模擬査読、総合判定 Major revision）
- 本対応表の作成日: 2026-12-27
- 対象コミット: 改訂前 `9175964`
- **この査読はジャーナルによる正式な査読ではない。** サブエージェントを査読者の立場に置いて実施した内部レビューであり、
  投稿後に受け取る査読意見とは別物である。本表は「指摘を網羅的に追跡した記録」であって、採択可能性の根拠ではない。

## 0. 件数の再確認（実ファイルを正とする）

`docs/phase7/referee_review.md` を機械的に数えた結果:

| 区分 | 件数 | 節 |
|---|---|---|
| Major（重大） | **10**（M-1 〜 M-10） | §1 |
| Moderate（中程度） | **11**（Mo-1 〜 Mo-11） | §2 |
| Minor（細かい指摘） | **16**（1 〜 16） | §3 |
| 数値・分母の不整合一覧 | 16 行（上記 Major/Moderate/Minor に対応） | §4 |
| 合計 | **37 件** | |

**前回（コミット `9175964`）の報告 `docs/phase7_final_report.md` §7 は「Major 4 件 + Moderate 11 件」と記載していたが、
これは誤りである。** 実ファイルの §1 には M-1 から M-10 までの 10 件が Major として記載されている。前回対応したのは
そのうち M-1〜M-4 の 4 件であり、M-5〜M-10 の 6 件は未対応のまま「Major は対応済み」と書かれていた。
この誤りを訂正し、本フェーズで残り全件を照合した。訂正の経緯は `docs/revision_notes.md` §N に記録する。

## 1. 状態の定義

- **対応済（前回）** — コミット `9175964` までに修正済み。本フェーズで実ファイルを再確認した。
- **今回修正** — 本フェーズで修正した。
- **根拠を示して不同意** — 指摘の事実認識または推奨に同意しない。根拠を示す。
- **実施不能** — 新規大規模計算（GPU 再学習・再推論）が必要、またはデータが存在しない。理由と影響を記す。
- **ユーザー判断待ち** — 研究方針に関わるため統括エージェントが独断で変更しない。

（以下、M-1 から順に記載）

---

## 2. Major（M-1 〜 M-10）

### M-1 — 退化評価遺伝子条件で No-Change が勝つ 1 例が、提案手法ではなく比較手法 GEARS との比である
- **状態: 対応済（前回、コミット `9175964`）。本フェーズで実ファイルを再確認した。**
- 指摘の事実確認: `results/phase4/metric_audit/degenerate_de_nochange_evidence.tsv` の `06_GeneCompass`
  ブロックに `is_proposed=True` の行は存在しない。34 倍は No-Change (0.001892) 対 GEARS (0.064269) の比である。
  提案手法行を持つ pack は 7 本（01 CPA, 04 scGPT, 05 scFoundation, 07 AIDO.Cell, 13 biolord, 15 scGenePT,
  16 SC-MAMBA2）。査読者の指摘はすべて正しい。
- 修正内容: 本文 Results 4 の M2 第 2 事例を「Nine evaluation packs contain such conditions, and in the 7 of
  those for which the study's own prediction exists, No-Change achieves a better MSE than the proposed method
  in 6 — by 11.3× for AIDO.Cell and 8.8× for scFoundation, and by 1.3–1.8× in the other four; only CPA is
  better than No-Change there」に書き換え、34 倍は「in those two packs No-Change beats the GEARS comparator
  by 34× and the additive baselines respectively, which is a different statement」として分離した。
- 根拠: `results/phase4/metric_audit/degenerate_de_nochange_evidence.tsv`、`manuscript/manuscript.md`
  Results 4「A second, sharper instance」段落。
- 残る制約: 06 GeneCompass と 10 PertAdapt は提案手法の予測が存在しないため、この 2 pack では
  「提案手法 vs No-Change」の比較自体が成立しない。

### M-2 — Fig 5c（ノイズ床）の数値範囲が 3 本のみに基づくのに分母が書かれていない
- **状態: 対応済（前回）。本フェーズで実ファイルを再確認した。**
- 指摘の事実確認: `results/phase4/noise_ceiling/ceiling_vs_methods_summary.tsv`（scope=common_subset）で
  `mse_de` を持つのは 03 AttentionPert, 05 scFoundation, 07 AIDO.Cell の 3 本のみ。相関側は 03, 04, 16 の 3 本。
- 修正内容: Results 6 冒頭に「which is **3 of the 17 studies (AttentionPert, scFoundation, AIDO.Cell)**;
  the ranges below are therefore the spread over those three and not an audit-wide rate」を明記し、
  "the papers' own methods" を "those three studies' own methods" に変更。Fig 5c 凡例にも
  MSE 側 3 本・相関側 3 本の内訳を明記。Abstract も "In the 3 studies placed on a common scale" に限定した。
  本文から Supplementary Table S9 を参照するようにした。

### M-3 — Fig 3d の論文別順位逆転率の一部が、その論文自身の手法を含まない比較から計算されている
- **状態: 対応済（前回）。本フェーズで実ファイルを再確認した。**
- 指摘の事実確認: `rank_changes.tsv.gz` を再集計すると、提案手法を含む pack は 13 本（率 4.0–29.2%、
  プール 12.21%、5,374/44,025）、参照モデルのみの pack は 3 本（06 GeneCompass, 09 scLong, 10 PertAdapt、
  率 2.2–3.0%、プール 2.71%、123/4,542）。本文が範囲の下端としていた 2.2% は提案手法不在の pack の値である。
- 修正内容: 本文 Results 4 の M1 段落と Fig 3d 凡例の双方で、16 本を「提案手法を含む 13 本」と
  「参照モデルのみの 3 本」に分け、範囲も分けて示した。「The claim that metric choice reorders methods
  therefore rests on the 13」と明記した。

### M-4 — 唯一の E3 厳格陽性（GenePert）が著者自身の感度解析では 0 をまたぐ
- **状態: (ii)(iii) は対応済（前回）。(i) 全 17 本のクラスタ化区間による再集計は本フェーズで実施（下記）。**
- 修正内容（前回）: Results 4 に「**This is the whole of the strict E3 count, so its fragility should be
  stated plainly.**」の段落を新設し、主要推定量での区間 [−0.579, −0.090] と gene-cluster 区間
  [−0.989, +0.041] を併記、Supplementary Methods S4.2 が paired bootstrap を推定量・gene-cluster を
  感度解析と事前に定めていること、結果を見た後に規則を変えていないことを明記した。Abstract にも
  「the latter not robust to a stricter dependence assumption」を入れた。
- 本フェーズの追加作業: `docs/phase7/verdict_robustness.md` / `results/phase7/verdict_robustness.tsv`。

### M-5 — 加法モデルの適用可能性が combo_seen2 にほぼ限定される事実と Abstract の一般的表現の乖離
- **状態: 今回修正（(a)(c) は本文・Abstract、(b) は下記の追加表）。**
- (a) 「17/17 で追加できた」の意味: 本文を "The additive baselines could be **computed** for at least one
  test condition in 17/17 studies" に変更し、直後に「Applicability is a property of the split alone; a
  *comparison* additionally needs the study's own predictions, which exist for the 12 studies that could be
  reproduced, so the five undecidable studies appear in the applicability column but in no comparison.」を追加した。
  見出しも "Applicability is the central result of this section" から "Applicability" に変更（Mo-8 と共通）。
- (c) Abstract: "no study's own method was better overall than both baselines" を
  "Among the 12 auditable studies, no study's own method beat both baselines overall on the conditions where
  the baselines apply — predominantly `combo_seen2`, not the subgroup these benchmarks emphasise" に二重に
  スコープ付けした。
- (b) 判定に使った条件数: `results/phase7/verdict_robustness.tsv` に論文ごとの `n_applicable` / `n_total` /
  subgroup 列を出し、`docs/phase7/verdict_robustness.md` に範囲を記載した。
- Table 1（三事象の表）に「五本の再現不能論文は全行で分母に入り分子には入らない。この表の "no" は
  『示されなかった』であって『原著手法が勝った』ではない」という注を追加した。

### M-6 — 低ランク構造の記述
- (a)「two orders of magnitude」→ 約 24 倍: **対応済（前回）**。本文・Supplementary Figure 6 凡例の双方で確認した。
- (b) ノイズ補正後スペクトルの負固有値の切り詰め: **今回修正**（下記 §5 参照、`results/phase7/lowrank_reported_values_check.tsv`）。
- (c) R²_∥ / R²_⊥ の独立推定: **今回修正**。
- (d) Fig 4d 凡例: **今回修正**。"77.70% of ε lies in the gene-additive space … a decomposition of the
  **observed** matrix" を "77.70% ± 0.15 of the *noise-corrected* ‖ε‖² … (76.62% / 23.38% without the noise
  correction) … a decomposition of a measured matrix, **not** a cross-validated score" に変更し、
  「13%」が別の量であることを凡例から Results 5 に誘導するようにした。
- (d) のうち「部分空間の軸は本文・数式ともに正しい」という査読者の確認はそのまま維持する（変更不要）。

### M-7 — 「17 本」という単位の重複（設計の独立性も 17 ではない）
- **状態: 今回修正。**（`results/phase7/benchmark_design_crosstab.tsv` に基づく。§5 参照）
- Discussion の「What this does not show」に「It does not replicate anything independently. Seventeen is a
  count of benchmark designs, not of independent validations, and those designs are themselves concentrated
  on a small number of shared pipelines (Results 1). Repeating this audit on a second combinatorial
  experiment is the necessary next step」を追加した。
- Abstract から "so these are 17 benchmark designs applied to one experiment rather than 17 independent
  validations" を削除し、"All 17 studies use one experiment as their primary data." に短縮した
  （語数制限と二重に効く）。

### M-8 — 「12 of the 17 studies で自己単独基準を計算した」が主要判定の条件集合を含まない
- **状態: 今回修正。**
- 事実確認: `docs/phase6/nonadditive_units_sensitivity.md` §5.2 と
  `results/phase6/nonadditive/o5_single_pred_inventory.tsv` により、12 本のうち 7 本
  （02 GEARS, 03 AttentionPert, 04 scGPT, 08 Scouter, 13 biolord, 15 scGenePT, 16 SC-MAMBA2）は
  `combo_seen0` 限定（1 本あたり 4〜34 条件）。05 scFoundation と 07 AIDO.Cell は test 側に単独摂動を持つ
  10 組合せ、14 GenePert は各 CV fold 内で両単独が揃う 2〜4 組合せ。主要判定の条件集合まで届くのは
  12 scLAMBDA（全 234 条件保存）と 17 SAMS-VAE（全 236 摂動の効果を保存）のみである。
- 修正内容: 本文 Results 5 の制約 1 を上記の内訳で書き換えた。「the remaining five either have no stored
  predictions or would require GPU re-inference」という曖昧な一文を、どの論文がどの条件集合で計算できたかの
  明示に置き換えた。
- 残る制約: 02/03/04/08/13/15/16 の `combo_seen2` における自己単独基準は GPU 再推論（Phase 4B §4.2 A1–A5 相当、
  24〜26 GPU 時間）が必要であり、本フェーズの方針により実施していない。**推測で埋めていない。**

### M-9 — ε スキル「14/14」のうち 6 変種はクラスタ化が定義上作用していない
- **状態: 今回修正。**
- 事実確認: `results/phase6/nonadditive/t1_variant_units_and_cluster_ci.tsv` で、scGenePT の 5 注釈版
  （GO BP / GO CC / GO MF / GO all / NCBI+UniProt）と「15 scgpt」の計 6 変種は
  `n_splits=1, n_runs=1, n_rows=14, n_unique_conditions=14, n_clusters=14` であり、
  `eps_r2_lo_naive` と `eps_r2_lo_cluster`、`eps_r2_hi_naive` と `eps_r2_hi_cluster` が完全に一致している。
  査読者の指摘は正しい。
- 修正内容: 本文 Results 5 に「The widening is confined to the variants that have repeats to cluster: in 6 of
  the 14 … each condition is its own cluster and the clustered interval is numerically identical to the
  unclustered one (Supplementary Table S7b). For those six the robustness claim is that the unclustered
  interval was already the clustered one, not that clustering left it unchanged.」を追加。
  Fig 4b 凡例にも灰バーと青バーが同一になる 6 変種を明記した。

### M-10 — Abstract が証拠の範囲を超える語を含み、語数が投稿規定を超過している
- **状態: 今回修正（語数 **249 語**）。** 改訂前 307 語 → スコープ語を入れた中間版 314 語 → 圧縮して 249 語。
  Genome Biology の投稿規程は「Abstract は 250 語以内・構造化」であり（`docs/journal_candidates.md` 78 行、
  Wayback 2025-10-31 取得）、語数はこれを満たす。**構造化（Background / Results / Conclusions の見出し付き）には
  していない。** 投稿先を確定していない段階で特定誌の体裁に合わせる大幅な変更は行わないという方針によるもので、
  見出しの付与は投稿時の整形作業として残る（§6 に未達項目として記載）。
- スコープ語の挿入:
  1. "no study's own method was better overall than both baselines" →
     "Among the 12 auditable studies, no study's own method beat both baselines overall on the conditions
     where the baselines apply — predominantly `combo_seen2`, not the subgroup these benchmarks emphasise"（M-5c）。
  2. "median ‖ε‖₂/‖δ_A+δ_B‖₂ = 0.430" → "0.430 over all genes, 0.259 on the top-20 differentially
     expressed genes these benchmarks score"。
  3. "survive subtraction of the expected cell-sampling error in all 131 combinations" →
     "their point estimates stay positive in all 131 combinations after subtracting expected cell-sampling
     error — point estimates, not per-combination tests"。
  4. "none … predicts them better than assuming they are zero" →
     "none of 14 audited method variants predicts ε better than Additive-Single, the baseline that assumes
     it is zero"（Additive-Regression は ε の一部を吸収するため、「0 と仮定するモデル」は Additive-Single のみ。Mo-1）。
- 削除した一般的勧告: "The results argue for better baselines, better-specified evaluation and broader
  perturbation coverage."

---

## 3. Moderate（Mo-1 〜 Mo-11）

### Mo-1 — Additive-Regression は「ε を 0 と仮定するモデル」ではない
- **状態: 今回修正。査読者の指摘に全面的に同意する。**
- 修正内容: Results 3 の Definitions 直後に段落を新設した。「**Only one of the two assumes that
  non-additivity is zero.** Additive-Single predicts ε̂ = 0 by construction. Additive-Regression fits its
  main effects to *all* conditions in the training scope, multi-gene conditions included, so it can absorb
  the gene-additive part of ε into re-parameterised main effects and its ε̂ is not identically zero
  (Results 5 and 7 quantify this). Where the distinction matters we therefore name the baseline rather than
  writing "the additive baselines".」
- Abstract の該当表現も "none of 14 audited method variants predicts ε better than Additive-Single, the
  baseline that assumes it is zero" に変更した。

### Mo-2 — 「evaluation pack」が定義されていないのに分母として使われる
- **状態: 今回修正。** `results/phase7/evaluation_pack_inventory.tsv` と Supplementary Methods の定義追記による（§5 参照）。

### Mo-3 — 「ratios 0.981–1.015」は raw Pearson のみのスライス値
- **状態: 今回修正。** `results/phase7/nochange_discrimination_by_slice.tsv` による（§5 参照）。

### Mo-4 — NaN→0 置換の影響の大きさが定量されていない
- **状態: 今回修正（定量できた範囲と、できない部分の明示）。** §5 参照。
- 本文には最低限「**We identified the direction of the effect but did not quantify its size**; what that
  would require is stated in Supplementary Methods.」を追加済み。

### Mo-5 — ノイズ「天井」の estimand が定義されていない
- **状態: 今回修正。** `results/phase7/noise_ceiling_estimand.tsv` による（§5 参照）。

### Mo-6 — バッチ・構築物変動「≤ 0.006」の単位と意味が不明
- **状態: 今回修正。** `results/phase7/batch_construct_variation_definition.tsv` による（§5 参照）。

### Mo-7 — 事後探索の陽性に帰無期待値が与えられていない
- **状態: 今回修正または実施不能（§5 参照）。** 既計算の帰無が走査に使える形で保存されているかに依存する。

### Mo-8 — Results に解釈・主張が混在している
- **状態: 今回修正。**
- Results から削除または中立化した評価的な文:
  | 削除・中立化した箇所 | 変更後 |
  |---|---|
  | "**Applicability is the central result of this section**" | "**Applicability** (Fig. 2c, Supplementary Table S3)" |
  | "**these benchmarks are conducted on the gene set where additivity holds best.**" | "the ratio falls to 0.259, against 0.430 over all 5,045 genes" |
  | "the quantity every non-additive method is built to predict is the least reliably measured one"（Results 6 本文） | 削除（Fig 5a 凡例と Discussion に残す） |
  | "Every published benchmark in this cohort therefore compares methods on the rising part of the curve." | "No study in this cohort trains on more combinations than the largest size on this ladder." |
  | "**From the original results alone, it is therefore not possible to tell whether the proposed architecture contributes to predicting non-additive effects.**" | "No reported number in these studies separates the contribution of the non-linear or interaction component from the rest of the architecture." |
  | "This is easy to misread." | 削除 |
- 削除した解釈は Discussion の「Why do current models not beat an additive baseline?」に新しい段落
  （"Four observations from the Results bear on this and are interpretations rather than measurements, so we
  state them here rather than there."）としてまとめ、内容を失わないようにした。

### Mo-9 — 同一の留保・同一の帰無値が過剰に反復されている
- **状態: 今回修正（部分的）。**
- 「生物学的レプリケートが無い」: manuscript.md 内の 5 箇所のうち Results 5 の 1 箇所を削除し、
  Results 6 への参照に置き換えた。残るのは Abstract 1 / Results 6 1 / Table 4 item 15 1 / Methods 1 の計 4 箇所。
  Table 4 item 15 は推奨項目そのものなので残す。
- 「ε=0 でも Additive-Regression は正の ε R²」: 値が 0.56 / 0.58 / 0.583 / 0.533 と揺れていた問題（Minor 10）を
  同時に解決した。本文 Results 5 で「シミュレーショングリッドの単一実行で 1,000 組合せ 0.533・10,000 組合せ 0.56」と
  「別の合成対照 21 反復の平均 0.415・最大 0.583」を明確に区別し、Supplementary Methods S11.5 の "up to 0.58" も
  同じ区別に書き換えた。
- 「17 本 = 1 実験」: Abstract を 1 文に短縮し（M-7, M-10）、Results 1 の 2 箇所は維持（事実の提示と、
  そこから導かれる集計上の帰結で役割が異なるため）。

### Mo-10 — Discussion の「7 つの説明」表が Results で示していない強さの主張を含む
- **状態: 今回修正。**
- "reproduces as much of ε as any of the audited architectures" → "reproduces *more* of ε than any of the
  audited architectures (+0.143, against negative scores for all 14 variants)"。査読者の指摘どおり、
  Results の値は「同じだけ」ではなく「どれよりも良い」である。
- 表に見出し注を追加した: 「**Table 3 | Seven candidate explanations. The verdict column is our overall
  judgement, not a pre-specified decision rule; the pre-specified rules govern the evidence column only.**」

### Mo-11 — 原著者への批判と読まれうる表現
- **状態: 今回修正（指摘された 5 箇所すべて）。**
  1. "**GEARS's headline \"normalised MSE\" does not exist in the released `cell-gears` package at all**" →
     "The clearest case concerns GEARS's headline \"normalised MSE\": the numerator is in the inference module,
     but the normalisation is defined only in the figure-generating notebook of the repository, so the
     released evaluation function on its own does not reproduce the published number."（太字と "at all" を削除）
  2. "the gene set least favourable to an additive model" → "That gene set is a reasonable choice for the
     purpose of that figure, which is to display non-additive behaviour; it is simply not a gene set from
     which a general disadvantage of an additive model can be read."
  3. "CPA even ships runnable code for the linear variant without publishing its result." →
     "runnable code for the linear variant is included in CPA's public repository, but its result is not
     reported."
  4. "and the original studies aggregated over them" → "These conditions were averaged into the reported
     scores, and their existence is not noted in any of the original reports."
  5. "The substitution therefore pins the floor of the comparison at \"zero correlation\", systematically and
     in one direction." → "sets the floor … rather than at the negative value the undefined cases would
     otherwise be given, in one direction for every affected condition" とし、
     「影響の向きは特定したが大きさは定量していない」を明記した（Mo-4 と連動）。

---

## 4. Minor（1 〜 16）

| # | 指摘 | 状態 | 対応 |
|---|---|---|---|
| 1 | Supplementary Table / Figure への本文参照がゼロ | **今回修正** | 本文 16 箇所に `Supplementary Table S1/S1b/S2a/S2b/S2c/S3/S4a/S5/S5b/S5c/S5d/S6/S7a/S7b/S7c/S8/S9/S10` と `Supplementary Figure 8` の参照を付した |
| 2 | Table 1 が無いのに Table 2 がある | **今回修正** | 無番号だった 4 表に番号を振り直した。Table 1 = 三事象、Table 2 = 原著の「加法ベースライン」分類、Table 3 = 7 つの説明、Table 4 = 推奨報告項目（旧 Table 2）、Table 5 = 6 研究デザイン比較。本文の相互参照とテスト（`tests/test_phase6.py::test46`）も更新 |
| 3 | 著者・所属・連絡先が未記入 | **ユーザー判断待ち** | `[AUTHORS — to be completed]` 等のプレースホルダーのまま。推測で埋めない |
| 4 | cos 負割合 72.5%（本文）と 73%（Fig 4a 凡例） | **今回修正** | 凡例を 72.5% に統一 |
| 5 | 相関天井の下端 91%（本文）と 92%（Fig 5c 凡例） | **今回修正** | 実測 0.9132–0.9242 に合わせ、凡例を「91–92% over all genes」に修正 |
| 6 | GenePert の RMSE の単位が混在 | **今回修正** | "+0.320 × 10⁻² RMSE; unpaired interval [−0.090, +0.750]" を "+0.0032 RMSE; unpaired interval [−0.0009, +0.0075]" に変え、「all RMSE values in this paragraph are on the same scale as the 3.73/4.16 figures above」と明記 |
| 7 | "(90/254/32 on the diagonal)" の説明がない | **今回修正** | 「cross-tabulating the split label against the observed singles puts all conditions on the diagonal (90 `combo_seen2`, 254 `combo_seen1`, 32 `combo_seen0`)」に書き換えた。根拠: `docs/phase6_final_report.md` 96 行、`docs/revision_notes.md` 123 行 |
| 8 | 前処理の括弧内（10 files / 8 contents）が解読困難 | **今回修正** | 「reducible to 7 distinct contents; counting the files prepared for the comparator methods as well, there are 10 files carrying 8 distinct contents (Supplementary Table S1b)」に分解した |
| 9 | "187 cells" のうち適用対象が何件か不明 | **今回修正** | 「187 cells, but the items are not all applicable to every architecture: 39 cells are marked not applicable, leaving 148 applicable cells, of which 2 could not be determined」。根拠: `results/phase4/ablation_audit/ablation_inventory_all.tsv` を 11 列 × 17 行で集計（該当しない 39、未確認 2） |
| 10 | ε=0 帰無の値が 0.56 / 0.58 / 0.583 の 3 通り | **今回修正** | 2 つの別々の null を明示的に分けた（Mo-9 参照）。Supplementary Methods S11.5 も同じ書き分けにした |
| 11 | "ratios 0.11–0.66" のスライスが本文にない | **今回修正** | Mo-3 と同じ再集計に基づきスライスを明記（§5 参照） |
| 12 | Wessels2023 のアクセッションが Data availability に無い | **今回修正** | "Wessels2023 (GEO GSE213957, obtained through scPerturb v1.4, Zenodo 13350497)"。根拠: `results/phase4/learning_curve/dataset_inventory.tsv` 18 行 |
| 13 | 「追加解析」と「判定材料」の線引きが不明確 | **今回修正** | Results 1 に「One boundary needs stating, because a single study straddles it: GenePert claims Wessels2023 as well as Norman2019, and our failure to reproduce it there is reported in the reproduction axis of Results 2, but it is excluded from every additive-comparison verdict, which is scoped to Norman2019 alone.」を追加 |
| 14 | Fig 2c 凡例の 12% と本文の 12.1% の桁が不揃い | **今回修正** | Fig 2c 凡例の「04 scGPT reaches 12%.」を「04 scGPT reaches 12.1% (14 of 116 conditions).」に変更し、本文と桁を揃えた |
| 15 | No-Perturb / No-Change / Ctrl が混在し定義されていない | **今回修正** | Results 3 の Definitions に「Three reference models recur below and are defined once here: **No-Change** … **No-Perturb** … **Ctrl** … **Train Mean** …」を追加 |
| 16 | タイトル "Beyond Model Complexity" が本研究のスコープに対して広すぎる | **ユーザー判断待ち** | Phase 7 の作業指示（ユーザー提供）が「タイトルは維持する。RBA という名称も維持する」と明示しているため、統括エージェントの判断で変更しない。査読者の代案「A retrospective benchmark audit of 17 combinatorial perturbation-prediction studies」を記録にとどめ、ユーザーの判断を待つ |

---

## 5. 再集計した項目の実測値（§6 B カテゴリ）

本フェーズで新たに計算した。すべて CPU のみ、新規 GPU 計算なし。
詳細は `docs/phase7/verdict_robustness.md` と `docs/phase7/denominator_recompute.md`。

### 5.1 M-4(i) — 全 17 本の主要判定をクラスター化区間で再集計
出力: `results/phase7/verdict_robustness.tsv`（34 行）、`verdict_robustness_estimators.tsv`（45 行）、
`scripts/phase7/verdict_robustness.py`。Supplementary Table **S4d** として収録し、本文 Results 3 から参照。

- **再集計できたのは 17 本中 12 本。** できなかったのは 06/09/10/11（提案手法の予測値が存在しない）と
  17 SAMS-VAE（主要尺度 ATE-Pearson が (33 条件 × 5,000 遺伝子) を平坦化した相関 1 本で、
  条件単位に分解できない。分解には GPU 再推論が必要）。**欠測として明示し、公表値からの捏造はしていない。**
- 実装の検証: 再計算した 36 行すべてで点推定が保存値と一致（最大差 6×10⁻⁹）。既存実装
  （`scripts/papers/04_scGPT/rba04.py::gene_cluster_bootstrap` ほか）の区間を同一 seed で小数 4 桁まで再現。
- **遺伝子クラスター区間は元の区間の中央値 1.76 倍（範囲 0.82–3.27 倍）。**
  Results 5 の ε スキルで報告済みの「最大 2.2 倍」と同じ桁であり、主要判定にも同程度の過小評価があった。
- **判定が変わる論文（感度解析として）**: 05 scFoundation（両加法モデル 逆転 → 明確な差なし）、
  13 biolord（Additive-Regression 逆転 → 明確な差なし）、14 GenePert（両方向、既開示）。
  01 CPA の第 2 主要尺度 R2_mean_DE も有意でなくなるが、区間拡大の主因は条件別 DEG R² の外れ値
  （最小 −56 〜 −1,135）であって依存構造ではない。
- **(b) を判定規則に使った場合の参考値**: E1 7/17 → ≤6/17（Single）、10/17 → ≤7/17（Regression）、
  E3 厳格 1/16 → 0/16。**変化の向きは 1 件を除きすべて加法モデルの優位を弱める側である。**
  唯一逆向きの 03 AttentionPert（Additive-Single）は、(a) が split 単位 t 区間から条件単位推定量への
  取り替えを含むため、クラスター化の効果に帰属できない。
- **これは事前登録基準の変更ではない。** `docs/experiment_plan.md` §7.2(3) / Supplementary Methods S4.2(3) は
  遺伝子クラスター bootstrap を「split が 1–2 の場合の感度解析」と定めており、判定には用いない。
  本再集計は判定確定後の事後的な感度解析であり、Supplementary Methods S4.2 にそう明記した。
- **新たに判明した未開示事項**: 05 scFoundation の遺伝子クラスター区間は
  `results/05_scFoundation/paired_differences.tsv` に**既に計算されており 0 をまたいでいた**が、
  原稿にも `docs/audits/05_scFoundation.md` の判定にも反映されていなかった。本フェーズで本文に明記した。
  なお既計算のクラスター区間を持つ論文は査読報告が挙げた 4 本ではなく **7 本**（05・06・16 も該当）だった。

### 5.2 M-5(b) — 判定に使った条件数
主要判定は **9〜131 の適用可能条件**（一意な摂動組合せ数の中央値 54）に立脚する。下端は 05 scFoundation と
07 AIDO.Cell の 9 条件、上端は 01 CPA の 131 組合せ。本文 Results 3 に範囲を記載し、論文別の内訳を
Supplementary Table S4d に収めた。

### 5.3 Mo-3 / Minor 11 — No-Change 識別比のスライス
出力: `results/phase7/nochange_discrimination_by_slice.tsv`（1,286 スライス）。Supplementary Table **S6b**。

- 本文の「0.981–1.015」は **`pearson_raw` のみ・subgroup pooled・all genes・mean 集計**のスライス値。
  `r2_raw` を同じスライスで取ると **0.961–1.046**。全スライスでは **0.50–1.06**。
- 本文を「raw Pearson … 0.981–1.016（pooled, all genes, mean）/ raw R² は同じスライスで 0.961–1.046 /
  全スライスでは 0.50–1.06 なので識別不能は raw かつ全遺伝子の尺度の性質であって全スライスの性質ではない」に書き換えた。
  top-20 DE では同じ raw Pearson 比が 0.83–0.95 に下がることも明記した。
- Fig 3b 凡例の「≥ 0.98 in all 13 packs」は当該スライスでは**正しい**（最小 0.98056）。
  「raw R² なら同じスライスで 0.96」を併記した。
- 「ratios 0.11–0.66」（原著の主要尺度）は**どのスライスとも一致しなかった**。実測は
  主要尺度が本表に現れる 9 pack で **0.07–0.77**（pooled・mean では 0.18–0.55）。本文を実測値に差し替えた。
- 併せて「8,624 中 2,267（26.3%）」の分母に、比が解釈不能な行が含まれていることを明記した
  （解釈可能な 6,700 行に限ると 33.8%）。

### 5.4 Mo-2 — evaluation pack の定義と分母
出力: `results/phase7/evaluation_pack_inventory.tsv`（18 行）。Supplementary Table **S6c**。

- 操作的定義「論文 × データセット × その論文の評価条件一式」がデータと整合することを確認した。
  Supplementary Methods に **S6.0** として新設した。
- 実測 pack 数: `nochange_discrimination` 18 pack / 17 論文、`rank_changes` 17 pack / 16 論文、
  top-20 DE 遺伝子リストを持つ 14 pack、退化条件を含む 9 pack、提案手法を含む 14 pack / 13 論文。
- **本文の「in our 15 evaluation packs」はどのファイルの pack 数とも一致しない**
  （`nan_to_zero_affected_methods.tsv` の 15 **行** = 14 pack の取り違えと考えられる）。
  「the 14 evaluation packs that carry a top-20 DE gene list」に訂正した。
- 「13 studies」と「13 packs」の混用も「13 studies (14 evaluation packs)」に統一した。

### 5.5 Mo-4 — NaN→0 置換の影響
出力: `results/phase7/nan_to_zero_impact.tsv`。

- **決定的な事実**: `gears/inference.py` の 18 箇所の置換はすべて `if m == 'pearson'` または
  `if m != 'mse'` の分岐の内側にあり、MSE は `else` 分岐で計算されて置換を通らない。
  したがって **GEARS Fig. 2f の正規化 MSE に対する影響は厳密に 0**
  （GEARS 0.220115 / Additive-Single 0.078104 / Additive-Regression 0.059194 / No-Perturb 1.050367 が
  置換あり・なしで完全一致）。
- **前回フェーズで私が書いた「負の値になるはずを 0 に固定した」も誤りだった。** 対象条件は
  107/107・116/116 のように**全条件が未定義**なので、置換しない場合の値は数として存在しない。
  置換は「未定義」を「相関 0」に変える操作である。
- したがって本文の「GEARS's own Figure 2f normalises by the No-Perturb model, so the model supplying the
  denominator is the sole target of the substitution.」は**機構として成立しない。削除した。**
  置換の向きは特定したが、**動いた公表値は 1 つも特定できていない**ことを本文に明記した。

### 5.6 Mo-7 — 事後探索の陽性に対する帰無期待値
出力: `results/phase7/posthoc_positive_null_expectation.tsv`、`scripts/phase7/posthoc_null_expectation.py`。
Supplementary Table **S7d**。

既計算の condition-swap 帰無（Supplementary Methods S9.3）は、実体が
`notebooks/20_NonAdditiveEffect.ipynb` cell 39 の「run ごとの Pearson 相関スカラー 1 個」であり、
遺伝子別・組合せ別の走査には流用できなかった。そのため走査と同じ単位（968 行・113 組合せ・5,045 遺伝子）で
帰無を作り直した（固定点なし順列、200 回、seed 20261227）。

| 走査の量 | 観測 | 帰無 平均 ± SD | 帰無 ≥ 観測 |
|---|---|---|---|
| pooled ε R² > 0 の遺伝子数（/5,045） | 76 | **0.00 ± 0.00** | 0/200 |
| 少なくとも 1 変種が正の組合せ数（/113） | **23** | **27.59 ± 3.32** | **187/200** |
| 少なくとも 1 条件で正の変種数（/14） | 13 | 5.68 ± 1.44 | 0/200 |
| 陽性組合せあたりの陽性行数 | 5.22 | 1.41 ± 0.13 | 0/200 |

- **仮説に反する所見をそのまま採用した。** 本文の「22 of the 113 combinations have at least one variant
  positive」は (i) 実測は 23 であり、(ii) 帰無期待値 27.59 ± 3.32 を**上回らない**（200 回中 187 回が 23 以上）。
  この量は「条件特異的な予測能力の証拠」としては提示できない。
- **ただし 4 つの評価量のうち帰無を超えないのは組合せ数だけである。**
  - 変種数 **13/14** は帰無 5.68 ± 1.44 を超え、**200 回の帰無試行すべて（最大 11）を上回る**。
  - 陽性の集中度 **5.22** は帰無 1.41 ± 0.13 を超える（0/200）。
  - 陽性遺伝子数 **76** は帰無 0.00 ± 0.00 を超える（0/200）。
- **一次修正（Phase 7b）で私が書いた「neither count exceeds chance」は誤りだった。**
  変種数は帰無を超えている。Phase 7c で本文を
  「The variant count clears the null … while the combination count does not」に書き直した
  （`docs/phase7/final_correction.md`）。
- 結論の書き方: 一部の条件・遺伝子に局在した予測可能な成分があることを示唆するが、
  **14 変種のいずれについても ε 予測スキル全体が正であることは示していない**。
  帰無試行 200 回で観測値に届かなかった量は「0/200」と書き、**p = 0 とは書かない**。

### 5.7 M-6(b)(c) — 低ランク解析の未記載数値
出力: `results/phase7/lowrank_reported_values_check.tsv`。

| 項目 | 実測値 | 出典 |
|---|---|---|
| 負固有値の寄与 | **3.16%**（−Σλ⁻/Σλ⁺ = 0.0316。個数比ではない） | `lowrank_component_spectra.tsv` |
| 0 への切り詰めの実装 | `scripts/phase6/lowrank_orthogonal_decomposition.py` **L67** `pos = np.clip(ev, 0, None)` | 同上 |
| 累積寄与率が満ランクで 0.968 止まりの理由 | 分子から負固有値を外し分母を正固有値和にしているため | `lowrank_insample_spectrum.tsv` |
| 77.70% ± 0.15 の ± | **20 回の細胞 split-half 反復の標本 SD**（細胞サンプリング由来の変動のみ） | 生成コード L117–132 |
| R²_∥ / R²_⊥ | **0.638 ± 0.037 / 0.600 ± 0.046**（± は 20 反復 × 2 方向 = 40 値の SD） | `lowrank_component_recovery.tsv` |
| 恒等式が循環でないこと | 各部分空間で独立の分母（`den_par`, `den_perp`）から推定。0.7770 × 0.6376 = 0.4954 が `svd_then_gene_additive_r2` と、0.2230 × 0.5995 = 0.1337 が score difference と、いずれも 4×10⁻⁵ 以内で一致 | `lowrank_crossfit_scorediff.tsv` |
| 参加比 | 補正後 5.243 / 観測 8.113 / サロゲート 123.8–127.7（真成分のみ 121.1–127.7）。反復はサロゲート 5 回・実データ 20 回 | `eps_structure_vs_simulation.tsv` |

本文・Methods・Fig 4d 凡例に反映した。とくに「比べている 2 つの量の片方だけがノイズ補正されている」点を
本文に書き添えた（補正後実データ 対 サロゲート真成分でも 23.1–24.4 倍で、結論は変わらない）。

### 5.8 Mo-6 — バッチ・構築物変動「≤ 0.006」
出力: `results/phase7/batch_construct_variation_definition.tsv`。

- 推定量の定義を実装から確定した: **「同一条件の条件平均を互いに素な 10x gemgroup 集合から作ったときの
  split-half Pearson 相関の中央値」から「同じ条件・同じ片側細胞数でランダム 2 分割したときの同じ中央値」を
  引いた差**。単位は相関係数であって分散比でも L2 比でもない。
- **「≤ 0.006」はどの集計範囲とも一致しなかった。** 実測の最大 |Δr| は 0.0114（ε, top-20 DE, 1 vs 1）、
  Phase 4D 報告書自身の記載も 0.0097。出所の候補は 2 つあるがいずれも**未確認**。
  本文を実測値（バッチ ≤ 0.011、構築物 ≤ 0.002）に差し替え、**相対 L2 では対照平均で 1.97 倍という
  バッチ成分が見えること**も併記した（前回は「検出限界以下」と書いていたが、これは正確ではなかった）。

### 5.9 Mo-5 — ノイズ天井の estimand
出力: `results/phase7/noise_ceiling_estimand.tsv`。

- Fig 5c 右の「ceiling」は **split-half 相関でも Spearman–Brown 補正値でもなく**、
  分散分解による減衰上限 ρ_max = √(信頼性) であることを実装から確定した。
  Spearman–Brown は別の推定量として `spearman_brown.tsv` に保存されているが、**どの図にも使われていない**。
- Methods に estimand を数式で記載し、Fig 5a（生の split-half 相関）・Fig 5c（減衰上限）・
  Spearman–Brown（補足表のみ）の 3 者を明確に分けた。MSE 床が発現空間の σ² であり delta 空間の床は
  別列に保存されていることも明記した。

### 5.10 M-7 — ベンチマーク設計の独立性
出力: `results/phase7/benchmark_design_crosstab.tsv`（17 行 × 18 列）、`benchmark_design_distinct_counts.tsv`、
`benchmark_design_distinct_groups.tsv`。Supplementary Table **S1c**。

**distinct (前処理内容群, 分割生成系, 主要尺度) = 10**（17 ではない）。内訳: 独立データセット 1、
前処理内容群 7（ファイル 8）、分割生成系 3（GEARS DataSplitter 12 本 / 論文固有 4 本 / 再実装 1 本）、
主要尺度 5。最大の 1 設計（GEARS 前処理 × GEARS 分割 × Pearson-delta）が 4 本を占める。
評価関数が `gears/inference.py` なのが 10 本、NaN→0 置換を含むのが 11 本。本文 Results 1 に反映した。

---

## 6. 本フェーズで新たに見つかった原稿側の誤り（査読報告には無いもの）

査読指摘への対応作業中に、実ファイルとの照合で次の誤りが見つかった。いずれも訂正済みである。

| # | 誤り | 実測値 | 対応 |
|---|---|---|---|
| A | Fig 3d / Results 4 の「提案手法を含む 13 pack」 | **14 pack / 13 論文**（14 GenePert が 2 pack） | 本文・凡例を「14 packs from the 13 studies」に訂正。率も 3.98%–29.20%、プール 12.21% に訂正 |
| B | 「06 GeneCompass の pack は加法ベースラインと参照モデルのみ」 | 06 の rank 表は**比較手法 GEARS を含む**。参照モデルのみなのは 09 scLong と 10 PertAdapt の 2 pack | 「in GeneCompass's pack only — the GEARS comparator」と明記 |
| C | M4「置換は比較の床を『相関 0』に固定し、置換しなければ負の値になる」（前回フェーズの私の記述） | 対象条件は全件未定義（107/107 等）。置換しなければ**値が存在しない** | 「未定義を相関 0 に変える操作であり、スコアを下げるのではなく作り出す」に訂正 |
| D | M4「GEARS Fig. 2f の分母を与えるモデルが置換の唯一の対象」 | 置換は `m != 'mse'` 分岐内のみ。Fig. 2f は正規化 MSE で**影響は厳密に 0** | 当該文を削除し、機構と「動いた公表値は特定できていない」ことを明記 |
| E | 「15 evaluation packs」 | どのファイルの pack 数とも一致しない（14 pack） | 「the 14 evaluation packs that carry a top-20 DE gene list」に訂正 |
| F | 「22 of the 113 combinations have at least one variant positive」 | 実測 **23**、かつ帰無期待値 **27.59 ± 3.32** を上回らない（187/200）。**ただし変種数 13/14 は帰無の全 200 回を上回る** | 実測値に訂正のうえ帰無を併記。Phase 7b の「neither count exceeds chance」は誤りで、Phase 7c で「組合せ数だけが帰無を超えない」に分離した |
| G | 「Batch- and construct-level variation was below the detection limit (≤ 0.006)」 | 0.006 はどの集計範囲とも一致しない。実測の上限は 0.011（バッチ）/ 0.002（構築物）。相対 L2 では対照平均で 1.97 倍のバッチ成分が見える | 実測値に差し替え、「検出限界以下」ではなく測定された上限として記述 |
| H | 「ratios 0.11–0.66」（原著の主要尺度の識別比） | 主要尺度が本表に現れる 9 pack で **0.07–0.77**（pooled・mean では 0.18–0.55） | 実測値に差し替え、スライスを明記 |
| I | 「8,624 中 2,267（26.3%）」の分母に、比が解釈不能な行が含まれる | 解釈可能な 6,700 行に限ると 33.8% | 両方を併記 |
| J | Fig 5c の相関側「additive baselines reach 91–97% of the ceiling」の分母 | 加法値があるのは **2 本（03 AttentionPert, 04 scGPT）**。16 SC-MAMBA2 は自手法のみ（0.63–0.74） | 本文・凡例に分母を明記 |
| K | Results 1「no rate in this paper is computed over "the studies that worked"」 | M-2 / M-3 の指摘どおり、後半の複数の量は計算できた範囲に制限されている | 原則の記述を実態に合わせて書き換え、制限分母を与える際の規則として述べ直した |
| L | 05 scFoundation の遺伝子クラスター区間が 0 をまたぐことが未開示 | `results/05_scFoundation/paired_differences.tsv` に既計算 | Results 3 の感度解析段落に明記 |
| M | Supplementary Methods の見出し「S6.5 Pre-registered operationalisations」 | 外部の事前登録サービスには登録していない | 「S6.5 Operationalisations specified in advance」に変更 |

## 7. 未達・残存する制約

1. **Abstract は 249 語で Genome Biology の 250 語以内を満たすが、構造化（Background / Results /
   Conclusions の見出し付き）にはしていない。** 投稿先を確定しない方針のため、見出しの付与は投稿時の整形作業として残る。
2. **著者名・所属・連絡先・謝辞・利益相反・Funding はプレースホルダーのまま**（Minor 3）。
3. **タイトルは維持した**（Minor 16）。ユーザー提供の Phase 7 作業指示が維持を明示しているため。
4. **クラスター化区間を再集計できなかった 5 本**（06, 09, 10, 11, 17）。うち 17 SAMS-VAE は
   主要尺度が条件単位に分解できず、GPU 再推論（2,500 粒子サンプリング × 100 run）が必要。
5. **02/03/04/08/13/15/16 の `combo_seen2` における「モデル自身の単独予測」基準**（M-8）。
   GPU 再推論 24〜26 時間相当。未実施。
6. **NaN→0 置換が実際に動かした公表値**は特定できていない。Pearson-delta 系の公表値のうち参照モデルの
   top-20 DE 値を表に載せている論文を網羅的に確認していない。
7. **「≤ 0.006」の元の出所**は未確認（候補 2 つ）。
8. **03 AttentionPert / 13 biolord の (a) 下の変化**が、クラスター化によるのか集計単位の取り替えによるのかは
   分離できていない。分離には同一集計関数での突き合わせという追加設計が要る。
9. **subgroup 定義の同一性**は、ラベル表記の違いしか機械的に確認できていない。同じ `combo_seen2` が
   論文間で同一の条件集合を指すかは cell-gears の版・GO フィルタの有無で異なる。
10. **出版社の投稿規程**は一部 Wayback 経由（nature.com 503 / cell.com・plos.org 403）。
    投稿前に一次確認が必要（`docs/journal_candidates.md` §「未確認事項」）。
11. **査読者の Moderate のうち Mo-8（Results と Discussion の分離）と Mo-9（留保の反復）は部分的対応**。
    評価的な文の移動と留保 1 箇所の削除は行ったが、全面的な再構成はしていない。
12. **notebook の全件再実行はしていない。** 本フェーズで通し実行したのは 24_IntegratedAnalysis のみ。
    18 と 20〜23 は静的検査（`docs/phase7/notebook_rerun_2.md`）。GPU を要する論文別 Notebook は未再実行。
