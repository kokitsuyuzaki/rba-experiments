# 03 AttentionPert — Literature Audit (Phase 0)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。

略記: 「本文」= Bioinformatics 40(Suppl 1):i453 (PMC11211811 全文)、「Supp」= btae244_supplementary_data.pdf (dated March 27, 2024)、「repo」= github.com/BaiDing1234/AttentionPert @ commit 8746d1a (shallow clone を読んだだけで、実行はしていない)。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | AttentionPert: accurately modeling multiplexed genetic perturbations with multi-scale effects | 本文タイトル, PMC11211811 |
| Authors | Ding Bai, Caleb N. Ellington, Shentong Mo, Le Song*, Eric P. Xing* (*corresponding) | 本文 Contributor Information; Supp p.1 |
| Year / Venue | 2024 / Bioinformatics 40 (Supplement_1): i453–i461 (ISMB 2024 proceedings issue) | repo README の BibTeX; 本文 |
| DOI | 10.1093/bioinformatics/btae244 | repo README BibTeX; PMC |
| Preprint (if any) | bioRxiv 10.1101/2024.02.02.578656 (同タイトル)。preprint と出版版の差分は未確認（bioRxiv は 403 で本文取得不可） | Web 検索結果 (biorxiv.org URL) |
| Official code | https://github.com/BaiDing1234/AttentionPert | 本文 Abstract "Availability and implementation" |
| Code license / last commit | LICENSE ファイル無し（GitHub API `license: null`）。最終 commit 8746d1a, 2024-07-24。stars 16, issues 4件 (#1–#4) | `git log -1`; GitHub API (2026-12-10 確認) |

## 2. Method overview（提案手法の概要, 3–6行）
GEARS の枠組み（control 細胞をランダムペアリングし、予測シフト gθ(c) を control 発現に加算、autofocus+direction loss）を継承し、シフト予測器 gθ を置き換えたモデル（本文 §2.1）。入力は摂動指示ベクトル zc∈{0,1}^K。(i) **PertWeight**: GO graph 上の SGConv で作った Q/K（遺伝子埋め込み）から K×K 注意重み行列を作り、摂動遺伝子の value を重み付き和する「非一様な global effect」+ 一般 global effect の和（本文 §2.3, 式(1)–(4)）。(ii) **PertLocal**: 拡張 GO graph（未接続ペアに α×最小重みの仮想辺）上の SGConv で局所効果を表現し、**NA-bias** E′z = Ez[1+β(m−1)tanh(K_NA zc)] で多重摂動の非加法性を導入（本文 §2.4, 式(5)–(7)）。(iii) GEARS の cross-gene layer を除いた gene-specific linear decoder（本文 §2.5, 式(8)）。全遺伝子埋め込みは Gene2Vec (200次元) で初期化。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの。可能なら原文を短く引用）
- "AttentionPert outperforms prior methods including the SOTA GEARS model on RPE1 and K562 datasets ..., and on the Norman dataset containing 131 two-gene perturbations" （本文 §1 最終段落）
- "AttentionPert has exceptional capability in the most challenging out-of-distribution (OOD) task: predicting the effects of novel multi-gene perturbations where none of the perturbed genes have been encountered during the training phase." （本文 §1）
- Table 1 について: "AttentionPert outperforms all baseline models across these scenarios, particularly in the most OOD scenario where both test genes are unseen in the train set." （本文 §3.2）
- Fig. 3 について: "AttentionPert outperforms GEARS on all nine perturbations of the hardest seen 0/2 scenario. Over three scenarios, AttentionPert has better performances on 63 perturbations, which is about 80% of the test cases." （本文 §3.2）
- 非加法性: "AttentionPert is adept at learning the combined response of these genes. This approach differs markedly from a simple additive model, which merely sums the transcriptional effects of each gene perturbed independently." （本文 §3.4, Fig. 6）; "AttentionPert with NA-bias more accurately predicts nonadditive expression changes" （本文 §3.4, Table 3）
- Supp §5.2.1 では自ら限定: "AttentionPert does not beat all other revised GEARS models in seen 1/2 and seen 2/2 metrics. However, the results for seen 0/2 demonstrate ... our model outperforms ..."（Supp p.7–8, Supp Fig. 4）

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| 本文 Table 1 | seen 0/2, 1/2, 2/2 別比較（Split 1） | Norman (GEARS 前処理版) | MSE(DE, top20), rel-MSE(DE, Ctrl比 %), ρΔ(all genes) | Ctrl, CPA, GEARS, Ours |
| 本文 Fig. 3 | 79 個の test 2遺伝子摂動ごとの MSE(DE) (GEARS比 %) | Norman Split 1 | MSE(DE) 相対値 | GEARS vs Ours |
| 本文 Fig. 4 | 誤差率指標 (top20 DE の逆方向率、1SD外率) | Norman Split 1 | P_opposite, P_beyond 1 std | Ctrl, CPA, GEARS, Ours |
| 本文 Fig. 5 / Supp Fig. 5–9, Supp Table 8 | 残差誤差解析（性能比較ではない） | Norman Split 1 | per perturbation-gene MSE | Ours のみ |
| 本文 Fig. 6 | FOXA1+HOXB9 (seen 2/2) の9遺伝子で、真値・真の単独効果の和・AttentionPert 予測を図示（定性） | Norman | 発現変化 | 「真の単独効果の和」(oracle additive) を可視化のみ |
| 本文 Table 3 | 非加法遺伝子 (NAG) 上の MSE, NA-bias 有無 | Norman Split 1 | MSE(NAG), η=0.25/0.5/0.75 | Ours w/ vs w/o NA-bias |
| 本文 Table 4 | GEARS 改変版 (CG/Rd/G2V) とのアブレーション | Norman Split 1 | MSE(DE) seen0/2,1/2,2/2 | GEARS 6変種, Ours |
| 本文 Table 5 | AttentionPert 内アブレーション (NA/PL/PW/G2V) | Norman Split 1 | MSE(DE) | 5構成 |
| Supp Table 3 | Split 2–5 の seen 別比較 | Norman | MSE(DE), rel-MSE, ρΔ(all) | Ctrl, CPA, GEARS, Ours |
| Supp Fig. 2 | 誤差率指標 全5 split | Norman | P_opposite, P_beyond 1 std | 同上 |
| Supp Fig. 4 | アブレーション rel-MSE 全5 split | Norman | rel-MSE(DE) | GEARS 変種, PL only, PW only, Ours |
| Supp Table 5 | ランダムグラフ vs GO graph | Norman Split 1 | MSE(DE), ρΔ(DE) | Ours の graph 変種 |
| Supp Table 7 | top 20/50/100/200 DE での比較 | Norman Split 1 | MSE(DE), ρΔ(DE) | CPA, GEARS, Ours |

多重遺伝子摂動は Norman で定量評価されている（上表）。RPE1/K562（本文 Table 2, Supp Table 4, Supp Fig. 3, Supp Table 6）は単一摂動のみ。

主要数値（本文 Table 1, Norman Split 1, mean±SD over 5 runs, MSE(DE)）: seen0/2 Ctrl 0.503 / CPA 0.243±0.032 / GEARS 0.219±0.011 / Ours 0.159±0.012; seen1/2 Ctrl 0.689 / CPA 0.388 / GEARS 0.221 / Ours 0.193; seen2/2 Ctrl 0.604 / CPA 0.321 / GEARS 0.130 / Ours 0.097。ρΔ(all) は seen2/2 で GEARS 0.657 / Ours 0.684。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman (2019) | GEO GSE133344; 実際は GEARS 前処理版 Harvard Dataverse datafile 6154020 (norman.zip) | CRISPRa (Perturb-seq) ※摂動方式は原著本文に記載なし、Norman 2019 原著由来の一般知識のため要確認 | K562 ※同左、本論文中に記載なし（未確認） | 105 | 131 (2遺伝子) | 91,205 (1-gene 48,407; 2-gene 35,445; 残りは ctrl と推定されるが記載なし) | norman.zip 168,758,985 bytes (~169 MB, Dataverse API) | Supp Table 1; 本文 Data availability; repo `attnpert/pertdata.py` L37–38 |
| Replogle RPE1 essential (filtered) | GEO GSE146194 (本文記載のまま); GEARS 版 Dataverse datafile 7458694 | CRISPRi (未確認: 本論文に記載なし) | RPE1 | 1,543 | 0 | 162,733 (perturbed 151,248) | ~666 MB zip | Supp Table 1; `pertdata.py` L46–48 |
| Replogle K562 essential (filtered) | 同上; Dataverse datafile 7458695 | CRISPRi (未確認) | K562 | 1,092 | 0 | 162,751 (perturbed 152,060) | ~670 MB zip | Supp Table 1; `pertdata.py` L43–45 |

- 遺伝子数: Norman 5,045 / RPE1 5,892 / K562 5,680。GO coverage 63.2% / 96.0% / 94.6%、Gene2Vec coverage 68.9% / 97.8% / 96.4%（Supp Table 1）。
- 注意: 本文 Data availability は GSE146194 を Replogle 2022 として挙げているが、Replogle 2022 (Cell) の一般的な公開先との整合は未確認。実際に使われたのは GEARS が Dataverse に置いた前処理済み h5ad（README "download the preprocessed datasets from GEARS"）。
- 追加ファイル: 縮約 GO graph (`go.csv` 置換) と `gene2vec.npy` を著者 SharePoint "Data&Results" から取得する手順（README "Download datasets"）。Gene2Vec 生ファイル `gene2vec_dim_200_iter_9_w2v.txt` は jingcheng-du/Gene2vec リポジトリ。

## 6. Preprocessing
- 遺伝子フィルタリング: GEARS 前処理済みデータをそのまま使用。"normalizes the expression values, discard low-varying genes"（Supp §1.1）。具体的な HVG 選択基準・閾値は本論文に記載なし（GEARS 側の記述に依存、本監査では未確認）。
- 正規化・変換: 同上（GEARS 依存、具体的手順は本論文に記載なし → 未確認）。
- HVG数 / 遺伝子数: Norman 5,045 遺伝子（Supp Table 1）。コードでは、発現行列に含まれない摂動遺伝子を `gene_names` に追加してパディング（`pertdata.py` L83–102, L380–382）。評価は `real_num_genes`（元の遺伝子）に限定（`inference.py` evaluate L37–38）。
- その他:
  - control ペアリング: 各摂動細胞に control 細胞をランダムに1つ対応付け（Supp §1.1; `pertdata.py` create_cell_graph_dataset L383–388, `np.random.randint`、seed 固定はこの関数内では無し）。著者は issue #2 で「ランダムペアリングが性能変動の最大要因の可能性」と回答。
  - GO graph: 遺伝子ペアの Jaccard（共有 GO term 数/和集合）で、各遺伝子の top-20 辺を保持。GEARS と異なりデータセット内遺伝子のみの「縮約 GO graph」（Supp §1.3; 本文 Fig. 2）。コード `utils.py` get_similarity_network L172–180（`nlargest(k+1)`）。
  - Gene2Vec 欠損遺伝子は Gene2Vec 全体の平均・共分散の多変量正規から乱数サンプル（Supp §1.1 式(1); `gene2vec_example.py`、乱数 seed 固定なし）。
  - 訓練 loss の計算では各摂動で全ゼロ遺伝子を除外（`utils.py` loss_fct L256–267, `dict_filter` = `adata.uns['non_zeros_gene_idx']`）。

## 7. Data split
- 方式: GEARS の **simulation split**（`run_attnpert.py` L76: `prepare_split(split='simulation', seed=seed)`; `data_utils.py` get_simulation_split L233–291）。摂動遺伝子の 75% を train 候補遺伝子に（`pertdata.py` prepare_split L168–169 default `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`; Supp §4 "75%"）。
  - train 候補遺伝子の単独摂動 → train。
  - 両遺伝子が train 候補の combo → 75% train / 25% test (= seen 2/2)。
  - 1遺伝子のみ train 候補の combo → test (seen 1/2)。
  - 残り 25% (OOD) 遺伝子の単独摂動 → test (seen 0/1)、両遺伝子 OOD の combo → test (seen 0/2)。
  - その後 train を同じ関数で再分割（train 遺伝子の 90%、combo 90%）して val を作成（`data_utils.py` split_data L160–164）。ctrl は train。
- train/val/test の構成（Supp Table 2, Norman, 摂動遺伝子 105、train-val 遺伝子 78、test seen 0/1 = 27 単独摂動）:

  | Split | seen0/2 | seen1/2 | seen2/2 | 2遺伝子 test 合計 |
  |---|---|---|---|---|
  | 1 | 9 | 52 | 18 | 79 (本文 Fig. 3 の "79 tested two-gene perturbations" と一致) |
  | 2 | 7 | 52 | 18 | 77 |
  | 3 | 2 | 39 | 23 | 64 |
  | 4 | 6 | 44 | 21 | 71 |
  | 5 | 10 | 58 | 16 | 84 |

  RPE1: 1,157 train-val / 386 test 単独摂動、K562: 819 / 273（Supp Table 2）。
- 単独摂動が train に含まれるか（Additive-Single 適用可能性に直結）:
  - seen 2/2: 両構成遺伝子とも train 候補遺伝子 → 単独摂動は train **または val** にある（val 作成時に train 遺伝子の 10% が val 側 OOD 遺伝子になり、その単独摂動は val へ移る: `data_utils.py` L160–164 + get_simulation_split）。したがって「train のみ」で見ると一部の seen2/2 combo で構成単独が欠ける可能性がある（どの程度かは split ファイル未取得のため未確認）。
  - seen 1/2: 片方の単独は train/val、もう片方の単独は test (seen 0/1) にある → train 内では片方のみ。
  - seen 0/2: 両方の単独が test 側 → train/val に無し。
  - 注意（定義の差）: Supp §2 の seen 定義は「train-val の**任意の条件**に現れた遺伝子数 t」（St/s 定義式）。コードでは OOD 遺伝子を含む combo はすべて test に行くため、実装上「train-val に現れる」⇔「train 候補遺伝子」で、単独摂動の有無とほぼ一致する（val 移動分を除く）。
- seed / 反復: split seed = `--split` 引数（1–5 の 5 split, 本文 §3.1 "five splits"）。各 split で初期化の異なる 5 反復（`--repeat 5`, 本文 §3.1）。split seed は `np.random.seed(seed)`（`data_utils.py` L150, L241, L270）。split pkl ファイルは `data/<name>/splits/` に生成（`pertdata.py` L185–186）。Split 番号 1–5 が seed 1–5 に対応するかは README の例 (`--split 1`) から推測されるが明記なし → 未確認。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| Ctrl | 全 control 細胞の平均発現をそのまま出力（非パラメトリック） | 本文 §3.1 "Baselines" |
| CPA (Lotfollahi 2023) | 学習設定・バージョン・HP は記載なし → 未確認。実行スクリプトは repo に無し（result_process は予測結果 `preds/CPA_seed_*` を読み込むのみ: `norman_pod_psd.py` L10） | 本文 §3.1; repo |
| GEARS (Roohani 2023) | batch size 128 を両モデルで選択（Supp §3）。その他 HP・epoch は記載なし → 未確認。env には `cell-gears==0.0.4`（environment.yml L125）。GEARS 実行スクリプトは repo に無し（`detail_analysis.py` L112 が `preds/GEARS_seed_1_data_norman` を読むのみ） | Supp §3; repo |
| GEARS 改変版 (CG/Rd/G2V の組合せ 5種) | 本文 Table 4。実装コードは repo に無し（issue #2 で著者 "We have used another code for a proper ablation study. I will upload ... if I can still find it."） | 本文 Table 4; GitHub issue #2 |
| Simple regression (Gene2Vec 共変量 → 応答行列) | 単一摂動 (RPE1/K562 Split 1) のみ。詳細式・正則化なし記載 → 未確認 | Supp §5.2.3, Supp Table 6 |

加法ベースライン（単独効果の和）は比較手法に含まれていない（§13参照）。

## 9. Hyperparameters of the proposed method（設定・選択方法）
- 最終値: De=200 (Gene2Vec 次元), SGConv hop t=1, D=Dp=DB=64, heads H=2, head dim 64, α=0.75, β=0.05, 20 epochs, batch 128, Adam lr 1e-3（本文 §3.1; Supp §3）。
- 探索範囲: t∈{1,2}, D∈{32,64,128}, H∈{1,2,4,8}, dq∈{8..256} (H×dq∈[64,256]), α∈{0,0.25,0.5,0.75}, β∈{0.001,0.005,0.01,0.05}, batch∈{32..512}, GO top-k∈{10,15,20,25}。**Norman Split 1 の validation set で調整し全データセットに固定**（Supp §3）。
- コードのみで判明（論文に記載なし）: weight_decay 5e-4、StepLR(step_size=1, gamma=0.5) で毎 epoch lr 半減、gradient clipping value 1.0（`attnpert/attnpert.py` L179–189, L217）; direction_lambda 0.1、autofocus γ=2（`attnpert.py` model_initialize L150 付近 default `direction_lambda=1e-1`; `utils.py` loss_fct L247）; uncertainty=False（Supp §1.1 は GEARS の uncertainty loss を説明しているが、既定では未使用: `attnpert.py` model_initialize default `uncertainty=False`, `run_attnpert.py` は指定なし）; 注意活性化 softmax（`run_attnpert.py` `--act softmax`）; best model は val の `mse_de` 最小 epoch（`attnpert.py` L262–264）。
- PertWeight の一般効果項 P は `ablation_strings["pw"]=="R"` により PertWeight value と同じ埋め込みを使う設定（`model.py` L103, L291–292）。これが論文の Ep と同一の意味かは未確認。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| MSE(DE) | 摂動 c の全細胞平均予測 vs 全細胞平均真値の二乗誤差平均 | 論文: "top 20 DE genes"。**コード/著者回答: `adata.uns['top_non_dropout_de_20']`（GEARS の non-dropout top20 DE）を用いた `mse_top20_de_non_dropout`** | scenario 内の摂動で単純平均 → 5 反復の mean±SD | 本文 §3.1; Supp §2 式(15)–(17); `inference.py` non_dropout_analysis L386, L476–479; GitHub issue #2 著者回答 "Yes we use test_combo_seen0_mse_top20_de_non_dropout" |
| rel-MSE(DE) | MSE(DE)/MSE_Ctrl(DE)×100%。Supp 式(19) は scenario 全体の和の比 | 同上 | scenario 単位 | 本文 §3.1; Supp §2 式(18)(19) |
| ρΔ(all) | Pearson(ȳθ(c)−x̄, ȳc−x̄)、x̄ = 全 control 平均 | 全遺伝子 | 摂動ごと → 平均 | Supp 式(20)(21); `inference.py` deeper_analysis L592 (`pearson_delta`) |
| ρΔ(DE) | 同上を top-k DE に限定（Supp Table 5, 7） | top 20/50/100/200 DE | 同上 | Supp Table 5, 7; `inference.py` L681–743 |
| P_opposite direction (DE) | top20 DE のうち予測変化の符号が真と逆の割合 | top20 non-dropout DE（コード） | 摂動平均 | Supp 式(22); `inference.py` L389–395 |
| P_beyond one std (DE) | |予測平均−真平均| > 真の細胞間 SD の割合 | 同上 | 摂動平均 | Supp 式(23); `inference.py` L456–461 (`1 - frac_sigma_below_1_non_dropout`) |
| MSE(NAG) | 2遺伝子 c={i,j} の top200 DE のうち |Δi+Δj−Δc| ≥ η|Δc| を満たす遺伝子上の MSE。Δ は**全データ中の真の単独/組合せ摂動の平均変化**（test の単独も使用） | NAG (η=0.25/0.5/0.75; 200 DE 中の平均割合 66.3/40.3/22.6%) | 全摂動×全 NAG の二乗誤差をプール平均、SD は反復間 | 本文 §3.4, Table 3; `result_process/NA_analysis.py` L139–200 |

- 注意: 学習中の自動 test 出力 `compute_metrics` の `mse_de` は `rank_genes_groups_cov_all` の top20（dropout 含む）で、`pearson` は Δ ではなく発現値そのものの相関（`inference.py` compute_metrics L174–231; `pertdata.py` L365, L376–377）。論文報告値に対応するのは `non_dropout_analysis`/`deeper_analysis` 側の指標（issue #2）。再現時は指標キーの取り違えに注意。
- 不整合: 本文 Table 1/4/5 の Ours seen0/2 MSE(DE) = 0.159±0.012 に対し、Supp Table 5 (GO graph 行) と Supp Table 7 (#DE=20) は 0.154±0.007（seen2/2 も 0.097±0.008 vs 0.097±0.006、seen1/2 0.193±0.003 vs 0.195±0.010）。同一 Split 1 で別実行と思われるが説明なし。
- Supp Table 3 Split 4 の Ctrl ρΔ(all) seen0/2 = −5.609 は Pearson の値域外（誤植と思われる）。

## 11. Replicates, seeds, statistical tests
- 5 split × 各 5 反復（異なる初期化）。mean±SD を報告（本文 §3.1, Table 1 脚注）。Ctrl は非パラメトリックで1回。
- split 間で平均せず split ごとに表示（Supp §5.1 "rather than averaging evaluation metrics across all splits, we present a split-by-split comparison"）。
- 統計検定: なし（本文・Supp に検定の記述なし）。優劣は平均値の大小と太字表示。
- 乱数: torch / numpy のグローバル seed 固定は `run_attnpert.py` に無い（split 生成時の `np.random.seed` のみ）。control ペアリング・Gene2Vec 欠損補完も seed 非固定。第三者が Table 5 の 0.159 を再現できず 0.170–0.171 だった報告あり（GitHub issue #2、著者は 1SD 内と回答）。

## 12. Ablations
- 内容:
  - 本文 Table 4: GEARS に (CG: cross-gene 層有無, Rd: 摂動候補遺伝子の縮約, G2V: Gene2Vec 初期化) を組み合わせた 6 変種 vs Ours（Norman Split 1）。seen0/2 では Ours 0.159 が最小だが、seen2/2 では GEARS(no CG, Rd) 0.087±0.003 が Ours 0.097±0.008 より低い（同 Table）。Supp Fig. 4 / §5.2.1 でも seen1/2・2/2 では改変 GEARS に負ける split があると明記。
  - 本文 Table 5: NA/PL/PW/G2V の有無（PL only, PW only, PL+PW w/o NA, PL+PW w/o G2V, full）。
  - 本文 Table 3: NA-bias 有無での MSE(NAG)。NA 無し = β=0（`NA_analysis.py` L72–73 コメント "beta = 0 means no NA at all"）。
  - Supp Table 5: GO graph vs random edges / random weights。
- 非加法効果を学習する構成要素を除いた比較の有無: **あり**。NA-bias 除去（β=0）は Table 3（NAG 上）と Table 5（PL+PW w/o NA: seen0/2 0.168, 1/2 0.196, 2/2 0.104 vs full 0.159/0.193/0.097）。PW only（論文上は "additive" と説明される encoder のみ）も Table 5 にあり（0.172/0.202/0.120）。
  - ただしコード上は、encoder 出力の和の後に BatchNorm→ReLU→MLP→gene-specific linear の非線形 decoder がある（`model.py` L304–316）ため、「PW only」や「NA 無し」モデルの**最終出力**が単独効果の厳密な加法になるわけではない（論文 Supp §1.4 の加法性主張は encoding H_PW についてのもの）。
  - アブレーション用コードは repo に無い（`model.py` L103 の `ablation_strings` は "very early stage code line" と著者; issue #2）。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和 / no-perturbation / mean baseline 等）との比較はあるか:
  - no-perturbation (Ctrl = control 平均) は全表で比較あり（本文 Table 1, 2; Supp Table 3, 4）。
  - **単独効果の和（additive）を予測モデルとして定量比較した結果はない**。本文 Fig. 6 で FOXA1+HOXB9 の 9 遺伝子について「真の単独変化の和」を棒グラフで並べた定性的図示のみ（本文 §3.4）。Table 3 の NAG 定義に真の単独効果の和を使うが、加法予測そのものの MSE は報告していない（`NA_analysis.py` は ours_NA / ours_no_NA のみ評価, L72–73）。
  - 線形系: Supp Table 6 の "Simple regression"（Gene2Vec 共変量）は単一摂動 RPE1/K562 のみ。多重摂動の加法回帰は無し。
- ある場合の結果: 該当なし（Ctrl の結果は §4 参照: Norman Split1 で Ctrl rel-MSE=100 に対し Ours 16.1–31.6%）。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- Norman 5 split × 5 反復の mean MSE(DE)/rel-MSE/ρΔ の大小比較（本文 Table 1, Supp Table 3）。統計検定なし。
- Split 1 の摂動単位比較で 79 中 63 (≈80%) で GEARS より低 MSE、seen0/2 の 9/9 で勝ち（本文 Fig. 3）。
- 誤差率指標（Fig. 4, Supp Fig. 2）、DE 数を変えた比較（Supp Table 7）。
- ハイパーパラメータは Norman Split 1 の val で調整（Supp §3）、Split 1 が本文の主表。比較手法 (GEARS/CPA) の HP 調整は batch size 以外記載なし。
- 注意（事実のみ）: Supp Table 3 Split 3 seen0/2 は GEARS 0.532±0.076 と Ours 0.532±0.100 が同値、ρΔ は GEARS 0.593 > Ours 0.532。seen0/2 の test 数は split 当たり 2–10 摂動と少ない（Supp Table 2）。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（LICENSE 無し） | https://github.com/BaiDing1234/AttentionPert (commit 8746d1a) | clone 約 1.2 MB |
| Processed data | GEARS 前処理版 h5ad は Harvard Dataverse で公開。縮約 GO graph・gene2vec.npy・gene2go_all.pkl は著者 SharePoint | Dataverse datafile 6154020 / 7458694 / 7458695; SharePoint link (README) | Norman 169 MB, RPE1 666 MB, K562 670 MB (zip, Dataverse API filesize)。SharePoint 分は未確認 |
| Pretrained weights | 公開なし（README・本文に記載なし） | — | — |
| Split files | repo には無し。コードが seed から生成（`pertdata.py` prepare_split）。SharePoint に含まれるかは未確認 | — | 小 |
| Reported raw numbers (source data) | 予測 `/preds`・`/csvs` を SharePoint で配布と README 記載（`result_process/README.md`）。**2026-12-10 時点で SharePoint リンクは Microsoft ログインページにリダイレクト**（匿名アクセス不可の可能性、内容・サイズ未確認） | README の Data&Results リンク | 未確認 |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中**
- 主な障害:
  1. 縮約 GO graph / gene2vec.npy / 予測結果が著者 SharePoint のみで、現時点で匿名アクセスできない可能性（自前生成は `gene2vec_example.py` と `gene2go_all.pkl` 経由だが、gene2go_all.pkl 自体も SharePoint 配布）。
  2. GEARS / CPA ベースライン・GEARS 改変版・AttentionPert アブレーションの実行コードが repo に無い（issue #2）。比較手法の HP も未記載。
  3. 乱数 seed 非固定（control ペアリング、Gene2Vec 補完、torch 初期化）。第三者報告で seen0/2 MSE 0.170 前後（論文 0.159±0.012; issue #2）。
  4. 論文の "top 20 DE" はコードでは non-dropout top20 であり、報告値の指標キー（`*_mse_top20_de_non_dropout`）を正しく選ぶ必要。
  5. 公開されている生数値（source data）がログイン必須のため、論文の表の値を機械可読な形で照合できない。
  6. 既知バグ報告: issue #1（`model.py` L255 付近のテンソルサイズ不一致 RuntimeError, 著者応答なし）、issue #4（`real_num_genes` と `num_genes` の不一致、単一摂動データで実行できないとの報告。著者は仕様と説明）。
- 必要計算資源の見積り（GPU VRAM, 学習時間, RAM, ストレージ）と根拠:
  - 原著には GPU 機種・VRAM・学習時間の記載が一切ない（本文・Supp を grep して該当なし）→ **未確認**。コードは epoch ごとの時間を print するのみ（`attnpert/attnpert.py` L229–232）。
  - 既知の構造から推定（あくまで Phase 0 の推定、要実測）: PertWeight の注意行列は heads×K×K（`model.py` L272: `einsum("qhd,khd->hqk")`）。Norman では K≈5,045+摂動遺伝子 → 2 heads × ~5,100² ≈ 5.2e7 要素 ≈ fp32 で約 0.2 GB（バッチ非依存）。一方 `base_emb` は B×K×D = 128×5,100×64 ≈ 4.2e7 要素 ≈ 0.17 GB/テンソルで、decoder の `out.unsqueeze(-1) * self.indv_w1` は B×K×D×1 を作る（`model.py` L314）ため活性化メモリが支配的。K が 5,680–5,892 の RPE1/K562 では更に増える。10–20 GB 級 GPU が必要と見込まれるが未検証。
  - データ: 展開後 h5ad + `cell_graphs.pkl`（全細胞を PyG オブジェクト化して pickle 保存: `pertdata.py` L74–81, L402–406）。細胞数 ~90k–163k × 遺伝子 ~5k の密 Tensor をオブジェクト化するため **ストレージ・RAM 消費が大きい**（Norman で数十 GB オーダーになる可能性。実測値は未確認）。
- 環境（Python / PyTorch / CUDA / 主要ライブラリのバージョン、原著指定）: `environment.yml`（conda export 形式、完全ピン止め）
  - python 3.7.16, pytorch 1.13.1 (py3.7_cuda11.7_cudnn8.5.0_0), pytorch-cuda 11.7, cuda-runtime 11.7.1, pyg 2.3.0 (py37_torch_1.13.0_cu117), torchvision 0.14.1, torchaudio 0.13.1, numpy 1.21.5, scanpy 1.9.3, pytorch-lightning 1.9.5, torchmetrics 0.11.4, **cell-gears 0.0.4**（pip）
  - 代替手順: "If not working: Install PyG ..., and then do `pip install cell-gears`"（README Installation）。
  - 注: Python 3.7 は EOL。新しい CUDA ドライバしかない環境では conda env 再現が困難になる可能性。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single（control + 訓練データ中の単独効果の和）:
  - **seen 2/2 では適用可能**（両構成遺伝子の単独摂動が train 候補遺伝子側にある: `data_utils.py` get_simulation_split L264–277）。ただし val 分割の際に train 遺伝子の 10% が val 側 OOD になるため、「train のみ」に限定すると一部 combo で片方の単独が val にある。RBA では「train+val を学習データとみなす」か「train のみ」かを明示的に決める必要がある。
  - **seen 1/2 では片方のみ**利用可能 → 「片方の単独効果のみを加える（もう片方は 0 とみなす）」という degenerate な形になる。原著の加法議論（Fig. 6）は seen 2/2 の例のみ。
  - **seen 0/2 では適用不能**（両構成遺伝子の単独摂動が test 側）。RBA では seen0/2 に対する Additive-Single は定義できないので、「適用不能」として記録するか、Ctrl と同一になることを明記する必要がある。原著が最も強く優位性を主張するのは seen 0/2 であり、ここでは加法ベースラインが原理的に構成できない点が重要。
  - 評価指標側は再構成容易: MSE は「摂動ごとの平均予測 vs 平均真値」を top20 non-dropout DE 上（`adata.uns['top_non_dropout_de_20']`）で取るだけなので、予測ベクトルがあれば `inference.py` の関数を使わずとも h5ad から再現できる。
- Additive-Regression（train の単独+combo から主効果を回帰）:
  - **seen 2/2 / seen 1/2 で適用可能**。train に単独摂動（78 遺伝子相当）と combo（seen2/2 の 75%）があるので、遺伝子主効果を回帰で推定できる（Supp Table 2; `data_utils.py` L268–275）。
  - **seen 0/2 では、摂動遺伝子そのものの主効果が train に無い**ため、素朴な one-hot 回帰では適用不能。GO/Gene2Vec などの遺伝子特徴量を介した回帰（Supp §5.2.3 の "simple regression" に近い形）であれば予測可能だが、それは「additive baseline」ではなく別手法になるため、RBA の定義と整合するか要検討。
- 想定される適用不能条件:
  1. seen 0/2（本文 Table 1 の最重要列）は Additive-Single・素朴 Additive-Regression ともに適用不能。
  2. RPE1 / K562 は単独摂動のみ（combo 0 件、Supp Table 1）→ 多重摂動の加法評価は適用外。
  3. Norman の 2遺伝子摂動は CRISPRa（activation）であり、単独摂動の片方が ctrl と組んだ条件 `X+ctrl` として格納されている（`pertdata.py` condition 解析 L83–102, `result_process/NA_analysis.py` get_pert_vec_errors L138–150 が `X+ctrl`/`ctrl+X` 両方を集める）。単独効果 Δ の定義は NA_analysis.py のやり方（該当条件の細胞平均 − ctrl 平均）をそのまま流用できる。
  4. control ペアリングがランダムなため、Additive-Single を「細胞ごと」に作るか「平均ベクトル」で作るかで結果が変わる。原著の MSE は平均ベクトル同士の比較なので、平均レベルで作るのが整合的。

## 18. Unconfirmed items（未確認事項）
1. GPU 機種・VRAM・学習時間・RAM・前処理後ストレージの実測値（原著に記載なし）。
2. 著者 SharePoint "Data&Results"（縮約 GO graph, gene2vec.npy, gene2go_all.pkl, /preds, /csvs）の匿名アクセス可否と内容・サイズ。2026-12-10 時点で Microsoft ログインへリダイレクト。
3. CPA・GEARS の実行設定（epoch 数、学習率、バージョン、HP 探索の有無）。batch size 128 のみ記載。
4. Split 番号 1–5 と `--split` seed 値の対応（README 例から seed=split 番号と推測されるが明記なし）。
5. 本文 Table 1 と Supp Table 5/7 の Ours seen0/2 値の差（0.159±0.012 vs 0.154±0.007）の理由。
6. Norman / Replogle の摂動方式（CRISPRa / CRISPRi）とセルラインが本論文中に明記されていない（原データ論文由来の知識で補わない限り未確認）。
7. bioRxiv preprint と出版版の差分（bioRxiv は 403 で本文未取得）。
8. 前処理の具体（正規化方式、low-varying gene の除外基準）は GEARS 側に委譲されており、本論文には書かれていない。
9. seen2/2 の各 combo について構成単独摂動が train か val のどちらにあるか（split pkl を生成していないため分布不明）。
10. 学習時の `uncertainty` が最終結果で使われていないこと（コード既定 False）は Supp §1.1 の記述と齟齬があるように見えるが、著者意図は未確認。

## 19. Notes / candidate related papers / future research candidates
- RBA 的に注目すべき点（事実のみ）:
  - 原著は「加法予測は不正確」と繰り返し述べるが（本文 §2.4 "Numerous previous studies have inaccurately used the additive prediction approach"）、加法予測そのものを定量ベースラインとして評価していない。Ctrl のみが非学習ベースライン。
  - 原著自身の数値では、NA-bias（非加法モジュール）を外しても seen0/2 0.168 / 1/2 0.196 / 2/2 0.104（Table 5）で、full モデル 0.159/0.193/0.097 との差は報告 SD と同程度。NAG 限定でも差は 0.033 vs 0.037 程度（Table 3）。
  - 最大の優位性が主張される seen 0/2 の test 件数は split 当たり 2–10 件（Supp Table 2）と非常に少なく、Split 3 では GEARS と同値。
  - Table 4 で seen2/2 では改変 GEARS（cross-gene 無し + 遺伝子縮約）が AttentionPert より良い。
- RBA 実施上の候補ターゲット: 本文 Table 1（Split 1）+ Supp Table 3（Split 2–5）を主軸に、seen2/2・seen1/2 に Additive-Single / Additive-Regression を追加。seen0/2 は加法ベースライン適用不能として扱う。
- 関連論文候補（本監査で確認した引用関係のみ）: GEARS (Roohani et al. 2023 Nat Biotechnol, 分割・前処理・loss・GO graph の供給元)、CPA (Lotfollahi et al. 2023 MSB)、Norman et al. 2019 Science、Replogle et al. 2022 Cell、Gene2Vec (Du et al. 2019 BMC Genomics)、SGConv (Li et al. 2022 arXiv:2210.09298)。
- 将来研究アイデア: AttentionPert の PertWeight は設計上 encoding レベルで加法（Supp §1.4 式(8)）なので、「non-additive モジュールを持つモデルが実際に非加法効果を捉えているか」を NAG 上で加法ベースライン込みで検証する枠組みは、本論文の Table 3 を拡張する形で自然に作れる。

## 20. Sources consulted
- 本文全文: https://pmc.ncbi.nlm.nih.gov/articles/PMC11211811/ （Bioinformatics 40(Suppl 1):i453–i461, doi:10.1093/bioinformatics/btae244）— 2026-12-10 取得
- Supplementary: btae244_supplementary_data.pdf（Europe PMC supplementaryFiles 経由で取得, 全14ページ, 2024-03-27 付）
- 公式コード: https://github.com/BaiDing1234/AttentionPert @ 8746d1a（2024-07-24）— `README.md`, `environment.yml`, `run_attnpert.py`, `pertdata_example.py`, `gene2vec_example.py`, `attnpert/{pertdata,data_utils,model,attnpert,inference,utils}.py`, `result_process/{README.md,NA_analysis.py,detail_analysis.py,*_pod_psd.py,ablation_plot.py}` を読解（実行はしていない）
- GitHub API: repo メタデータ（license null, 16 stars, pushed 2024-07-24）、issues #1–#4 と全コメント
- Harvard Dataverse API: files/6154020, 7458694, 7458695 のメタデータ（filesize）
- 著者 SharePoint "Data&Results" リンク: ログインへリダイレクトすることのみ確認（内容未取得）
