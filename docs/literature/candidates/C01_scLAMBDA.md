# C01 scLAMBDA — Literature Audit (Phase 0, 候補論文)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
>
> 略記:
> - [Main] = bioRxiv preprint v1 本文 PDF（posted 2024-12-08, 26 pp, `https://www.biorxiv.org/content/10.1101/2024.12.04.626878v1.full.pdf`）。行番号 "L123" は PDF 左端の行番号。
> - [SI] = Supplementary Information（bioRxiv media-1.pdf、Europe PMC `PMC11643044/supplementaryFiles` 経由で取得。Supp. Figs 1–10, Supp. Tables 1–3）
> - [code] = github.com/gefeiwang/scLAMBDA @ a5be849（2026-03-20 HEAD）。`sclambda/` 以下。行番号はこのコミット時点。
> - [code@preprint] = 同リポジトリの preprint 公開直後のコミット 1916031（2024-12-11）。本監査では中身は読んでいない（HEAD のみ精読）。
> - [NB] = `demos/Norman_tutorial.ipynb`（[code] 内、保存済み出力つき）
> - 著者の bioRxiv API / PubMed / Crossref 照会結果は §20。

## 0. Inclusion decision（対象判定）

| # | 基準 | 判定 | 根拠 |
|---|---|---|---|
| 1 | 同一細胞内の 2 遺伝子以上の摂動を扱う | **満たす** | 2 遺伝子摂動の埋め込みを p_ab = p_a + p_b として扱う（[Main] Methods "The model of scLAMBDA" L335–337; [code] model.py L379–391）。Norman CRISPRa の 130 two-gene perturbations を使用（[Main] L197–199） |
| 2 | 未観測の組合せを予測する | **満たす** | GEARS 型 split で test に 0/2, 1/2, 2/2 seen の 2 遺伝子組合せを置く（[Main] Fig. 5a, L228–230, Methods "Data splitting" L414–418; [code] utils.py `get_simulation_split` L78–119） |
| 3 | 予測対象がトランスクリプトーム | **満たす** | top 5,000 HVG の単一細胞発現を生成・予測（[Main] Methods "Model training details" L394; Fig. 5 legend "using highly variable genes"） |
| 4 | 原著自身が実データで定量評価 | **満たす** | Fig. 5b–f（PCC_delta, W2、カテゴリ別、10 random splits）、Supp. Fig. 5（DEG 版）、Fig. 6a（GI スコア RMSE） |

- 区別: scLAMBDA は「**原著論文自身が多重遺伝子摂動予測を評価している手法**」に該当（後発研究による転用ではない）。タイトル自体が "multi-gene perturbation responses"。
- **結論: 採用推奨（include）**。ただし原著は査読前 preprint（§1）。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Modeling and predicting single-cell multi-gene perturbation responses with scLAMBDA | [Main] p.1 |
| Authors | Gefei Wang, Tianyu Liu, Jia Zhao, Youshu Cheng, Hongyu Zhao（Yale Univ., corresponding: Hongyu Zhao） | [Main] p.1; bioRxiv API |
| Year / Venue | 2024 / bioRxiv（category: bioinformatics, type "new results"）。**査読済み版は確認できず**（2026-12-10 時点） | bioRxiv API `details`（version "1" のみ）および `pubs`（"no articles found for published version"）; PubMed 39677694 は source=bioRxiv; Crossref relation 空 |
| DOI | 10.1101/2024.12.04.626878 | [Main] header |
| Preprint (if any) | 本体が preprint（v1, posted 2024-12-08, CC-BY-NC-ND 4.0）。PMC11643044 / PubMed 39677694 / Europe PMC PPR951493 に収載 | [Main] header; NCBI esummary |
| Official code | https://github.com/gefeiwang/scLAMBDA（PyPI 配布は未確認; README は git clone + conda env を指示） | [Main] Code availability L451–452; [code] README.md |
| Code license / last commit | GPL-3.0（LICENSE, GitHub API）/ HEAD a5be849 2026-03-20。リポジトリ作成 2024-09-06。preprint 後も 2025-07, 2025-11（"Add an option to predict target gene expressions" = `use_tg_coord`）, 2026-01（Apple MPS 対応, multi-cell-line `Model_context`）と更新あり。tag/release は未確認（未調査） | GitHub API commits |

## 2. Method overview（提案手法の概要）
- VAE 型生成モデル。basal 潜在変数 z ~ N(0, I_d)（Encoder_cell(x) で事後近似）と、摂動埋め込み p を Encoder_perturb で写した salient 表現 s を **加算** し、Decoder_cell(z + s) で発現を生成（[Main] Methods "Latent variable modeling" L339–352; [code] networks.py `Net`）。
- 摂動埋め込み p は遺伝子名から LLM 由来の埋め込み（既定: GenePT, GPT-3.5 系 text-embedding-3-large, 3,072 次元）。**2 遺伝子は p_a + p_b の和**（[Main] L335–337; [code] model.py L379–391; [NB] cell 10 出力 "3072-dimentisonal"）。
- 正則化: (i) p の再構成デコーダ D_perturb、(ii) MINE による I(z; s) 最小化（λ_MI = 200）、(iii) p への FGSM 型 adversarial example（ε = 0.001‖p‖）（[Main] L355–386; [code] model.py L442–446, L548–563）。
- 学習データは発現から control 平均を差し引いたもの（[code] model.py L406–412）。予測は control 細胞を encoder に通す `predict`、または z を事前分布から引く `generate`（[code] README; model.py `predict`, `generate`）。

## 3. Original claims（多重摂動予測に関する主張）
- Abstract: "scLAMBDA consistently outperformed state-of-the-art methods in predicting perturbation outcomes ... demonstrated robust generalization to unseen target genes and perturbations"。
- Introduction L58–59: "scLAMBDA demonstrated superior performance over existing methods in predicting the effects of both single-gene and two-gene perturbations."
- Norman 全体: "scLAMBDA demonstrated superior overall prediction accuracy, achieving the highest average PCC=0.664 and lowest average W2 = 13.228 on highly variable genes. GenePert followed with an average PCC of 0.635, while scGPT achieved the second lowest W2 of 13.912 (Fig. 5b)."（[Main] L232–235）
- カテゴリ別: "For each individual category, scLAMBDA outperformed other methods in both PCC and W2 metrics on highly variable genes (Fig. 5c-f)." 2 遺伝子 0/1/2 seen の平均 PCC = 0.593, 0.718, 0.850（[Main] L236–240）。
- GI: "scLAMBDA achieved the lowest mean RMSE for these scores"（magnitude, model fit, singles-to-double similarity; 2/2 seen のみ）（[Main] L263–268, Fig. 6a）。
- 線形モデル GenePert は GI magnitude を ≈0.819 に偏らせると理論的に指摘（[Main] L269–285, Fig. 6b–c, Supp. Figs 8–9）。
- 注: 著者は Introduction で "foundation models for perturbation prediction have yet to demonstrate consistently better performance than simple baselines [19, 20]"（ref 20 = Ahlmann-Eltze et al. bioRxiv 2024）と引用している（[Main] L47–49）が、自身の比較には単純ベースラインを含めていない（§13）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Fig. 5b**（主対象） | 全 test perturbation（単独 unseen + 2 遺伝子 3 カテゴリ）の総合 | Norman 2019 | PCC_delta（HVG 5,000）, W2（HVG） | GEARS, scGPT, GenePert（**加法モデル無し**; 図目視） |
| **Fig. 5d / 5e / 5f** | 2 遺伝子 0/2 seen / 1/2 seen / 2/2 seen | Norman | 同上 | 同上 |
| Fig. 5c | 単独 unseen（0/1 seen） | Norman | 同上 | 同上 |
| Supp. Fig. 5a–e | Fig. 5b–f の top DEG 版 | Norman | PCC_delta on DEGs, W2 on DEGs | 同上 |
| **Fig. 6a** | GI スコア（magnitude, model fit, singles-to-double similarity）の RMSE、2/2 seen の test 組合せのみ | Norman | RMSE | GEARS, scGPT, GenePert（凡例の手法一覧は図目視未実施 → 比較手法の正確な集合は未確認） |
| Fig. 6b–c, Supp. Fig. 9 | 予測 vs 真の magnitude / 係数 c_a, c_b（10 replicates） | Norman | 散布図 | scLAMBDA, GenePert |
| Fig. 6d | 全ペアの GI マップ（全データ学習、真値なし） | Norman | 定性 | なし |
| Supp. Fig. 6 | Ablation（λ_MI=0, ε=0, 両方 0） | Norman | PCC_delta, W2（HVG） | ablated scLAMBDA |
| Supp. Fig. 7 | 遺伝子埋め込みの比較（GenePT, scGPT, HyenaDNA, DNABERT-2） | Norman | PCC_delta, W2（HVG） | — |
| Supp. Fig. 10 | 計算時間・ピークメモリ | Norman | hour, GB | GEARS, scGPT, GenePert |

単独摂動のみの評価: Fig. 2 / Supp. Figs 1–3（Adamson 2016）, Fig. 3 / Supp. Fig. 4（Replogle 2022 RPE1）。RBA の主対象外。
報告値は図（箱ひげ）と本文の平均値のみ。表形式の数値（source data）は無い（[Main], [SI] に該当表なし）。

## 5. Datasets
| Dataset | 取得元 | 摂動方式 | 細胞種 | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019（主対象） | GEO GSE133344（[Main] Data availability）。著者前処理済: Google Drive `adata_norman_preprocessed.h5ad` | CRISPRa Perturb-seq | K562 | 104 | 130（2 遺伝子） | 111,122（[NB] cell 10 出力; ctrl 込み, 235 conditions） | h5ad 2.52 GB + 埋め込み pickle 791.4 MB（Drive フォルダ表示, 2024-12-12） | [Main] L197–199, L287; [NB] cell 3–4, 10; Drive folder |
| Adamson et al. 2016（単独のみ） | GSE90546 | CRISPRi | K562 | 86 genes | 0 | 未確認 | 未確認（前処理済データ公開は未確認） | [Main] L113–114, Data availability |
| Replogle et al. 2022 RPE1 essential（単独のみ） | [Main] Data availability は GSE146194 と記載するが、これは Replogle **2020** の accession であり、本文参照 [35] の 2022 Cell 論文と食い違う → 実際に使ったファイルは未確認 | CRISPRi | RPE1 | 2,393 | 0 | 未確認 | 未確認 | [Main] L167–168, L449 |

- Norman の「単独 104 / 2 遺伝子 130」は GEARS 版（131 combos）と 1 件異なる。差分の理由（どの combo が除外されたか）は未確認。
- 前処理済 h5ad の作成元（GEARS Dataverse 版か GEO 生データからか）は未確認（作成スクリプト非公開）。

## 6. Preprocessing
- 遺伝子フィルタリング: 全細胞で top 5,000 HVG（[Main] L394）。HVG の flavor・被摂動遺伝子の追加有無は未確認。
- 正規化・変換: 入力は "logarithmized data"（[code] README Preprocessing）。target sum・log 底は未確認（前処理スクリプト非公開）。
- HVG数 / 遺伝子数: 5,000（[Main] L394; [SI] Supp. Table 1 入力 5,000）。
- その他: モデル内部で全 ctrl 細胞の平均を差し引く（[code] model.py L406–412）。GI スコア計算は "highly variable genes with a minimum of 100 counts and expression in at least three cells" に限定（[Main] L433–434）。

## 7. Data split
- 方式: GEARS simulation split の移植（[Main] Methods "Data splitting" L414–419: "we followed the GEARS protocol"; [code] utils.py L9–12 コメント "from or modified based on GEARS dataset spiltting", `data_split` L14–63, `get_simulation_split` L78–119）。
  1. 被摂動遺伝子の 75% を train gene とする（`train_gene_set_size=0.75`）。
  2. train gene の単独 → train、残りの単独 → test（unseen_single）。
  3. 片方のみ train gene の combo → test（combo_seen1）、両方非 train → test（combo_seen0）、両方 train gene の combo の 25% → test（combo_seen2）。
  4. train 部分に同手続きを 0.9 / 0.9 で再適用して val を作成（utils.py L30–32）。ctrl は train。
- 命名: コードの `combo_seen0/1/2` = 論文 Fig. 5a の "0/2 seen, 1/2 seen, 2/2 seen"（GEARS と異なり、**scLAMBDA では名前と "seen" 数が一致**）。単独 unseen = "0/1 seen"。
- train/val/test の構成例（split seed 0, [NB] cell 7–8 出力）: val に combo_seen1 7 件, combo_seen2 5 件, unseen_single 8 件。test の combo_seen0 は 10 件（IRF1+SET 等）。test 各カテゴリの件数全体は出力が切れており未確認。
- 単独摂動が train に含まれるか（Additive-Single 適用可能性）:
  - 2/2 seen（combo_seen2）: 両遺伝子は first-stage の train gene。ただし **second-stage の train/val 分割で train gene の約 10% が val 側に移る**ため、test combo の構成単独摂動の一部が train ではなく val にある可能性（utils.py L30–32 の再帰呼び出しより。GEARS と同構造）。また "train gene" は combo 中の出現でも判定され、当該遺伝子の単独 condition の実在は保証されない（utils.py L83–91: 単独 train は `intersect1d(..., unique_perts)` で実在分のみ）。実件数は未確認。
  - 1/2, 0/2 seen: 少なくとも一方の単独が train に無い → Additive-Single は適用不能。
- seed / 反復: "ten random dataset splits"（Fig. 5 legend）。split 関数の seed 引数は `seed=n_split`（[NB] cell 4 で `n_split = 0`）だが、論文で使った seed 値が 0–9 かは未確認。モデル側 seed は既定 1234（[code] model.py L334）。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS | 未確認（[Main] Methods に設定記載なし） | [Main] L115–117, Fig. 5 |
| scGPT | 未確認（fine-tuning 設定の記載なし） | 同上 |
| GenePert（GenePT 埋め込み + ridge 回帰、平均効果を予測） | 未確認。W2 計算のため GEARS 同様に予測平均変化を control 細胞の部分集合に加算（[Main] L130–132） | [Main] L130–132, L443–445 |
| 加法モデル / no-perturbation / mean baseline | **無し** | Fig. 5 目視; [Main] 全文検索 |

- ベースラインの実行スクリプトは [code] に含まれない（リポジトリのファイル一覧: sclambda/{model,networks,utils}.py と demos 2 notebook のみ）。

## 9. Hyperparameters of the proposed method
- 論文記載（[Main] "Model training details" L393–399）: batch 500, 200 epochs, Adam lr 5e-4, StepLR γ=0.2 / 30 epochs, (β1, β2)=(0.9, 0.999), latent d=30, λ_MI=200。ε=0.001‖p‖（L386）。
- コード既定（[code] model.py `Model.__init__` L324–339, `train` L456–465）: 上記と一致。hidden 512（[SI] Supp. Tables 1–3 と一致）、sigma_x_sq=1、MINE optimizer weight_decay 1e-4。
- モデル選択: 10 epoch ごとに val perturbation の PCC_delta（全遺伝子、control 細胞を encoder に通した予測平均）を計算し最大のモデルを採用（[Main] L412–413; [code] model.py L566–600）。
- ハイパーパラメータの探索方法: 未確認（記載なし）。
- preprint 後に追加された `use_tg_coord`（被摂動遺伝子自身の発現を別ヘッドで予測）は既定 False。論文の結果がこのオプション無しで得られたことは、追加時期（2025-11）から推測されるが明示はなく未確認。

## 10. Metrics
| 指標 | 定義 | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| PCC_delta（主指標） | corr(x̄'_a − x̄_ctrl, x̄_a − x̄_ctrl)、x̄_ctrl は全 control 平均 | HVG 5,000（Fig. 5）/ top-20 DEG（Supp. Fig. 5） | 摂動ごと → カテゴリ内平均 → 10 splits の箱ひげ | [Main] L400–404, Fig. 5 legend; [NB] cell 13 |
| W2（2-Wasserstein） | 予測細胞と真の細胞から各 n=100 細胞をサンプルし、二乗ユークリッドコストの最適輸送（POT） | HVG / top-20 DEG | 同上 | [Main] L405–409, ref [30] |
| top-20 DEG | Scanpy t-test による摂動ごと上位 20（[Main] L135–136 は単独の文脈で記述。Norman での DEG 定義も同一かは未確認） | — | — | [Main] L135–136 |
| GI scores RMSE | Norman 2019 式 δx̄_ab = c_a δx̄_a + c_b δx̄_b + e を回帰（回帰手法の詳細 = OLS か Theil-Sen かは未確認）。magnitude, model fit (dcor), singles-to-double similarity (dcor) の真値と予測値の RMSE | HVG のうち counts ≥100 かつ ≥3 細胞で発現 | 2/2 seen の test combo のみ、replicate ごと | [Main] L259–268, L428–439 |

- 注 1: 予測細胞の作り方（`predict` = control 細胞入力 か `generate` = prior サンプリング か）が論文の数値でどちらかは未確認。[NB] cell 13 の評価例は `generate` を使用。
- 注 2: PCC_delta の真値側 `pert_delta[i]` は全データ（test 含む）の当該摂動平均 − ctrl 平均（[code] model.py L436–440）。これは評価用の参照で、学習 dataloader には train 分割のみが入る（L421, L430–434）。
- 注 3: 平均を出力しない GEARS/GenePert の W2 は control 細胞の分散をそのまま継承するため、W2 は分布生成型モデルに構造的に有利な指標（[Main] L129–132 で著者も GEARS/GenePert は平均予測向けと明記）。

## 11. Replicates, seeds, statistical tests
- 10 random dataset splits（Fig. 2, 3, 5 legend; Supp. Figs）。error 表示は箱ひげ（Fig. 5 画像目視）。
- 統計検定: 記載なし（[Main] 全文で検定に関する記述を確認できず）→ 優位性は平均値比較のみ。
- モデル初期化 seed の反復は無し（split ごとに 1 回学習と読めるが明記なし → 未確認）。

## 12. Ablations
- 内容: λ_MI=0, ε=0, λ_MI=ε=0（Supp. Fig. 6, Norman, HVG, 10 splits）。埋め込み源の比較（Supp. Fig. 7）。
- 非加法効果を学習する構成要素を除いた比較の有無: **無し**。組合せは埋め込み空間で p_a + p_b としたうえで非線形 encoder/decoder を通す設計であり、「出力空間で単独効果を足す」構成との比較は行われていない（Supp. Fig. 6 の項目一覧より）。ablation は 2 遺伝子カテゴリ別には示されていない（Supp. Fig. 6 は総合のみ）。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和）/ no-perturbation / mean baseline との比較: **無し**（Fig. 5, Supp. Fig. 5, Fig. 6a の比較手法は scLAMBDA, GEARS, scGPT, GenePert のみ）。
- 関連: GI 解析で GenePert（GenePT 埋め込みの和を正規化して ridge 回帰）の magnitude が理論値 ≈0.819 に集中することを示した（Fig. 6c）が、これは加法 baseline との比較ではない。
- 著者は ref [20]（Ahlmann-Eltze et al. bioRxiv 2024; 本研究の出発点の preprint 版）を引用している（[Main] L47–49, L497–498）。

## 14. Basis of superiority claim
- Norman の Fig. 5b–f で、全体・各カテゴリとも scLAMBDA の平均 PCC_delta が最大かつ平均 W2 が最小（[Main] L232–240）。
- Fig. 6a で GI スコアの平均 RMSE が最小（[Main] L266–268）。
- 判断は 10 splits の平均値の大小によるもので、統計検定・効果量の基準は示されていない（§11）。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（GPL-3.0）。モデル本体・split 関数・Norman チュートリアル | https://github.com/gefeiwang/scLAMBDA | 3.6 MB（shallow clone） |
| Processed data | Norman のみ公開（Google Drive）。Adamson / Replogle の前処理済データは未確認 | https://drive.google.com/drive/folders/1koperOkF4SfGt9aJgJ1yiQnmDY6zKvLV | h5ad 2.52 GB |
| Gene embeddings | GenePT 埋め込み（`GPT_3_5_gene_embeddings_3-large.pickle`）を同 Drive で公開 | 同上 | 791.4 MB |
| Pretrained weights | 未公開（確認範囲で該当なし） | — | — |
| Split files | 未公開。`data_split(adata, seed=n)` で再生成可能だが論文の seed 値は未確認 | [code] utils.py | — |
| Reported raw numbers | 無し（図と本文平均値のみ） | — | — |
| ベースライン実行・評価・図作成コード | 未公開 | — | — |

## 16. Reproducibility assessment（Phase 0 時点）
- 再現の見込み: **中**。
- 主な障害:
  1. 論文図の評価スクリプト（W2, DEG, GI, ベースライン実行）が非公開。PCC_delta は [NB] cell 13 で再構成可能。
  2. 10 splits の seed 値、`predict`/`generate` のどちらで評価したか、ベースラインの設定が未記載。
  3. preprint 後にコードが改変されている（2025-07〜2026-03）。preprint 時点の 1916031（2024-12-11）を使うべきかの判断が必要。
  4. 前処理済 h5ad の作成手順が非公開（Norman 130 combos の除外理由不明）。
  5. 査読前のため、改訂版で条件が変わる可能性。
- 必要計算資源の見積り:
  - GPU: [NB] cell 10 出力で 200 epochs 約 7 分 11 秒（使用 GPU 機種は未確認）。Supp. Fig. 10 に時間・メモリの棒グラフがあるが数値の読み取りは未実施（未確認）。
  - VRAM（推定、コードからの読み取り）: train の発現行列（float32, ~10 万細胞 × 5,000 未満）と細胞ごとの 3,072 次元摂動埋め込みを丸ごと GPU に載せる（[code] model.py L392, L430–434）。111,122 × 3,072 × 4 B ≈ 1.4 GB、111,122 × 5,000 × 4 B ≈ 2.2 GB の規模 → L40S 48GB で十分と見込む（実測は未確認）。
  - RAM: h5ad 2.52 GB + 埋め込み 0.79 GB を読込み、さらに密行列化・コピーが発生（model.py L412 で `adata.X` を減算）。数十 GB 未満と推定、実測未確認。
  - ストレージ: 約 3.4 GB（Norman h5ad + 埋め込み）+ 10 splits のチェックポイント（1 個あたりのサイズは未確認; パラメータ数は SI Tables 1–3 から encoder/decoder 合計で数百万 + 摂動 encoder 分）。
  - ベースライン（GEARS, scGPT, GenePert）を原著条件で再実行する場合は別途資源が必要（scGPT は事前学習重みが必要）。
- 環境（原著指定）: `environment.yml` は python>=3.7, pytorch>=1.6.0 かつ <=1.13.1, scanpy>=1.7.2, anndata>=0.7.6, pandas==1.1.5, numpy>=1.19.0, umap-learn>=0.4.6, numba>=0.49.1, matplotlib<3.7, scikit-learn>=1.3.0, scipy>=1.10.1, tqdm。CUDA バージョンの指定は無し（未確認）。[NB] の実行環境は python3.8 の conda env（出力のパス `~/.conda/envs/pytorch1/lib/python3.8/`）。
  - 注: pandas==1.1.5 と scikit-learn>=1.3.0 / scipy>=1.10.1 は同時に満たしにくく（後者は python>=3.8 かつ新しい pandas を想定）、環境構築時に調整が必要になる可能性。
  - 依存に POT（最適輸送）は含まれない。W2 評価は論文で POT 使用と記載（ref [30]）だが、評価コードが非公開のため環境ファイルに現れない。

## 17. Additive baseline applicability（Phase 0 時点の見込み）
- **Additive-Single**（control 平均 + 学習データ中の単独効果の和）:
  - 2/2 seen（combo_seen2）: 原則適用可能。ただし §7 の通り、構成遺伝子の単独摂動が val 側に落ちている場合があるため、「train のみ」に限定すると一部 combo で適用不能になる可能性。実件数は split 再生成後に確認が必要。
  - 1/2 seen, 0/2 seen: 適用不能（片方または両方の単独効果が学習データに無い）。原著の主張の中核はこれらのカテゴリにあるため、**Additive-Single は Fig. 5f（2/2 seen）と Fig. 6a（2/2 seen の GI）に限定した比較**になる。
  - 単独 unseen（0/1 seen）カテゴリにも適用不能。
- **Additive-Regression**（train の単独 + combo から遺伝子主効果を回帰）:
  - train に combo_seen2 の 75% と train gene の単独が含まれるため、train gene については主効果を推定可能 → 2/2 seen に適用可能。
  - 1/2, 0/2 seen は未観測遺伝子の主効果が推定できないため適用不能（LLM 埋め込み等の外部情報を使わない限り）。これは scLAMBDA の「埋め込みによる未観測遺伝子への外挿」という主張点そのものであり、加法モデルは原理的に競合しない。
- 想定される適用不能条件: 上記のほか、(i) 前処理済 h5ad が入手できない場合、(ii) 評価が `generate`（prior サンプリング）ベースだった場合に W2 の比較条件を加法モデルに対してどう定義するか（加法モデルは平均のみを与えるため、GEARS/GenePert と同様に control 細胞へ加算する扱いが必要。これは原著が GenePert に適用した扱い（[Main] L130–132）と同一にできる）。
- 評価指標の性質: PCC_delta（平均ベース）では加法モデルが競合しうる。W2 は分布生成能力を測るため、control 細胞に平均を足すだけの加法モデルは原理的に不利（GEARS/GenePert と同じ不利）。**主解析は原著の両指標を維持し、指標の構造的性質は考察で区別して記録する**。

## 18. Unconfirmed items（未確認事項）
1. 査読済み版の有無（2026-12-10 時点で bioRxiv API / PubMed / Crossref いずれも未掲載。v2 以降の preprint も bioRxiv API 上は存在せず v1 のみ）。
2. Fig. 5 / Fig. 6 の数値（図の箱ひげの読み取りは未実施。本文に記載のある平均値のみ記録）。Fig. 6a の比較手法の正確な集合。
3. 10 splits の seed 値、および論文結果が `predict` と `generate` のどちらで得られたか。
4. ベースライン（GEARS, scGPT, GenePert）のハイパーパラメータ・バージョン・fine-tuning 設定。
5. Norman 前処理の詳細（正規化の target sum、HVG の flavor、104 単独 / 130 combos の選定基準、GEARS の 131 combos との差分）。
6. Replogle データの accession 不整合（Data availability の GSE146194 は Replogle 2020、本文参照 [35] は Replogle 2022 Cell）。RBA の主対象（Norman）には影響しないが記録。
7. preprint 時点のコード（1916031, 2024-12-11）と HEAD（a5be849, 2026-03-20）の差分。本監査は HEAD のみ精読。
8. Supp. Fig. 10 の計算時間・メモリの具体値（図の軸読み取り未実施）。
9. モデル初期化 seed の反復有無、統計検定の有無（本文に記載を確認できず、「無し」と判断したが明示的な否定記述も無い）。
10. 学習時の DEG フィルタや遺伝子重み付けの有無（`Model` では `gene_weight` は `Model_context` 側のみに存在するように見えるが、全経路の確認は未実施）。

## 19. Notes / candidate related papers / future research candidates
- 本手法は 2 遺伝子を埋め込みの**和** p_a + p_b で表現する。これは「埋め込み空間での加法」であり「発現空間での加法」ではない。RBA の加法ベースラインとは別概念だが、非加法効果をどこで獲得しているかを議論する際の重要な設計上の特徴。
- 2/2 seen での PCC 0.850 に対し 0/2 seen で 0.593（[Main] L238–240）と、著者自身が「組合せ中の既知単独効果が多いほど精度が上がる」と述べている。これは加法的寄与の大きさを示唆する記述として記録する（著者はこの解釈を主張していない）。
- GenePert（Chen & Zou, bioRxiv 2024）は GenePT 埋め込み + ridge 回帰の線形手法で、Norman の多重摂動でも評価されている。RBA の候補論文として別途検討の価値あり（本監査の対象外）。
- scLAMBDA が単純ベースライン（no-perturbation, mean, additive）を一切含めていないことは、RQ3（優位性の主張が維持されるか）の典型例となる。
- 既存監査 02_GEARS.md と同じ Norman データ・同じ split 設計（GEARS 由来）を使うため、データとスプリット生成コードの一部を共有できる可能性がある。ただし前処理済 h5ad は別物（scLAMBDA 独自の Drive 配布）であり、**原著の条件を維持するため統合してはならない**。

## 20. Sources consulted
- bioRxiv preprint v1 PDF: https://www.biorxiv.org/content/10.1101/2024.12.04.626878v1.full.pdf （ローカル: `/tmp/claude-1000/s/183012991968/scratchpad/C01_scLAMBDA/v1.pdf`, テキスト化 `v1.txt`）
- Supplementary Information: Europe PMC `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11643044/supplementaryFiles` 内 `media-1.pdf`（ローカル: `.../supp/media-1.pdf`, `media-1.txt`）。Fig. 5 本体画像は同 zip の `nihpp-2024.12.04.626878v1-f0005.jpg`。
- bioRxiv API: `https://api.biorxiv.org/details/biorxiv/10.1101/2024.12.04.626878`（version 1 のみ, published: "NA"）、`https://api.biorxiv.org/pubs/biorxiv/...`（published version 無し）。
- NCBI esummary (PubMed 39677694): source = bioRxiv。PubMed の "scLAMBDA" 検索結果は本 preprint 1 件のみ（他 1 件は無関係の多発性硬化症論文）。
- Crossref `https://api.crossref.org/works/10.1101/2024.12.04.626878`: relation 空（is-preprint-of なし）。
- GitHub: `git clone --depth 1 https://github.com/gefeiwang/scLAMBDA.git` @ a5be849（ローカル: `.../scLAMBDA/`）。GitHub API で commit 履歴・license・作成日を取得。
- Google Drive 配布フォルダのファイル一覧（WebFetch）: `adata_norman_preprocessed.h5ad` 2.52 GB, `GPT_3_5_gene_embeddings_3-large.pickle` 791.4 MB（いずれも 2024/12/12）。
- 本監査では bioRxiv 本体サイトは Cloudflare により直接取得不可の箇所があり、PDF は直 URL、SI は Europe PMC 経由で取得した。
