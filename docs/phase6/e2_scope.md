# Phase 6 §3.2 — 事象 E2 の分母を論文ごとに確定する

作成: 2026-12-27 / 担当: 論文横断サブエージェント / 対象: 監査コホート 17 論文
入力: `docs/phase5_report.md` §3.2・§4.5、`docs/phase3_report.md`、`docs/audits/NN_*.md` §5–§7、`docs/literature/` および `docs/literature/candidates/` の §4・§8、`docs/audit_registry.tsv`、`results/NN_*/` の TSV
出力: `results/phase6/e2_comparator_inventory.tsv`（17 行 × 19 列）、本ファイル
**計算実験は行っていない。既存ファイルの読み取りのみ。既存ファイルは書き換えていない。**

---

## 1. 背景と目的

ユーザー指示（2026-12-27）:

> * E2：加法モデルが再現・評価できた比較手法群の中で最良だった。
> 原著の全比較手法を再実行していない場合、E2 を「全比較手法中で最良」と表現しない。

Phase 5（`docs/phase5_report.md` §3.2・§4.5、`results/phase5/t05_best_overall.tsv`）は E2 を
「加法モデルが**全比較手法中で最良**（点推定、有意性は問わない）」と定義し、
Additive-Single 9/17、Additive-Regression 10/17 と集計している。
この表現が成り立つのは「原著が当該の主要比較で並べた比較手法をすべて本研究が再実行した論文」だけである。
本ファイルは、その実態を論文ごとに棚卸しし、E2 を正しく述べる文言を論文単位で確定する。

## 2. 列の定義（`results/phase6/e2_comparator_inventory.tsv`）

| 列 | 定義 |
|---|---|
| `paper_id` / `method` | 監査コホートの通し番号と手法名 |
| `primary_comparison_unit` | E2 の判定に使った図表・尺度・サブグループ（Phase 3 §3 の「主要評価単位」と一致） |
| `orig_comparators_listed` | その主要比較で**原著が並べた比較手法の名前**（セミコロン区切り）。提案手法とその変種、および正規化分母（No-perturb 等）は含めない |
| `n_orig_comparators` | その個数 |
| `n_rerun_by_us` / `rerun_names` | そのうち**本研究が自分で学習・推論を実行して値を得た**もの（公式実装、最小限の修正、独自再実装を含む） |
| `n_reported_value_only` / `reported_only_names` | そのうち**原著の報告値（数値表・図の読み取り）を参照しただけ**のもの |
| `n_unavailable` / `unavailable_names` | そのうち**再実行値も当該単位の報告値も得られなかった**もの |
| `n_author_pred_reeval` / `author_pred_reeval_names` | （**ブリーフの列に追加した**）**著者が公開した予測値から指標だけを再計算した**もの。08 Scouter の biolord・GEARS がこれに当たる |
| `e2_phase5_single` / `e2_phase5_regression` | Phase 5 `t05_best_overall.tsv` の判定（yes / no / undecidable） |
| `e2_scope` | `all_comparators_rerun` / `subset_rerun` / `undecidable` |
| `e2_wording` | その論文について E2 を正しく述べる文言 |
| `notes` / `source` | 留保事項と出典 |

**ブリーフからの逸脱（1 件）**: `n_author_pred_reeval` / `author_pred_reeval_names` の 2 列を追加した。
Phase 5 §4.2 の軸 A は「原著の公開済み予測値による再評価」を「本研究による再実行」とも
「原著の報告値を参照した比較」とも別の区分として扱っている。08 Scouter の比較手法 2 件はこの区分であり、
既存の 3 区分のどれに入れても事実と異なるため、列を分けた。
3 区分に押し込めなかったことを隠さないための処置であり、合計は
`n_rerun_by_us + n_reported_value_only + n_unavailable + n_author_pred_reeval = n_orig_comparators`
で検算済み（全 17 行一致）。

## 3. 論文別の結果（要約）

| # | 手法 | 主要比較 | 原著比較手法 | 再実行 | 報告値のみ | 値なし | 著者予測の再評価 | `e2_scope` |
|---|---|---|---|---|---|---|---|---|
| 01 | CPA | Fig. 5D | 2 | **2** | 0 | 0 | 0 | **all_comparators_rerun** |
| 02 | GEARS | Fig. 2f (0/2 unseen) | 3 | 1 | 2 | 0 | 0 | subset_rerun |
| 03 | AttentionPert | Table 1 (seen 2/2) | 3 | 1 | 2 | 0 | 0 | subset_rerun |
| 04 | scGPT | Supp Table 6 | 2 | 1 | 1 | 0 | 0 | subset_rerun |
| 05 | scFoundation | Fig. 5b/5c | 1 | **1** | 0 | 0 | 0 | **all_comparators_rerun** |
| 06 | GeneCompass | Fig. 5e / S9 | 1 | 1 | 0 | 0 | 0 | **undecidable** |
| 07 | AIDO.Cell | Table 4 「0/2 Unseen」 | 2 | 1 | 1 | 0 | 0 | subset_rerun |
| 08 | Scouter | Fig. 2e,f (seen2) | 2 | 0 | 0 | 0 | 2 | subset_rerun |
| 09 | scLong | SI Table 1 (Seen 2/2) | 7 | 1 | 6 | 0 | 0 | **undecidable** |
| 10 | PertAdapt | Table 1 (seen 2/2) | 7 | 1 | 6 | 0 | 0 | **undecidable** |
| 11 | TxPert | Fig. 3B / Fig. 11 Both | 5 | 2 | 2 | 1 | 0 | **undecidable** |
| 12 | scLAMBDA | Fig. 5f (2/2 seen) | 3 | 1 | 2 | 0 | 0 | subset_rerun |
| 13 | biolord | Ext. Data Fig. 2b (seen2) | 1 | **1** | 0 | 0 | 0 | **all_comparators_rerun** |
| 14 | GenePert | Table 3 (Norman) | 6 | 2 | 4 | 0 | 0 | subset_rerun |
| 15 | scGenePT | Table 5/17 (seen 2/2) | 4 | 1 | 3 | 0 | 0 | subset_rerun |
| 16 | SC-MAMBA2 | Fig. 4a (Seen2) | 3 | 0 | 3 | 0 | 0 | **undecidable** |
| 17 | SAMS-VAE | Fig. 4 左 (norman-ood) | 3 | **3** | 0 | 0 | 0 | **all_comparators_rerun** |

論文ごとの `e2_wording`（E2 を正しく述べる文言）と `notes`・`source` は TSV に記載した。

### 3.1 `e2_scope` の 3 区分

| 区分 | 件数 / 17 | 論文 |
|---|---|---|
| `all_comparators_rerun`（主要比較の全比較手法を再実行） | **4** | 01 CPA, 05 scFoundation, 13 biolord, 17 SAMS-VAE |
| `subset_rerun`（一部のみ再実行） | **8** | 02 GEARS, 03 AttentionPert, 04 scGPT, 07 AIDO.Cell, 08 Scouter, 12 scLAMBDA, 14 GenePert, 15 scGenePT |
| `undecidable`（原著手法の再現が成立していない） | **5** | 06 GeneCompass, 09 scLong, 10 PertAdapt, 11 TxPert, 16 SC-MAMBA2 |

`undecidable` の 5 本は `docs/phase5_report.md` §4.2 の判定不能 5 本と一致する。
これらは**比較手法の再実行数とは無関係に**判定不能である（06 は比較手法 GEARS を再実行済み、
11 は 5 件中 2 件を再実行済みだが、いずれも原著手法 A の再現値が無い）。

### 3.2 `all_comparators_rerun` の 4 本についての留保

4 本とも「主要比較（当該の図表）で原著が並べた比較手法」を全件再実行しているが、
分母が小さい、あるいは論文内の別パネルに未実行の比較手法が残るという違いがある。
**「4 本は全比較手法を再実行した」と要約するときは、この内訳も添える。**

- **01 CPA**: 比較手法 2 件（linear, random）。適用率 131/131 = 100% で、全手法が同一条件集合で集計されている。
  ただし原著は Norman で CPA の優位性を主張していない（Phase 5 §3.2 により E3 の分母外）。
- **05 scFoundation**: Fig. 5b/5c の比較手法は GEARS baseline **1 件のみ**。査読で追加された Supp. Fig. 6c の
  CPA は未実行（統括エージェント 2026-12-17 の GPU 優先順位判断）。
  「論文全体の全比較手法を再実行した」のではない。
- **13 biolord**: Extended Data Fig. 2b の比較手法は GEARS **1 件のみ**。
  Additive-Single と biolord の差は明確でない（Δ −0.0059 [−0.0159, +0.0041]）ため、
  Single については「点推定で最良。ただし原著手法との差は明確でない」と述べる。
- **17 SAMS-VAE**: 比較手法 3 件（CPA-VAE, Conditional VAE, SVAE+）をすべて再学習（100 run）、適用率 33/33 = 100%。
  ただし原著のもう一方の主要尺度 Relative IWELBO は加法予測に定義できず、E2 は ATE-Pearson に限った主張である。

### 3.3 特記事項

- **11 TxPert**: 原著の比較手法「General baseline」は、両単独摂動が train にある条件では
  Additive-Single と**同一の予測**である（差 −0.00004 [−0.00008, −0.00001]、単一 batch では完全一致。
  `docs/audits/11_TxPert.md` §6.3・§6.5）。したがって 11 については、仮に TxPert が再現できたとしても
  「加法モデルが（原著比較手法を含む）全手法中で最良」という形の主張は成り立たない
  （加法モデル自身が原著比較手法の一つである）。また Experimental reproducibility（0.9345）は
  加法モデル（0.9175）より高い。
- **08 Scouter**: 比較手法 2 件（biolord, GEARS）は本研究が学習し直したものではなく、
  著者公開の予測 pkl から指標を再計算したものである。E2 は成立しない（Scouter が点推定で最良）ので
  結論への影響は無いが、「再実行した比較手法 0 件」である事実は記録する。
- **14 GenePert**: 原著 Table 3 の**報告値の scGPT 埋め込み（RMSE 3.46×10⁻²）が原著手法 GPT-4 版（3.50）より良い**。
  すなわち「GenePert が最良」という原著の主張自体が、加法モデルを加える前から原著自身の数値と一致していない
  （`docs/literature/candidates/C04_GenePert.md` §4 注 1）。E2 の表現とは別に記録すべき事実である。
- **12 scLAMBDA**: W2 では原著比較手法中の最良が報告図上の scGPT（≈13.9、未実行）である。
  「優位性維持／縮小」の区別が未実行の比較手法に依存する（`docs/audits/12_scLAMBDA.md` §7 脚注）。

## 4. E2 を 17 論文横断で正しく要約する文言（提案）

### 4.1 厳密な分子

- 「**原著が主要比較で並べた比較手法をすべて再実行したうえで、加法モデルが点推定で最良だった**」論文:
  **Additive-Single 4 / 17、Additive-Regression 4 / 17**（いずれも 01 CPA, 05 scFoundation, 13 biolord, 17 SAMS-VAE）。
- 「**本研究が再実行できた比較手法の範囲で最良だった**」論文（上の 4 本に含まれないもの）:
  **Additive-Single 5 / 17**（02 GEARS, 03 AttentionPert, 04 scGPT, 07 AIDO.Cell, 15 scGenePT）、
  **Additive-Regression 6 / 17**（上記 5 本 + 14 GenePert）。
- 合計は Phase 5 の E2 件数と一致する（Single 4 + 5 = 9、Regression 4 + 6 = 10）。
- 残り: 最良でなかった論文（Single 3 = 08, 12, 14 / Regression 2 = 08, 12）、判定不能 5（06, 09, 10, 11, 16）。

### 4.2 要約文案（日本語）

> 加法モデルが比較手法群の中で点推定で最良だったのは、Additive-Single で 9/17、Additive-Regression で 10/17 である。
> ただしこの分子は 2 つの異なる状況を含むため、分けて述べる。
> **原著が当該の主要比較で並べた比較手法をすべて本研究が再実行したうえで加法モデルが最良だったのは、
> Additive-Single・Additive-Regression とも 4/17（01 CPA, 05 scFoundation, 13 biolord, 17 SAMS-VAE）である。**
> 残り（Additive-Single 5 本: 02 GEARS, 03 AttentionPert, 04 scGPT, 07 AIDO.Cell, 15 scGenePT。
> Additive-Regression はこれに 14 GenePert を加えた 6 本）では、原著の比較手法の一部しか再実行できておらず、
> **「本研究が再実行できた比較手法の範囲で最良」** にとどまる。未実行の比較手法は原著の報告値しか無く、
> 条件集合（全テスト条件 vs 加法モデルの適用可能部分集合）も一致しないため、同一条件での順位に加えていない。
> 判定不能の 5 本（06 GeneCompass, 09 scLong, 10 PertAdapt, 11 TxPert, 16 SC-MAMBA2）は原著手法の再現が
> 成立していないことによるもので、比較手法の再実行数とは無関係である。
> したがって本研究は、17 論文中 13 本について E2 を「全比較手法中で最良」とは述べない。

### 4.3 要約文案（英語）

> The additive models were the best-performing method by point estimate in 9/17 papers (Additive-Single) and
> 10/17 (Additive-Regression). This numerator covers two distinct situations, which we report separately.
> **In 4/17 papers (01 CPA, 05 scFoundation, 13 biolord, 17 SAMS-VAE) — the same four for both additive models —
> we re-ran every comparator that the original paper placed in the primary comparison, and the additive model was
> best within that complete set.** In the remaining papers (Additive-Single: 02 GEARS, 03 AttentionPert, 04 scGPT,
> 07 AIDO.Cell, 15 scGenePT; Additive-Regression: those five plus 14 GenePert) we re-ran only part of the original
> comparator set, so the additive model was **best only among the comparators we were able to re-run**. The
> comparators we did not re-run are available only as the original papers' reported values, computed over a
> different set of test conditions (all test conditions rather than the subset where the additive model is
> applicable), so we did not place them in the same ranking. The 5 undecidable papers (06 GeneCompass, 09 scLong,
> 10 PertAdapt, 11 TxPert, 16 SC-MAMBA2) are undecidable because the original method itself was not reproduced,
> which is unrelated to how many comparators were re-run.
> We therefore do not state E2 as "best among all comparators" for 13 of the 17 papers.

### 4.4 混ぜてはならない点（チェックリスト）

1. 「全比較手法を再実行したうえで最良（4 本）」と「再実行できた範囲で最良（Single 5 / Regression 6）」を
   足して 9 / 10 と書き、それを「全比較手法中で最良」と呼ばない。
2. 判定不能 5 本を「加法モデルが最良でなかった」側に数えない（理由は原著手法の再現不成立）。
3. 4 本のうち 05 と 13 は原著比較手法が **1 件だけ**である。「全比較手法を再実行した」は
   「比較手法が十分に多い」ことを意味しない。
4. 11 TxPert では加法モデルが原著比較手法（General baseline）と同一の予測であり、
   「加法モデルが比較手法を上回る」という構図自体が成り立たない。
5. 17 の E2 は ATE-Pearson に限った主張であり、原著のもう一方の主要尺度（IWELBO）では判定不能である。

## 5. 未確認事項

TSV の全セルに値が入っており、`未確認` と記載したセルは無い。ただし次の点は **原著側の記述が不完全**であり、
比較手法の名前の一覧そのものに不確かさが残る。いずれも TSV の `notes` / `source` 列に記録した。

| # | 事項 | 内容 | 出典 |
|---|---|---|---|
| 1 | 12 scLAMBDA | Fig. 6a（GI）の凡例の手法一覧は図目視が未実施で、比較手法の正確な集合は未確認。本ファイルの主要比較は Fig. 5f なので影響しないが、GI の分母には不確かさがある | `docs/literature/candidates/C01_scLAMBDA.md` §4（Fig. 6a 行） |
| 2 | 16 SC-MAMBA2 | Fig. 4a の legend 本文は "SC-MAMBA2 scGPT and GEARS" としか書かず scFoundation に触れていない（凡例にのみ現れる）。scFoundation が自前実行か引用値かも未確認。数値表は本文・SI に無く、値は図の読み取りのみ | `docs/literature/candidates/C05_SC-MAMBA2.md` §4・§8 |
| 3 | 04 scGPT | LR（Linear Regression）の入力特徴・目的変数の定義が論文に無い（掲載版 Methods 未読）。したがって「再実行不能」であり、報告値（pooled）しか無い | `docs/literature/04_scGPT.md` §8 |
| 4 | 09 scLong | ALM（additive linear model）の定義・実装が本文・SI・公開コードのいずれにも無い。原著の加法比較の分母に何が入っていたかを特定できない | `docs/literature/09_scLong.md` §8 |
| 5 | 11 TxPert | Batch only のアーキテクチャ・学習条件が未確認で、公開コードにも実装が無い。Fig. 11 Both には棒自体が無い（Fig. 3B の読み取り値 0.485 のみ） | `docs/literature/11_TxPert.md` §8; `results/11_TxPert/reported_values_digitized.tsv` |
| 6 | 15 scGenePT | GEARS のバージョン・ハイパーパラメータ・学習 seed 数・split が未記載（表の値は "± 0.00"）。比較手法の分母に Table 5（scGPT のみ）を採るか Table 17（+ GEARS, random, non-ctrl-mean）を採るかで `n_orig_comparators` が 1 と 4 に変わる。本ファイルは Table 17 を採った | `docs/literature/candidates/C06_scGenePT.md` §4・§8 |
| 7 | 02 GEARS | Fig. 2f の数値は非公開（private wandb）。CPA・GRN の値は図の目視読み取り（誤差 ±0.01 程度） | `docs/audits/02_GEARS.md` §5.2 |
| 8 | 01 CPA | Fig 5D の出版版画像を取得できず、報告値は著者ノートブックの保存出力画像からの画素読み取り。ノートブック出力と出版版が同一かは未確認（比較手法の名前の一覧には影響しない） | `docs/audits/01_CPA.md` §5.2 |

## 6. ユーザーの判断が必要な事項

1. Phase 5 報告書（`docs/phase5_report.md` §3.2・§4.5）の E2 の定義文「加法モデルが**全比較手法中で最良**」を、
   §4.2 の要約文案に沿って書き換えてよいか。**本サブエージェントは既存ファイルを書き換えていない。**
2. `results/phase5/t05_best_overall.tsv` を据え置いたまま本ファイルの TSV を併記するか、
   `t05` に `e2_scope` 列を追加した改訂版を Phase 6 の出力として新規に作るか。
3. 05 scFoundation の Supp. Fig. 6c（CPA）を追加実行して 05 を「論文全体で全比較手法を再実行した」状態にするか
   （未実行のまま分母に残す現状の扱いは Phase 3 §6 の記録どおり）。

## 7. 次の作業の提案

- Phase 6 §3.2 の残りの事象（E1・E3）についても同様に分母の実態を棚卸しし、
  E3 の厳格版／広義版と本ファイルの `e2_scope` を突き合わせる。
- 論文横断の図（Phase 5 図 3）に `e2_scope` による色分け（全件再実行／一部再実行／判定不能）を加える案。
