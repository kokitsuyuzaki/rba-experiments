# 01 CPA (Compositional Perturbation Autoencoder) — Literature Audit (Phase 0)

> Status: Phase 0（机上調査のみ。コードの実行、データのダウンロードは行っていない）
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
>
> 略記
> - **[Paper]** = Lotfollahi et al., Mol Syst Biol 2023 本文（PMC10258562 の全文。PMC BioC/OAI XML から取得）
> - **[App]** = Appendix（MSB-19-e11517-s002.pdf。Europe PMC の supplementaryFiles から取得）
> - **[PRF]** = Peer Review File（MSB-19-e11517-s001.pdf）
> - **[repro]** = github.com/theislab/cpa-reproducibility（commit d5d1e56, 2022-12-09）
> - **[fbCPA]** = github.com/facebookresearch/CPA（原著時点の実装。commit 50e283a, 2023-09-07。README に "not being maintained anymore" と記載）
> - **[newCPA]** = github.com/theislab/cpa（scvi-tools ベースの再実装 cpa-tools v0.8.8。commit fbd7c02, 2024-08-14）

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Predicting cellular responses to complex perturbations in high-throughput screens | [Paper] title |
| Authors | Mohammad Lotfollahi, Anna Klimovskaia Susmelj, Carlo De Donno, Leon Hetzel, Yuge Ji, Ignacio L. Ibarra, Sanjay R. Srivatsan, Mohsen Naghipourfar, Riza M. Daza, Beth Martin, Jay Shendure, Jose L. McFaline-Figueroa, Pierre Boyeau, F. Alexander Wolf, Nafissa Yakubova, Stephan Günnemann, Cole Trapnell, David Lopez-Paz, Fabian J. Theis（19名） | [Paper] Author contributions; [App] p.1 |
| Year / Venue | 2023 / Molecular Systems Biology 19(6): e11517（受理 2023-03-31、PMC掲載 2023-05-08、号 2023-06-12） | PubMed 37154091; [PRF] Review timeline; OAI XML の date 要素 |
| DOI | 10.15252/msb.202211517 | [Paper] article-id |
| Preprint (if any) | bioRxiv 10.1101/2021.04.14.439903（v1 タイトル "Compositional perturbation autoencoder for single-cell response modeling"。後の版のタイトルは "Learning interpretable cellular responses to complex perturbations in high-throughput screens"）。プレプリント各版の中身（Norman 解析が v1 から入っていたか等）は**未確認**（取得していない）。[repro] のノートブックが `figure4/` という名前なので、いずれかの版では Norman 解析が Fig 4 だった可能性がある（推測であり未確認） | WebSearch 結果（bioRxiv の URL）; [repro] notebooks/figure4/ |
| Official code | (a) 原著時点の実装: github.com/facebookresearch/CPA（現在はメンテ終了）。(b) 論文の Data availability に記載された新実装: github.com/theislab/cpa（cpa-tools）。(c) 図の再現用: github.com/theislab/cpa-reproducibility | [Paper] Data availability; [fbCPA] README; [newCPA] README |
| Code license / last commit | fbCPA: MIT, 2023-09-07 / newCPA: BSD 3-Clause（LICENSE ファイル）。ただし pyproject.toml は "MIT" と記載しており不一致。2024-08-14 / repro: LICENSE ファイルなし（ライセンス**未確認**）, 2022-12-09 | 各リポジトリの LICENSE と `git log -1` |

## 2. Method overview（提案手法の概要, 3–6行）
エンコーダ f_enc が細胞の発現 x_i を basal 潜在状態 z_basal に写像する。z_basal からは敵対的判別器（摂動・共変量）を使って摂動情報と共変量情報を取り除く。潜在空間では次のように**加法的**に合成する: z = z_basal + Σ_m V_pert[m]·f_m(dose_m) + Σ_j V_cov_j·c_ij。ここで V_pert は摂動の埋め込み辞書、f_m は用量応答を表す学習可能な非線形スケーラである。合成した z を非線形デコーダ f_dec に通し、遺伝子ごとの平均と分散（Gaussian NLL。新実装では NB/ZINB も選べる）を出力する。予測時は、対照細胞から得た z_basal に未観測の摂動組合せの埋め込みを足し、反実仮想として発現を出す（[Paper] Materials and Methods "Compositional perturbation autoencoder (CPA)", "Training", "Testing"; [App] Fig S1 の式）。多重遺伝子摂動は「各遺伝子の埋め込みベクトルを潜在空間で足し合わせる」ことで表現する。非加法効果を表現しうる部分は非線形デコーダのみである。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの。可能なら原文を短く引用）
- Abstract: "CPA is also applicable to genetic combinatorial screens. We demonstrate this by imputing in silico 5,329 missing combinations (97.6% of all possibilities) in a single-cell Perturb-seq experiment"（[Paper] Abstract）
- 非加法性について: "The non-linearity of the decoded enables capturing complex cell-type-specific and non-additive effects of combinatorial treatments."（[Paper] Results "Compositional perturbation autoencoder (CPA)"）
- **Norman データの定量評価の結論（注目点）**: "Surprisingly, The baseline approach achieved accurate predictions on par with both CPA and linear models. This observation demonstrates that the transcriptomic effects caused by different perturbations are very similar and the dataset contains limited non-linear effects on the whole transcriptome level. Thus, a linear model or simple baseline can provide accurate predictions on mean as opposed to combinatorial drug effects previously demonstrated."（[Paper] Results "CPA allows modeling combinatorial genetic perturbations", Fig 5D の説明）
  → 原著自身が、遺伝子の組合せ（Norman）では CPA が linear/random baseline を上回らないと述べている。多重遺伝子摂動に関する原著の主張は「CPA が優位」ではない。主張の中心は「CPA で予測でき、データ量が十分なら頑健」と「in silico で補完した組合せの解釈」である。
- "lower scores were seen for perturbations where the evaluation was noisy due to sample scarcity (n < 100), or when one of the perturbations was only available as singly perturbed cells in the data"（Fig 5E）
- "overall prediction accuracy improved when the model was trained with more combinations and that it could fail to predict DEGs when trained with fewer combinations (see n < 71 combinations in Fig 5F)"
- 薬剤の組合せ（範囲外、参考）: "CPA performs better than the control random baseline model described previously and a linear model"（combosciplex, Fig 3C）

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Fig 5D**（主対象） | 131 の二重摂動すべてを、13 モデル（各回約10組合せを OOD として除外）で予測した | Norman 2019 (K562 CRISPRa) | R² of mean expression（全 5,000 HVG と DEG） | CPA, linear model（2単独の pseudobulk の**平均**）, random baseline |
| Fig 5E | R² と実データ細胞数の関係 | 同上 | R² mean | CPA のみ |
| Fig 5F（[App] Fig S10b も） | 学習に含める組合せ数（0, 11, 31, 51, 71, 91, 111）と R² の関係 | 同上 | R² mean（全遺伝子/DEG） | CPA のみ（組合せ数が異なる CPA 同士の比較） |
| Fig 5B/C | CBL+CNN1（synergy）と DUSP9+ETS2（epistasis）の予測と実測の比較 | 同上 | 定性的（DEG の発現の可視化） | なし |
| [App] Fig S9b/S10a | Fig 5D と同じ設定で、top 100 DEG について mean/variance の R² | 同上 | R² mean, R² var | CPA（S9b は CPA のみと読めるが、図本体は未確認） |
| [App] Fig S9c,d | 細胞数、既見組合せ数と R² var の関係 | 同上 | R² var | CPA |
| Fig 5G–L, [App] Fig S11 | 未測定 5,329 組合せの in silico 予測と、相互作用モード（Norman の線形回帰指標）による注釈 | 同上 | 定性的（正解データなし） | なし |
| [App] Fig S8 | CPA 潜在空間と平均発現埋め込みのクラスタリング比較 | 同上 | NMI/homogeneity/silhouette | 平均発現の埋め込み |

多重遺伝子摂動の定量評価は**あり**（Fig 5D/E/F, [App] S9, S10）。ただし数値表（source data）は公開されていない（§15）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| **Norman et al. 2019**（多重遺伝子・主対象） | GEO GSE133344（raw count） | CRISPRa (Perturb-seq) による過剰発現 | K562。注: コード上の covariate ラベルは誤って 'A549' になっている | 遺伝子 105（CPA の摂動埋め込みは ctrl を含めて 106 行）。単独の condition ラベルは "X+ctrl" と "ctrl+X" の2つの向きがあり、条件数としては 152 と計算される（284−131−1）。この 152 は算出値で、論文には明記されていない | 131 | 108,497（全 condition 計 284。Fig 5A は "281 single and double-gene perturbations" と記載） | 処理済み h5ad（108,497×5,000）。dense float32 換算で約 2.2 GB。実ファイルサイズは**未確認** | [Paper] Methods "Genetic CRISPR screening experiment"; Results; Fig 5A; [repro] preprocessing/Norman19.ipynb cell 14, 20, 26, 30; SuppFig_11.ipynb cell 13（106×64） |
| sci-Plex 3（薬剤・範囲外） | GEO GSM4150378 | 薬剤 188 × 4 用量 | A549, MCF7, K562 | — | なし（単剤） | 290,888（半分にサブサンプル） | 未確認 | [Paper] Methods Datasets |
| combosciplex（薬剤組合せ・範囲外。新規データ） | GEO GSE206741 | 薬剤 13 種の組合せ（1 μM） | A549 | — | 32 サンプル（単剤と組合せを含む） | 63,378 | 未確認 | [Paper] Fig 3A, Methods |
| Kang（IFN-β）、Hagai（cross-species, E-MTAB-6754）、sci-Plex 2 (GSM4150377)、L1000（範囲外） | 各 accession | 単一の刺激/薬剤 | PBMC 等 | — | — | Hagai 113,400 など | 未確認 | [Paper] Methods Datasets |

## 6. Preprocessing
（Norman のみ。[Paper] Methods と [repro]/[fbCPA] preprocessing/Norman19.ipynb。両リポジトリのノートブックは同一で、diff なし）
- 遺伝子フィルタリング: 明示的な cell/gene フィルタはない。対照 guide "NegCtrl1_NegCtrl0__NegCtrl1_NegCtrl0" を除外し（111,445 → 108,497 cells）、残りの NegCtrl を "ctrl" に統合した（cell 11–17）。
- 正規化・変換: `sc.pp.normalize_total`（target_sum は既定値）→ `sc.pp.log1p`。raw count は `layers['counts']` に保持（cell 23–25）。モデルは log 正規化値を Gaussian loss で学習する（`loss_ae='gauss'`; [repro] seml/norman_splits.py L40）。
- HVG数 / 遺伝子数: `sc.pp.highly_variable_genes(n_top_genes=5000, subset=True)`（flavor は既定値）→ 5,000 遺伝子。HVG は全細胞（OOD を含む）で選んでいる（cell 25）。
- その他:
  - DEG: `cpa.helper.rank_genes_groups_by_cov(..., control_group='ctrl_1', n_genes=20)` を使う（cell 37）。scanpy の t-test で、`rankby_abs=True`（[fbCPA] cpa/helper.py L45–130）。**全データ（OOD 細胞を含む）**で condition ごとに ctrl と比較している。
  - **DEG 数の不一致**: コードは top **20**（n_genes=20）だが、Fig 5D と [App] Fig S9b/S10a のキャプションは "top 100 DEGs" と書いている。どちらが図に使われたかは**未確認**（保存済み h5ad の uns を見れば確認できる）。
  - dose は ctrl を '1'、それ以外（単独 "X+ctrl" を含む）を '1+1' とする。つまり "ctrl" 自体が摂動トークンとして埋め込みを持つ（cell 29–30）。
  - 新実装のチュートリアル（[newCPA] docs/tutorials/Norman.ipynb）は別の前処理済みファイル（`Norman2019_normalized_hvg.h5ad`, 111,122×5,044, NB loss, raw counts で学習）を使っており、**原著 Fig 5 とは別物**。

## 7. Data split
- 方式: Norman 独自の「組合せ hold-out」（GEARS の simulation split とは異なる）。
  - **split2–split14（Fig 5D の 13 モデル）**: 131 の二重摂動をシャッフルし、約 10 個ずつ 13 グループに分けた（最後の余りは 12 番目のグループに併合）。各 split ではそのグループの全細胞を `ood` にし、残りの細胞を細胞単位でランダムに train 80% / test 20% に分けた（`train_test_split(test_size=0.2, random_state=42)`）（[repro] preprocessing/Norman19.ipynb cell 49–50; [repro] notebooks/figure4/Fig4d.ipynb cell 10, 14 は `np.arange(2, 15)`）。
  - **split15–20（Fig 5F/[App] S10）**: シャッフル済みリストの先頭 120, 100, 80, 60, 40, 20 組合せを OOD にする入れ子構造。既見の組合せ数は 11, 31, 51, 71, 91, 111 になる。**split23** は二重摂動をすべて OOD にしたもの（既見 0）（cell 53–54, 68–69; [App] Fig S10 caption "for these 20 combinations"）。Fig 5F を作ったノートブックは [repro] に見当たらない（**未確認**）。
  - split1（DUSP9/ETS2/MAPK1/CBL/CNN1 系の 8 ラベル）、split21（epistasis 9 組）、split22（neomorphic 12 組）、split24（DUSP9+MAPK1）、split25（DUSP9+ETS2）も定義されている。Fig 5B/C（CBL+CNN1, DUSP9+ETS2）がどの split を使ったかは**未確認**。
  - Fig 5G 以降（in silico 5,329 組合せ）は全組合せで学習したモデル（`split`, `fig4_model.pt`; [repro] seml/norman_train.py, SuppFig_11.ipynb cell 7）。
- train/val/test の構成: train（非 OOD 細胞の 80%）、test（非 OOD 細胞の 20%。学習中の評価とモデル選択に使い、ctrl 細胞の供給元でもある）、ood（評価対象の組合せ）。OOD 評価では **test split の ctrl 細胞**を入力として反実仮想予測を行う（[fbCPA] cpa/train.py L224–226; Fig4d.ipynb cell 14）。
- 単独摂動が train に含まれるか: split2–14 では OOD は**二重摂動だけ**なので、単独の condition（"X+ctrl"/"ctrl+X"）は細胞の約 80% が train に入る。ただし、**131 組合せのすべての構成遺伝子が単独 condition として測定されているか**は Phase 0 では**未確認**。CPA の埋め込みが 106 行（=105 遺伝子+ctrl）であり、SuppFig_11 で単独と二重のラベル集合を比較しているので、Phase 1 で h5ad を見て確認すべき事項。本文の "when one of the perturbations was only available as singly perturbed cells" は「他の組合せに登場しない遺伝子」の話であり、単独が欠けているという意味ではないと読める（解釈）。
- seed / 反復: split 定義のための組合せシャッフル `np.random.shuffle(double_ko_list)` は **seed が固定されていない**（Norman19.ipynb cell 49, 53）ので、ノートブックからは再生成できない。保存済みの `Norman2019_prep_new.h5ad` の obs 列 split1–25 が必要。細胞の train/test 分割は random_state=42。学習スクリプトは `np.random.seed(420)`（[repro] seml/norman_splits.py L9）、`cpa.api.API` の seed は既定 0（[fbCPA] cpa/api.py L40）。各 split の学習は 1 回だけで、反復はない。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| **Linear baseline**（Fig 5D の "linear model"） | 論文: "the average between the pseudobulked gene expressions of the two perturbations"。コード: `mean_A = adata_split.X[obs.condition.str.contains(ko_A)].mean(0)` を B についても計算し、`(mean_A+mean_B)/2` とする。対象は split の **train 細胞**、log 正規化した発現の絶対値。注意点: (1) **和ではなく平均**であり、効果（δ）の加算ではない。発現の絶対値の平均なので、ctrl+(δA+δB)/2 に相当する。(2) `str.contains` は部分一致なので、単独だけでなく **gene A を含む train 中の二重摂動の細胞も含む**。また、ko_A が遺伝子名ならば、PTPN1⊂PTPN12、ZBTB1⊂ZBTB10 のような部分文字列の衝突が起きうる。(3) `single_perturb_ids` を定義するセルがノートブックに存在しないので、ko_A/ko_B の正確な値は**未確認** | [Paper] Methods "Linear baseline"; [repro] notebooks/figure4/Fig4d.ipynb cell 3, 10 |
| **Random baseline** | 当該 split の train 細胞から 1,000 細胞をランダムに抽出し（`sc.pp.subsample`）、その平均（と分散）を予測値とする | [Paper] Methods "Random baseline"; [fbCPA] cpa/api.py L1409–1427; Fig4d.ipynb cell 14 |
| CPA（linear decoder 版） | `decoder_activation='linear'` で split ごとに学習するスクリプトはあるが、論文の図に使われたかは**未確認**（Fig4d.ipynb は ReLU 版の `model_split{n}.pt` のみを読み込む） | [repro] seml/norman_splits_linear.py, norman_splits_linear_config.yaml |
| scGen | 薬剤（sci-Plex3, [App] Fig S7）のみで、Norman では比較していない | [Paper] Methods "scGen"; [App] Fig S7 |
| chemCPA | 薬剤（Fig 4）のみ | [Paper] Fig 4 |
| GEARS / 他の遺伝子組合せ予測手法 | **比較なし** | [Paper] 全文 |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- 論文: "For each dataset, we perform a random hyper-parameter search of 100 trials"。Table 1 に探索範囲と既定値がある（例: embedding dim 256, batch 128, AE 512×4 層, lr 1e-3 など）（[Paper] Methods "Hyper-parameters and training", Table 1）。
- コード（Norman）: `seml/norman_config.yaml` で、**split23（全二重摂動が OOD）**を使って random 200 samples + grid（doser_type∈{mlp, logsigm}, decoder_activation∈{linear, ReLU}）を探索し、max_epochs 1000, max_minutes 120, patience 20 とした。論文の「100 trials」と食い違っている（どちらが正しいか**未確認**）。最良設定の選択基準（OOD 指標で選んだか否かを含む）は**未確認**（[fbCPA] scripts/run_collect_results.sh が参照する `cpa.collect_results` は fbCPA に存在しない）。
- Fig 5D の split モデルの固定値（[repro] seml/norman_splits.py L34–73）: loss gauss, doser linear, decoder ReLU, dim 64, AE width 512 / depth 2, AE lr 6e-4, wd 1e-8, adversary depth 1 / width 128 / lr 1e-3 / steps 3, reg_adversary 45, penalty_adversary 33, dosers 128×3, batch 256, step_size_lr 45, patience 500, max_epochs 2000, **max_minutes 240**。
- 新実装のチュートリアル（参考、原著外）: n_latent 32, NB loss, encoder 256×4, decoder 256×2 など（[newCPA] docs/tutorials/Norman.ipynb cell 13）。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| R² mean（全遺伝子） | `sklearn.metrics.r2_score(yt_m, yp_m)`。yt_m は OOD condition の実細胞の遺伝子別平均、yp_m は test split の ctrl 細胞から反実仮想予測した平均の細胞平均。**log 正規化発現の絶対値**で計算し、**delta（対照との差）ではない**。r2_score(y_true, y_pred) の y は遺伝子方向のベクトル | 5,000 HVG | condition ごとに 1 値。13 split × 約10 = 131 condition の分布を箱ひげ図で示す | [fbCPA] cpa/api.py `evaluate_r2` L1332–1408; [Paper] Methods "R2 score"; Fig 5D |
| R² mean（DEG） | 上と同じ計算を DEG 部分集合で行う。DEG は `uns['rank_genes_groups_cov']['A549_{cond}_1+1']`（t-test, |score| 順位, ctrl との比較, 全データで計算） | コードでは top 20、キャプションでは top 100（**不一致・未確認**） | 同上 | 同上; Norman19.ipynb cell 37 |
| R² var（全遺伝子/DEG） | 遺伝子別分散の R²（予測は decoder が出す分散の平均） | 同上 | 同上 | [fbCPA] cpa/api.py L1389–1397; [App] Fig S9c,d, S10a |
| （学習中・モデル選択） | test split 上の R² mean/var と disentanglement スコア | — | — | [fbCPA] cpa/train.py `evaluate` L199–241 |
| （参考: 新実装チュートリアル） | r2_mean_deg（count スケールの平均の R²）と r2_mean_lfc_deg（ctrl 平均との差の R²）。top 10/20/50/all | — | — | [newCPA] docs/tutorials/Norman.ipynb cell 47。原著とは別の定義 |

注: Linear baseline の R² は Fig4d.ipynb cell 10 で別途計算している（同じ `r2_score`、同じ DEG キー）。

## 11. Replicates, seeds, statistical tests
- 各 split の CPA は 1 回学習するだけで、seed の反復はない（[repro] seml/norman_splits_config.yaml の grid は split_key_int だけ）。
- 統計検定: Fig 5D には**ない**（箱ひげ図で目視比較）。図の凡例: "median ... interquartile range ... whiskers represent minimum and maximum values"。ただし Fig4d.ipynb は `showfliers=False` で描画しており、ひげの定義は seaborn の既定（1.5 IQR）と思われ、キャプションとの整合は**未確認**。
- 数値の要約（中央値など）は本文にない。

## 12. Ablations
- 内容: Norman については「学習に含める組合せ数」を変える実験（Fig 5F, [App] S10b）がある。アーキテクチャの ablation は Norman では報告されていない。ハイパーパラメータ探索の grid に decoder_activation∈{linear, ReLU} が含まれ（[repro] seml/norman_config.yaml）、split ごとの linear decoder 版スクリプトもある（norman_splits_linear.py）が、**結果は論文中に見当たらない**。
- 非加法効果を学習する構成要素を除いた比較の有無: **論文中ではなし**。linear decoder 版のモデルは非線形デコーダを除いた構成に相当するが、結果は報告されていない（コードのみ）。

## 13. Additive model comparison
- 原著に加法モデルとの比較はあるか: **部分的にある**。
  - "Linear baseline" = 2つの単独摂動の pseudobulk の**平均**（Fig 5D）。Additive-Single（ctrl + δA + δB）とは**異なる**。平均は効果を半分にする形であり、さらにコードでは train 中の二重摂動の細胞も混ざる。
  - "Random baseline" = train 細胞のランダム 1,000 個の平均。no-perturbation / mean baseline に近い。
  - 対照（ctrl）の平均そのものを予測値とするベースラインはない。
- ある場合の結果: 本文 "The baseline approach achieved accurate predictions on par with both CPA and linear models"、"a linear model or simple baseline can provide accurate predictions on mean"。数値は本文になく、図の値も公開データとして提供されていない（§15）。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- 多重遺伝子（Norman）: 原著は**優位性を主張していない**。Fig 5D で CPA、linear、random が同程度であることを明記している（§3）。主張の根拠は (i) 多くの組合せで R² が高いこと（Fig 5D/E）、(ii) 既見の組合せ数を増やすと精度が上がること（Fig 5F）、(iii) 事例（CBL+CNN1, DUSP9+ETS2）の定性的な再現（Fig 5B/C）、(iv) in silico 補完と解釈（Fig 5G–L）である。
- 薬剤組合せ（範囲外）: combosciplex の 5 OOD 組合せで、CPA が linear/random baseline より高い R²（HVG と top 50 DEG）を示したこと（Fig 3C、箱ひげ図、統計検定なし）。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（原著版=fbCPA、図の再現用=repro、新実装=newCPA） | github.com/facebookresearch/CPA ; github.com/theislab/cpa-reproducibility ; github.com/theislab/cpa | repro の clone は約 209 MB（ノートブックの出力を含む） |
| Processed data | 図に使った `Norman2019_prep_new.h5ad`（split1–25 を含む）の公開場所は**未確認**。候補 (a): fbCPA README の tarball `https://dl.fbaipublicfiles.com/dlp/cpa_binaries.tar`（datasets/ と pretrained_models/。HEAD で 16,301,711,360 bytes ≈ 16.3 GB, last-modified 2021-04-13）。ただし 2021-04 時点の版なので、split24/25 は含まれず、split2–14 の中身が Fig 5D（MSB 版）と同じかどうかも**未確認**。候補 (b): newCPA README の Google Drive フォルダ（`drive.google.com/drive/folders/1yFB0gBr72_KLLp1asojxTgTqgz6cwpju`）。中身とサイズは**未確認**。チュートリアル用の `Norman2019_normalized_hvg.h5ad` は別の前処理によるもの | 同左 | tarball 16.3 GB（全データセット込み）。Norman h5ad 単体は未確認（dense 換算で約 2.2 GB） |
| Pretrained weights | Fig 5D の `model_split{2..14}.pt` と `fig4_model.pt` は、ノートブック中ではクラスタ上のパス（/storage/groups/ml01/...）にあり、公開は**未確認**。fbCPA tarball の pretrained_models の中身も未確認 | — | 未確認 |
| Split files | 独立したファイルはなく、h5ad の obs 列（split1–25）に含まれる。split2–14 を作ったシャッフルは seed 非固定なので、h5ad がなければ再生成できない | — | — |
| Reported raw numbers (source data) | **なし**。MSB の補足は Appendix PDF と Peer Review File のみ。Fig4d.ipynb が読み込む `df_norman.csv` / `df_norman_wlinear.csv` はリポジトリに含まれていない | Europe PMC supplementaryFiles (PMC10258562) | — |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中**
- 主な障害:
  1. Fig 5D の split（split2–14）は seed なしのシャッフルで作られているので、図に使った h5ad を入手しなければ同じ split を再現できない。入手経路（16.3 GB tarball や Google Drive）に同じ版が入っているかは未確認。
  2. DEG 数が食い違っている（コード 20 vs キャプション 100）。
  3. linear baseline の入力 `single_perturb_ids` が未定義で、`str.contains` による部分一致の挙動も確定できない。
  4. Fig 5F のノートブックがない。
  5. 原著の数値がなく、図を目で読むしかない。
  6. fbCPA は依存バージョンを固定しておらず（requirements.txt に版指定なし）、seml/MongoDB/SLURM 前提のスクリプトで、conda 環境 `cpa_2` の定義も公開されていない。
- 必要計算資源の見積り: 原著の SLURM 設定は GPU 1 基、mem 50G、6 CPU、1 split あたり `max_minutes=240`（[repro] seml/norman_splits_config.yaml, norman_splits.py L72）。全組合せで学習したモデル（fig4_model）の学習時間記録は "Computation time: 166 min"（SuppFig_11.ipynb cell 8）。よって Fig 5D の 13 モデルは上限約 13×4 = 52 GPU 時間（逐次実行の場合）。VRAM は**未確認**（MLP で入力 5,000 次元、幅 512 なので小さいと見込まれるが、根拠となる記録はない）。ストレージは tarball を使う場合 16.3 GB 以上。
- 環境: 論文の Reagents and tools table には python v3.7, pytorch v1.10, scanpy v1.8, anndata v0.7 とある。ノートブックの実行記録は torch 1.10.0+cu102（=CUDA 10.2 ビルド）, scanpy 1.8.2, anndata 0.7.8, numpy 1.21.5, scipy 1.7.2–1.7.3, pandas 1.3.4–1.3.5, scikit-learn 1.0.2（SuppFig_11.ipynb cell 1–2; Fig4d.ipynb cell 1）。前処理時は scanpy 1.7.1, anndata 0.7.5, sklearn 0.24.1, python 3.7（Norman19.ipynb cell 0, 44 のパス）。新実装（原著の図には未使用）は python >=3.9,<3.11, torch >1.8,<=2.0.1, scvi-tools >=0.20.3,<1.0, lightning >=2.2,<2.3（[newCPA] pyproject.toml）。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single: **適用可能な見込み（条件付き）**。split2–14 では OOD は二重摂動のみで、単独 condition は train に含まれる。発現空間（log 正規化、5,000 HVG）で ctrl 平均 + (mean_A − ctrl) + (mean_B − ctrl) を計算し、同じ `r2_score`（全遺伝子/DEG）で評価できる。条件: (i) 131 組合せすべての構成遺伝子に単独 condition が存在すること（**未確認**）、(ii) "X+ctrl" と "ctrl+X" の 2 つの向きの単独 condition をどう統合するか（原著の linear baseline の扱いも未確認）、(iii) 原著の linear baseline（平均）とは別物なので、両方を並べて報告すること。split15–20、split23 も OOD は二重摂動のみなので、同じく適用できる見込み。
- Additive-Regression: **適用可能な見込み**。split2–14 では train に約 121 の二重摂動があり、単独と組み合わせて遺伝子の主効果を回帰で推定できる。split23（既見の組合せ 0）では単独のみの回帰になり、ほぼ Additive-Single と同じになる。
- 想定される適用不能条件: 単独 condition の細胞が極端に少ない遺伝子（Fig 5E が指摘する n<100 の問題）。DEG リストが入手できない場合（h5ad の uns に依存）。新実装チュートリアルの split（2 組合せのみ OOD）を「原著の benchmark」と誤って扱うこと。

## 18. Unconfirmed items（未確認事項）
1. Fig 5D の DEG 数（コード top 20 vs キャプション top 100）。
2. Fig4d.ipynb の `single_perturb_ids` の内容（遺伝子名か condition ラベルか）。それに伴う `str.contains` の部分一致（PTPN1/PTPN12, ZBTB1/ZBTB10）の影響。
3. 131 組合せの全構成遺伝子に単独 condition があるか。"X+ctrl"/"ctrl+X" の向きの扱い。
4. `Norman2019_prep_new.h5ad`（MSB 版、split1–25 を含む）の公開場所、サイズ、fbCPA tarball 版との同一性。
5. 学習済み split モデルの公開有無。
6. ハイパーパラメータ選択の基準（OOD を使ったかどうか）。論文の「100 trials」とコードの「200 samples」の食い違い。
7. Fig 5F のコード。Fig 5B/C に使った split。
8. Fig 5D の数値（中央値等）。図の画像は PMC/Europe PMC で入手できるが、数値は読み取っていない。
9. 箱ひげのひげの定義（キャプションは min/max、コードは showfliers=False の seaborn 既定）。
10. GPU VRAM の要件。
11. bioRxiv 版（2021）の Norman 解析の内容と、MSB 版との差。
12. repro リポジトリのライセンス。

## 19. Notes / candidate related papers / future research candidates
- **原著自身が、Norman では「baseline が CPA や linear と同程度」と報告している**ことは、RBA における重要な事前情報である。RBA で見るべき点は「優位性の主張が維持されるか」ではなく、「原著の linear baseline（平均）を Additive-Single（効果の和）に置き換えたとき、CPA との差がどうなるか」と「R² を delta 空間で評価したらどうなるか」である（Ahlmann-Eltze et al. 2025 の論点と関係する）。
- 指標は log 発現の絶対値に対する R² なので、ctrl の発現プロファイルを当てるだけでも高い値が出やすい（原著もこの趣旨の考察をしている）。Phase 1 では原著指標に加えて、参考として delta 指標を併記することを検討する（ただし原著の benchmark とは区別して報告する）。
- 新実装の Norman チュートリアルは、GEARS 系の split 列（`split_1..6`, `split_hardest`）を持つ別データを使っている。これは原著 Fig 5 とは別の評価系なので、RBA の再現対象には含めない（混同に注意）。
- 候補論文: chemCPA（Hetzel et al. 2022, NeurIPS。薬剤のみ）、MultiCPA（Inecik et al.。多モーダル）、GEARS（Roohani et al. 2023。Norman で CPA と比較）。GEARS 論文の CPA 実装と設定は、原著の設定と別物として扱う必要がある。
- Peer review（[PRF]）では、Norman の相互作用ラベルを Norman 原著の推薦系と比較するよう求められた。著者は、相互作用の注釈は CPA ではなく Norman の線形モデルで行ったと回答している。

## 20. Sources consulted
- 論文全文: PMC10258562（BioC JSON: `https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json/PMC10258562/unicode`、OAI-PMH XML）、PubMed 37154091
- Supplementary: Europe PMC `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10258562/supplementaryFiles`（MSB-19-e11517-s002.pdf = Appendix, s001.pdf = Peer Review File）
- bioRxiv 10.1101/2021.04.14.439903（検索結果の URL のみ。本文は未取得）
- github.com/theislab/cpa-reproducibility @ d5d1e56: preprocessing/Norman19.ipynb, seml/norman_*.py|yaml, notebooks/figure4/Fig4d.ipynb, notebooks/SuppFig_11.ipynb, notebooks/figure4/figure4_01_embedding.ipynb
- github.com/facebookresearch/CPA @ 50e283a: README.md, requirements.txt, cpa/api.py（evaluate_r2 L1332–1429, evaluate_r2_benchmark L1473–）, cpa/train.py（evaluate_r2 L117–, evaluate L199–241）, cpa/helper.py（rank_genes_groups_by_cov L45–130）, scripts/run_sweeps.sh
- github.com/theislab/cpa @ fbd7c02: README.md, pyproject.toml, docs/installation.rst, docs/tutorials/Norman.ipynb
- HTTP HEAD: https://dl.fbaipublicfiles.com/dlp/cpa_binaries.tar（content-length 16301711360）
