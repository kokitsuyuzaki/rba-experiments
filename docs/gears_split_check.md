# GEARS simulation split の検証（Phase 1）

Date: 2026-12-10 / 実行: `scripts/gears_split_check.py`（環境 `rba-gears-split`: cell-gears 0.1.2, torch 2.3.1+cpu, torch_geometric 2.5.3, Python 3.10）
結果ファイル: `results/phase1/gears_norman_split/`（`dataset_meta.json`, `split_sets.tsv`, `test_subgroups.tsv`, `applicability.tsv`, `combo_seen2_applicability_seed{1..5}.tsv`）

学習は行っていない。分割は**GEARS 公式コードを無修正で**実行して作成した（`PertData.prepare_split(split="simulation", seed=s)`、既定値 `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`）。
`PertData.load()` との唯一の違いは、分割に使われない細胞ごとの PyG グラフ（`cell_graphs.pkl`）を作らなかったこと。データ読み込みと GO フィルタは `gears/pertdata.py` `load()` と同じ処理を同じ順序で実行した。

**注意: この分割は「cell-gears 0.1.2 + GEARS 版 Norman（Dataverse file 6154020）」の分割である。他の論文に無条件に適用してはならない**（§5 参照）。

---

## 1. データ

| 項目 | 値 |
|---|---|
| 取得元 | https://dataverse.harvard.edu/api/access/datafile/6154020（GEARS `load('norman')` が使う URL） |
| `perturb_processed.h5ad` md5 | `0b7f5cd203a27ff6e54c242213885ccc` |
| 保存先 | `/data/rba/raw/gears/norman/`（共有 raw）。GEARS は分割 pkl を `norman/splits/` に保存するが、cell-gears 0.0.2 と 0.1.2 は**同じファイル名**を使い既存ファイルを黙って読み込むため、Phase 1 の 0.1.2 分割は `/data/rba/processed/phase1_gears_split_cellgears0.1.2/splits/` に退避した。今後は論文・版ごとに別のデータディレクトリを使う |
| 細胞数（読み込み時 / GO フィルタ後） | 91,205 / **89,357** |
| 遺伝子数 | 5,045 |
| 発現スケール | 非整数、最大値 8.90（log 正規化値と考えられる。正規化方法の確認は Phase 2） |
| GO フィルタで除かれた条件 | `IER5L+ctrl`, `ctrl+IER5L`, `KIAA1804+ctrl`, `RHOXF2BB+ctrl`, `LYL1+IER5L`, `RHOXF2BB+SET`, `RHOXF2BB+ZBTB25` |
| フィルタ後の条件 | 277（ctrl 1、単独摂動ラベル 148、2 遺伝子組合せ 128） |
| 対照細胞 | 7,353 |

- Phase 0 文献値との整合: 91,205 細胞・5,045 遺伝子・131 組合せ（GO フィルタ前）は 02 GEARS 監査と一致。
  GO フィルタ後の 89,357 細胞は 08 Scouter 監査 / biolord 候補調査の値と一致。
- **単独摂動ラベルの向き**: 105 遺伝子の単独摂動が 152 ラベル（フィルタ前）として存在し、47 遺伝子は `A+ctrl` と `ctrl+A` の両方を持つ
  （例: CEBPE 473 / 566 細胞）。5 seed すべてで、同一遺伝子の 2 ラベルは同じ set に入ることを確認した。
  組合せ（A+B）には向きの重複はない（131 ラベル = 131 正準組合せ）。

## 2. train / validation / test の構成

GEARS の分割は 2 段階: (1) 摂動遺伝子の 75% を train 候補とし、test = unseen_single + combo_seen0 + combo_seen1 + combo_seen2 の 25%;
(2) train を同じ関数で 0.9/0.9 に再分割して validation を作る（`gears/data_utils.py` `DataSplitter.split_data`）。

| seed | set | 細胞数 | 単独ラベル | 2遺伝子組合せ |
|---|---|---|---|---|
| 1 | train / val / test | 49,849 / 10,754 / 28,754 | 99 / 13 / 36 | 39 / 18 / 71 |
| 2 | train / val / test | 51,035 / 4,050 / 34,272 | 102 / 9 / 37 | 37 / 11 / 80 |
| 3 | train / val / test | 48,115 / 10,972 / 30,270 | 100 / 13 / 35 | 32 / 22 / 74 |
| 4 | train / val / test | 52,192 / 7,705 / 29,460 | 99 / 12 / 37 | 40 / 14 / 74 |
| 5 | train / val / test | 48,194 / 8,068 / 33,095 | 98 / 10 / 40 | 32 / 19 / 77 |

（train の細胞数は対照細胞 7,353 を含む。単独ラベルは向き違いを別に数えた値。）

### test サブグループ（GEARS の定義、条件数）
| seed | combo_seen0 | combo_seen1 | combo_seen2 | unseen_single |
|---|---|---|---|---|
| 1 | 9 | 43 | 19 | 36 |
| 2 | 12 | 52 | 16 | 37 |
| 3 | 4 | 51 | 19 | 35 |
| 4 | 4 | 52 | 18 | 37 |
| 5 | 3 | 56 | 18 | 40 |

## 3. 加法モデルの適用可能性

`scripts/rba_additive.py` の `applicability_table`（Additive-Single: 構成遺伝子の単独摂動がすべて学習情報範囲にあるか、
Additive-Regression: 学習デザイン行列の行空間で推定可能か）で判定した。

### 3.1 combo_seen2（GEARS 定義で「両遺伝子 seen」）

| seed | combo_seen2 条件数 | Single 適用（train のみ） | Regression 推定可能（train のみ） | Single / Regression（train+val） | 単独が val 側に移った遺伝子数 |
|---|---|---|---|---|---|
| 1 | 19 | 15 (79%) | 15 (79%) | 19 / 19 (100%) | 2 |
| 2 | 16 | 15 (94%) | 15 (94%) | 16 / 16 (100%) | 1 |
| 3 | 19 | 9 (47%) | 9 (47%) | 19 / 19 (100%) | 7 |
| 4 | 18 | 12 (67%) | 12 (67%) | 18 / 18 (100%) | 4 |
| 5 | 18 | 13 (72%) | 13 (72%) | 18 / 18 (100%) | 4 |

**所見**: GEARS が「seen2（0/2 unseen）」と定義した組合せのうち、seed あたり 1–10 件は、構成遺伝子が第 2 段階で validation 側に移っており、
**train には単独摂動も、その遺伝子を含む組合せも存在しない**（`n_with_gene_unseen_in_scope` = `n_with_any_single_missing`）。
つまり、GEARS モデル自身もそれらの遺伝子の摂動を学習時に観測していない（validation はモデル選択にのみ使用）。
これは原著のサブグループ定義と、実際の学習データにおける観測状況が一致しないことを示す（experiment_plan v0.2 §5.4 で区別して記録する）。

### 3.2 combo_seen0 / combo_seen1 / unseen_single
5 seed すべて、train のみ・train+val のいずれでも **Additive-Single・Additive-Regression ともに適用可能 0 件**（構成遺伝子の少なくとも 1 つが学習情報範囲に一度も現れない）。
→ これらのサブグループは「加法モデルとの比較不能」（experiment_plan v0.2 §8.3）。

### 3.3 デザイン行列のランクと識別可能性
| 情報範囲 | 条件数（seed 1–5） | パラメータ数（切片 + 遺伝子） | ランク |
|---|---|---|---|
| train | 139, 140, 133, 140, 131 | 69 | 69（フルランク） |
| train+val | 170, 160, 168, 166, 160 | 77 | 77（フルランク） |

全 seed でフルランクであり、train に出現する全遺伝子の主効果が識別可能。このため本データでは Additive-Regression の適用可能集合は
Additive-Single と一致した（単独摂動が欠けているのに組合せから主効果を識別できるケースは、本分割では生じなかった）。

## 4. 情報範囲（train vs train+val）の影響
- combo_seen2 の適用率は train のみで 47–94%、train+val で全 seed 100%。
- experiment_plan v0.2 では主解析を train のみ、train+val を感度解析としている。どちらを主とするかで比較対象の条件数が変わるため、
  Phase 2 で原著手法が validation をどう使ったかを論文ごとに確認する（GEARS ではモデル選択のみに使用: `gears/gears.py` の best model 選択。Phase 2 で行番号を確認）。

## 5. Phase 0 文献情報との整合性

| 論文 | 文献上の記載 | 本検証（cell-gears 0.1.2, GO フィルタ後） | 評価 |
|---|---|---|---|
| 02 GEARS | 5 seeds、75% 遺伝子 seen、0.9/0.9 で val | 同じ設定で再生成できた | 整合（ただし原著の数値を生んだ GEARS バージョンでの再確認が必要） |
| 03 AttentionPert | Supp Table 2: Split 1 = seen0/2 9, seen1/2 52, seen2/2 18（計 79）; train-val 遺伝子 78 | seed 1 = 9 / 43 / 19（計 71）; train 候補遺伝子は 102×0.75 = 76 | **不一致**。AttentionPert は GO フィルタで 3 遺伝子を落としていない可能性（105×0.75 = 78）、cell-gears 0.0.4 / 縮約 GO グラフの違いが候補。Phase 2 で原著環境で再生成して確認 |
| 05 scFoundation | seed 1 test: seen0 10, seen1 60, seen2 14, unseen single 25 | 9 / 43 / 19 / 36 | **不一致**（データ版が異なる: scFoundation 再処理版 19,264 遺伝子）。想定どおり |
| 04 scGPT | cell-gears < 0.0.3、seed 1 | 未検証 | cell-gears 0.0.2 で再生成が必要 |
| 09 scLong / 10 PertAdapt / 11 TxPert / biolord / scLAMBDA | GEARS 系分割（版・seed は論文ごとに異なる） | 未検証 | 論文ごとに原著の環境・データ版で再生成する |

追記（候補監査 C06 scGenePT より）: scGenePT リポジトリが公開している subgroup pickle（cell-gears **0.0.2**、GO フィルタなし、seed 1）は
seen0 9 / seen1 52 / seen2 18 / unseen single 37 で、**03 AttentionPert の Split 1（9/52/18）と一致**する。
したがって AttentionPert との不一致は、cell-gears 0.1.2 の GO フィルタ（3 遺伝子・7 条件の除外）によるものである可能性が高い（Phase 2 で 0.0.2 系環境で再生成して確認する。未確認）。

結論: **同じ「GEARS simulation split, seed 1」でも、GEARS のバージョン・データ版・GO フィルタの有無で test 集合が変わる**。
各論文の分割は、その論文の環境とデータで個別に再生成・確認する。

## 6. 未確認事項
- 原著 GEARS の Fig. 2f を生成した GEARS バージョンとデータ版（02 監査で未確認とされた点）。
- `perturb_processed.h5ad` の正規化方法（log1p(CP10k) 等）。
- GEARS 学習時に validation が early stopping 以外に使われていないか（コード行の確認）。
