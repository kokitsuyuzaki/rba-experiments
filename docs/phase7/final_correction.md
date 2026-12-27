# Phase 7c — 帰無分布の解釈に関する最終訂正

- 作業日: 2026-12-27
- 訂正前のコミット: `9f883b8`（Phase 7b）
- 根拠: `results/phase7/posthoc_positive_null_expectation.tsv`（Supplementary Table S7d）、
  生成コード `scripts/phase7/posthoc_null_expectation.py`
- **追加計算は行っていない。既存の実測値・集計ファイルは一切変更していない。**

## 1. 何を間違えていたか

Phase 7b では、事後探索（Results 5）の結果が条件スワップ帰無を超えるかを再集計し、
本文を次のように書き換えた。

> … the expected counts are 5.7 ± 1.4 variants and **27.6 ± 3.3 combinations**, so neither
> count exceeds chance, and **the number of positive combinations is in fact below it**
> (93.5% of null draws give 23 or more).

**「neither count exceeds chance」は誤りである。** 帰無を超えないのは**組合せ数だけ**であり、
変種数は帰無分布の外にある。

誤りの出所は `docs/phase7/denominator_recompute.md` の解釈項目 3 である。同項は
「14 変種中 13 が少なくとも 1 条件で正」も帰無（5.68）より多いが、帰無でも平均 5.7 変種が正になる」
とだけ書き、**観測の 13 が帰無試行 200 回のいずれにも達しないこと**（帰無の最大値 11）を述べていなかった。
私はこの記述から「変種数も偶然の範囲内」と読み、2 つの量をまとめて「偶然を超えない」と書いた。
TSV の `frac_null_ge_observed` 列は当時も 0.0 であり、照合すれば分かる誤りだった。

## 2. 実測値（TSV をそのまま転記）

| 評価量（TSV の `quantity`） | 観測 | 帰無 平均 ± SD | 帰無 [2.5, 97.5] | 帰無 最小–最大 | 帰無 ≥ 観測 |
|---|---:|---:|---|---|---:|
| `n_variants_with_any_pos` 少なくとも 1 条件で正の変種数（/14） | **13** | 5.68 ± 1.44 | [3, 9] | 2–11 | **0/200** |
| `n_cond_pos` 少なくとも 1 変種が正の組合せ数（/113） | **23** | 27.59 ± 3.32 | [21, 34] | 19–38 | **187/200** |
| `n_rows_pos` 正の 手法 × 条件 行数（/968） | 120 | 38.79 ± 5.06 | [29.98, 50] | 26–55 | 0/200 |
| `positives_per_positive_condition` 集中度 | 5.217 | 1.410 ± 0.128 | [1.193, 1.667] | 1.143–1.840 | 0/200 |
| `n_genes_pos` pooled ε R² > 0 の遺伝子数（/5,045） | **76** | 0.00 ± 0.00 | [0, 0] | 0–0 | **0/200** |
| `sst_share_of_positive_genes` それらが担う ε エネルギー比 | 0.2358 | 0.00 ± 0.00 | [0, 0] | 0–0 | 0/200 |
| `pooled_r2_all_genes` 全遺伝子 pooled ε R² | −1.2587 | −2.0493 ± 0.0182 | [−2.087, −2.016] | −2.095 – −2.001 | 0/200 |

**6 つの評価量のうち帰無を上回らないのは `n_cond_pos` だけである。**

## 3. 訂正後の本文（`manuscript/manuscript.md` Results 5）

> **We searched for conditions where the audited methods do predict ε, and the search needs its own null,
> which one of its two counts does not clear.** Thirteen of the 14 variants have a positive ε R² in at
> least one condition and 23 of the 113 combinations have at least one variant positive. Under a
> condition-swap null — each variant's predicted residual scored against the observed residual of a
> different condition, 200 draws — the expected counts are 5.68 ± 1.44 variants and 27.59 ± 3.32
> combinations. **The variant count clears the null** — 13 exceeds every one of the 200 draws, whose
> largest value is 11 — **while the combination count does not**: 187 of the 200 draws give 23 or more, so
> 23 of 113 is if anything below chance. The *concentration* of the positives also exceeds the null: 5.22
> positive method × condition rows per positive combination against 1.41 ± 0.13 in the null, …
> The gene-level result clears it by the widest margin: **76 of 5,045 genes — carrying 23.6% of the total
> ε energy — have a positive pooled R², against 0 such genes in all 200 null draws** (Supplementary Table S7d) …

直後の段落末の留保は変更していない:

> **What we searched for and did not find is any original method variant whose score clears zero under
> combination clustering, gene clustering or influential-combination removal: zero of 14.**

### 3.1 書き方として守ったこと
- 「0/200」は**帰無試行 200 回で観測値に達したものが無かった**という意味であり、**p = 0 とは書かない**。
  200 回の分解能を超える主張はしていない（PDF 全文に "p = 0" は 0 件）。
- 探索は**事後的**であることを維持した。帰無は走査全体を枠づけるものであり、
  事前に指定した個別条件の検定ではない。
- **一部の条件・遺伝子に局在した予測可能な成分がある**ことを示唆するにとどめ、
  14 変種のいずれかの ε 予測スキルが全体として正であるとは書いていない。

## 4. 条件スワップ帰無の定義（Supplementary Methods に追記）

`posthoc_positive_null_expectation.tsv` の `null_definition` / `scan_set` 列と
`scripts/phase7/posthoc_null_expectation.py` に一致させて、Supplementary Methods S9.3 に次を追記した。

- 各手法変種の内部で、評価された各行の**予測**残差を、**別の条件**の**観測**残差に対して採点する
  （その変種の行の derangement。自分自身の組み合わせを保持する行は無い）。
- 200 draws、seed 20261227。
- 走査集合は **968 の 手法 × 条件 行**で、14 変種・**113 の一意な摂動組合せ**・5,045 遺伝子からなる。
  **1 つの組合せは複数の変種に現れるため、968 行と 113 組合せは別の単位であり、
  それぞれについて別々に集計する。**
- 集合は `scripts/phase6/gene_unit.py` が作る `model_eps_percondition.tsv.gz` の
  `n_singles_in_train == 2` の行であり、本フェーズで新たに選び直したものではない。
- すべての変種が 2 行以上を持つため、derangement できずに観測ペアリングを保持する変種は無い
  （TSV の `caveat` 列: `(none)`）。

## 5. 同じ誤解を含んでいた他の箇所

| ファイル | 修正内容 |
|---|---|
| `manuscript/manuscript.md` Results 5 | §3 のとおり書き換え |
| `manuscript/supplementary_methods.md` S9.3 | 帰無の定義を §4 のとおり追記（元は「A condition-swap null was also computed.」の 1 文のみ） |
| `docs/phase7_final_revision_report.md` §2.3-2 | 「帰無を超えるものは何もない」ではなく「組合せ数だけが超えない」に分離 |
| `docs/phase7/final_response_to_reviewers.md` §5.6, §6 表 F | 4 つの評価量を個別に列挙し、Phase 7b の誤りを明記 |
| `docs/phase7/denominator_recompute.md` 解釈項目 3・修正案ブロック | 誤りの出所として訂正注を挿入（当時の記述は履歴として残した） |
| `docs/revision_notes.md` §N.1.6 | 行を分割し、訂正を追記 |
| `docs/claim_evidence_matrix.tsv` C84 | 主張・値・限界の 3 欄を書き換え |
| `docs/progress.md` | 未解決事項の記述を修正 |

図凡例（`manuscript/figure_legends.md`、`manuscript/supplementary_figure_legends.md`）には
この帰無に関する記述が無いため、変更していない（`grep` で確認）。

## 6. 再生成と検証

| 項目 | 結果 |
|---|---|
| `scripts/phase7/sync_supplementary_tables.py` | 26 表、S10（claim-evidence matrix）を更新 |
| `scripts/phase7/build_supplementary_tables_xlsx.py` | 27 シート、242 kB |
| `bash scripts/phase7/build_manuscript.sh` | exit 0。docx 5,042,622 B / pdf 5,562,220 B |
| PDF | **31 ページ**（Phase 7b と同数）。未解決引用 `[@` 0 件、`[?]` 0 件、"neither count exceeds chance" 0 件、"p = 0" 0 件 |
| 当該段落の表示 | p.14 に正しく組版されていることを本文抽出で確認（§3 の文言と一致） |
| Supplementary Figures | 18 ページ。本訂正では再生成不要（内容に変更なし） |
| `manuscript/supplementary_methods.md` | **Phase 6 以降どのフェーズでも PDF / docx に組んでいない**（`scripts/phase7/build_manuscript.sh` は本文と図凡例のみを組む）。本フェーズでも Markdown のままであり、この点は変更していない。投稿時には投稿先の様式に合わせて別途組む必要がある |
| テスト | `/data/conda/envs/rba-additive/bin/python -m pytest -q tests/` → **141 passed / 0 failed / 0 skipped** |

## 7. 主要結論への影響

**無い。** 変更したのは事後探索の結果の読み方だけであり、主解析の判定（E1 7/17・10/17、E2 9/17・10/17、
E3 厳格 0/16・1/16）、非加法効果の大きさ、**14 変種すべての ε 予測スキルが負であること**、
低ランク性と予測可能性の乖離、学習曲線、ノイズ天井はいずれも変更していない。
図表番号・タイトル・コホート（17 論文）も変更していない。

訂正の向きは、**事後探索の結果を Phase 7b よりやや強く読む**ものである（変種数が帰無を超える）。
これは加法モデルに不利な向きの訂正だが、実測がそうである以上そのまま記載した。
同時に、この局在した信号は「14 変種のどれかが ε を予測できている」ことを意味しない
（どの変種も全体スキルは負、クラスター化後も 14/14 で上限 < 0）ことを本文で維持した。
