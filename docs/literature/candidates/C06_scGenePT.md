# C06 scGenePT — Literature Audit (Phase 0, 追加候補)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
> 位置づけ: 追加候補（`C03_screening_others.md` で include 推奨）。コホートへの追加はユーザー承認後。
>
> 略記:
> - [P] = bioRxiv preprint v1 全文 PDF（2024-10-28 公開, 45 ページ, 付録 A.1–A.8 を含む。別の Supplementary ファイルは無い）。https://www.biorxiv.org/content/biorxiv/early/2024/10/28/2024.10.23.619972.full.pdf
> - [code] = github.com/czi-ai/scGenePT @ 5847c57（2025-01-22, "Adding metrics evaluation code"。2026-12-10 時点の main の最新コミット）。行番号はこのコミット時点
> - [G002] = PyPI `cell-gears==0.0.2` sdist（2022-08-17 upload）の `gears/` 以下
> - [S3] = 公開 S3 バケット `s3://czi-scgenept-public/` のオブジェクト一覧（ListObjectsV2 の XML。メタデータのみ取得し、オブジェクトはダウンロードしていない）
> - [pkl] = [code] `tutorials/norman_pert_data_subgroups.pkl`（md5 66b492317c3a05a89f4dc970c67920c3）。**unpickle はせず**、`pickletools` で opcode を逆アセンブルして文字列を読んだ
> - 「我々の計算」= 本監査で、原著の表の数値から行った算術による整合性チェック（原著の報告値ではない）

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | scGenePT: Is language all you need for modeling single-cell perturbations? | [P] p.1; bioRxiv API |
| Authors | Ana-Maria Istrate, Donghui Li, Theofanis Karaletsos（全員 Chan Zuckerberg Initiative, Redwood City, CA。責任著者 Istrate） | [P] p.1 脚注; bioRxiv API `author_corresponding_institution`; Crossref（ORCID 付き 3 名） |
| Year / Venue | bioRxiv preprint（type "new results", category bioinformatics, CC-BY 4.0）。**査読付き出版版は見つからなかった**（2026-12-10 時点: bioRxiv API の `published` = "NA"、Crossref の `relation` は空、Europe PMC では PPR（preprint）レコードのみ、Semantic Scholar の venue は bioRxiv。Web 検索でも学会/ワークショップ版は見つからず） | api.biorxiv.org; api.crossref.org; Europe PMC REST; Semantic Scholar API; WebSearch |
| DOI | 10.1101/2024.10.23.619972 | bioRxiv API |
| Preprint (if any) | 本体が preprint。**v1 のみ**（2024-10-28 posted。PDF 作成日 2024-10-24）。v2 以降は bioRxiv API に存在しない | bioRxiv API; PDF metadata |
| Official code | https://github.com/czi-ai/scGenePT（2024-07-08 作成）。[P] §7 では "will be made available upon publication" とされていたが、preprint 公開後に公開された。README の引用は bioRxiv v1 | [P] §7; GitHub API; [code] README.md |
| Code license / last commit | LICENSE ファイルは "scGenePT is licensed for use as follows: MIT License …"（GitHub API の SPDX 判定は NOASSERTION）。最終コミット 5847c57（2025-01-22）。リリース・タグなし。open issues 5 件 | [code] LICENSE; GitHub API |

## 2. Method overview（提案手法の概要, 3–6行）
- scGPT（whole-human 事前学習済み, 12 層・8 head・d=512）の摂動 fine-tune 構成をそのまま使い、各遺伝子トークンの入力埋め込み（gene token + 発現値 + perturbation flag の和）に、**LLM で埋め込んだ遺伝子のテキスト表現**を線形射影して加算し、LayerNorm を挟んで Transformer encoder → decoder で摂動後発現を出力する（[P] §2.2, 式 (3)–(19), Fig. 2; [code] `models/scGenePT.py`, `utils/scgpt_config.py` EMBSIZE=512, NLAYERS=12, NHEAD=8）。
- テキストの出典は NCBI Gene summary、NCBI + UniProt protein summary（GenePT 由来）、GO の Molecular Function / Cellular Component / Biological Process とその連結（GO-all）。埋め込みモデルは主に GPT-3.5 text-embedding-ada-002（付録で LLaMA-3.1-8b/70b も比較）（[P] §2.3, Table 1, A.8）。
- 二重摂動は scGPT と同じく、2 つの遺伝子の perturbation flag を立てて表現する（GEARS 0.0.2 の dataloader を使用; `n_perturbagens=2`。[code] train.py L211–233; [P] §4.1）。**非加法性専用のモジュールは無い**。
- 損失は、ランダムに対応づけた control 細胞を入力に、ランダム抽出した 1,536 遺伝子上の MSE（[P] §3, 式 (23); [code] `models/scGenePT.py` `get_batch_data` L693–696）。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの）
- 抄録: "textual representations of genes provide additive and complementary value to gene representations learned from experimental data alone in predicting perturbation outcomes"; "protein information helps the most for modeling perturbation effects of interactions of combinations of genes"（[P] Abstract）。※ ここでの "additive" は「上乗せの価値がある」という意味であり、遺伝子効果の加法性のことではない。
- §5.1: "the increase is more proeminent in the two-gene perturbation setting"; Table 5 について "We see the biggest jump in model performance in the two-gene, seen 0/2 setting ... we also see an increase in performance across all four categories"（[P] §5.1）。
- §5.4 / §9: "we are able to match or beat models that have extra knowledge embedded into the model architecture directly (such as GEARS)"（[P] §9）。一方で §5.4 は **"the same does not always hold in the two-gene perturbation setting as seen in Table 16"** と認め、seen 0/2 では GEARS が上回ること、**"predicting the effect of a random perturbation from the training set, or the non-ctrl-mean obtains values similar to GEARS"** ことを "dataset-specific issue" の可能性として記している（[P] §5.4, §8 "Structured information is useful as prior…"）。
- 主張の主な比較対象は **scGPT（言語埋め込みなし）**である。scGenePT が全手法の中で最良であるとは主張していない（Norman 全体では GEARS が Pearson ΔTop20・MSE_Top20 で最良。Table 16）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Table 3**（= Table 16 の一部） | test 全体の条件平均（single と two-gene を合算。§4.2 "One perturbation condition corresponds to either one single-gene or two-gene perturbation condition"） | Norman（GEARS 0.0.2, simulation split, split seed 1） | Pearson ΔTop20, Pearson Δall, MSE_Top20, MSE_all | scGPT と scGenePT 6 変種 |
| **Table 5**（= Table 17 の一部） | test のサブグループ別: single gene / two-gene seen 0/2 / seen 1/2 / seen 2/2 | Norman | **Pearson ΔTop20 のみ** | scGPT と scGenePT 6 変種 |
| **Table 16** | Table 3 に GEARS, random perturbation, non-ctrl-mean を追加 | Norman | 4 指標 | scGPT, scGenePT_NCBI+UniProt, scGenePT_GO-all, GEARS, random perturbation, non-ctrl-mean |
| **Table 17** | Table 5 に GEARS, random perturbation, non-ctrl-mean を追加 | Norman | Pearson ΔTop20 | scGPT, scGenePT_NCBI+UniProt / GO-C / GO-all, GEARS, random perturbation, non-ctrl-mean |
| Table 12–15, Fig. 10 | 言語埋め込みのみ（genePT_X, learned / scGPT attention）と scGenePT の比較（test 全体） | Norman | 4 指標 | scGPT, scGenePT, genePT |
| Table 19 | アブレーション scGPT(−counts), scGPT(−tokens)（test 全体） | Norman | 4 指標 | scGPT |
| Table 25, 26 | GO 注釈の avg と concat の比較 | Norman | 4 指標 | scGPT |
| Table 32–35, Fig. 15 | 埋め込み LLM（GPT-3.5 / LLaMA-3.1-70b / 8b）の比較 | Norman | 4 指標 | scGPT |
| Table 4, 8–11, 18, 20, 23, 24, 27–30, 36–39 | 単独摂動のみ（Adamson） | Adamson | 4 指標 | — |
| Fig. 8, 9 | POU3F2, CDKN1B（Norman の unseen single）の top-20 DE 予測の定性例 | Norman | — | scGPT vs scGenePT_GO-C |

**判定: 多重遺伝子摂動の定量評価あり（met）。** 主対象は Table 5 / Table 17（seen 0/2, 1/2, 2/2 のサブグループ別）と Table 3 / Table 16（single を含む test 全体）。
- 注意 1: サブグループ別に報告されているのは **Pearson ΔTop20 だけ**である。MSE と Δall のサブグループ値は報告されていない。
- 注意 2: Table 3 / 16 は単独摂動（unseen single）を含む test 全体の平均である。本文 §5.1 の "Table 3 for the two-gene perturbation Norman dataset" はデータセット（Norman）を指す表現であり、2 重摂動だけの平均ではない（§4.2 の集計定義による）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman 2019 | GEARS 0.0.2 `PertData.load('norman')` → Harvard Dataverse datafile 6154020（`02_GEARS` / `gears_split_check.md` と同じファイル）。CZI による同等データのミラー: `s3://czi-scgenept-public/training_data/norman_pert_data_adata.h5ad.gz` | Perturb-seq CRISPRa（[P] は "CRISPR perturb-seq" とのみ記載） | K562（[P] は細胞種を記載していない。tutorial 出力の obs `cell_type` は "A549" と表示されるが、これは GEARS 処理版のラベルのまま） | 105 遺伝子（[P] §4.1, Table 2）。ラベル数は向き違い（`A+ctrl` / `ctrl+A`）を含めるとより多い | 131（[P] §4.1, Table 2） | 91,205（control 7,353; single 48,407; two-gene 35,445。[P] Table 2）。tutorial 出力も 91,205 × 5,045 | Dataverse zip 168,758,985 B（04 scGPT 監査の値）; S3 の h5ad.gz 165.4 MB | [P] §4.1, Table 2; [G002] `pertdata.py` L28–34; [code] tutorial cell 6, 9, 11; [S3] |
| Adamson 2016 | GEARS 0.0.2 → Dataverse datafile 6154417; S3 `training_data/adamson_pert_data_adata.h5ad.gz` | Perturb-seq CRISPRi | K562（[P] に記載なし） | 87（[P] §4.1 本文）/ 86（[P] Table 2）※不一致 | 0 | 68,603（[P] Table 2）/ "68k"（§4.1） | S3 の h5ad.gz 134.1 MB | [P] §4.1, Table 2; [S3] |

- 言語埋め込み（モデルの入力として必要。評価データではない）: GenePT の Zenodo 10833191（NCBI）、GO 注釈 Zenodo 10.5281/zenodo.10536401（2024-07-15 取得）、CZI が再計算したもの（S3, 各 0.42–0.61 GB）（[P] §7; [S3]）。

## 6. Preprocessing
- 遺伝子フィルタリング: GEARS 0.0.2 の処理版をそのまま使用（"top 5000 highly variable genes"）。実際の遺伝子数は 5,045（tutorial 出力 `n_vars = 5045`）（[P] §4.1; [code] tutorial cell 9, 15）。
- 正規化・変換: "log-normalized"（[P] §4.1）。詳細（log1p(CP10k) 等）は未確認（GEARS 処理版に依存。`gears_split_check.md` §6 と同じ未確認点）。
- HVG 数 / 遺伝子数: 5,045 遺伝子。そのうち scGPT vocab に一致するのは 4,547（tutorial 出力 "match 4547/5045 genes in vocabulary of size 60697"）。一致しない遺伝子は scGPT と同様に pad token に写像されると考えられるが、`match_genes_to_scgpt_vocab` の行単位の確認は未実施（[code] `utils/data_loading.py` L107–）。
- GO フィルタ: **cell-gears 0.0.2 では、0.1.2 で除かれる条件（`RHOXF2BB+SET`, `LYL1+IER5L`, `IER5L+ctrl` など）が残っている**。[pkl] の test サブグループに `RHOXF2BB+SET`（combo_seen0）と `LYL1+IER5L`（combo_seen2）が含まれ、tutorial 出力の細胞数は 91,205（0.1.2 の GO フィルタ後は 89,357。`gears_split_check.md` §1）。
- 言語埋め込みのカバレッジ: 例として GO-C は 5,045 遺伝子中 2,945 遺伝子に一致（tutorial 出力）。一致しない遺伝子の埋め込みは `create_embs_w(..., init_value=0.1)` で初期化される（[code] `utils/data_loading.py` L209）。この初期値の具体的な意味（定数か乱数か）は未確認。
- その他: 学習時はペアごとに 1,536 遺伝子をランダム抽出する（scGPT と同じく、摂動遺伝子が入力から落ちうる。04 scGPT 監査 §6 参照）（[P] §3; [code] `models/scGenePT.py` L693–696）。

## 7. Data split
- 方式: **GEARS simulation split（cell-gears 0.0.2）, `prepare_split(split='simulation', seed=1)`, 既定値 `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`**。split seed は 1 に固定され、5 回の反復はいずれも同じ split 上での学習 seed 違いである（[code] train.py L56–59, L108–111; [G002] `pertdata.py` L101–104; [P] §4.1, §7 "we use the dataloaders and splits from GEARS [14], version 0.0.2"）。著者は GitHub issue #2 で「後の GEARS 版では dataloader の構造が異なる。0.0.2 で検証した」と回答している。
- train/val/test の構成（Norman, split seed 1）:

| set | 2 遺伝子組合せ | 単独摂動（遺伝子数 / ラベル数） | 出典 |
|---|---|---|---|
| train | 36（[P] Table 2） | 70 遺伝子（[P] Table 2） | [P] Table 2 |
| val | 16（seen1 11, seen2 5） | 8 遺伝子 / 14 ラベル（ARRDC3, CBFA2T3, CLDN6, COL1A1, ETS2, KIF2C, SNAI1, UBASH3A） | [pkl] `val_subgroup`; [P] Table 2 |
| test | **79**（combo_seen0 **9** / combo_seen1 **52** / combo_seen2 **18**） | 27 遺伝子 / **37 ラベル**（unseen_single） | [pkl] `test_subgroup`; [code] tutorial cell 6, 22 の出力 "combo_seen0:9 combo_seen1:52 combo_seen2:18 unseen_single:37" |

  - **不整合**: [P] Table 2 は Norman two-gene の test を **69** と記載している。しかし公開 [pkl] と tutorial 出力では 9+52+18 = 79 であり、36+16+79 = 131（全組合せ数）と整合する。69 は誤記の可能性があるが、未確認（原著の数値をそのまま記録する）。
  - 単独摂動の 70/8/27 は [pkl] の unseen_single 27 遺伝子・val 8 遺伝子と一致する（ラベル数ではなく遺伝子数で数えている）。
  - **他論文の分割との照合**: この test 構成（9 / 52 / 18）は、03 AttentionPert の Supp Table 2 Split 1（9 / 52 / 18、計 79）と一致する。一方、`gears_split_check.md` の cell-gears 0.1.2 + GO フィルタ後 seed 1（9 / 43 / 19）とは一致しない。同ファイル §5 の「GO フィルタの有無・GEARS 版の違い」という仮説を支持する追加証拠である（ただし本監査では split を再生成していない）。04 scGPT も `cell-gears<0.0.3`・seed 1 なので、同じ split である可能性が高い（04 では件数が未確認とされていた。Phase 2 で同一性を確認する）。
- 単独摂動が train に含まれるか（Additive-Single 適用可能性に直結）:
  - combo_seen2（18 件）のうち、**4 件は構成遺伝子の単独摂動が val に移っている**（ETS2: `ETS2+CNN1`, `ETS2+IKZF3`, `ETS2+MAPK1`。UBASH3A: `CNN1+UBASH3A`）。これは val 単独遺伝子リスト（[pkl]）との照合による我々の判定である。さらに ETS2 / UBASH3A を含む組合せは val にあり（`TGFBR2+ETS2`, `ETS2+IGDCC3`, `ETS2+CEBPE`, `ETS2+PRTG`, `UBASH3B+UBASH3A`）、train には現れないと考えられる（train の組合せリストは [pkl] に無いため、全条件の確認は Phase 2）。
  - したがって、原著の定義（[P] §4.1「both genes has been seen perturbed during training」、tutorial「individually or as part of a combination」）と、train データでの実際の観測状況は一致しない。これは `gears_split_check.md` §3.1 と同じ型の現象である（experiment_plan v0.2 §5.4 に従い区別して記録する）。
  - combo_seen1 / combo_seen0: 構成遺伝子の少なくとも 1 つは単独摂動が train に無い（GEARS の定義による）。
- seed / 反復: split seed = 1（固定）。学習 seed = 42, 23, 89, 30, 12（[code] train.py L111 のコメント "we run models with rnd_seeds: 42, 23, 89, 30, 12"）。[P] §3 "Each experiment has been run 5 different times, with 5 different seeds"。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| scGPT（言語埋め込みなし） | 著者による再学習。scGenePT と同じコード・ハイパラ（dropout 0.2, 20 epochs, val MSE で選択, 5 学習 seed）。**scGPT 原著（04）の設定（dropout 0, 15 epochs, val の生発現 Pearson で選択）とは異なる** | [P] §3, A.7 Table 31; [code] train.py（`--model-type scgpt`）; 04_scGPT §9 |
| GEARS | "We benchmark our models against GEARS"。GEARS のバージョン、ハイパラ、学習 seed 数、split は**未記載**（表の値は "± 0.00"）。実行コードはリポジトリに無い | [P] §4.3, Table 16–18 |
| random perturbation | "We predict the post-perturbation gene expression vector of a perturbation taken at random from the training set of perturbations"。抽出の単位（条件平均か細胞か）と反復数は未記載。コードは無い | [P] §4.3 |
| non-ctrl-mean | "we take an average of all the perturbation responses from training data, and make that prediction for all the perturbations in the testing data"（Märtens et al. に倣ったもの）。RBA の参照モデル Train Mean（experiment_plan §5.3）に相当すると考えられるが、平均の単位（細胞か条件か）は未記載。コードは無い | [P] §4.3 |
| genePT_X（アブレーション） | scGPT のアーキテクチャで、事前学習の token / counts 埋め込みを除き、言語埋め込みのみを使う | [P] §5.3, Table 12–15 |

- **加法モデル（単独効果の和）、線形回帰、no-change（control 平均）は比較対象に含まれていない**（§4.3 のベースラインは上の 3 つのみ。"additive" の語は本文中で「上乗せ価値」または「非加法効果」の文脈でしか使われていない。全文 grep で確認）。

## 9. Hyperparameters of the proposed method（設定・選択方法）
- [P] A.7 Table 31: Adam, lr 1e-4, StepLR gamma 0.9, batch 64, dropout 0.2, 20 epochs。"We kept most of the hyperparameters the same as in scGPT"（[P] §3）。
- [code] train.py の既定値: 上記に加えて max_seq_len 1536, early_stop 10, schedule_interval 1, `amp=True`, `use_fast_transformer=True`（flash-attn）, `INCLUDE_ZERO_GENE="all"`。事前学習から読み込むのは encoder / value_encoder / transformer_encoder（L71–160, L171–192）。
- モデル選択: val の MSE が最小の epoch（[P] §3 "We keep the best model the one with the lowest MSE loss on the validation data"; [code] `models/scGenePT.py` `train_model` L863–866）。val MSE も、ランダムに抽出した 1,536 遺伝子上で `do_sample=True` により計算される（`evaluate_on_epoch` L779–815）。
- 埋め込みの整合（射影・正規化の方法）は複数を試し、"we kept a configuration that gave reasonable results for both scGPT and scGenePT"（[P] §8, A.2）。探索の手順と、探索に使ったデータ（val か test か）は記載がなく、未確認。
- **コード上の注意（我々の読解）**: train.py L254 は `best_model = train_model(...)` を受け取って保存するが、L262 の test 評価は `compute_test_metrics(pert_data, model, ...)` であり、`best_model` ではなく**学習を最後まで続けた `model`**（最終 epoch の状態）を評価している。`train_model` は `copy.deepcopy(model)` で best を保持するため、両者は別物である。一方 `evaluate-perturbation.py` は保存された best_model を読み込んで評価する（L139–163）。論文の数値がどちらの経路で得られたかは未確認。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| Pearson ΔTop20（主指標） | 各条件で (予測平均 − ctrl 平均) と (真値平均 − ctrl 平均) の Pearson。ctrl 平均は全 control 細胞の平均 | 条件ごとの top 20 DE（GEARS が全データで事前計算した `rank_genes_groups_cov_all` の先頭 20。"including dropout genes"） | 条件平均 → 5 学習 seed の平均 ± 誤差 | [P] §4.2 式 (30)–(35); [code] `utils/evaluation.py` L28–55（`deeper_analysis` の `pearson_delta_de`）; [G002] `inference.py` L372–407 |
| Pearson Δall | 同上 | 全 5,045 遺伝子 | 同上 | [P] §4.2; `deeper_analysis` の `pearson_delta` |
| MSE_Top20 | 条件平均プロファイル間の MSE（delta ではなく生の値） | top 20 DE | 同上 | [P] §4.2 式 (27), (29); [G002] `compute_metrics` の `mse_de`（L63–103） |
| MSE_all | 同上 | 全遺伝子 | 同上 | [P] 式 (26), (28); `compute_metrics` の `mse` |
| Pearson（生発現, all / top20） | 定義はあるが "we don't make heavy use of this metric" | — | — | [P] §4.2 |

- 予測は、test の各細胞にランダムな control 細胞を対応づけ、その control から予測した値の条件平均である（[P] §4.2; GEARS 0.0.2 の dataloader）。
- サブグループの値（Table 5 / 17）は、`pert_data.subgroup['test_subgroup']` の各リストについて条件ごとの値を平均したもの（[code] `utils/evaluation.py` L36–60）。コードが出力するサブグループ指標は `pearson_delta`, `pearson_delta_de`, `pearson_delta_top20_de_non_dropout`, `pearson_top20_de_non_dropout` で、**MSE のサブグループ値は出力されない**。
- test 全体の Pearson ΔTop20（Table 3 / 16）を計算するコードは、[code] の `compute_test_metrics` には見当たらない（`compute_metrics` は delta でない pearson / pearson_de / mse / mse_de を返す）。全体値をどう集計したかは未確認。
- **整合性チェック（我々の計算）**: Table 5 / 17 のサブグループ値を条件数（single 37 ラベル, seen0 9, seen1 52, seen2 18）で重み付け平均すると、scGPT は 0.664（Table 3 の報告値 0.665）とほぼ一致する。しかし他の手法は一致しない: GEARS 0.669（報告値 0.710）、scGenePT_GO-all 0.684（0.698）、NCBI+UniProt 0.682（0.696）、random 0.565（0.604）、non-ctrl-mean 0.577（0.608）。重みを single 27 遺伝子にした場合も、組合せのみにした場合も、全手法では整合しない。原因（集計単位、別の実行、別の split）は未確認。
- DE 遺伝子は test 条件を含む全データから GEARS が事前に計算したものである（評価対象遺伝子の選択のみに使われる。experiment_plan §5.0 に従い、加法モデルにも同じ処理を適用する）。

## 11. Replicates, seeds, statistical tests
- 5 回の学習 seed（同一 split, seed 1）。"Metrics are reported over 5 different model runs, each ran with a different random seed. Error bars correspond to 95% intervals"（[P] §5 冒頭）。表中の "±" が 95% 区間の半幅か SD かは明記されておらず、未確認。
- GEARS / random perturbation / non-ctrl-mean の反復数は未記載（多くが "± 0.00"）。
- 統計検定: なし。優劣は平均値の大小と、太字（最良）・*（2 位）で示されている（[P] §5 冒頭）。
- split は 1 つのみ（seed 1）。split 間の変動は評価されていない。

## 12. Ablations
- 内容:
  - 言語埋め込みのみ（genePT_X）と scGenePT の比較（Table 12–15, 27–30）。
  - scGPT(−counts), scGPT(−tokens)（Table 19, 20）。
  - GO 注釈の avg と concat の比較（Table 23–26）。
  - 埋め込み LLM の比較（Table 32–39）。
  - 知識源の組合せ NCBI+UniProt+GO-X（Adamson のみ。Table 8–11）。
- 非加法効果を学習する構成要素を除いた比較の有無: **なし**。非加法性専用の構成要素が無いため、該当しない。言語埋め込みの有無（scGPT と scGenePT の比較）が主要なアブレーションである。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和 / no-perturbation / mean baseline 等）との比較はあるか: **単独効果の和との比較は無い。** mean 系の参照として **non-ctrl-mean**（train の全摂動応答の平均）と **random perturbation** が含まれる（[P] §4.3, Table 16–18）。no-change（control 平均）は無い。
- ある場合の結果（参考。mean 系 baseline の結果）:
  - Norman 全体: non-ctrl-mean の Pearson Δall は 0.571 で、scGPT の 0.534 と scGenePT 各変種（0.543–0.557）より高く、GEARS の 0.573 とほぼ同じである（Table 16）。
  - Table 17 seen 0/2: non-ctrl-mean 0.741 と random 0.771 は、scGPT（0.579）と全 scGenePT 変種（最大 0.662）を上回る。GEARS は 0.785。
  - Table 17 seen 2/2: non-ctrl-mean 0.640, random 0.619 に対し、scGenePT は 0.860–0.874。
  - 著者自身も §8 で "often times the results that obtained the highest metrics on the entire set of genes were random perturbation or non-ctrl-mean" と記している。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- 主張の対象は「scGenePT > scGPT」（言語の上乗せ価値）である。根拠は Table 3, 5（Norman）と Table 4（Adamson）の 5 学習 seed の平均値の大小で、検定はない。
- Table 5 / 17（Pearson ΔTop20, 報告値）:

| Model | single | seen 0/2 | seen 1/2 | seen 2/2 |
|---|---|---|---|---|
| scGPT | 0.509 ± 0.03 | 0.579 ± 0.08 | 0.727 ± 0.04 | 0.844 ± 0.03 |
| scGenePT_NCBI | 0.517 ± 0.04 | 0.649 ± 0.03 | 0.717 ± 0.06 | 0.857 ± 0.04 |
| scGenePT_NCBI+UniProt | 0.507 ± 0.03 | 0.660 ± 0.03 | 0.745 ± 0.03 | 0.872 ± 0.03 |
| scGenePT_GO-F | 0.521 ± 0.05 | 0.633 ± 0.07 | 0.731 ± 0.01 | 0.857 ± 0.03 |
| scGenePT_GO-C | 0.529 ± 0.03 | 0.615 ± 0.1 | 0.746 ± 0.02 | 0.860 ± 0.03 |
| scGenePT_GO-P | 0.507 ± 0.03 | 0.629 ± 0.05 | 0.736 ± 0.02 | 0.857 ± 0.01 |
| scGenePT_GO-all | 0.510 ± 0.04 | 0.662 ± 0.04 | 0.745 ± 0.00 | 0.874 ± 0.03 |
| GEARS（Table 17） | 0.448 ± 0.01 | 0.785 ± 0.00 | 0.737 ± 0.01 | 0.869 ± 0.00 |
| random perturbation（Table 17） | 0.397 ± 0.04 | 0.771 ± 0.06 | 0.630 ± 0.01 | 0.619 ± 0.00 |
| non-ctrl-mean（Table 17） | 0.397 ± 0.00 | 0.741 ± 0.00 | 0.656 ± 0.00 | 0.640 ± 0.00 |

- Table 3 / 16（Norman test 全体, 報告値）:

| Model | Pearson ΔTop20 ↑ | Pearson Δall ↑ | MSE_Top20 ↓ | MSE_all ↓ |
|---|---|---|---|---|
| scGPT | 0.665 ± 0.01 | 0.534 ± 0.02 | 0.223 ± 0.01 | 0.00421 |
| scGenePT_NCBI | 0.685 ± 0.03 | 0.548 ± 0.03 | 0.223 ± 0.03 | 0.00415 |
| scGenePT_NCBI+UniProt | 0.696 ± 0.01 | 0.557 ± 0.02 | 0.205 ± 0.02 | 0.00403 |
| scGenePT_GO-F | 0.686 ± 0.01 | 0.554 ± 0.02 | 0.216 ± 0.02 | 0.00405 |
| scGenePT_GO-C | 0.687 ± 0.03 | 0.550 ± 0.02 | 0.219 ± 0.01 | 0.00405 |
| scGenePT_GO-P | 0.682 ± 0.02 | 0.543 ± 0.02 | 0.220 ± 0.02 | 0.00412 |
| scGenePT_GO-all | 0.698 ± 0.02 | 0.554 ± 0.02 | 0.209 ± 0.02 | 0.00400 |
| GEARS（Table 16） | 0.710 ± 0.00 | 0.573 ± 0.00 | 0.177 ± 0.00 | 0.00510 |
| random perturbation | 0.604 ± 0.03 | 0.495 ± 0.00 | 0.340 ± 0.00 | 0.00488 |
| non-ctrl-mean | 0.608 ± 0.00 | 0.571 ± 0.00 | 0.337 ± 0.00 | 0.00466 |

- 多くのセルで、scGPT と scGenePT の差は報告された "±" の幅と同程度かそれ以下である（例: seen 1/2 の scGPT 0.727 ± 0.04 と scGenePT_NCBI 0.717 ± 0.06）。"±" の定義が未確認のため、統計的な差は判断できない。
- 対 GEARS の主張（§9 "match or beat"）の根拠は単独摂動と seen 1/2・2/2 である。seen 0/2 と Norman 全体（Pearson ΔTop20, MSE_Top20）では GEARS が上回ることを原著自身が報告している（Table 16, 17）。
- 原著内の数値の不一致（記録のみ）:
  - Table 32 の scGenePT_NCBI+UniProt（GPT-3.5）0.705 ± 0.04 と Table 3 の 0.696 ± 0.01。
  - Table 14 の NCBI+UniProt MSE_Top20 0.214 と Table 3 の 0.205。
  - Table 25 は見出しが "Top20" だが、数値（scGPT 0.534）は Δall の値である。
  - Table 30 では genePT 列の scGPT 行が 0.135（MSE_Top20 の値）になっている。
  - §10 で述べた全体値とサブグループ値の不整合。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（MIT と記載）。train.py, evaluate-perturbation.py, `models/scGenePT.py`, `utils/`, tutorial notebook。**GEARS / random / non-ctrl-mean の実行コード、および表を作成したスクリプトは無い** | github.com/czi-ai/scGenePT @5847c57 | リポジトリ約 0.6 MB（html docs を除く） |
| Processed data | GEARS 0.0.2 経由の Dataverse（6154020 / 6154417）。CZI の S3 ミラー h5ad.gz もある | dataverse.harvard.edu/api/access/datafile/6154020; `s3://czi-scgenept-public/training_data/` | norman 165.4 MB, adamson 134.1 MB（gz） |
| Pretrained weights | scGPT whole-human（S3 ミラー `models/pretrained/scgpt/best_model.pt`）。fine-tune 済みモデルは **学習 seed 42 のみ**公開: scgpt（norman, adamson; 各 205.4 MB）、scgenept_go_all / go_c / go_f / go_p / ncbi+uniprot（norman, adamson; 各 954.4 MB）、scgenept_ncbi（**adamson のみ**。norman は S3 に無い）。他の 4 seed（23, 89, 30, 12）の重みは無い | [S3]; README の Model Zoo 表 | バケット全体 30 オブジェクト・14.40 GB |
| Gene embeddings | 公開（S3）: NCBI 460.8 MB, NCBI+UniProt 415.7 MB, GO-C 513.4 MB, GO-F 419.9 MB, GO-P 502.4 MB, GO-all 613.4 MB（concat 版のみ。avg 版は S3 に見当たらない） | [S3] | 計 約 2.9 GB |
| Split files | GEARS 0.0.2 が seed 1 で決定的に生成する（split pkl 自体は未公開）。**test / val のサブグループリストは [pkl] として公開**されている（train の条件リストは含まれない） | [code] `tutorials/norman_pert_data_subgroups.pkl`, `adamson_pert_data_subgroups.pkl` | 3.0 KB / 0.5 KB |
| Reported raw numbers (source data) | 論文の表の数値のみ。seed ごとの値や条件ごとの値は無い | — | — |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中**（scGPT・scGenePT の数値の再現は高めだが、比較手法の再現と原著の集計方法に不確実性がある）。
- 主な障害:
  1. GEARS・random perturbation・non-ctrl-mean のコードと設定（GEARS のバージョン、epochs、seed 数）が未公開であり、RBA が独自に実装する必要がある（experiment_plan §6.3 の「独自再実装」に分類）。
  2. test 全体の値（Table 3 / 16）の集計方法が不明で、サブグループ値と整合しない（§10）。
  3. 公開されている重みは seed 42 の 1 本のみ。5 seed の再現には再学習が必要（Norman の scGenePT_NCBI は seed 42 も無い）。
  4. train.py の test 評価が best ではなく最終 epoch のモデルで行われる（§9）。どちらの評価経路が論文値を生んだかで、結果が変わりうる。
  5. Table 2 の test 組合せ数（69）と公開サブグループ（79）の不一致。
  6. 依存環境が古い: cell-gears 0.0.2 は必須（後の版では dataloader の形状が変わり失敗する。issue #2）。scgpt 0.2.1 + flash_attn 1.0.4 + torch 2.1.2 も必要（現行 scgpt では tutorial が壊れる。issue #3）。
- 必要計算資源の見積り:
  - GPU: 原著は H100（[P] §3; issue #1 の著者回答 "we've trained the models on H100"）。VRAM と学習時間は未記載で、未確認。
  - モデル規模は scGPT と同じ（12 層, d=512, seq 1536, batch 64）に、言語埋め込み行列（60,697 語彙 × 1,536 次元〔ada-002 の次元。我々の推定〕）が加わる。重みファイルは 954 MB（scGPT 205 MB）。L40S 48GB で学習可能と見込むが未検証。
  - flash-attn 1.0.4 が L40S（Ada, sm_89）でビルド・動作するかは未確認。README には flash-attn 無しでも学習可能とある。
  - 計算量: Norman で 7 モデル × 5 seed = 35 回の fine-tune（主対象の Table 3 / 5 のみ）。genePT アブレーションまで含めると更に増える。1 run の時間は未確認。
  - ストレージ: 必要分（norman データ、scGPT 事前学習、使用する埋め込み）で数 GB。S3 全体は 14.4 GB。
- 環境（原著指定）: Python 3.10、torch 2.1.2、torch_geometric 2.5.3、torchtext 0.16.2、cell-gears 0.0.2、scgpt 0.2.1、flash_attn 1.0.4、scanpy 1.10.3、anndata 0.10.9、numpy 1.26.4（[code] requirements.txt, requirements_conda.txt, README Step 3）。CUDA のバージョンは未記載。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single:
  - **Table 5 / 17 の seen 2/2（18 条件）のみ適用可能**。train のみ: **14/18（78%）**（ETS2・UBASH3A を含む 4 件は単独摂動が val にあるため適用不能）。train+val: 18/18（100%）。[pkl] の test / val リストからの我々の判定であり、「残り 14 件の構成遺伝子の単独摂動が実際に train に存在する」ことは、Phase 2 で cell-gears 0.0.2 で split を再生成して確認する。
  - seen 0/2（9）, seen 1/2（52）, single（37 ラベル）: 適用不能（0 件）。
  - Table 3 / 16（test 全体 116 条件）: 適用可能は 14/116（train）または 18/116（train+val）。全体値と同じ集計単位では比較できないため、適用可能条件で原著手法を再集計して併記する（CLAUDE.md §2）。
- Additive-Regression:
  - seen 2/2 は Additive-Single と同じ 14/18（train）と見込む。ETS2 と UBASH3A は train の組合せにも現れないと考えられるため（§7）、組合せから主効果を識別できる追加の条件は無い見込み。ただしデザイン行列のランクは Phase 2 で確認する（`gears_split_check.md` §3.3 と同様）。
  - seen 0/2, 1/2: 推定不能な遺伝子を含むため適用不能。
- 想定される適用不能条件・注意:
  - (1) 原著がサブグループ別に報告しているのは Pearson ΔTop20 のみである。主解析（原著尺度）は Pearson ΔTop20 の seen 2/2 となる。MSE_Top20 などは原著指標だがサブグループ値が報告されていないため、原著手法をサブグループ別に再集計する必要がある。
  - (2) 原著には non-ctrl-mean（≒ Train Mean）が既にあり、seen 0/2 で scGenePT を上回っている（0.741 対 0.662）。RBA の参照モデルと原著の baseline の定義の違い（細胞平均か条件平均か）を Phase 2 で確認する。
  - (3) 適用可能条件 14–18 件と小さいため、不確かさ（experiment_plan §7）を必ず併記する。
  - (4) 評価用 DE 遺伝子は test を含む全データで GEARS が計算したもの。加法モデルにも同一の評価処理を適用する（予測には使わない）。
  - (5) 学習 seed 5 回は同一 split 上の反復である。加法モデルは決定的なので seed 間の変動は 0 になる。原著手法の seed 間変動と区別して報告する。

## 18. Unconfirmed items（未確認事項）
1. 査読付き出版版の有無（2026-12-10 時点で見つからず。網羅的な確認ではない）。
2. Table 3 / 16（test 全体）の集計方法と、サブグループ値との不整合の原因。
3. 表中の "±" の定義（95% 区間の半幅か SD か）。
4. GEARS 比較の条件（GEARS のバージョン、ハイパラ、seed 数、同じ split か）。random perturbation と non-ctrl-mean の実装の詳細（細胞平均か条件平均か、反復数）。
5. 論文の数値が `train.py`（最終 epoch モデルで評価）と `evaluate-perturbation.py`（best model で評価）のどちらで得られたか。
6. Table 2 の Norman two-gene test「69」の真偽（公開資料では 79）。
7. train split の条件リスト（[pkl] は test / val のみ）。seen 2/2 の 14 件の構成単独が train にあること。
8. "log-normalized" の具体的な処理（GEARS 処理版に依存）。
9. 摂動 fine-tune の VRAM・所要時間。flash-attn 1.0.4 の Ada GPU での動作。
10. 埋め込み整合方法（A.2）の選択に使ったデータ（val か test か）。
11. scGPT 原著（04）が scGenePT と完全に同一の split を使ったか（ともに cell-gears 0.0.x・seed 1 だが、04 では件数が未確認）。
12. Norman scGenePT_NCBI の seed 42 重みが S3 に無い理由。

## 19. Notes / candidate related papers / future research candidates
- 04 scGPT との関係: scGenePT は scGPT の摂動 fine-tune コードを流用し、同じ GEARS 0.0.2 の split（seed 1）を使っている。ただし scGPT のハイパラ（dropout, epochs, モデル選択の基準）は変更されている（§8）。RBA では、04 の「scGPT 原著の scGPT」と C06 の「scGenePT 論文内の scGPT」を別の比較対象として扱う必要がある。一方、split が同一であることが確認できれば、加法モデルの予測（seen 2/2）は 04 と共有できる可能性がある（評価処理は論文ごとに原著に合わせる）。
- 分割に関する発見（`gears_split_check.md` への追加証拠）: cell-gears 0.0.2・GO フィルタなし・seed 1 の test は 9 / 52 / 18 / 37 で、03 AttentionPert の Split 1 と一致した。
- 原著は自ら mean 系 baseline（non-ctrl-mean, random）を含めており、seen 0/2 や全遺伝子の指標でそれらが強いことを認めている。RBA の観点では、この baseline 選択が適切だったか（RQ5）を評価する際の材料になる。
- 将来の研究候補（記録のみ）: 言語埋め込みの寄与を、加法モデル上の主効果 β_g の予測（テキストから β_g を回帰する）と比較する。
- 関連して後で確認する候補: GenePT（Chen & Zou）、Märtens et al.（ICLR 2024 MLGenX, LLM 埋め込み + GP）、arXiv 2507.10039 "Towards Applying Large Language Models to Complement Single-Cell Foundation Models"（Web 検索で見つかったが、scGenePT を評価しているかは未確認）。

## 20. Sources consulted
- bioRxiv preprint v1 PDF（45 頁）: https://www.biorxiv.org/content/biorxiv/early/2024/10/28/2024.10.23.619972.full.pdf （Abstract, §2–§9, Table 1–39, A.1–A.8）
- bioRxiv API: https://api.biorxiv.org/details/biorxiv/10.1101/2024.10.23.619972
- Crossref API（10.1101/2024.10.23.619972）、Europe PMC REST（query=scGenePT）、Semantic Scholar Graph API（DOI 指定）
- Web 検索（出版版・ワークショップ版の有無）: sciety.org/articles/activity/10.1101/2024.10.23.619972 ほか。出版版は見つからなかった
- GitHub czi-ai/scGenePT @5847c57（`git clone --depth 1`, LFS なし）: README.md, LICENSE, requirements.txt, requirements_conda.txt, train.py（L43–60, L107–111, L164–264）, evaluate-perturbation.py（L123–165）, utils/evaluation.py（L11–112）, utils/data_loading.py（L25–, L107–, L209–）, utils/scgpt_config.py, models/scGenePT.py（L693–696, L779–881）, tutorials/scgenept_tutorial.ipynb（セル出力）, tutorials/norman_pert_data_subgroups.pkl（pickletools で逆アセンブル。unpickle していない）
- GitHub API: repo メタデータ、コミット履歴、issues #1–#5（#1 GPU, #2 GEARS 版, #3 scgpt 版固定）
- S3 オブジェクト一覧: https://czi-scgenept-public.s3.amazonaws.com/?list-type=2 （メタデータのみ）
- PyPI cell-gears 0.0.2 sdist: gears/pertdata.py（L28–34 データ URL, L101–147 prepare_split）, gears/inference.py（L63– compute_metrics, L372– deeper_analysis）
- RBA 内部資料: docs/literature/candidates/C03_screening_others.md（scGenePT 行・§2.5）, docs/literature/04_scGPT.md, docs/gears_split_check.md, docs/experiment_plan.md v0.2
