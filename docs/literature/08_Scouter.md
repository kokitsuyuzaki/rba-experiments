# 08 Scouter — Literature Audit (Phase 0)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。

略号: **[Main]** = Nat Comput Sci 本文 (PMC12855003 の全文 HTML)、**[SI]** = Supplementary Information PDF (43588_2025_912_MOESM1_ESM.pdf, 49 pp.)、**[SD]** = Source Data Fig.1/Fig.2 (MOESM3/MOESM4 zip)、**[pkg]** = `PancakeZoy/scouter` (commit fe2a73b, 2026-09-16)、**[misc]** = `PancakeZoy/scouter_misc` (commit 6f2c83e, 2025-10-01)。コードは `git clone --depth 1` で読んだのみで、実行していない。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Scouter predicts transcriptional responses to genetic perturbations with large language model embeddings | [Main] タイトル |
| Authors | Ouyang Zhu, Jun Li（責任著者）。Dept. of Applied and Computational Mathematics and Statistics, University of Notre Dame | [Main] 著者欄 |
| Year / Venue | Nature Computational Science 6(1):21–28。Brief Communication。Received 2024-10-09 / Accepted 2025-10-24 / Published 2025-12-05（issue 2026） | [Main] 冒頭; [SI] 表紙 "Brief Communication" |
| DOI | 10.1038/s43588-025-00912-8 | [Main] |
| Preprint (if any) | bioRxiv 10.1101/2024.12.06.627290 ("Scouter: Predicting Transcriptional Responses to Genetic Perturbations with LLM embeddings")。プレプリント本文と出版版の差分は未確認（読んでいない） | Web 検索結果; Zenodo 17239634 の related_identifiers (isSupplementTo) |
| Official code | パッケージ: https://github.com/PancakeZoy/scouter (PyPI `scouter-learn`, v0.1.10)。再現用: https://github.com/PancakeZoy/scouter_misc。Zenodo: 10.5281/zenodo.17239634（`scouter_deposit.zip`, 4,152,571,027 bytes）。注: 本文 Code availability は Zenodo の URL を誤って GenePT の GitHub URL と記載しているが、ref. 24 は zenodo.17239634 | [Main] Code availability, ref. 24; [pkg] README; Zenodo API |
| Code license / last commit | [pkg] MIT (2024 Ouyang Zhu), 最終 commit fe2a73b 2026-09-16。[misc] LICENSE あり（種類は未確認）, 最終 commit 6f2c83e 2025-10-01。Zenodo deposit は CC-BY-4.0 | [pkg] LICENSE; `git log -1`; Zenodo API |

## 2. Method overview（提案手法の概要, 3–6行）
- 対照細胞 1 個の発現ベクトルを compressor MLP（2048→512→bottleneck 64）で圧縮し、摂動遺伝子の固定（学習しない）LLM 埋め込み（GenePT, OpenAI text-embedding-ada-002, 長さ 1,536）と連結し、generator MLP（hidden 2048）で摂動後細胞の発現を出力する。([Main] Methods "Network architecture", "Detailed architecture"; [pkg] `scouter/_model.py` L177–206)
- **2 遺伝子摂動は 2 遺伝子の埋め込みを単純に和として入力**（`self.embd[pert_idx].sum(axis=1)`; 'ctrl' はゼロ埋め込み）。([Main] Results 2 遺伝子段落; [pkg] `_model.py` L202; [misc] `run_scouter_norman.py` L102–103)
- 損失は GEARS の autofocus + direction-aware loss（非ゼロ遺伝子に限定して条件ごとに平均）。([Main] "Loss function"; [pkg] `_utils.py` `gears_loss` L11–33)
- 学習ペア: 摂動細胞と無作為な対照細胞。予測時は K=300 個の対照細胞から予測し平均を点推定とする。([Main] Methods; [pkg] `Scouter.py` `pred` L235–276, `evaluate` L353)

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの。可能なら原文を短く引用）
- Abstract: "Scouter accurately predicts transcriptional responses to both single- and two-gene perturbations, reducing errors from state-of-the-art Gene Ontology-term-based methods (GEARS and biolord) by half or more."
- 2 遺伝子 (Norman): "Scouter substantially outperforms biolord and GEARS, with MSE and 1 − PCC values that are less than a half (34.7% and 38.2%) of those of biolord and less than a quarter (21.2% and 22.6%) of those of GEARS. Scouter's performance is even more pronounced in two-gene perturbation cases compared to single-gene cases." ([Main] Results, Fig. 2e,f)
  - 34.7% 等は seen0/seen1/seen2 の各サブグループで (中央値の比) を計算し、3 群で単純平均した値（[misc] `code/plot_main/Fig2_fg.ipynb` cell 1–2 の `pert_biolord.mean()` 計算; 下記 §14 の再計算と整合）。
- 非加法性: "the response to a two-gene perturbation can often be markedly different from the sum of the responses of their individual perturbations ... We have also shown that Scouter outperforms GEARS in this regard." ([Main] Results; [SI] Sec. 3)
- 基盤モデル比較: "Across both the Adamson and Norman datasets, Scouter consistently outperforms these foundation models by large margins in both single-gene and two-gene perturbation scenarios." ([Main] Discussion; [SI] Sec. 6)

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| Main Fig. 2e,f（凡例の表記。SD ファイル名では Fig2f/Fig2g） | 2 遺伝子摂動の seen0/seen1/seen2 別性能（中央値 + 50% bootstrap CI） | Norman (GEARS 前処理版) | normalized MSE, 1 − PCC（top-20 DEG） | biolord, GEARS |
| Main Fig. 2g,h（SD: Fig2h/Fig2i） | 2 遺伝子摂動の例（ETS2+IKZF3 ほか、GO 非収載例） | Norman | 定性（top-20 DEG の予測値） | biolord, GEARS |
| Main Fig. 2l,m（凡例表記; SI 本文では 2m,n、SD: Fig2m_n.csv） | Norman を single/seen0/seen1/seen2 で層別した基盤モデル比較 | Norman | normalized MSE, 1 − PCC | scGPT, scELMo, GEARS（SD には biolord 行も含まれる） |
| Main Fig. 2n（SI 本文では 2o、SD: Fig2o.csv） | 生 MSE（非正規化）での比較 | Norman | raw MSE | scFoundation（論文値を転記）, GEARS |
| SI Fig. 6, 7, 8, 9; SI Table 2, 3 | GI（遺伝的相互作用）スコアの回帰・分類・Precision@10。72 組合せを 6 分割 (12 組ずつ) | Norman (72 curated combos) | GI スコアの MSE/MAE, one-vs-all AUC, Precision@10 | GEARS のみ（biolord は加法的なので除外と明記） |

注（パネル文字の不一致）: PMC 掲載の Fig. 2 凡例は a–n だが、SI 本文は "Figure 2j/2k/2l/2m/2n/2o" を参照し、Source Data は Fig2b–Fig2o。出版版 Figure 画像とどちらが一致するかは未確認（画像を確認していない）。本ドキュメントでは凡例表記を主とし、SD ファイル名を併記した。

多重遺伝子摂動は定量評価されている（Norman のみ）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman (GEARS 前処理版) | GEARS `PertData.load('norman')`（Harvard Dataverse datafile 6154020 = `norman.zip`）; 原データ GEO GSE133344 | CRISPRa（Norman 2019）※論文中に方式の明記はなく、原典からの既知事項。本論文内では未記載 | K562 | 105 | 131 | 91,205 | `norman.zip` のサイズは未確認（Dataverse→S3 リダイレクトが 403）。参考: Dataverse DVN/Q2ZV3E の `norman2019_gears.zip` は 367,282,582 bytes だが同一ファイルかは未確認 | [SD] Source_Data_Fig1d.csv; [Main] Data availability; [misc] `data/Data_GEARS/generating_data.py` |
| Norman (biolord 用前処理版) | figshare 39756733 (`norman2019_single_biolord.h5ad`), 39756463 (`norman2019_biolord.h5ad`) | 同上 | K562 | — | — | — | 未確認 | [misc] `data/Data_biolord/Gen_biolord_Data.ipynb` cell 6 |
| Dixit | GEARS; GSE90063 | CRISPR KO | K562 | 20 | 0 | 44,375 | 未確認 | [SD] Fig1d; [Main] |
| Adamson | GEARS; GSE90546 | CRISPRi | K562 | 87 | 0 | 68,603 | 未確認 | 同上 |
| Replogle K562 (essential) | GEARS; GSE146194（論文記載のまま） | CRISPRi | K562 | 1,092 | 0 | 192,648 | 未確認 | 同上 |
| Replogle RPE1 (essential) | GEARS; GSE146194（論文記載のまま） | CRISPRi | RPE1 | 1,543 | 0 | 175,398 | 未確認 | 同上 |
| 遺伝子埋め込み | GenePT V1: Zenodo 10030426 `data_embedding.zip` (221,991,269 bytes; 中の `GPT_3_5_gene_embeddings.pickle`)。GenePT V2: Zenodo 10833191 `GenePT_emebdding_v2.zip` (574,395,233 bytes; 中の `GenePT_gene_embedding_ada_text.pickle`)。scELMo: https://sites.google.com/yale.edu/scelmolib の "Gene-GPT 3.5"（サイズ未確認） | — | — | — | — | — | 上記 | [misc] `data/Data_GeneEmbd/README.md`; Zenodo API |

- 各データの遺伝子数は "about 5,000 genes"（[Main] Fig. 1d 凡例）。正確な数は未確認。
- GEO accession の Replogle (GSE146194) は論文記載のまま転記。正誤は本監査では未確認。

## 6. Preprocessing
- 遺伝子フィルタリング: Scouter 側では追加フィルタなし。GEARS が配布する `perturb_processed.h5ad` をそのまま使用（"All datasets were obtained through the GEARS package, which provides preprocessed and thoroughly annotated data"）。([Main] Data availability; [misc] `run_scouter_norman.py` L91–97)
- 正規化・変換: GEARS 前処理に依存（log-normalized 発現と SI Fig. 13 の記述 "log-normalized expression" がある）。詳細は GEARS 原著参照で本論文内には記述なし → 詳細は未確認。
- HVG数 / 遺伝子数: "about 5,000 genes"（[Main] Fig. 1d）。正確な数は未確認。
- その他:
  - 条件名を `A+B` と `B+A` で同一視するため遺伝子名をソート（`condition_sort`）。([misc] `run_scouter_norman.py` L17–18, L96)
  - 埋め込みに存在しない摂動遺伝子を含む条件は削除（`ScouterData.setup_ad` L108–115）。Norman 用に 5 遺伝子の別名を手動リネーム（MAP3K21→KIAA1804 等）。([pkg] `ScouterData.py`; [misc] `run_scouter_norman.py` L105–110)
  - DEG: `scanpy.tl.rank_genes_groups`（method 未指定=scanpy 既定。reference='ctrl', rankby_abs=True）を**全データ（train+val+test）**で計算し、"non-dropout" 遺伝子から上位 20 を選び、さらに摂動対象遺伝子自身を除外（結果として 20 未満になり得る）。([pkg] `ScouterData.py` `gene_ranks` L168–197, `get_dropout_non_zero_genes` L199–250; [pkg] `Scouter.py` `evaluate` L350–351; [misc] `code/Scouter/get_degs.py` L76–86)
  - 比較手法の評価にも同一の DEG セット（`results/degs_all.pkl`）を適用し、除外遺伝子リスト（GARS, WDR61 ほか 9 個）を含む条件を除外。([misc] `code/plot_main/Combine_Results.ipynb` cell 0)

## 7. Data split
- 方式（論文の記述）: "Following the approach used in GEARS and biolord, we generated five different train–validation–test splits for the Adamson, Norman, Replogle K562 and Replogle RPE1 datasets, with 20% of the data set aside for testing and the remaining 80% split into 90% for training and 10% for validation." Dixit は 80:10:10 で 10 分割。([Main] Methods "Data splits")
- 方式（コードの実際, Norman）: **GEARS の simulation split ではなく独自関数 `subgroup()`** を使用。([misc] `code/Scouter/run_scouter_norman.py` L47–80, L113–121)
  1. 単独摂動を test/val/train = 20/5/75% に無作為分割（seed=split 番号 1–5）。
  2. 2 遺伝子組合せを「構成遺伝子の単独摂動が train に何個含まれるか」で seen0/seen1/seen2 に分類。
  3. 各 seen 群を test/val/train = 20/10/70% に無作為分割。
  → 論文の「80→90/10」記述とも、GEARS simulation split とも一致しない（**論文とコードの相違**）。
- 比較手法の split: GEARS は `prepare_split(split='simulation', seed=1..5)`（既定 train_gene_set_size）を使用 ([misc] `code/GEARS/run_gears_norman.py` L14–17)。biolord は figshare 配布 h5ad の `split{seed}`/`subgroup{seed}` 列を使用 ([misc] `code/biolord/run_biolord_norman.py` L144–148, L178–180)。
- **手法間で test 集合が異なる（本監査で確認）**: [misc] `results/norman.csv`（図の元データ）を集計すると、GEARS と biolord の test 条件は各 split で完全一致する一方、Scouter と GEARS の重なりは極めて小さい（例: split1 で single 9/21, seen0 1/2, seen1 4/12, seen2 1/12; split2–5 の seen0 は 0）。test 件数（5 split 合計, 行数）: Scouter = single 105 / seen0 6 / seen1 48 / seen2 71; GEARS・biolord = single 185 / seen0 32 / seen1 254 / seen2 90。つまり Fig. 2e,f の比較は**同一 test 組合せ上の比較ではない**。（集計スクリプトは scratchpad の独自スクリプト、入力は [misc] `results/norman.csv`。[SD] Fig2m_n.csv の件数とも一致）
- 注: GEARS・biolord の single 行は 5 split で 185 行だがユニーク条件は各 split 26 個（条件名正規化後）。行の重複原因（`A+ctrl`/`ctrl+A` の両表記等）は未確認。
- train/val/test の構成: 上記。対照細胞は train/val/test すべてに含まれる（`split_TrainVal` で 'ctrl' を各集合に追加, [pkg] `_utils.py` L36–55）。評価時の対照平均は train 側対照細胞 (`self.ctrl_adata` = train の ctrl, [pkg] `Scouter.py` L74)。
- 単独摂動がtrainに含まれるか（Additive-Single適用可能性に直結）:
  - Scouter split: seen2 test 組合せは両構成遺伝子の単独摂動が train に存在（定義上）。seen1 は片方のみ、seen0 はどちらも train に存在しない。
  - 副次的事実（コードロジックからの帰結）: train に入る seen0/seen1 組合せは、単独摂動が val/test にある遺伝子を含み得る。したがって「unseen single」の test 遺伝子が train の組合せ内に登場し得る。実際に何件あるかは未確認（データ未取得のため未集計）。
- seed / 反復: split seed 1–5（Norman）、モデル seed は固定 24 (`set_seeds(24)`)。([misc] `run_scouter_norman.py` L88–90)

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS | 公式再現スクリプト準拠。`hidden_size=64`, `epochs=15`, batch 32, simulation split seed 1–5 | [Main] Benchmarks (ref. 20 = gears_misc `fig2_train.py`); [misc] `code/GEARS/run_gears_norman.py` |
| biolord | biolord_reproducibility 準拠。n_latent=32, max_epochs=200, early_stopping_patience=200 等 (`varying_arg`)。**2 遺伝子予測は単独効果の加算**: 両遺伝子が train なら観測単独平均の和 − ctrl（= 実質 Additive-Single）、未観測遺伝子は biolord 予測単独で代替して加算 | [misc] `code/biolord/run_biolord_norman.py` L35–64, L203–217; [SI] Sec. 3 末尾 (式 4: "biolord manually adds the effect of each single-gene perturbation") |
| scGPT, scELMo | 公式パイプライン準拠で fine-tune、split seed 1–5、test 20% | [Main] Benchmarks; [SI] Sec. 6。[misc] `code/extra/foundation/README.md` は `scgpt/script.py` 等を参照するが、クローンした repo にスクリプト本体は存在しない（Zenodo deposit 内にあるかは未確認） |
| scFoundation | GPU メモリ不足で実行できず、**scFoundation 論文 Fig. 5b の値を転記**（raw MSE, 単一 split） | [SI] Sec. 6 |
| Control average（no-change） | normalized MSE = 1 に相当 | [SI] Sec. 10 Baseline 1 |
| Training average（train 摂動平均） | **単独摂動 4 データセットのみ**（Norman では未実施） | [SI] Sec. 10 Baseline 2, SI Fig. 2 |
| GEARS/biolord + LLM 埋め込み | GO 埋め込みを LLM 埋め込みに置換。単独 4 データセットのみ | [SI] Sec. 5; Main Fig. 2j（SD Fig2k） |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- 固定: compressor (2048, 512) → 64, generator (2048,), SELU, BatchNorm あり, LayerNorm なし, dropout 0, batch 256, Adam, ExponentialLR γ=0.9, 最大 40 epoch, early stopping patience 5 / min improvement 0.001, grad clip 1.0。([Main] "Detailed architecture", "Training configuration"; [pkg] `Scouter.py` L86–131, L160–232)
- グリッド探索: autofocus 指数 γ ∈ {0,2}, λ ∈ {0.01,0.05,0.1,0.5}, lr ∈ {0.001,0.005,0.01}。全 split の validation 平均で選択。([Main] "Selection of hyperparameters")
- 選択値: 全データ γ=0。Norman: λ=0.05, lr=0.001。([Main]; [misc] `run_scouter_norman.py` L125 と一致)
- **埋め込みの相違（論文 vs コード）**: 論文は GenePT 埋め込み（ada-002）を使用と記述するが、[misc] の Norman スクリプトは `embd_path_list['scELMo']`（scELMo の "Gene-GPT 3.5" 埋め込み）を使用（`run_scouter_norman.py` L92）。Dixit/K562 は GenePT_V1、Adamson/RPE1 は GenePT_V2 (`run_scouter_*.py` L30)。GI 解析 (`code/extra/GI/GI_scores_scouter_trueab.py` L66) と `get_degs.py` は GenePT_V1。データセットごとに埋め込みが異なる点・その選択方法は論文に記載なし。
- **学習ペアの相違**: 本文 Results は「n0·Σnk 通りの学習サンプル」と述べるが、コードの `BalancedDataset` は対照細胞インデックスを `np.resize` で摂動細胞数に合わせ、初期化時に一度だけシャッフルして固定ペアを作る（epoch ごとの再サンプリングなし）。Methods の「各 epoch で n−n0 triplets」とは整合。([pkg] `_datasets.py` L28–63)
- 予測: K=300 対照細胞、seed 24。([pkg] `Scouter.py` `pred` L235)

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| normalized MSE | MSE(x̄_true, x̄_pred)/MSE(x̄_true, x̄_ctrl)。x̄_true = 当該条件の全細胞平均、x̄_pred = 300 個の予測細胞の平均、x̄_ctrl = train 対照細胞平均（Scouter）。GEARS/biolord は Combine_Results で同式（ctrl は全対照平均） | top-20 non-dropout DEG（全データで計算、摂動遺伝子除外） | 摂動ごとに計算 → 5 split をプールし **中央値**、50% bootstrap CI（seaborn `errorbar=('ci',50)`, `estimator='median'`） | [Main] "Metrics of prediction performance"; [pkg] `Scouter.py` L353–358; [misc] `Combine_Results.ipynb` cell 0, 6; `Fig2_fg.ipynb` |
| 1 − PCC（"normalized PCC"） | 1 − Pearson(x̄_true − x̄_ctrl, x̄_pred − x̄_ctrl) | 同上 | 同上 | 同上 |
| 改善率 | 各サブグループの中央値比 (または減少率) を seen0/1/2 で単純平均 | — | — | [misc] `Fig2_fg.ipynb` cell 1–2 |
| raw MSE | 非正規化 MSE（scFoundation 準拠） | 未確認（scFoundation 準拠と記載のみ） | 平均（SI では "average MSE"） | [SI] Sec. 6 |
| GI スコア | Norman 2019/GEARS 準拠: Δ(a+b)=βaΔ(a)+βbΔ(b)+ε を Theil–Sen で推定し magnitude, model fit, equality of contribution, similarity (dcor) を計算。**Δ(a), Δ(b) は真値、Δ(a+b) のみ予測**（GEARS は予測単独を使う点が異なると明記） | 未確認（"genes_with_hi_mean.npy" を使う旨 README にあり） | MSE/MAE, AUC, Precision@10 | [SI] Sec. 3, Table 3; [misc] `code/extra/GI/README.md` |
| 補助 | Spearman（コードで計算されるが図では除外）、energy distance 比（SI Sec. 12, Adamson のみ） | — | — | [pkg] `Scouter.py` L359; [SI] Sec. 12 |

## 11. Replicates, seeds, statistical tests
- Norman: 5 split（seed 1–5）。モデル seed は固定 24 で、モデル初期化の反復は行っていない。([misc] `run_scouter_norman.py`)
- 統計検定: なし。不確実性表示は 50% bootstrap CI のみ ([Main] Fig. 2 凡例)。
- 頑健性: K（100–1000）と予測 seed（10 個）の感度解析は **Adamson のみ**。([SI] Sec. 9, SI Fig. 10–11)
- DEG 数を 20–100 に変えた感度解析は Adamson のみ。([SI] Sec. 11)

## 12. Ablations
- 内容:
  - LLM 埋め込みの劣化（NCBI 要約の先頭 K% / ランダム K% / 単語シャッフル）: 単独 4 データセット（Dixit, Adamson, K562, RPE1）のみ。Norman は含まれない。([SI] Sec. 4; Main Fig. 2i（SD Fig2j の列は Adamson, Dixit, K562, RPE1）)
  - GEARS/biolord に LLM 埋め込みを入れる置換実験: 単独 4 データセットのみ。([SI] Sec. 5)
  - 細胞種記述付き埋め込み: Adamson のみ。([SI] Sec. 7)
  - Cross-dataset: Adamson → K562/RPE1。([SI] Sec. 8)
- 非加法効果を学習する構成要素を除いた比較の有無: **なし**。2 遺伝子入力は埋め込み和で、組合せ専用の相互作用モジュールは存在しない（[pkg] `_model.py` L202）。埋め込み和を MLP に入れる構造自体が非加法的出力を許すが、それを加法版（例: 単独予測の和）と比較するアブレーションは行われていない。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和 / no-perturbation / mean baseline 等）との比較はあるか:
  - 明示的な「Additive（単独効果の和）」ベースラインとして命名された比較は**ない**。Ahlmann-Eltze et al. 2025 は参考文献 24 件に含まれない ([Main] References)。
  - **ただし実質的な加法比較が含まれる**: 比較手法 biolord の 2 遺伝子予測は単独効果の和である（[SI] Sec. 3 式 4; [misc] `run_biolord_norman.py` L203–217）。特に seen2 では両単独が train にあり、観測単独平均の和 − ctrl ＝ RBA の Additive-Single と同等の予測になっている（コード上の確認。biolord の単独平均は全セル平均 `df_singleperts_expression` を使用）。
  - no-perturbation（control mean）は normalized MSE=1 として言及。training mean ベースラインは単独 4 データセットのみ ([SI] Sec. 10)。Norman の 2 遺伝子に対する mean/control ベースラインの数値は提示されていない。
  - GI 解析では biolord を「常に完全加法で非加法相互作用を捉えられない」として除外 ([SI] Sec. 3 末尾)。
- ある場合の結果（biolord を加法的予測とみなした場合; [misc] `results/norman.csv` = SD Fig2m_n の中央値, 本監査で再集計）:

| subgroup | Scouter nMSE (n) | biolord nMSE (n) | GEARS nMSE (n) | Scouter 1−PCC | biolord 1−PCC | GEARS 1−PCC |
|---|---|---|---|---|---|---|
| seen2 | 0.054 (71) | 0.098 (90) | 0.221 (90) | 0.014 | 0.025 | 0.065 |
| seen1 | 0.069 (48) | 0.254 (254) | 0.345 (254) | 0.019 | 0.071 | 0.106 |
| seen0 | 0.083 (6) | 0.376 (32) | 0.434 (32) | 0.038 | 0.116 | 0.133 |
| single | 0.164 (105) | 0.604 (185) | 0.687 (185) | 0.072 | 0.222 | 0.199 |

  - **注意**: §7 の通り Scouter と biolord/GEARS は test 組合せが異なる（重なりは各 split 数件）。この表は原著が行った比較の再集計であり、同一組合せ上の比較ではない。seen0 の Scouter は 5 split 合計 6 組合せのみ。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- 摂動単位の normalized MSE / 1 − PCC（top-20 DEG）を 5 split でプールした**中央値**の比較（Main Fig. 2a,b,e,f）。統計検定なし、50% bootstrap CI のみ。
- 改善率はサブグループ別中央値比の単純平均。再計算: seen0 0.083/0.376=0.22, seen1 0.069/0.254=0.27, seen2 0.054/0.098=0.55 → 平均 ≈0.35（本文 "34.7%" と整合）。
- 2 遺伝子の非加法性については GI スコア解析で GEARS のみと比較（[SI] Sec. 3）。加法モデル自身の GI 予測（定義上 model fit 等が自明になる）との比較はない。
- 基盤モデルは「公式パイプライン + split seed 1–5」で再実行、scFoundation のみ論文値転記。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（パッケージ + 再現スクリプト + 図作成 notebook）。scGPT/scELMo 比較スクリプトは GitHub 版 [misc] に欠落（README のみ） | https://github.com/PancakeZoy/scouter, https://github.com/PancakeZoy/scouter_misc, Zenodo 10.5281/zenodo.17239634 | pkg 2.3 MB, misc 93 MB（clone 時）, Zenodo zip 4.15 GB |
| Processed data | GEARS 経由で取得（Scouter 独自の前処理なし）。biolord 用は figshare | GEARS `PertData.load`; figshare 39756733/39756463 | 未確認（Zenodo zip に同梱されている可能性あり、未確認） |
| Pretrained weights | 学習済みモデルの公開は確認できず（GI 解析用 `Scouter_model/` はコードが生成する前提）。埋め込みは GenePT Zenodo / scELMo サイト | Zenodo 10030426, 10833191; scELMo lib | 埋め込み zip 222 MB + 574 MB、scELMo 未確認 |
| Split files | Scouter の Norman split は `subgroup()` 関数で決定的に再生成可能（`random.seed(split)`, ただし条件リストの順序に依存）。GEARS split は GEARS が生成。GI 用 `splits_scouter/split_dict_{0..5}.pkl` は GitHub 版に見当たらず（Zenodo は未確認） | [misc] code | — |
| Reported raw numbers (source data) | 公開: 摂動単位の指標 CSV（[misc] `results/norman.csv` 等）と Source Data Fig.1/2 zip | [misc] `results/`; Nature ESM | SD Fig2 zip 747 KB |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中**
- 主な障害:
  1. 論文記述（GenePT 埋め込み、GEARS/biolord 準拠 split）とコード（Norman は scELMo 埋め込み、独自 `subgroup()` split）が相違。原著の数値はコード側設定で得られたと考えられるが、どちらを「原著ベンチマーク」とするか方針決定が必要。
  2. 手法間で test 集合が異なる。"faithful reproduction" では原著どおり別 split を再現することになる。
  3. scELMo 埋め込みの入手先が Google Sites（バージョン固定・永続性不明）。OpenAI 埋め込みの再生成は不要（配布ファイル利用）。
  4. 環境バージョンが pin されていない（下記）。結果ファイルは A40 GPU で得たと README に明記、PyTorch リリース間で完全再現は保証しないと記載 ([misc] `results/README.md`)。
  5. split 生成が `adata.obs.condition.unique()` の順序と Python `random` に依存し、anndata/pandas のバージョンで順序が変わると別 split になる可能性（未検証）。ただし [misc] `results/norman.csv` に test 条件名が残っているので照合は可能。
- 必要計算資源の見積り（GPU VRAM, 学習時間, RAM, ストレージ）と根拠: Norman で Scouter GPU 7 分 / CPU (M2) 13 分、GPU メモリ 910 MB（nvidia-smi 計測）、GEARS GPU 38 分 / 1,490 MB、biolord GPU 3 分 / 356 MB（[SD] Fig1d; [Main] "Computing resources": A40 48 GB, Xeon Gold 6326, RAM 256 GB）。5 split × 3 手法でも数時間規模と見込む。ストレージ: GEARS Norman + 埋め込み (~0.8 GB) + Zenodo (4.15 GB, 任意)。
- 環境（Python / PyTorch / CUDA / 主要ライブラリのバージョン、原著指定）: pin なし。`setup.py` の下限のみ: python>=3.10, torch>=2.0.0, anndata>=0.10.0, pandas>=2.2.0, numpy>=1.26.0, scanpy>=1.10.0, scikit-learn>=1.5.0, scipy>=1.14.0 ([pkg] `setup.py`)。CUDA 指定なし。比較手法は `pip install cell-gears biolord`（バージョン未指定, [misc] README）。Reporting Summary の software 欄は未確認（読んでいない）。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single: **seen2 test 組合せには適用可能**（両単独が train に存在、Scouter split の定義上）。seen1 は片方、seen0 は両方の単独が train にないため、厳密な Additive-Single は適用不能（seen1 は片側のみの部分加法、または他の扱いが必要）。single サブグループは対象外。なお biolord の seen2 予測は実質 Additive-Single なので、原著の数値はすでに「加法的予測 vs Scouter」の比較を（別 test 集合上で）含んでいる。
- Additive-Regression: train に単独 75% と各 seen 群の組合せ 70% が入るため、遺伝子主効果を train の単独 + 組合せから回帰推定できる。seen1/seen0 の「train 単独なし」遺伝子でも、その遺伝子を含む train 組合せがあれば主効果が推定可能（ただしその件数は未確認）。どの train 組合せにも現れない遺伝子は推定不能。
- 想定される適用不能条件:
  - seen0 の test は Scouter split で 5 split 合計 6 組合せと極少数で、評価自体の分散が大きい。
  - 評価は train 対照平均と全データ DEG を使う設計のため、加法ベースラインも同じ ctrl 定義・DEG を使う必要がある。
  - Scouter と GEARS/biolord の split が異なるため、「原著どおり」に加法ベースラインを足す場合、どの split 上で評価するか（Scouter split / GEARS split の両方）を決める必要がある。

## 18. Unconfirmed items（未確認事項）
- bioRxiv プレプリント版と出版版の差（split・埋め込み・比較手法）: 未読のため未確認。
- 出版版 Figure 2 のパネル文字（凡例 a–n vs SI/SD の b–o）の正しい対応: Figure 画像未確認。
- GEARS Norman (`norman.zip`, Dataverse 6154020) のファイルサイズ、正確な遺伝子数: 未確認（ダウンロード禁止 / S3 403）。
- Norman の摂動方式（CRISPRa）は原典の既知事項であり、本論文内での記述は確認できず。
- Zenodo deposit (4.15 GB) の中身（処理済みデータ・split・foundation スクリプトの有無）: 未確認（ダウンロードしていない）。
- scELMo "Gene-GPT 3.5" 埋め込みのサイズ・バージョン・現在の入手性: 未確認。
- 論文が "GenePT" と述べる埋め込みと、Norman コードの scELMo 埋め込みのどちらで Fig. 2e,f が作られたか: [misc] スクリプトからは scELMo と読めるが、図生成時に実行されたスクリプト版であるかは未確認。
- scGPT/scELMo 比較で用いた split の詳細（"held out 20% of perturbations"; GEARS split か否か）: SD の件数が GEARS と一致（seen2 90 等）することから GEARS split と推測されるが未確認。
- train 組合せ内に test 単独遺伝子が登場する件数: データ未取得のため未集計。
- GEARS/biolord の single 行重複（185 行 vs ユニーク 26×5）の原因: 未確認。
- [misc] LICENSE の種類、Reporting Summary のソフトウェアバージョン記載: 未確認。

## 19. Notes / candidate related papers / future research candidates
- 関連候補論文:
  - GenePert (bioRxiv 10.1101/2024.10.27.620513): GenePT 埋め込み + ℓ2 正則化線形回帰。埋め込み系の線形ベースラインとして RBA の対照に有用。
  - scLAMBDA (bioRxiv 10.1101/2024.12.04.626878): LLM 埋め込みを用いた多重遺伝子摂動予測。監査候補。
  - scELMo (Liu et al., bioRxiv 2023): Scouter の Norman スクリプトが実際に使用した埋め込みの出典。
  - arXiv 2602.13791（2026 年 2 月, LLM 系遺伝子表現を扱う研究, 検索結果で確認、内容未確認）。
- 研究アイデア:
  - Scouter split と GEARS simulation split の双方で、Scouter / Additive-Single / Additive-Regression / biolord を**同一 test 組合せ**上で比較すると、原著 Fig. 2e,f の「biolord の 1/3」主張が test 集合差にどれだけ依存するかを切り分けられる。
  - 埋め込み和入力の Scouter で、2 遺伝子予測と「Scouter 単独予測の和」(Scouter-additive) の差を見ることで、MLP が実際に非加法成分をどれだけ寄与しているかを測るアブレーション。
  - GI 解析が Δ(a), Δ(b) に真値を用いる設計なので、Additive-Single の GI スコア（model fit 等）を同じ枠組みで計算するのは容易。

## 20. Sources consulted
- 本文: https://pmc.ncbi.nlm.nih.gov/articles/PMC12855003/ （Nat Comput Sci 6:21–28, doi:10.1038/s43588-025-00912-8）
- SI PDF: https://static-content.springer.com/esm/art%3A10.1038%2Fs43588-025-00912-8/MediaObjects/43588_2025_912_MOESM1_ESM.pdf
- Source Data: 同 MediaObjects/43588_2025_912_MOESM3_ESM.zip (Fig.1), 43588_2025_912_MOESM4_ESM.zip (Fig.2)
- bioRxiv: https://www.biorxiv.org/content/10.1101/2024.12.06.627290 （検索結果で存在のみ確認）
- コード: https://github.com/PancakeZoy/scouter (commit fe2a73bdda02c9ec639bd55dabe758da2f7ff335), https://github.com/PancakeZoy/scouter_misc (commit 6f2c83e5a32505038060155ca8257fa094732e35)
  - 読んだ主なファイル: [pkg] `setup.py`, `scouter/{Scouter.py, ScouterData.py, _model.py, _utils.py, _datasets.py, _version.py}`; [misc] `README.md`, `data/Data_GEARS/generating_data.py`, `data/Data_GeneEmbd/README.md`, `data/Data_biolord/Gen_biolord_Data.ipynb`, `code/Scouter/run_scouter_norman.py`, `code/Scouter/get_degs.py`, `code/GEARS/run_gears_norman.py`, `code/biolord/run_biolord_norman.py`, `code/plot_main/Combine_Results.ipynb`, `code/plot_main/Fig2_fg.ipynb`, `code/extra/GI/README.md`, `code/extra/foundation/README.md`, `results/norman.csv`
- Zenodo API: records 17239634 (Scouter deposit), 10030426 / 10833191 (GenePT 埋め込み)
- Harvard Dataverse API: doi:10.7910/DVN/Q2ZV3E（ファイル一覧のみ）
