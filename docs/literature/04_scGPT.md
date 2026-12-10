# 04 scGPT — Literature Audit (Phase 0)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。

**重要な前提（資料アクセス状況）**
- Nature Methods 掲載版の本文（Results / Online Methods / Fig. 3 の数値）は**ペイウォールのため未読**。nature.com からは抄録・図タイトル・Data/Code availability・参考文献のみ取得できた。
- 自由に取得できた一次資料は以下の 4 つ：
  - [S] 掲載版の Supplementary Information PDF（41592_2024_2201_MOESM1_ESM.pdf; Supplementary Notes 1–12, Tables 1–9, Figs. 1–13）
  - [P2] bioRxiv preprint v2（2023-07-02, 10.1101/2023.04.30.538439v2, full PDF）
  - [Z] Zenodo の再現用コードスナップショット（doi:10.5281/zenodo.10466117, `scGPT-release-branch_reproducibility.zip`, 2024-01-07）
  - [G] GitHub main（bowang-lab/scGPT, commit cebd6fa, 2026-04-27）
- 以下で「掲載版」と書く場合は [S] と nature.com のページで確認できた事項に限る。preprint v2 の記述は掲載版と異なる可能性がある。実際、ベースライン（v2 は GEARS+CPA、掲載版 Supp Table 6 は GEARS+LR）とデータセット（v2 には Replogle がない）が異なる。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | scGPT: toward building a foundation model for single-cell multi-omics using generative AI | nature.com 記事ページ; Europe PMC (PMID 38409223) |
| Authors | Haotian Cui, Chloe Wang, Hassaan Maan, Kuan Pang, Fengning Luo, Nan Duan, Bo Wang | Europe PMC authorString |
| Year / Venue | Nature Methods 21(8):1470–1480, 2024（オンライン公開 2024-02-26） | Europe PMC; nature.com |
| DOI | 10.1038/s41592-024-02201-0 | nature.com |
| Preprint (if any) | bioRxiv 10.1101/2023.04.30.538439（v1 2023-05-01, v2 2023-07-02; 著者は 6 名で Nan Duan を含まない） | api.biorxiv.org; [P2] |
| Official code | https://github.com/bowang-lab/scGPT ; Zenodo 10.5281/zenodo.10466117（MIT License） | 掲載版 Code availability |
| Code license / last commit | MIT。GitHub main の最新コミットは cebd6fa（2026-04-27, "cuda-12.8 and FlashAttention 2.x compatibility (#351)"）。Zenodo スナップショット公開日は 2024-01-07 | [G] LICENSE, `git log`; Zenodo API |

## 2. Method overview（提案手法の概要, 3–6行）
scGPT は CELLxGENE 由来の約 3,300 万個の正常ヒト細胞で生成的に事前学習した transformer で、構成は 12 層・8 head・埋め込み 512 次元である（[P2] Online Methods 4.8）。入力は gene token、発現値、condition token の和である。
摂動予測では事前学習の重み（encoder / value_encoder / transformer_encoder）で初期化し、**perturb-GEP** 目的で fine-tune する（[P2] 4.4, 4.5）。
- 入力は「ランダムに対応づけた control 細胞の log1p 発現」と「各遺伝子が摂動されたかを示す binary condition token」。
- 出力は摂動後細胞の全入力遺伝子の発現で、MSE 損失で学習する。
- 二重摂動は、2 つの遺伝子の pert flag を 1 にして表現する（GEARS の PertData / cell graph 形式を流用。[G] `scgpt/model/generation_model.py` `TransformerGenerator.pred_perturb` L292–）。
- 二重摂動の非加法性を扱う専用モジュールは記載されていない。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの）
- 抄録（掲載版）: "scGPT can be optimized to achieve superior performance across diverse downstream applications. This includes ... perturbation response prediction ..."。
- Supp Table 6（掲載版）では、Adamson・Norman・Replogle の 3 データセット、Pearson_delta / Pearson_delta+de の両指標すべてで scGPT（fine-tuned）が GEARS と LR を上回る（後述 §14）。
- preprint v2 §2.3 には "Our results demonstrate that scGPT achieves the highest correlation on both datasets (Figure 3A)" とある（この時点の比較対象は GEARS と CPA）。
- 多重摂動に関する主張（いずれも preprint v2）:
  - (a) Norman 全 105 遺伝子の 5,565 通りの組合せを in-silico で予測し、UMAP/Leiden で "dominant gene" クラスタが現れる（Fig. 3D,E）。これは定性的な主張である。
  - (b) reverse perturbation: Norman の 20 遺伝子サブセット（210 通りの single/double）で 7 test cases を評価し、"scGPT identified 71.4% correct perturbations (5/7 test cases) within the top 5 predictions"（Fig. 3F,G）。
  - 掲載版の Fig. 3 タイトルは "Prediction results for perturbation response and reverse perturbation"（nature.com 図一覧）。掲載版の具体的な数値・比較対象は未確認（本文はペイウォール）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| 掲載版 Supp Table 6 | 摂動応答予測（test perturbations 全体の平均） | Adamson / Norman / Replogle (All, TF only) | Pearson_delta, Pearson_delta+de | GEARS, LR |
| 掲載版 Supp Table 9 | 生発現 Pearson の不適切さを示す表 | 同上 | Pearson, Pearson_de | GEARS, LR, Control（control 平均） |
| 掲載版 Fig. 3A（推定） | 摂動予測の比較 | 未確認（掲載版本文未読） | 未確認 | 未確認 |
| 掲載版 Fig. 3F,G（v2 では reverse perturbation） | 20 遺伝子サブセットでの top-K retrieval | Norman サブセット（double を含む） | Top-K hit rate（correct / relevant） | v2 では比較なし。掲載版で GEARS と比較した可能性を示す第三者コメントがある（GitHub issue #150 の 2 番目のコメント）が未確認 |
| [P2] Fig. 3A | 摂動予測の比較（preprint v2） | Adamson, Norman | corr, corr(Δ)（top 20 DE） | GEARS, CPA |
| [S] Supp Table 8 | KnockTF の bulk profile による検証（single TF のみ） | Replogle 学習モデル → KnockTF | Spearman_delta, Spearman_delta+de | GEARS |

**多重遺伝子摂動の定量評価についての判定: partial**
- Norman の test set には GEARS simulation split の combo_seen0/1/2 が含まれる（コード: `prepare_split(split="simulation", seed=1)`）。ただし掲載版 Supp Table 6 は **single と combo を区別しない test 全体の平均**しか報告していない。
- コードは subgroup 別の値（combo_seen0/1/2, unseen_single）を log 出力する（[Z] `tutorials/Fig3_AB_PerturbPred.py` L670–692）。しかし、これらを報告した表は Supplementary にない。掲載版本文での報告の有無は未確認。
- reverse perturbation は double を含むが、test は 7 件のみで retrieval 精度の評価である（[P2]）。
- 結論として、combo サブグループ別の定量比較は確認できる範囲では報告されていない。対象からは除外しない。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Adamson | GEARS 処理版 Harvard Dataverse datafile 6154417（adamson.zip, doi:10.7910/DVN/Q2ZV3E） | Perturb-seq CRISPRi | K562 | 87 | 0 | 「各摂動約 100 cells」。総数は未確認 | 140,744,228 B（zip） | 掲載版 Data availability; [P2] 4.6; Dataverse API |
| Norman | GEARS 処理版 Dataverse datafile 6154020（norman.zip） | Perturb-seq CRISPRa | K562 | 105 | 131（v2 では計 236 摂動・105 遺伝子） | 「各摂動約 300–700 cells」。総数は未確認 | 168,758,985 B（zip） | 同上; [P2] L171–174, L838–840 |
| Replogle | https://gwps.wi.mit.edu/ （処理版は figshare zip 内） | Perturb-seq CRISPRi（genome-wide / essential のどちらかは未確認） | K562（Supp Note 8 で「K562 / CRISPRi で一致」と記載） | 未確認（コード上のデータ名は `k562_1900_100`。1900 摂動・100 cells/摂動を示唆するが未確認） | 0（single のみと推定されるが未確認） | 未確認 | figshare zip に含まれる | 掲載版 Data availability; [Z] Fig3_AB_PerturbPred.py L54, L118, L138 |
| Norman 20 遺伝子サブセット（reverse） | Norman から派生（`norman_ctrl_500`） | 同上 | K562 | サブセット内 210 通り（single+double）。train 39 / val 3 / test 7、残りは未観測 | 同左 | 未確認 | figshare zip 内 | [P2] L905–910; [Z] Fig3_FG_ReversePerturb.py L123–135, L646–648 |
| 全処理済みデータ | figshare 10.6084/m9.figshare.24954519.v1 `scGPT_processed_datasets.zip`（全 Figure 分） | – | – | – | – | – | 2,057,534,871 B（約 2.06 GB） | [Z] tutorials/readme.md; figshare API |

注:
- Dataverse の現行 version（v4 相当）には 6154020 / 6154417 が載っていないが、旧 version（v2/v3）のファイルとして ID 指定でダウンロードできる（HEAD で 303 リダイレクトを確認）。
- KnockTF（72 TF → 63 TF を使用）は bulk データで、検証用途のみ（Supp Note 8）。

## 6. Preprocessing
- 遺伝子フィルタリング: GEARS（Roohani et al.）の前処理に従う（[P2] Online Methods 4.7 "scRNA-seq perturbation"）。
- 正規化・変換: 細胞ごとに total count で正規化し log 変換（[P2] 4.7）。fine-tune の入出力は log1p 値で、binning はしない（[P2] 4.5）。コードには log 変換済みかを確かめる assert がある（[G] `scgpt/utils/util.py` L495, L498）。
- HVG 数 / 遺伝子数: 5,000 HVG に、含まれていない摂動遺伝子を追加（[P2] 4.7）。Adamson は 5,060 遺伝子で、そのうち 4,399 が scGPT vocab にある（[G] `tutorials/Tutorial_Perturbation.ipynb` cell 6 の出力）。Norman / Replogle の遺伝子数は未確認。
- その他:
  - vocab にない遺伝子は `<pad>` token id に写像される（notebook cell 6 の `gene_ids`）。
  - 学習時、遺伝子数が `max_seq_len=1536` を超えるとバッチごとに 1,536 遺伝子をランダムに抽出する。このため**摂動遺伝子の flag が入力から落ちることがある**（notebook cell 9 の `torch.randperm`; [Z] Fig3_AB_PerturbPred.py L347; GitHub issue #189, #298）。推論時は全遺伝子を使う（issue #189 の著者回答）。
  - control 細胞との対応づけは GEARS 0.0.2 の `create_cell_graph_dataset(num_samples=1)` によるランダムペアリング（GEARS 0.0.2 `pertdata.py` L248, L270–298）。
  - Replogle 実行時は train/val から `ctrl` 条件を除く（[Z] L148–153）。
  - 掲載版本文の前処理記述は未確認。

## 7. Data split
- 方式: **GEARS simulation split**。`pert_data.prepare_split(split="simulation", seed=1)` で、既定値 `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`（[Z] Fig3_AB_PerturbPred.py L113, L147; GEARS 0.0.2 `pertdata.py` L101–147, `data_utils.py` L233–290）。依存は `cell-gears<0.0.3`（[G] pyproject.toml; [Z] pyproject.toml）。
- train/val/test の構成（GEARS 0.0.2 のコードを読んだ結果）:
  - 摂動遺伝子の 75% を train gene とする。
  - test = unseen_single（ood gene の single）＋ combo_seen0 ＋ combo_seen1 ＋ combo_seen2 の 25%。
  - 残りの train に同じ関数を（0.9, 0.9）で再適用し、val を切り出す（`data_utils.py` L153–161）。
  - [P2] 4.7 の記述「single は test 摂動が train に現れない。double は 0/2, 1/2, 2/2 unseen の 3 シナリオ」もこれと一致する。
  - 具体的な件数（Norman の test combo 数など）は未確認。Adamson の notebook 出力は "unseen_single:22, combo 0"。
- 単独摂動が train に含まれるか（Additive-Single の適用可能性）:
  - combo_seen2: 2 遺伝子とも train gene に属する。ただし val 切り出しで一部の train gene の single が **val に移る**ことがある（`data_utils.py` L158–161）。このため「構成 single が必ず train にある」とは言えず、split ファイルでの確認が必要（未確認）。
  - combo_seen1: 片方の遺伝子の single は test（unseen_single）にあり、train にない。
  - combo_seen0: 両方の single が train にない。
  - Norman は 105 遺伝子・105 single なので全遺伝子に single があると読めるが、データ上は未確認。
- seed / 反復:
  - split seed = 1（固定）。
  - 学習 seed は notebook が 42（[G] cell 1）、再現スクリプトが 0（[Z] L53）。
  - Supp Table 6 に SD はなく、反復回数は未確認（単回の可能性あり）。
  - Supp Fig. 13（事前学習データ量の実験）だけは "n = 5 random train-validation splits" と明記されている。
- reverse perturbation:
  - 20 遺伝子は「scGPT の train-test split に基づき train・test の観測データ割合が最大になるよう選ぶ」（[P2] L905–908）。
  - コード上は、train と test の両方に出現する遺伝子のうち、Train+Test 出現数の上位 20 を選ぶ（[Z] Fig3_FG_ReversePerturb.py L646–648）。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS | 「全モデルを同じ設定で学習」（v2）。詳細なハイパラは未確認 | [S] Supp Table 6, 8, 9; [P2] 4.7 |
| LR（Linear Regression） | 掲載版で追加。モデルの定義（入力特徴・目的変数）は**未確認**（掲載版 Methods 未読。Supplementary には "the Linear Regression (LR) model" とのみ） | [S] Supp Table 6, 9 |
| Control（mean control expression） | 生発現 Pearson の比較（Supp Table 9）にのみ使用。delta 指標では報告なし | [S] Supp Note 9, Table 9 |
| CPA | preprint v2 の比較対象。掲載版 Supp Table 6 にはない | [P2] L182–183, 4.7 |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- 共通（[Z] Fig3_AB_PerturbPred.py L52–72; notebook cell 3）:
  - lr 1e-4、Adam、StepLR gamma 0.9/epoch、batch 64、epochs 15、early_stop 10、dropout 0。
  - max_seq_len 1536、amp=True、`use_fast_transformer=True`（flash-attn）、include_zero_gene="all"。
  - 読み込む層は encoder / value_encoder / transformer_encoder（デコーダは新規初期化）。
- 事前学習モデル:
  - 摂動予測は `cellxgene_census_human-May23-08-36-2023`（whole-human 相当と推定。README の推奨は `scGPT_human`）（[Z] L55）。
  - **reverse perturbation のスクリプトは `blood_legacy/epoch1_cellxgene-Apr22-19-03-2023`（blood モデル）を読み込む**（[Z] Fig3_FG_ReversePerturb.py L85）。論文側でどのモデルを使ったかは未確認。
- モデル選択: val の **生発現 Pearson（"pearson"、delta ではない）** が最良の epoch を選ぶ（[Z] L507; notebook cell 10）。
- reverse perturbation:
  - early_stop 2。
  - 参照集合の作り方は、論文（v2）では「40 個の control 細胞から予測 → 8,400 profiles」。
  - コードは `predict(model, pert_list, pool_size=30) #40`（[Z] Fig3_FG_ReversePerturb.py L795）で、**30 と 40 の不一致**がある。
- ハイパラ探索の手順: 記載なし（未確認）。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| Pearson | 摂動条件 k ごとに、予測細胞の平均プロファイルと真値細胞の平均プロファイルの Pearson | 全遺伝子（約 5,000） | 条件平均 | [S] Supp Note 12.2; [G] util.py L452–620 |
| Pearson_delta | (x_pred − x_ctrl) と (x_truth − x_ctrl) の Pearson。x_ctrl は全 control 細胞の平均 | 全遺伝子 | 条件平均 | 同上; util.py L494, L502, L514, L535 |
| Pearson_de | top 20 DE 遺伝子で計算した Pearson | 条件ごとの top 20 DE（`adata.uns["rank_genes_groups_cov_all"]` の先頭 20。GEARS が事前に計算） | 条件平均 | 同上; util.py L544–566 |
| Pearson_delta+de | delta と top 20 DE の両方を適用（コード上の名前は `pearson_de_delta`） | top 20 DE | 条件平均 | 同上; util.py L599–606 |
| subgroup 指標 | GEARS の `deeper_analysis` / `non_dropout_analysis` による `pearson_delta`, `pearson_delta_de`, `pearson_delta_top20_de_non_dropout` など | – | combo_seen0/1/2 と unseen_single ごとの平均 | [Z] L664–692（出力はするが報告は未確認） |
| Spearman_delta(+de) | KnockTF の bulk との比較用 | 全遺伝子 / top 20 DE | – | [S] Supp Note 8, 12.2 |
| Reverse Top-K hit rate | correct: top-K に正解 X+Y が含まれる。relevant: X, Y, X+A などの 1 遺伝子重複を含めば hit | – | test case 平均（7 cases） | [S] Supp Note 12.3; [P2] |

- 補足:
  - 予測側の「平均」は、test 細胞と同数のランダム control 細胞を入力として得た予測の平均である（GEARS の loader）。
  - DE 遺伝子は全データ（test 条件を含む）で事前に計算された GEARS の `rank_genes_groups_cov_all` を使う。DE の検定法は未確認（GEARS 側の処理）。

## 11. Replicates, seeds, statistical tests
- Supp Table 6 / 8 / 9 は点推定のみで、SD・反復数・検定の記載はない（[S]）。
- Supp Fig. 13 のみ n=5（random train-validation split）で平均 ± SE を示す。
- 統計検定: 確認できる範囲ではなし。
- 掲載版 Fig. 3A のエラーバーの有無は未確認。

## 12. Ablations
- 内容:
  - 事前学習データ量のアブレーション: 30K / 300K / 3M / 33M 細胞（Supp Note 4, Supp Fig. 13C, Replogle）。
  - 結果は "the performance gain on perturbation is marginal ... Pearson_delta improvement from 0.229 to 0.242"（30k→33M）。
  - from-scratch（事前学習なし）との比較は Supplementary では確認できず、掲載版本文は未確認。
- 非加法効果を学習する構成要素を除いた比較の有無: なし。そもそも非加法性専用の構成要素は提案されていない（§2）。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和）との比較はあるか: **なし（確認できる範囲で）**。
  - 比較対象は GEARS、LR、Control（生発現 Pearson のみ）で、CPA は preprint のみ（[S] Supp Table 6, 9; [P2]）。
  - LR の具体的な定義は未確認のため、「加法的な線形モデル」に当たるかは判断できない。
  - "Additive"・"sum of single effects" に当たる記述は Supplementary・preprint v2 に見当たらない（grep で確認）。
- ある場合の結果: 該当なし。
  - 参考として、no-perturbation（control 平均）baseline は生発現の Pearson / Pearson_de で高スコア（Pearson 0.981–0.994）を示した。著者はこれを生発現 Pearson が不適切な根拠として使っている（Supp Table 9）。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- Supp Table 6 の数値（test 全体の条件平均、点推定）:

| Dataset | Model | Pearson_delta | Pearson_delta+de |
|---|---|---|---|
| Adamson | scGPT | 0.615 | 0.789 |
| Adamson | GEARS | 0.531 | 0.678 |
| Adamson | LR | 0.387 | 0.620 |
| Norman | scGPT | 0.583 | 0.742 |
| Norman | GEARS | 0.547 | 0.715 |
| Norman | LR | 0.532 | 0.697 |
| Replogle (All Perturbations) | scGPT | 0.242 | 0.464 |
| Replogle (All Perturbations) | GEARS | 0.154 | 0.277 |
| Replogle (All Perturbations) | LR | 0.141 | 0.298 |
| Replogle (TF Only) | scGPT | 0.154 | 0.340 |
| Replogle (TF Only) | GEARS | 0.091 | 0.241 |
| Replogle (TF Only) | LR | 0.096 | 0.221 |

- 優位性の判断は平均値の大小のみに基づく。分散・検定はない。
- Norman の値は single と combo を合算したもの。
- 公開 notebook の Adamson 実行出力（2024-06-03）は pearson_delta 0.642 / pearson_de_delta 0.797 で、Supp Table 6（0.615 / 0.789）と完全には一致しない（[G] notebook cell 16 の出力）。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（MIT）。Figure ごとの再現スクリプトは Zenodo の reproducibility branch（`tutorials/Fig3_AB_PerturbPred.py`, `Fig3_FG_ReversePerturb.py`）。GitHub main の `tutorials/Tutorial_Perturbation.ipynb` は簡略版 | github.com/bowang-lab/scGPT ; doi:10.5281/zenodo.10466117 | Zenodo zip 2.1 MB |
| Processed data | 公開（figshare。Figure 別フォルダ、例 `Fig3_Perturbation/Fig3_AB_PerturbPred`）。GEARS Dataverse 版の Adamson / Norman も取得可 | doi:10.6084/m9.figshare.24954519.v1 ; dataverse datafile 6154417 / 6154020 | 2.06 GB（全体）; adamson.zip 141 MB, norman.zip 169 MB |
| Pretrained weights | 公開（Google Drive フォルダ。whole-human 推奨、blood 等もあり）。論文で使った内部チェックポイント（`cellxgene_census_human-May23-08-36-2023`、`blood_legacy/epoch1_...Apr22`）と公開版の同一性は未確認 | README 表の Drive リンク | 未確認（Drive フォルダのためサイズ未取得） |
| Split files | GEARS が seed=1 で決定的に生成する（`splits/*.pkl`）。figshare zip に同梱されているかは未確認 | – | 未確認 |
| Fine-tuned 摂動モデル | 公式公開なし（issue #275 で要望あり）。第三者の HF モデル（matthewshu/scGPT-norman-ft）は非公式 | – | – |
| Reported raw numbers (source data) | Supp Table 6 / 8 / 9 の数値のみ。W&B run URL がスクリプト冒頭に記載されているが（[Z] L1–7）、公開閲覧できるかは未確認。掲載版の Source Data の有無は未確認 | – | – |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中**。
- 主な障害:
  1. 掲載版本文（Methods / Fig. 3）が未読のため、LR の定義、Replogle の処理、Fig. 3 の数値を照合できない。
  2. 事前学習チェックポイントの同一性（内部パスと公開 Drive 版の対応）。
  3. 古い依存関係（torch 1.13 + torchtext 0.14 + flash-attn<1.0.5 + cell-gears 0.0.2 + torch-geometric 2.3）の再構築。
  4. 単回実行で SD がなく、学習時の遺伝子ランダム抽出もあるため、run 間のばらつきが不明。
  5. reverse perturbation のコードと論文の不一致（pool_size 30 vs 40、blood モデル）。
- 必要計算資源の見積り:
  - GPU は必須（flash-attn・amp 前提。CPU 実行は非現実的）。
  - Supp Table 7 では integration の fine-tune で A100 上の peak 約 18 GB（default）。摂動タスクの VRAM は未確認だが、seq 1,536 × batch 64 でも同程度以上が見込まれる（推定）。
  - 時間: notebook 出力から Adamson は 849 batch/epoch × 約 0.315 s ≒ 4.5 分/epoch（GPU 種は未確認）× 最大 15 epoch ≒ 1 時間強。Norman / Replogle はより大きい（未確認）。
  - ストレージ: 数 GB（figshare 2.06 GB ＋ Dataverse ＋ checkpoint）。
- 環境（原著指定）:
  - Python: >=3.7.13,<3.11。notebook metadata は 3.7.13。
  - torch 1.13.0、torchtext 0.14.0、flash-attn ^1.0.1（README は "flash-attn<1.0.5"、CUDA 11.7 推奨: README L35, L54）。
  - cell-gears <0.0.3（= 0.0.2）、torch-geometric 2.3.0、scanpy ~1.9.1、scvi-tools ^0.16、orbax <0.1.8（[Z] pyproject.toml; [G] docs/requirements.txt）。
  - 現行 main は torch>=2.2 + flash-attn>=2.8（optional `fa2`）と CUDA 12.8 対応（commit cebd6fa）だが、論文当時の環境ではない。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single:
  - **Norman の combo_seen2 にのみ原則適用可能**。ただし、構成 single が val に回っている可能性があり、split pkl で要確認（§7）。
  - combo_seen1 / seen0 は構成 single が train にないため、定義どおりには適用できない。
  - Adamson / Replogle は single のみなので、combo 予測としては不適用。unseen single に対する加法 baseline は定義できない。
- Additive-Regression:
  - train の single と combo で遺伝子主効果を推定する。test combo の 2 遺伝子が train に出現する combo_seen2 には適用可能。
  - seen1 / seen0 / unseen_single は主効果を推定できない遺伝子を含むため不適用。
- 想定される適用不能条件:
  - (1) 原著は single+combo を合算した 1 つの数値を報告している。加法 baseline は seen2 にしか適用できないため、原著と同じ集計単位では比較できない。サブグループ別の再評価（コードは出力可能）が必要。
  - (2) reverse perturbation（7 test cases、retrieval）では、加法予測で参照データベースを作れば形式的には比較可能。ただし未観測の single に依存する組合せが多い。
  - (3) 評価用 DE 遺伝子が GEARS の事前計算（test 条件を含む全データ）に依存する。

## 18. Unconfirmed items（未確認事項）
1. 掲載版本文（Results / Online Methods）全体。特に Fig. 3A の数値・比較手法・エラーバー、LR baseline の定義、Replogle データの詳細（サブセット、摂動数、細胞数、前処理）。ペイウォールのため未読。
2. 掲載版 Fig. 3F,G（reverse perturbation）の設定・数値・比較手法（GEARS との比較の有無）。
3. Norman / Replogle の HVG 後の遺伝子数、細胞総数、split 後の各サブグループ件数（seed=1）。
4. combo_seen2 の構成 single が train にあるか val にあるか。
5. Supp Table 6 の実行回数と seed。
6. 公開 checkpoint と論文で使った内部 checkpoint の同一性。checkpoint のファイルサイズ。
7. from-scratch アブレーションの有無。
8. 摂動 fine-tune の GPU 種別と VRAM。
9. W&B run の公開アクセス可否。掲載版 Source Data の有無。
10. Reporting Summary（MOESM2）は画像 PDF のためテキスト抽出できず、内容は未確認。

## 19. Notes / candidate related papers / future research candidates
- 気づいた点（コード）:
  - (a) 学習時に 1,536 遺伝子をランダム抽出するため、摂動 flag が欠落しうる（issue #189 / #298。著者は「ノイズにはなるが学習は機能した」と回答）。
  - (b) モデル選択が生発現 Pearson で行われる。著者自身が Supp Note 9 でこの指標を不適切と論じており、評価指標（delta）と整合しない。
  - (c) reverse スクリプトに `elif g1 == 'ctrl' and g1 in test_gene_list`（L622; g0 の誤りと思われる）がある。L863 は正しく g0 を使っている。
  - (d) issue #277「予測が条件間で非常に類似する」は、mode collapse 型の挙動を示唆するユーザー報告。
- 関連候補論文（Phase 0 では未精査）:
  - Ahlmann-Eltze et al. 2025 Nat Methods（本プロジェクトの動機。scGPT を含む）。
  - Csendes et al. 2025 BMC Genomics "Benchmarking foundation cell models for post-perturbation RNA-seq prediction"（Train Mean baseline が Replogle で scGPT を上回ると報告）。
  - Wenteler et al. PertEval-scFM。
  - Systema（Nat Biotechnol 2025, s41587-025-02777-8）。
  - "Deep learning perturbation models can outperform baselines on calibrated metrics"（Nat Biotechnol 2026, s41587-026-03307-w）。
  - Diversity by Design（arXiv 2506.22641）。
  - bioRxiv 2024.09.16.613342 "Deep learning-based predictions of gene perturbation effects do not yet outperform simple linear baselines"。
- 将来研究案:
  - GEARS simulation split の subgroup 別（seen2 のみ）で原著指標と加法 baseline を比較する。
  - モデル選択基準（Pearson と Pearson_delta）の違いが結果に与える影響を調べる。

## 20. Sources consulted
- nature.com 記事ページ https://www.nature.com/articles/s41592-024-02201-0 （抄録、図タイトル、Data/Code availability、参考文献のみ取得）
- Supplementary Information: https://static-content.springer.com/esm/art%3A10.1038%2Fs41592-024-02201-0/MediaObjects/41592_2024_2201_MOESM1_ESM.pdf （Supp Notes 4, 8, 9, 10, 12; Tables 6–9; Fig. 13）
- Reporting Summary: …/41592_2024_2201_MOESM2_ESM.pdf（テキスト抽出不可）
- bioRxiv preprint v2 PDF: https://www.biorxiv.org/content/biorxiv/early/2023/07/02/2023.04.30.538439.full.pdf （§2.3, Fig. 3, Online Methods 4.4–4.8）
- Europe PMC REST（PMID 38409223 のメタデータ）; api.biorxiv.org; Semantic Scholar API
- GitHub bowang-lab/scGPT @cebd6fa: README.md, pyproject.toml, docs/requirements.txt, docs/environment.yml, tutorials/Tutorial_Perturbation.ipynb, scgpt/utils/util.py（`compute_perturbation_metrics` L452–620）, scgpt/model/generation_model.py（L292–）
- GitHub issues #87, #150, #189, #266, #275, #277, #298, #302
- Zenodo 10466117 `scGPT-release-branch_reproducibility.zip`: tutorials/readme.md, tutorials/Fig3_AB_PerturbPred.py, tutorials/Fig3_FG_ReversePerturb.py, pyproject.toml
- figshare API, article 24954519
- Harvard Dataverse doi:10.7910/DVN/Q2ZV3E（version 一覧 API）
- PyPI cell-gears 0.0.2 sdist: gears/pertdata.py（`load` L25–45, `prepare_split` L101–）, gears/data_utils.py（`DataSplitter` L132–290）
- Web 検索（Hugging Face matthewshu/scGPT-norman-ft など。参考のみで、一次情報としては使っていない）
