# Phase 7 最終改訂報告（残存査読コメントへの対応・投稿前検証）

- 作業日: 2026-12-27
- 改訂前のコミット: `9175964`
- 作業範囲: ユーザー提供の作業指示「RBA Phase 7 — 最終修正・投稿前検証」
- **新規の大規模 GPU 学習・GPU 推論は行っていない。AWS リソースの変更・データ削除・インスタンス操作も行っていない。投稿もしていない。**

## 0. 完了条件の達成状況

| 完了条件 | 状態 | 根拠 |
|---|---|---|
| 全査読コメントの対応が追跡可能で、未解決の重大な科学的誤りがない | **達成**（ただし下記 §5 の残存制約あり） | `docs/phase7/final_response_to_reviewers.md`（全 37 件） |
| 主解析と追加感度分析を混同せず、結果・分母・評価条件・限界が明記されている | **達成** | 本文 Results 3 の感度解析段落、Supplementary Methods S4.2 の追記、S6.0 の pack 定義 |
| 変更した解析と Notebook 24 の最終セルが正常動作し、差分とテストが記録されている | **達成** | `docs/phase7/notebook_rerun_2.md`（24 を 29/29 セル通し実行、`results/phase5` はバイト一致） |
| 原稿・図・補足資料が同一の最新結果を参照しており、各投稿用ファイルが開ける | **達成** | manuscript.pdf 31 ページ / manuscript.docx / supplementary_figures.pdf 18 ページ / supplementary_tables.xlsx 27 シート |
| 大規模 GPU 再学習を実施せず、必要なデータと成果物の保全状況が確認されている | **達成** | `docs/phase7/data_preservation.md` |
| 報告書と成果物が commit・push され、残存する制約を隠さず報告している | **達成** | 本報告 §5、`final_response_to_reviewers.md` §7 |

## 1. 査読コメントの件数（実ファイルを正とする再確認）

| 区分 | 件数 | 前回の状態 | 本フェーズの状態 |
|---|---|---|---|
| Major（M-1〜M-10） | **10** | 4 件のみ対応（M-1〜M-4）。にもかかわらず報告書は「Major 対応済み」と記載 | **10 件すべて対応** |
| Moderate（Mo-1〜Mo-11） | 11 | 未対応 | **11 件すべて対応**（Mo-8・Mo-9 は部分的対応。§5-11） |
| Minor（1〜16） | 16 | 未対応 | **14 件修正、2 件はユーザー判断待ち**（著者情報・タイトル） |
| 合計 | **37** | 4 件 | **35 件対応 / 2 件ユーザー判断待ち** |

**前回報告 `docs/phase7_final_report.md` §7 の「Major 4 件」は誤りであった。** この訂正は
`docs/revision_notes.md` §N.0 に記録した。

## 2. 主要結果への影響

### 2.1 変わらなかったこと
- **監査対象 17 本・比較可能 12 本・主要結論は変わっていない。** E1 7/17・10/17、E2 9/17・10/17、
  E3 厳格 0/16・1/16、E3 広義 6/16・9/16 はいずれも事前登録した判定規則の下での値のまま。
- 非加法効果の大きさ（0.430 / 0.259）、14 変種すべての ε スキルが負であること、
  低ランク性と予測可能性の乖離（0.833 対 +0.00164）、学習曲線が飽和しないこと、
  被覆形状が 7–17% 動かすことは、いずれも変更していない。

### 2.2 新たに開示した感度解析（判定は変更していない）
主要判定を遺伝子クラスター bootstrap で再推定したところ（12 本で計算可能）、
区間は中央値 1.76 倍に広がり、**05 scFoundation（両加法モデル）・13 biolord（Additive-Regression）・
14 GenePert（両方）で区間が 0 をまたぐ**。これを判定規則に用いた場合の参考値は
E1 ≤6/17・≤7/17、E3 厳格 0/16 である。**変化の向きは 1 件を除きすべて加法モデルの優位を弱める側**であり、
加法モデルに有利な集計を選んでいないことの確認にもなっている。
事前登録（`docs/experiment_plan.md` §7.2(3)）は遺伝子クラスター bootstrap を感度解析と定めており、
本再集計は判定確定後の事後解析である。**事前登録基準は変更していない。**

### 2.3 訂正した数値（旧版 → 新版）
13 件。一覧は `docs/revision_notes.md` §N.1。影響が最も大きいのは次の 3 件:

1. **NaN→0 置換と GEARS Fig. 2f の関係**: 置換は `m != 'mse'` 分岐内にしかなく、Fig. 2f の正規化 MSE への
   影響は厳密に 0。前稿の「分母を与えるモデルが置換の唯一の対象」という文は機構として成立しないので削除した。
   また置換は「スコアを下げる」のではなく「未定義からスコアを作り出す」操作である。
2. **事後探索の「113 組合せ中 22」**: 実測は 23 であり、条件スワップ帰無の期待値 27.59 ± 3.32 を
   **上回らない**（200 回中 187 回が 23 以上）。一方、**少なくとも 1 条件で陽性となる変種数 13/14 は
   帰無の全 200 回（最大 11）を上回る**。陽性の集中度（5.22 対 1.41 ± 0.13、0/200）と
   陽性遺伝子数（76 対 帰無 0、0/200）も帰無を上回る。
   **したがって「帰無を超えるものは何もない」のではなく、組合せ数だけが超えない。**
   一部の条件・遺伝子に予測可能な成分があることを示唆するが、14 変種すべての ε 予測スキルが負である
   という主結論は変わらない。0/200 を p = 0 とは書かない。
3. **バッチ変動「≤ 0.006」**: どの集計範囲とも一致しない。実測の上限はバッチ 0.011・構築物 0.002 であり、
   相対 L2 では対照平均で 1.97 倍のバッチ成分が見える。「検出限界以下」ではなく測定された上限として書き直した。

## 3. 実行した計算と再現性

| 項目 | 内容 |
|---|---|
| 実行環境 | `/data/conda/envs/rba-additive`（解析）、`/data/conda/envs/rba-doc`（pandoc 3.15 + typst 0.15.1） |
| 通し実行した Notebook | `notebooks/24_IntegratedAnalysis.ipynb`（29/29 セル、4.5 秒、`execution_count` 1–29、エラー 0、最終セル出力 `141 passed`） |
| 静的検査のみの Notebook | `18_MetricAudit`（`prop_methods` のリネーム残存＝退行なし）、`20`〜`23`（入力・キャッシュパスの欠落 0、未実行セル 0）。**再実行していない** |
| 再実行していない Notebook | 論文別 Notebook 01〜17（GPU を要する）。**全件再実行したとは記載しない** |
| 新規スクリプト | `scripts/phase7/verdict_robustness.py`（CPU 2.5 分）、`denominator_recompute.py`、`posthoc_null_expectation.py`、`reported_values_check.py` |
| 乱数 seed | 20261227（新規の bootstrap・順列）、0（既存実装との照合） |
| テスト | `/data/conda/envs/rba-additive/bin/python -m pytest -q tests/` → **141 passed / 0 failed / 0 skipped** |
| 既存結果との差 | `results/phase5` は notebook 24 再実行後にバックアップとバイト一致（SVG 5 枚の `<dc:date>`・乱数 ID のみの差は復元）。`results/phase4`・`results/phase6` は本フェーズで変更していない |
| 実装の検証 | クラスター再推定スクリプトは、再計算した 36 行すべてで点推定が保存値と一致（最大差 6×10⁻⁹）、既存 `gene_cluster_bootstrap` の区間を同一 seed で小数 4 桁まで再現 |

### 3.1 Notebook 24 の修正
最終セルの `assert "passed" in r.stdout and "failed" not in r.stdout` を
`assert r.returncode == 0 and "passed" in r.stdout` に変更した。文字列判定は xfail があると
`1 xfailed` に引っかかって誤って落ち、逆に全件 skip されても通ってしまう。終了コード判定（0 = 全件成功、
1 = 失敗、5 = 収集 0 件）のほうが厳密である。**数値・判定は変わらない。**

## 4. 再生成したファイル

| ファイル | 内容 |
|---|---|
| `manuscript/manuscript.pdf` | 31 ページ。引用マーカー `[@` 0 件、未解決引用 `[?]` 0 件、"pre-registered" 1 件（他研究を指す正しい 1 件）。References p.22、Figures p.25–31 |
| `manuscript/manuscript.docx` | pandoc 経由。Main Figures 6 点を挿入済み |
| `manuscript/supplementary_figures.pdf` | 18 ページ（構成は前回から変更なし） |
| `manuscript/supplementary_tables.xlsx` | **27 シート**（Index + 26 表）。前回の 21 表に S1c / S4d / S6b / S6c / S7d の 5 表を追加 |
| `manuscript/tables/table_S*.tsv` | 索引と同期（`scripts/phase7/sync_supplementary_tables.py`） |
| `manuscript/figure_legends.md` | Fig 2c / 3b / 3d / 4a / 4b / 4d / 5c を修正 |
| `manuscript/supplementary_methods.md` | S4.2 にクラスター bootstrap の位置づけを追記、S6.0（evaluation pack の定義）を新設、S6.5 の見出しを変更、S11.5 の null を書き分け |
| `docs/claim_evidence_matrix.tsv` | C78〜C89 を追加（89 行） |

## 5. 残存する制約（隠さず列挙する）

1. **Abstract は 249 語で Genome Biology の 250 語以内を満たすが、構造化していない。** 投稿時の整形作業。
2. **著者名・所属・連絡先・謝辞・利益相反・Funding はプレースホルダー。**
3. **タイトルは維持した。** 査読者は「広すぎる」として `A retrospective benchmark audit of 17
   combinatorial perturbation-prediction studies` を代案に挙げている。ユーザー判断待ち。
4. **クラスター化区間を再集計できなかった 5 本**（06 GeneCompass, 09 scLong, 10 PertAdapt, 11 TxPert,
   17 SAMS-VAE）。うち 17 は主要尺度が平坦化相関 1 本で条件単位に分解できず、GPU 再推論が必要。
5. **02/03/04/08/13/15/16 の `combo_seen2` における「モデル自身の単独予測」基準は未計算**（GPU 24〜26 時間）。
6. **NaN→0 置換が実際に動かした公表値は特定できていない。**
7. **「≤ 0.006」の元の出所は未確認**（候補 2 つ）。
8. **03 AttentionPert / 13 biolord の (a) 下の変化**は、クラスター化の効果と集計単位の取り替えの効果を分離できていない。
9. **subgroup 定義の同一性**はラベル表記の一致しか機械的に確認できていない。
10. **出版社の投稿規程は一部 Wayback 経由**（nature.com 503 / cell.com・plos.org 403）。一次確認が必要。
11. **Mo-8（Results と Discussion の分離）と Mo-9（留保の反復）は部分的対応。** 評価的な文 6 件を
    Discussion に移し、留保 1 箇所を削除したが、全面的な再構成はしていない。
12. **大容量成果物のバックアップは存在しない。** `/data`（2.9 TB EBS）が唯一のコピーである
    （`docs/phase7/data_preservation.md`）。

## 6. 投稿可否の判断

**投稿してよい状態にはまだない。** 理由は §5 の 1〜3（著者情報・Abstract の体裁・タイトル）が
いずれもユーザーの判断を要するためであり、科学的内容の側で投稿を妨げる未解決の誤りは、本フェーズの
照合の範囲では残っていない。§5 の 4〜9 は限界として本文・補足に明記済みであり、§10 は投稿先確定時の作業、
§11 は体裁、§12 は研究成果物の保全に関する別件である。

## 7. 参照

- 対応表: `docs/phase7/final_response_to_reviewers.md`
- 再集計の詳細: `docs/phase7/verdict_robustness.md`, `docs/phase7/denominator_recompute.md`
- Notebook: `docs/phase7/notebook_rerun_2.md`（本フェーズ）、`docs/phase7/notebook_rerun.md`（前フェーズ）
- 訂正履歴: `docs/revision_notes.md` §N
- 成果物の保全: `docs/phase7/data_preservation.md`
- 模擬査読: `docs/phase7/referee_review.md`
- 投稿先候補: `docs/journal_candidates.md`
