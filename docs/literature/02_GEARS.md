# 02 GEARS — Literature Audit (Phase 0)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
>
> 略記:
> - [Main] = Nat Biotechnol 本文（Europe PMC full-text XML, PMC11180609 から取得）
> - [SI] = Supplementary Information PDF（41587_2023_1905_MOESM1_ESM.pdf, Notes 1–23, Tables 1–6, Figs 1–20）
> - [RS] = Reporting Summary（41587_2023_1905_MOESM2_ESM.pdf）
> - [code] = github.com/snap-stanford/GEARS @ f374e43 (2025-02-01), `gears/` 以下
> - [misc] = github.com/yhr91/GEARS_misc @ f882118 (2024-10-14)（論文の Code availability で「Results can be reproduced using」と指定された再現用リポジトリ）
> - 行番号は上記コミット時点のもの。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Predicting transcriptional outcomes of novel multigene perturbations with GEARS | [Main] |
| Authors | Yusuf Roohani, Kexin Huang, Jure Leskovec (Stanford) | [Main] |
| Year / Venue | Nature Biotechnology 42(6):927–935 (online 2023-08-17; 印刷 2024)。Received 2022-07-09, Accepted 2023-07-12 | Europe PMC XML の pub-date / history |
| DOI | 10.1038/s41587-023-01905-6 | [Main] |
| Preprint (if any) | bioRxiv 10.1101/2022.07.12.499735（タイトル "GEARS: Predicting transcriptional outcomes of novel multi-gene perturbations"; v1, v2 あり。v2 の日付は未確認、本文との差分は未確認・未精査） | WebSearch 結果; [misc] README |
| Official code | https://github.com/snap-stanford/GEARS（PyPI: `cell-gears`, version 0.1.2）。図の再現: https://github.com/yhr91/GEARS_misc | [Main] Code availability; [code] README.md, setup.py, gears/version.py |
| Code license / last commit | MIT (setup.py `license='MIT'`, LICENSE ファイル) / 最終コミット f374e43 "Update requirements.txt" 2025-02-01。GEARS_misc: f882118 2024-10-14 | git log |

## 2. Method overview（提案手法の概要, 3–6行）
- 各遺伝子に学習可能な gene embedding と perturbation embedding を持たせ、gene embedding は共発現グラフ（訓練データから Pearson 相関, top-H, 閾値 δ）上の GNN、perturbation embedding は GO 由来グラフ（GO term 集合の Jaccard 類似度 top-H）上の GNN で更新する（[Main] Methods "Gene coexpression graph encoder", "Incorporating prior knowledge ... GO graph"; [code] model.py `GEARS_Model`, SGConv）。
- 多重摂動は perturbation embedding の **和 → MLP**（`pert_fuse`）で合成し、各 gene embedding に加算 → MLP → gene-specific linear decoder → cross-gene MLP → gene-specific decoder で摂動効果 ẑ を出し、ランダムに選んだ control 細胞の発現に加算して摂動後発現を予測（[Main] Methods "Modeling combinatorial perturbations across genes", "Cross-gene effects"; [code] model.py L120–216）。
- 損失は autofocus loss（誤差の (2+γ) 乗, γ=2）+ λ·direction-aware loss（control 平均からの符号一致）（[Main] Methods "Autofocus direction-aware loss"; [code] utils.py `loss_fct` L388–431）。
- 不確実性ヘッド（log variance）オプションあり（[Main] Methods "Uncertainty"）。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの）
- Abstract: "GEARS exhibited 40% higher precision than existing approaches in predicting four distinct genetic interaction subtypes in a combinatorial perturbation screen and identified the strongest interactions twice as well as prior approaches."
- 2遺伝子摂動 (Norman): "GEARS improves performance by more than 30% across all cases (Fig. 2f), with the highest improvement of 53% observed when both perturbed genes in the combination are unseen."（[Main] Results "Predicting multigene perturbation outcomes"）
- Introduction: 既存の GRN ベースモデルは "linearly combine the effects of individual perturbations, which renders them incapable of predicting non-additive effects of multigene perturbations, such as synergy"（[Main] Main）。
- 非加法効果: "GEARS was able to capture the effects of different types of genetic interactions more than 40% better than existing methods across three of the five genetic interaction subtypes (Extended Data Fig. 6a)"（[Main] Results "Predicting non-additive combinatorial perturbation effects"）。
- GI score: "the correlation coefficient (R2) was approximately 0.4 for synergy, neomorphism and redundancy, whereas it was only around 0.0 ... CPA (Extended Data Fig. 5)"。
- precision@10: "GEARS improved precision@10 by more than 40% for four of five genetic interaction subtypes, and the improvement exceeded 90% for redundancy and epistasis (Fig. 3c)"。
- 注意書き（著者自身）: "training GEARS using combinatorial perturbation data is essential for accurate prediction of multigene perturbations"（[Main] Discussion; [code] README "A note on usage" にも同旨）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Fig. 2f**（主対象） | 2遺伝子摂動予測、汎化カテゴリ別（0/1/2 unseen of 2） | Norman 2019 | Normalized MSE of top-20 DE genes（No-perturb の MSE で正規化）。コード上は `mse_top20_de_non_dropout`（[misc] paper/Fig2f.ipynb） | GRN, CPA, No perturb（GEARS）。**加法モデルは含まれない**（図を目視確認） |
| Fig. 2c, 2d | Pearson delta（全遺伝子）/ top-20 DE の逆方向率。Norman は 1遺伝子+2遺伝子をまとめた値 | Norman, Replogle K562/RPE1 | Pearson delta, % opposite direction | No perturb, CPA |
| Fig. 2g | FOSB+CEBPB（1 unseen of 2）の遺伝子別予測例 | Norman | 定性 | なし |
| Fig. 2h / ED Fig. 2 | 予測 DE 遺伝子と真の DE の Jaccard / 超幾何 | Norman | Jaccard, hypergeometric p | GRN, CPA |
| **Fig. 3c** | GI subtype の precision@10（131 combos、LOO 学習） | Norman | precision@10 | Random, CPA（**加法モデルは不使用と明記**: SI Note 17） |
| Fig. 3d / SI Fig. 14 | 非加法効果の例（PTPN12+ZBTB25 等）、naive additive の棒を併記 | Norman | 定性 | Naive additive（図示のみ） |
| **ED Fig. 6a** | 非加法的遺伝子（加法予測からの乖離 top-20）上の MSE、GI subtype 別 | Norman (LOO) | MSE | **Additive**, CPA, GEARS |
| ED Fig. 6b,c | top-10 accuracy, precision/recall | Norman | — | Random, CPA |
| ED Fig. 5 | GI score の真値 vs 予測（R2） | Norman (LOO) | R2 | CPA, Naive（ED5a のみ） |
| ED Fig. 3 / SI Fig. 8 | Ablation（汎化カテゴリ別） | Norman | top-20 DE MSE 他 | ablated GEARS |
| SI Fig. 5 | 2遺伝子カテゴリ別の追加指標 | Norman | ±10/25% 範囲, z-score, fold change, top100/200 MSE | CPA, No-perturb |
| SI Table 2 | データセット別の改善率（Norman: ΔMSE −54.2%, ΔPearson DE +27.4%） | 12 データセット | ΔMSE, ΔPearson DE（next best baseline 比） | baselines |
| SI Table 4 | Replogle 2020 (2-gene) のカテゴリ別改善率 | Replogle 2020 | ΔMSE, ΔPearson DE | next best baseline |
| SI Table 6 | Norman: No Perturb MSE 0.551±0.029, CPA 0.354±0.049, CPA+KG 0.333±0.046, GEARS 0.216±0.053 (Pearson DE 0.004/0.440/0.504/0.556) | Norman (5 splits) | MSE(top20), Pearson DE | No perturb, CPA, CPA+KG |
| SI Fig. 12 / 13 | 別データ (Replogle 2020, 37 combos) の GI 分類; 1 遺伝子 unseen の GI | Replogle 2020 / Norman | accuracy, PR/ROC, R2 | — |

多重遺伝子摂動は定量評価されている（yes）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019 (主対象) | GEO GSE133344; GEARS 処理済: Harvard Dataverse doi:10.7910/DVN/Q2ZV3E `norman.zip` (file id 6154020) | CRISPRa (Perturb-seq) | K562 | 全体 283 perturbations のうち 2遺伝子 131 → 単独は差分 152 condition と推定されるが、"A+ctrl"/"ctrl+A" 表記の重複有無を含め単独「遺伝子」数は未確認（Fig. 4 では 102 single genes、128 combos を使用 = UMI フィルタ済 gene set 版） | 131 | 91,205 | 168.8 MB (zip) | [Main] Results; SI Table 2; Fig. 4 legend; Dataverse API |
| Norman (別版) `norman2019_gears.zip` | Dataverse file 6894431 ("Updated dataloader") | 同上 | 同上 | 未確認 | 未確認 | 未確認 | 367.3 MB | Dataverse API; [misc] supp_train.py は `norman2019` を使用 |
| Norman GI 解析用 (UMI>0.5 遺伝子) `gears_umi_go.tar.gz` | Dataverse 6979957 | 同上 | 同上 | 102 genes (Fig.4) | 128（Fig.4）/131（Fig.3） | 未確認 | 1,095 MB | Dataverse; SI Note 3; [misc] predicting_GIs.py (`norman_umi_only`) |
| Replogle 2020 | GEO GSE146194 | CRISPRi | K562 | 未確認 | 2-gene を含む（87 perturbations 合計; GI 解析では 37 combos） | 37,238 | 未確認 | SI Table 2, SI Fig. 12 |
| Replogle 2022 K562/RPE1 essential (ES) | figshare 10.25452/figshare.plus.20022944; GEARS 版 Dataverse 7458695/7458694 | CRISPRi | K562 / RPE1 | 1,092 / 1,543 | 0 | 192,648 / 175,398（細胞フィルタ後 162,751 / 162,733） | 669.7 / 665.9 MB | Main; SI Note 4; Dataverse |
| Adamson 2016, Dixit 2016, Jost, Tian (iPSC/Neuron), Replogle 2022 E/GW | GSE90546, GSE90063, GSE132080, GSE124703 他 | CRISPRi/KO | 各種 | SI Table 2 参照 | 0 | SI Table 2 参照 | adamson 140.7 MB, dixit 168.1 MB | SI Table 2; Data availability |
| Horlbeck 2018 (cell fitness) | GSE116198 | CRISPRa fitness screen | K562 | — | 92 genes の全ペア (4,186) | — | 未確認 | ED Fig. 7; SI Note 19 |
| GO graph / gene2go | Dataverse 6153417 (gene2go.pkl 9.5 MB), 6934319 (go_essential_all 60.7 MB), 6934320 (essential gene list 0.6 MB) | — | — | — | — | — | ~70 MB | [code] pertdata.py L92–128 |

## 6. Preprocessing
- 遺伝子フィルタリング: 上位 5,000 HVG + HVG に含まれない被摂動遺伝子を追加（SI Note 3）。Norman で 5,045 genes（SI Note 11 "original 5045 genes used to train the model"）。GI 解析 (Fig. 4/5) は Norman 原著同様 mean UMI>0.5 の遺伝子集合（SI Note 3）。HVG の flavor / batch 指定は未確認。
- 正規化・変換: total-count 正規化 → log（natural log）（SI Note 3, Note 8）。target sum は SI Note 8 で「通常は median」と一般論のみで、実際の値は未確認。処理済 h5ad はダウンロード提供されるため処理スクリプト自体は [code] に無い（`new_data_process` は正規化済み adata を前提）。
- HVG数 / 遺伝子数: 5,000 HVG（+被摂動遺伝子）→ Norman 5,045。
- その他:
  - GO graph に存在しない遺伝子を含む perturbation は除外（[code] pertdata.py `load` L183–196 `filter_pert_in_go`）。除外数は未確認。
  - DE 遺伝子: `sc.tl.rank_genes_groups`（default = t-test, `rankby_abs=True`, reference = ctrl, 全遺伝子ランク）を全データ（test 含む）で計算（[code] data_utils.py `get_DE_genes` L57–70, `rank_genes_groups_by_cov` L15–55; SI Note 8）。
  - "non-dropout" top-20 DE: 摂動群平均が非ゼロの遺伝子 + (摂動群でも ctrl でも平均ゼロの遺伝子) に限定した上位 20（[code] data_utils.py `get_dropout_non_zero_genes` L72–135）。
  - 訓練時の loss は摂動ごとに "non-zero" 遺伝子のみで計算（[code] gears.py L91–94 `dict_filter`, utils.py L413–418）。
  - Replogle 2022 は強い摂動のみに絞る (ES) フィルタ（SI Note 4）。Norman にはこの filter は非適用（SI Note 4 冒頭）。

## 7. Data split
- 方式: GEARS "simulation" split（[code] pertdata.py `prepare_split(split='simulation')` L268–407 → data_utils.py `DataSplitter.split_data` L145–198, `get_simulation_split` L231–289; SI Note 10, SI Fig. 4）。
  1. 摂動に登場する全遺伝子から `train_gene_set_size`=0.75 を "seen genes" としてランダム抽出（seed 固定）。
  2. seen 遺伝子の単独摂動 → train。unseen 遺伝子の単独 → test (`unseen_single`)。
  3. 両遺伝子 seen の combo のうち `combo_seen2_train_frac`=0.75 を train、残り → test (`combo_seen2`)。
  4. 片方 unseen の combo → test (`combo_seen1`)、両方 unseen → test (`combo_seen0`)。
  5. train 部分に対して同じ手続きを 0.9/0.9 で再実行し train/val を作成（L163–166）。ctrl は train。
- **命名の不一致（要注意）**: コードの `combo_seen2` = 論文の "0 unseen of 2"（両方 seen）, `combo_seen1` = "1 unseen of 2", `combo_seen0` = "2 unseen of 2"。[misc] Fig2f.ipynb では "2/2 Seen" 等と表記。さらに SI Fig. 4 のキャプションは "two genes unseen (2-Gene, 0/2 Unseen)"、"both genes seen ... (2-Gene, 2/2 Unseen)" と逆の表記になっており、本文/ED Fig. 3 の定義（2/2 Unseen = 両方 unseen）と矛盾する。
- train/val/test の構成: 摂動（condition）単位の分割。各カテゴリの具体的件数（Norman, seed 1–5）は論文に記載なし → 未確認（データ取得後 split pkl から算出可能: `{data}/splits/norman_simulation_{seed}_0.75_subgroup.pkl`）。
- 単独摂動が train に含まれるか（Additive-Single 適用可能性）:
  - "0 unseen of 2"（`combo_seen2`）: 定義上、両遺伝子は first-stage の seen gene。ただし **second-stage の train/val 分割で seen gene の約10%が val 側に移る**ため、test combo の構成単独摂動の一部は train ではなく val にある可能性がある（data_utils.py L163–166 の再帰呼び出しからの読み取り。実件数は未確認）。また「seen」は gene 単位で判定され、当該遺伝子の単独摂動 condition がデータ中に実在することは split コードでは保証されない（Norman で combo 構成遺伝子すべてに単独摂動があるかは未確認）。
  - "1 unseen of 2", "2 unseen of 2": 少なくとも1遺伝子の単独摂動は train に無い → Additive-Single は素直には適用不可。
- seed / 反復: seed 1–5 の 5 split（Fig. 2 legend "five models trained using different data splits (n = 5)"; [misc] Fig2f.ipynb `range(1, 6)`）。GI 解析（Fig. 3c, ED5/6）は 131 combos それぞれを hold-out する LOO（SI Note 17、131 models）を 3 回（n = 3; Fig. 3c legend、[misc] Fig3c.ipynb で GEARS seed 1,2,3）。LOO の学習ドライバスクリプトは公開リポジトリ内で特定できず未確認（[misc] legacy/train.py に `--test_perts` 引数あり）。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| No perturbation | 摂動後 = control（GEARS コードで `no_perturb=True`, epochs=0 → 入力 control 細胞をそのまま出力） | SI Note 5(1); [code] model.py L125–128; [misc] paper/fig2_train.py |
| GRN baseline (CellOracle 風) | GRNBoost で各 split ごとに GRN 推定、target ごと top-50 edges、線形回帰で重み、摂動ベクトル(±1)を d=3 hop 線形伝播。SI Table 5 で GENIE3/共発現/GO 等の変種比較 | SI Note 5(2), Note 7, Table 5; [misc] paper/GRN/ |
| CPA | 原著 CPA（GitHub facebookresearch/CPA, accessed 09/2021）。CPA+KG 変種も SI Table 6 | SI Note 5(3), Table 6; [RS]; [misc] paper/CPA_reproduce/ |
| CellOracle | v0.12.0、比較可能な部分集合のみ（SI Fig. 20） | [RS]; SI Fig. 20 |
| Random (GI 解析) | 10 combos を 1,000 回ランダム抽出 | Fig. 3c legend; SI Note 17 |
| Naive additive (GI 解析のみ) | δḡa + δḡb（真の単独効果の和）。ED Fig. 6a, ED Fig. 5a, Fig. 3d, SI Fig. 14 のみ | SI Note 18; ED Fig. 6a legend |
| Mean baseline（平均摂動効果） | ED Fig. 1d（クラスタリング）で使用。[misc] Fig2f_mean.ipynb / Fig2f-gearsonly_Norman.ipynb に Mean / Median baseline の Fig2f 型比較が存在するが論文本文図には不掲載（掲載先は未確認） | ED Fig. 1 legend; [misc] |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- 選択方法: Norman の固定 split の validation set で HyperBand（グループごとに探索）。同一設定を全データセット・全 split に流用（SI Note 22）。
- 最終値（SI Note 22）: GNN = SGC, layers = 1, hidden d = 64, γ = 2, λ = 0.1, H_pert = 20, H_gene = 5, δ = 0.4, lr = 1e-3, batch size = 32。
- コード既定値（[code] gears.py `model_initialize` L122–137, `train` L478–480）: hidden 64, GO/coexpress 近傍数 ともに 20（**SI の H_gene=5 と不一致**、ただし SI 内でも H_pert/H_gene の説明が入れ替わっている）, coexpress_threshold 0.4, direction_lambda 0.1（docstring は "default 1" と誤記）, decoder_hidden 16, epochs 20, lr 1e-3, weight_decay 5e-4, Adam + StepLR(step=1, γ=0.5), grad clip 1.0。
- 論文図の学習スクリプト（[misc] paper/fig2_train.py）: epochs = 15, batch 32, hidden 64, seed 1–5, `default_pert_graph=False`（norman/adamson/dixit）。
- モデル選択: 各 epoch の val の `mse_de`（top-20 DE MSE）最小のモデルを best とする（[code] gears.py L560–562）。
- epochs 数は論文本文/SI に記載なし（コード上のみ）→ 論文記載としては未確認。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| MSE top-20 DE（Fig. 2f の実体: `mse_top20_de_non_dropout`） | 摂動ごとに、予測細胞の平均 vs 真の test 細胞平均を、ctrl 平均を差し引いた delta で MSE（delta でも raw でも MSE は同値） | non-dropout 遺伝子に限定した rank_genes_groups 上位20 | 摂動ごとに計算 → カテゴリ内平均 → seed 間平均 | [code] inference.py `non_dropout_analysis` L229–356（MSE は L352–354）; gears.py L601–659; [misc] Fig2f.ipynb |
| Normalized MSE | 上記 MSE を No-perturb の MSE（カテゴリ別・seed 平均）で除算 | 同上 | カテゴリ別 | SI Table 1; [misc] Fig2f.ipynb `normalize` |
| `mse_de`（コード内 validation/test ログ） | 平均予測 vs 平均真値の MSE、top-20 DE（**dropout 除外なし**, `rank_genes_groups_cov_all[:20]`） | top-20 DE | 摂動平均 | [code] inference.py `compute_metrics` L63–119; pertdata.py `create_cell_graph_dataset` L554–566 |
| Pearson delta (`pearson_delta`) | pearsonr(mean pred − mean ctrl, mean truth − mean ctrl), 全遺伝子 | 全遺伝子 (~5,045) | 摂動ごと → 平均。NaN は 0 | [code] inference.py `deeper_analysis` L465–471; SI Table 1 |
| Pearson delta top-20 DE (`pearson_delta_de`, `pearson_delta_top20_de_non_dropout`) | 同上を top-20 DE に限定 | top-20 DE | 同上 | inference.py L473–477, L341–345 |
| Direction (`frac_opposite_direction_top20_non_dropout`) | sign(mean pred − ctrl) と sign(mean truth − ctrl) の差が 2（逆符号）の割合 | non-dropout top-20 DE | 摂動平均 | inference.py L265–273; Fig. 2d |
| Jaccard of DE genes | diffxpy Wilcoxon、|logFC|>1, q<0.05 の DE 集合の Jaccard | mean log-norm >0.01 の遺伝子（Norman 1,400 genes） | 摂動ごと | SI Note 11; Fig. 2h |
| GI scores | δ=平均−ctrl 平均。δ_ab = c_a δ_a + c_b δ_b を Theil-Sen（切片なし）で fit。magnitude=√(c_a²+c_b²), model fit = corr(fit, ab), similarity = dcor([a,b],ab), equality of contribution = min/max dcor | mean UMI>0.5 の遺伝子 (`genes_with_hi_mean.npy`) | combo ごと | SI Note 15; [code] utils.py `get_coeffs` L483–516, gears.py `GI_predict` L371–412 |
| GI subtype 閾値 | synergy: mag>1.15, suppressive: mag<1.0, neomorphism: model fit<0.88, redundant: similarity>0.85, epistasis: eq. contribution>0.28 | — | — | SI Note 16 Table 2 |
| precision@10, top-10 accuracy, precision, recall, accuracy | SI Note 17 の定義 | — | LOO 131 combos, n=3 | SI Note 17 |
| Non-additive MSE (ED Fig. 6a) | 真の δ_ab と naive additive (δ_a+δ_b) の乖離 top-20 遺伝子上の MSE | combo ごとの top-20 乖離遺伝子 | GI subtype 別平均 | SI Note 18 |

補足: 予測は「各 test 細胞に control 細胞を1つランダムに対応付けて予測し、それを平均」する形（[code] pertdata.py L574–581, `num_samples=1`; inference.py `evaluate`）。ctrl 平均は全 ctrl 細胞の平均。

## 11. Replicates, seeds, statistical tests
- Fig. 2: 5 splits (seed 1–5)、平均と 95% CI（Fig. 2 legend; ED3 は bootstrapped 95% CI）。
- Fig. 3c / ED6: LOO を 3 回 (n=3)、random は 1,000 draws、error bar は s.d.。
- ED Fig. 7: one-sided t-test (P<0.0013, n=123; P<4×10⁻⁵, n=69)。ED Fig. 2: hypergeometric + Bonferroni (561 tests)。
- 手法間比較 (Fig. 2f 等) に対する有意性検定は記載なし（"significantly outperformed" の表現は Fig. 2b 文脈で使用されるが検定名は未記載）→ 未確認。

## 12. Ablations
- 内容: ED Fig. 3 / SI Fig. 8 / SI Note 12: No Graph, No GO Graph, No Co-Express Graph, No Cross-gene, No Gene-specific Decoder, MSE Loss（autofocus → L2）。カテゴリ 1/1, 2/2, 1/2, 0/2 Unseen で top-20 DE MSE 他。SI Fig. 19: prior knowledge（GO 情報量、共発現グラフの細胞種、GO 近傍数）の影響。
- 非加法効果を学習する構成要素を除いた比較の有無: **部分的**。SI Note 12 は "0/2 unseen では非加法相互作用の予測が本質であり、cross-gene layer と多次元 gene embedding がそれを可能にする" と述べ、No Cross-gene を比較している。ただし合成演算子 (sum→MLP の `pert_fuse`) を純加法（予測効果の和）に置き換える ablation は無い（ED Fig. 3 legend の項目一覧より）。[misc] Fig3c.ipynb には `no_crossgene_baseline` の GI 出力パスがあるが論文図での扱いは未確認。

## 13. Additive model comparison
- 原著に加法モデルとの比較はあるか: **限定的にあり**。
  - 主ベンチマーク（Fig. 2f, 2遺伝子 MSE）: **加法モデル無し**。比較は GRN, CPA, No perturb のみ（Fig. 2f 目視、[misc] Fig2f.ipynb の run 一覧 `CPA_`, `gears2_seed`, `No_Perturb_`, `Linear_grnboost_top50_linear_`）。
  - GI precision@10（Fig. 3c）: 加法モデルは「全 combo で同じ GI score になり自明」として**意図的に除外**（SI Note 17 末尾）。
  - ED Fig. 6a: Additive vs CPA vs GEARS の MSE（LOO, 131 combos のうち GI subtype ラベル付き; Synergy n=30, Suppression 12, Redundancy 8, Neomorphism 13, Epistasis 9）。
  - ED Fig. 5a: Naive モデルの GI score 分布を図示。Fig. 3d / SI Fig. 14: 個別例で additive を図示。
- ある場合の結果:
  - ED Fig. 6a（画像の目視読み取り、概数）: Additive / CPA / GEARS の平均 MSE ≈ Synergy 0.15 / 0.20 / 0.11、Suppression 0.17 / 0.04 / 0.07、Redundancy 0.26 / 0.30 / 0.14、Neomorphism 0.17 / 0.06 / 0.06、Epistasis 0.12 / 0.10 / 0.05。図中注記は GEARS の next-best 比 −24%, +96%(suppression で CPA に劣る), −46%, −0%, −52%。目視では 5 subtype すべてで GEARS < Additive。数値表（source data）は未確認。
  - 注意: ED6a の評価遺伝子は「真値が加法予測から最も乖離した top-20」で選ばれており、構成上 additive に不利な遺伝子選択である（SI Note 18 の定義からの帰結）。また LOO 設定（他の 130 combos + 全単独で学習）であり Fig. 2f の simulation split とは条件が異なる。
  - Additive-Regression 相当（訓練 singles+combos から主効果を回帰）の比較は無い。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- Fig. 2f: 3 カテゴリすべてで next-best（CPA）比 normalized MSE −32.4% / −47.2% / −53.8%（seed 5 の平均、95% CI）。SI Table 2 (Norman ΔMSE −54.2%, ΔPearson DE +27.4%)、SI Table 6。
- Fig. 3c / ED Fig. 6b: precision@10・top-10 accuracy で Random, CPA と比較（+14%〜+252%）。
- ED Fig. 5: GI score の R2（GEARS ≈0.4 vs CPA ≈0.0）。
- ED Fig. 6a: 非加法遺伝子上の MSE で Additive / CPA と比較。
- 比較対象に加法モデル（Fig. 2f）や線形 additive 回帰が含まれないため、"0 unseen of 2" カテゴリの優位性は CPA/GRN/No-perturb に対するもの。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開 (MIT)。図再現は GEARS_misc（ローカルの `../gears` を使用、"Tested with GEARS v 0.1.1"） | https://github.com/snap-stanford/GEARS ; https://github.com/yhr91/GEARS_misc | GEARS_misc clone 28 MB |
| Processed data | 公開（Harvard Dataverse doi:10.7910/DVN/Q2ZV3E, BD93JY）。`PertData.load('norman')` は file 6154020 (norman.zip) を取得。論文図の run は `norman2019`（file 6894431?）由来の可能性があり、どちらが Fig. 2f に使われたかは未確認 | https://dataverse.harvard.edu/api/access/datafile/6154020 等 | norman.zip 168.8 MB; norman2019_gears.zip 367.3 MB; gears_umi_go 1.1 GB; GO 関連 ~70 MB; CPA 用 Norman h5ad 167 MB |
| Pretrained weights | Dataverse `model_ckpt.zip` (8.5 MB) 公開。どのモデル（split/seed）かは未確認。README の Colab で Norman 学習済モデル | Dataverse file 10457098 | 8.5 MB |
| Split files | 明示的な公開は無し。split は seed から決定的に生成（`np.random.seed`）され、`{data}/splits/*.pkl` に保存される。同一 seed・同一データ版で再生成可能と見込まれるが未検証 | — | — |
| Reported raw numbers (source data) | 論文図の数値は private な wandb project（`kexinhuang/pert_gnn_simulation_norman2019`, `yroohani/norman_naive`）や Stanford 内部パス (`/dfs/user/yhr/...`) から読まれており公開されていない。Nature の Source Data の有無は未確認。SI Table 5/6 に一部数値あり | [misc] paper/Fig2f.ipynb, Fig3c.ipynb | — |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中〜高**（Fig. 2f 型の simulation split ベンチマーク）/ **中**（GI LOO 解析）。
- 主な障害:
  1. Fig. 2f の実数値（source data）非公開 → 再現値の照合は図の目視読み取りと SI Table 6 に限られる。
  2. 処理済データに複数版（norman.zip v3 vs norman2019_gears.zip v7）があり、論文図がどちらかは未確認。
  3. 分割名の表記揺れ（コード seen2 = 論文 "0 unseen"、SI Fig. 4 の逆表記）。
  4. コード既定値と SI の不一致（H_gene 20 vs 5、epochs 20 vs 図スクリプト 15）。
  5. 公式 `gears/inference.py` の `GI_subgroup`/`get_all_vectors` は `GIs`, `pd` が未定義（import 無し）で、GI 関連の論文解析は GEARS_misc 側のコードに依存。LOO 学習のドライバスクリプトは未特定。
  6. CPA/GRN baseline の再実行は別環境（CPA 2021 版, pySCENIC 0.12.0, CellOracle 0.12.0）が必要。
  7. 予測時に control 細胞をランダムサンプリング（pertdata.py L576 `np.random.randint`、torch の seed 固定はコード上に無し）→ 数値の完全一致は困難と見込まれる。
- 必要計算資源の見積り（GPU VRAM, 学習時間, RAM, ストレージ）と根拠: GPU 1 枚（コードは `device='cuda'` 前提だが CPU も指定可能）。学習時間は SI Table 3 で Replogle 2020 (37k cells) ~30 min、Tian iPSC (105k cells) ~1 h、Replogle ES (~175–190k cells) ~2 h。Norman (91k cells) は表に無く未確認（上記から ~1 h 程度と推測されるが未確認）。GPU 型番・VRAM は記載なし → 未確認。全細胞を PyG Data オブジェクトとして pickle 化（`cell_graphs.pkl`）するため RAM/ディスク消費が大きい可能性（量は未確認）。ストレージ: Norman 系データ + GO で 0.3–1.5 GB 程度（Dataverse サイズより）。
- 環境（原著指定）: [code] requirements.txt: numpy==1.26.4, pandas==2.2.2, tqdm==4.66.5, scikit-learn==1.5.1, scanpy==1.10.2, networkx==3.3, scipy==1.14.1, dcor（未固定）, **torch / torch_geometric は未固定**。Python / CUDA バージョン指定なし。README は "Install PyG, then pip install cell-gears"。requirements は 2025-02 の更新で、論文当時（v0.1.1 以前）の環境は未確認。[RS] は Python/PyTorch バージョン未記載（CellOracle v0.12.0, pySCENIC v0.12.0, CPA accessed 09/2021 のみ）。`from torch_geometric.data import DataLoader`（pertdata.py L5, gears.py L336）は新しい PyG では非推奨/削除の可能性があり、PyG バージョン選定が必要（互換性は未検証）。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single: "0 unseen of 2"（`combo_seen2`）カテゴリで適用可能見込み。ただし (a) second-stage train/val 分割で構成単独の一部が val 側にある可能性、(b) 単独摂動 condition の実在（"A+ctrl" と "ctrl+A" の両表記の扱い含む）を split pkl とデータで確認する必要がある。"1/2 unseen", "2/2 unseen" と unseen single では unseen 遺伝子の単独効果が無いため不可（unseen 遺伝子の効果を 0 とする fallback 等を使う場合は明示が必要）。
- Additive-Regression: 同上の制約（訓練に一度も登場しない遺伝子の主効果は推定不能）。"0 unseen of 2" では train の singles + combos から主効果推定可能。"1 unseen of 2" では seen 側遺伝子の主効果のみ推定可。
- 想定される適用不能条件: unseen gene を含むカテゴリ全般。LOO GI 解析（131 LOO）では hold-out combo の単独はすべて訓練に含まれる設計（SI Note 17、Fig. 3 legend "only holding out that specific interaction"）なので適用可能見込みだが、GI 解析用データ版（UMI フィルタ版、102 genes/128 or 131 combos）の確認が必要。なお precision@10 では加法モデルは定義上 GI score が定数になるため（SI Note 17）評価自体が退化する点に留意。

## 18. Unconfirmed items（未確認事項）
1. Norman 処理済データの単独摂動遺伝子数・condition 数の内訳（283 perturbations の内訳、"A+ctrl"/"ctrl+A" 重複）— データ未ダウンロードのため。
2. 各 seed の split におけるカテゴリ別件数（combo_seen0/1/2, unseen_single）— 論文に記載なし。
3. "0 unseen of 2" test combo の構成単独が train ではなく val に入る件数 — split 実行が必要。
4. Fig. 2f に使われたデータ版（norman.zip vs norman2019_gears.zip）と GO graph 版（`default_pert_graph` / `essential_norman.pkl`）。
5. 論文用モデルの epochs（論文に記載なし; スクリプトは 15）と H_gene の真の値（SI 5 vs コード 20）。
6. Fig. 2f / ED6a の数値（source data の有無）— Nature 側 Source Data の有無を未確認。
7. GPU 型番・VRAM・Norman の学習時間。
8. Python / PyTorch / CUDA / PyG の当時のバージョン。
9. LOO GI 解析の学習スクリプトと、Fig. 3c で使用したデータ（`norman_umi_only` か）。
10. bioRxiv v1/v2 と出版版の差分（特に加法比較の有無）— 未精査。
11. `model_ckpt.zip` の中身（どの split/seed のモデルか）。
12. Fig. 2f の "significantly" の検定方法。
13. HVG 選択の詳細（flavor 等）と正規化の target sum。

## 19. Notes / candidate related papers / future research candidates
- GEARS の simulation split（seen0/1/2, unseen_single）と `deeper_analysis`/`non_dropout_analysis` 指標（top-20 DE MSE, Pearson delta, direction）は scGPT、scFoundation 等の後続論文で再利用されたとされる（ユーザー指示に基づく; 各論文での正確な再利用内容は本監査では未確認）。後続論文監査時は、どの関数（`compute_metrics` の `mse_de` か `non_dropout_analysis` の `mse_top20_de_non_dropout` か）を使ったかを必ず確認すること。両者は DE 遺伝子選択（dropout 除外の有無）が異なる。
- `pearson_delta` は全遺伝子 (~5k) 上で計算され、No-perturb は定義上 ~0（SI Table 6: 0.004）。加法ベースラインは非ゼロになるため、この指標での比較は有益と考えられる。
- Ahlmann-Eltze et al. 2025 (Nat Methods, doi:10.1038/s41592-025-02772-6) は Norman double perturbation で GEARS を加法ベースラインと比較している（本プロジェクトの動機論文; 本監査では内容を再確認していない）。RBA では原著の split・指標をそのまま使う点で差別化される。
- 将来案: (a) ED6a の「加法予測からの乖離 top-20 遺伝子」選択バイアスを補正した指標（例: 全遺伝子または DE 遺伝子固定）での additive vs GEARS 比較、(b) `pert_fuse` を恒等+和（純加法合成）に置き換えた GEARS ablation、(c) GI precision@10 での Additive-Regression（相互作用項なし）の扱い方の検討。
- 関連候補: CPA (Lotfollahi et al. 2023 Mol Syst Biol), CellOracle (Kamimoto et al. 2023 Nature), Norman et al. 2019 Science（GI score 原典）, Horlbeck et al. 2018 Cell（fitness GI）。

## 20. Sources consulted
- Nat Biotechnol 本文: Europe PMC REST full text XML `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11180609/fullTextXML`（PMC11180609, CC BY 4.0）
- Supplementary Information PDF: `https://static-content.springer.com/esm/art%3A10.1038%2Fs41587-023-01905-6/MediaObjects/41587_2023_1905_MOESM1_ESM.pdf`
- Reporting Summary PDF: `.../41587_2023_1905_MOESM2_ESM.pdf`（画像 PDF、page 1 を目視）
- 図画像: Fig. 2, Fig. 3 (`media.springernature.com/.../41587_2023_1905_Fig2_HTML.png`, `Fig3_HTML.png`), Extended Data Fig. 6 (`.../41587_2023_1905_Fig11_ESM.jpg`)（目視）
- bioRxiv preprint 10.1101/2022.07.12.499735（存在のみ確認、本文未精査）
- GitHub snap-stanford/GEARS @ f374e43: README.md, requirements.txt, setup.py, gears/{gears.py, model.py, pertdata.py, data_utils.py, inference.py, utils.py, version.py}
- GitHub yhr91/GEARS_misc @ f882118: README.md, paper/README.md, paper/fig2_train.py, paper/supp_train.py, paper/Fig2f.ipynb, paper/Fig2f_mean.ipynb, paper/Fig2f-gearsonly_Norman.ipynb, paper/Fig3c.ipynb, paper/Ext_Fig_6a.ipynb, paper/predicting_GIs.py, paper/GRN/README.md, paper/CPA_reproduce/README.md, gears/inference.py (`GIs` 定義)
- Harvard Dataverse API metadata（ファイルのダウンロードはしていない）: doi:10.7910/DVN/Q2ZV3E（versions）, doi:10.7910/DVN/BD93JY
