# 07 AIDO.Cell (GenBio AI) — Literature Audit (Phase 0)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
>
> 略記: [P] = Ho et al. bioRxiv 10.1101/2024.11.28.625303 v1 本文PDF（pdftotextで読解）。[MG] = github.com/genbio-ai/ModelGenerator（commit bda6f2d, 2026-08-19, `git clone --depth 1` で閲覧）。[SF-GEARS] = github.com/biomap-research/scFoundation の `GEARS/` ディレクトリ（AIDO.Cellが「同じ定式化に従った」と述べる比較元）。
> 注意: 2025年以降、AIDO.Cell は「GB.Cell」に改名されている（HF `genbio-ai/AIDO.Cell-*` は `genbio-ai/GB.Cell-*` へ 307 リダイレクト; [MG] `modelgenerator/backbones/__init__.py` L617-619 の alias `aido_cell_* -> gb_cell_*`）。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Scaling Dense Representations for Single Cell with Transcriptome-Scale Context（NeurIPS workshop版のタイトルは "...for Single Cell Gene Expression with Transcriptome-Scale Context"） | [P] 表紙; neurips.cc/virtual/2024/102812 |
| Authors | Nicholas Ho, Caleb N. Ellington, Jinyu Hou, Sohan Addagudi, Shentong Mo, Tianhua Tao, Dian Li, Yonghao Zhuang, Hongyi Wang, Xingyi Cheng, Le Song†, Eric P. Xing†（GenBio AI / MBZUAI / CMU / UW） | [P] p.1; bioRxiv API |
| Year / Venue | 2024; bioRxiv preprint（v1, posted 2024-12-03）。NeurIPS 2024 Workshop on AI for New Drug Modalities（HF model card の BibTeX booktitle; [P] p.1 脚注 "38th Conference on NeurIPS 2024"）。**査読付きジャーナル版は確認できず**（Crossref タイトル検索で posted-content のみヒット、bioRxiv API で "published": "NA"、2026-12-10時点） | bioRxiv API details; Crossref; HF GB.Cell-100M README |
| DOI | 10.1101/2024.11.28.625303 | bioRxiv API |
| Preprint (if any) | 上記が preprint そのもの（v1のみ）。CMU掲載PDF（cs.cmu.edu/~epxing/papers/2025/AIDO.Cell.pdf）は bioRxiv v1 と同一内容（テキストdiffでヘッダ以外差分なし） | 本監査で比較 |
| Official code | 論文記載: https://github.com/genbio-ai/AIDO（現在 genbio-ai/Research-Overview へ 301 リダイレクト）。実コード: https://github.com/genbio-ai/ModelGenerator（`experiments/GB.Cell/`, `huggingface/gb.cell/`）。**AIDO.Cell+GEARS（Table 4）の実装コードは公開されていない**（後述） | [P] Abstract; [MG] |
| Code license / last commit | GenBio AI Community License（[MG] `LICENSE`）; 重みも同ライセンス（HF card）。`huggingface/gb.cell/pyproject.toml` は "Apache-2.0" と記載（ライセンス表記に不一致あり）。ModelGenerator 最終コミット bda6f2d (2026-08-19) | [MG] |

## 2. Method overview（提案手法の概要, 3–6行）
AIDO.Cell は encoder-only の dense Transformer（LayerNorm + SwiGLU, dropoutなし）で、19,264遺伝子の全トランスクリプトームを truncation なしで入力とする単一細胞基盤モデル（3M/10M/100M/650M）。連続発現値は xTrimoGene/scFoundation の auto-discretization で埋め込み、scFoundation と同じ read-depth-aware (RDA) masked MSE 目的で 5,000万細胞に事前学習（[P] §2.1–2.3, Table 1–2）。FlashAttention-2 + bf16 + Megatron-LM Core によるデータ並列で学習。摂動予測では AIDO.Cell(100M) の遺伝子ごと潜在表現で GEARS のノードをパラメータ化し、単独/組合せ遺伝子摂動の発現変化を予測する（[P] §3.4）。すなわち**摂動予測専用手法ではなく、GEARS の入力表現を差し替える「FM+GEARS」構成**。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの。可能なら原文を短く引用）
- Abstract: "AIDO.Cell (100M) achieves state-of-the-art results in tasks such as zero-shot clustering, cell-type classification, and perturbation modeling."（[P] Abstract）
- §3.4: "AIDO.Cell takes as input a cell and provides a latent representation for each gene in the cell. This representation is used to parameterize the nodes of GEARs and make predictions on changes in gene expression from single or combinations of genetic perturbations."
- §3.4: "We found that AIDO.Cell reaches SOTA performance, outperforming GEARs, and achieves comparable scores to scFoundation over a short hyperparameter search."
- 注: Table 4 では 1/2 Unseen, 2/2 Unseen 列で scFoundation+GEARS の方が MSE が低い（0.192 < 0.201, 0.216 < 0.232）。つまり「SOTA」主張は列により成立しない。著者自身は "comparable" と表現。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| [P] Table 4 (§3.4, p.8) "MSE on Differentially Expressed Genes in the Norman et al. Dataset" | 4カテゴリ別 MSE。列: "1 Unseen", "0/2 Unseen", "1/2 Unseen", "2/2 Unseen" | Norman et al. (2019) K562 CRISPRa（GEARS/scFoundation 処理版と推定、下記§5） | MSE on DEGs（DEG数・定義は本文に記載なし） | AIDO.Cell(100M)+GEARS, scFoundation(100M)+GEARS, Baseline(GEARS) |

Table 4 の数値（[P] Table 4, 転記）:

| Model | 1 Unseen | 0/2 Unseen | 1/2 Unseen | 2/2 Unseen |
|---|---|---|---|---|
| AIDO.Cell (100M) + GEARs | 0.187 | 0.118 | 0.201 | 0.232 |
| scFoundation (100M) + GEARs | 0.189 | 0.129 | 0.192 | 0.216 |
| Baseline (GEARs) | 0.222 | 0.158 | 0.245 | 0.24 |

判定: **多重遺伝子摂動は定量評価されている（partial）**。Table 4 の 0/2, 1/2, 2/2 Unseen 列が二重摂動（組合せ）の評価に相当すると読める（GEARS の combo_seen2/seen1/seen0 に対応すると解釈できるが、本文に明示的対応付けはなく**未確認**）。ただし (i) データ1つ・表1つのみ、(ii) 分散/反復/seed 情報なし、(iii) 実装・split・指標定義が論文内で自己完結せず scFoundation に委ねられている、(iv) 加法ベースラインや no-change ベースラインなし、という限定的な評価。Figure は摂動関連なし（Fig.1–4 は概要・スケーリング・クラスタリング・UMAP）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019 (GSE133344) | 論文は "Norman et al. dataset" とのみ記載。scFoundation の GEARS 実験用処理済み h5ad: figshare 10.6084/m9.figshare.24049200 の `gse133344_k562gi_oe_pert227_84986_19264_withtotalcount.h5ad.zip`。AIDO.Cell がこのファイルを使ったかは**未確認**（"We followed the same perturbation formulation to scFoundation" からの推定に留まる） | CRISPRa (overexpression) | K562 | 未確認（論文記載なし。GEARS 原著の Norman 処理版は単独105程度だが本論文での数値は記載なし） | 未確認（論文記載なし） | 未確認（scFoundation ファイル名に "84986" が含まれるが細胞数か否か未確認） | zip 614,079,631 bytes（≈0.61 GB, figshare API） | [P] §3.4, Table 4; [SF-GEARS] README, run_sh/run_singlecell_norman.sh; figshare API |
| 事前学習データ（参考） | scFoundation の補足リスト準拠（GEO, DISCO, hECA, Single Cell Portal 等）。AIDO.Cell 用の処理済みコーパスは非公開（公開を確認できず） | – | 100+組織のヒト細胞 | – | – | 50M（うち検証 100,000） | 963B gene tokens | [P] §2.3 |

## 6. Preprocessing
- 遺伝子フィルタリング: 19,264遺伝子の固定語彙（[MG] `modelgenerator/cell/gene_lists/OS_scRNA_gene_index.19264.tsv`; [P] Table 1 Context=19264）。Norman 摂動タスク固有の前処理は論文に記載なし → **未確認**（scFoundation 版 h5ad はファイル名から19,264遺伝子に整列済みと読めるが未確認）。
- 正規化・変換: 事前学習は RDA 目的（ダウンサンプリング + total count S,T 付与, [P] §2.3.1 式(1)）。摂動タスクの正規化は論文記載なし → 未確認。
- HVG数 / 遺伝子数: 未確認（GEARS 標準は HVG 5,000 だが、scFoundation 版は 19,264 遺伝子をモデル入力に用いる。評価遺伝子集合は未確認）。
- その他: AIDO.Cell 表現は frozen か finetune か論文記載なし → 未確認（scFoundation 側 run script は `finetune_method=frozen`）。

## 7. Data split
- 方式: 論文には split の記述なし。"Following the task formulation in both GEARs and scFoundation" のみ（[P] §3.4）。scFoundation 側スクリプトは GEARS `split=simulation`, `train_gene_set_size=0.75`, `seed=1`（[SF-GEARS] `run_sh/run_singlecell_maeautobin-0.1B-res0-norman.sh`）。AIDO.Cell が同設定を使ったかは**未確認**。
- train/val/test の構成: 未確認（論文記載なし）。モデル選択は "the best validation score over differentially expressed genes"（[P] §3.4）。
- 単独摂動がtrainに含まれるか: 列名 "0/2 Unseen"（両構成遺伝子とも学習時に見えている）, "1/2 Unseen", "2/2 Unseen" から、GEARS simulation split の組合せサブグループと解釈できる。この解釈が正しければ **0/2 Unseen の組合せでは両方の単独摂動が train に存在 → Additive-Single 適用可**、1/2 Unseen は一方のみ、2/2 Unseen は両方欠如（Additive-Single 適用不能）。ただし対応付けは本文で明示されず未確認。
- seed / 反復: 記載なし（単一値のみ報告）。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| Baseline (GEARS) | "we used the same hyperparameters referenced in the paper to reproduce their results"（どの paper か曖昧: scFoundation 論文と読める）。scFoundation 側スクリプト: epochs=20, batch_size=10, hidden_size=128, seed=1, simulation split | [P] §3.4; [SF-GEARS] `run_sh/run_singlecell_norman.sh` |
| scFoundation (100M) + GEARS | 同上（scFoundation 論文の HP で再実行と記載）。スクリプト: epochs=15, batch 6×accum 5 (=実効30), lr=0.01, hidden 512, frozen | [P] §3.4; [SF-GEARS] `run_sh/run_singlecell_maeautobin-0.1B-res0-norman.sh` |
| 加法 / no-change / mean ベースライン | なし | [P] §3.4, Table 4 |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- AIDO.Cell(100M)+GEARS: batch size {30, 60} × lr {1e-2, 1e-3} の小規模スイープ（scFoundation の batch 30, lr 1e-2 を起点）。DEG 上の validation score 最良モデルを選択（[P] §3.4）。
- epoch数・GEARS hidden size・AIDO.Cell の frozen/finetune・使用 GPU: 記載なし → 未確認。
- 事前学習: 3 epochs, 150k steps, cosine + 5% warmup, max lr 3e-4 (100M/650M), AdamW(0.9,0.95), wd 1e-2, bf16, batch 1024 cells, mask 30% nonzero/3% zero（[P] §2.2, §2.3.1）。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| MSE on Differentially Expressed Genes | 論文に式・DEG数の定義なし。"reported the same metrics to scFoundation" とのみ。GEARS/scFoundation 慣行では top-20 DE genes 上の予測平均発現と真値平均発現の MSE だが、AIDO.Cell での定義は**未確認** | DEG（数未確認） | 4カテゴリ別の単一値（摂動平均と推定、未確認） | [P] §3.4, Table 4 |

Pearson delta 等の他指標は報告なし。

## 11. Replicates, seeds, statistical tests
- 反復・seed・誤差棒・統計検定の記載なし（Table 4 は各セル単一値）。[P] 全文 grep で "seed", "±", "std" 該当なし。

## 12. Ablations
- 内容: 摂動タスクに関するアブレーションなし。モデルサイズ別（3M–650M）の比較は事前学習 loss のスケーリング（Fig.2）のみで、摂動タスクは 100M のみ評価（"We plan to evaluate our large model AIDO.Cell (650M) in our next steps", [P] §3.1）。
- 非加法効果を学習する構成要素を除いた比較の有無: なし。間接的に「Baseline (GEARS)」= AIDO.Cell 表現なしの GEARS との比較のみ。

## 13. Additive model comparison
- 原著に加法モデルとの比較はあるか: **なし**。Ahlmann-Eltze et al.（bioRxiv版 "Deep learning-based predictions of gene perturbation effects do not yet outperform simple linear methods"）を参考文献[22]として引用しているが、Intro（[P] p.2, "[19, 20, 21, 22]"）で既存FMの限界の文脈で引用するのみで、加法ベースラインの実験は行っていない。
- ある場合の結果: 該当なし。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
Table 4 の単一実行 MSE が GEARS 単体より全列で低いこと、および scFoundation+GEARS と比べて 1 Unseen / 0/2 Unseen で低いこと（[P] §3.4）。統計的検定・反復なし。1/2, 2/2 Unseen では scFoundation+GEARS に劣後しており、著者は "comparable" と記述。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code (AIDO.Cell本体 / 推論・finetune) | 公開 | https://github.com/genbio-ai/ModelGenerator （`modelgenerator/backbones` の `gb_cell_3m/10m/100m`, `huggingface/gb.cell/`） | repo shallow clone 数十MB規模（未計測） |
| Code (AIDO.Cell+GEARS, Table 4) | **非公開**。ModelGenerator 全履歴（118 commits, blobless clone）のファイル名・コミットメッセージに "gears"/"norman"/"perturb" 該当なし。`pert_classification.yaml` は Tahoe-100M の薬剤分類タスクで無関係。genbio-ai org の GitHub code search でも GEARS 関連は別論文 repo（foundation-models-perturbation）のみ | – | – |
| Code (比較元 scFoundation+GEARS) | 公開 | https://github.com/biomap-research/scFoundation/tree/main/GEARS | – |
| Processed data | scFoundation 処理版 Norman h5ad が公開（AIDO.Cell が使用したかは未確認） | https://doi.org/10.6084/m9.figshare.24049200 | 0.61 GB (zip) + GO graph `go.csv.zip`（Dropbox, サイズ未確認） |
| Pretrained weights | 3M/10M/100M: HF公開（`genbio-ai/GB.Cell-{3M,10M,100M}`、非gated）。**650M: HF API が 401 を返し公開を確認できず**（genbio-ai の HF モデル一覧に GB.Cell は 3 件のみ; ModelGenerator にも 650M backbone クラスなし） | https://huggingface.co/genbio-ai/GB.Cell-100M 等 | 3M: 14.6MB (safetensors), 10M: 44.3MB (bin), 100M: 399MB (safetensors)（HF API siblings size） |
| Split files | 非公開（論文・コードともになし）。GEARS simulation split を seed から再生成する必要あり（AIDO.Cell が使った seed は未確認） | – | – |
| Reported raw numbers (source data) | Table 4 の 12 数値のみ。per-perturbation の結果は非公開 | – | – |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **低〜中**（Baseline GEARS / scFoundation+GEARS の行は scFoundation の公開コードで中程度に再現可能。AIDO.Cell+GEARS 行は統合コード非公開のため、scFoundation の GEARS fork に AIDO.Cell 100M 埋め込みを差し込む再実装が必要で、原著と同一である保証がない）。
- 主な障害: (1) AIDO.Cell+GEARS の統合コード非公開（遺伝子表現の取り出し層、frozen/finetune、GEARS への注入方法すべて未記載）; (2) split/seed/DEG数/指標定義が論文に書かれず scFoundation に委任; (3) 反復なしの単一値で、再現値との一致判定基準が曖昧; (4) 650M 重み非公開（ただし摂動評価は100Mのみなので Table 4 の再現には不要）。
- 必要計算資源の見積り: 論文に摂動タスクの計算資源記載なし → 未確認。参考情報: 事前学習は 256×H100（100Mで3日）（[P] §2.2）、ModelGenerator の Tahoe 分類 config は "batch_size: 32 # For 3M model on H100"（[MG] `experiments/GB.Cell/pert_classification.yaml`）。scFoundation README は "Due to the GPU memory limitation, we used 'frozen'" と記載。100M・19,264トークン・FlashAttention-2 前提なら単一 48GB L40S で frozen 埋め込み抽出＋GEARS 学習は可能と見込むが**未検証の推定**。650M（32層, hidden 1280）の 48GB L40S での推論可否も**未確認**（重み自体が入手不可）。ストレージは Norman h5ad ≈0.6GB zip + 重み 0.4GB + GEARS 埋め込みキャッシュ（19,264×hidden×細胞数で大きくなり得る、未見積）。
- 環境: ModelGenerator Dockerfile: CUDA 12.4.0 (nvcr.io/nvidia/cuda:12.4.0-devel-ubuntu22.04), Python 3.10, torch==2.6.0, flash_attn==2.7.4.post1, torch_geometric==2.6.1（[MG] `Dockerfile` L1,7,16,17,20）。pyproject: python >=3.10,<3.13, flash_attn extra で torch==2.6.0（[MG] `pyproject.toml` L59,71-73）。HF config: transformers 4.38.0.dev0 で保存（GB.Cell-100M `config.json`）。**論文 Table 4 実行時の環境（GEARS 版、PyG 版など）は未記載 → 未確認**。scFoundation GEARS 側は `pip install cell-gears` + PyG（バージョン未固定）。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single: Norman simulation split の "0/2 Unseen"（両構成遺伝子の単独摂動が train に存在）サブグループには適用可能と見込む（列とGEARSサブグループの対応は未確認）。"1/2 Unseen" は片方の単独効果が欠けるため部分的にしか適用できず、"2/2 Unseen" と "1 Unseen"（単独摂動）には適用不能（既知単独効果なし）。
- Additive-Regression: train の singles+combos から遺伝子主効果を回帰推定する場合も、test 組合せの構成遺伝子が train の何らかの条件（単独 or 他組合せ）に出現していることが必要。0/2 Unseen は適用可、1/2 Unseen は unseen 遺伝子が他の train 組合せに出現しない限り不可（GEARS simulation split では unseen 遺伝子は train に現れない設計のため原則不可、未確認）、2/2 Unseen・1 Unseen は不可。
- 想定される適用不能条件: unseen 遺伝子を含むサブグループ全般。適用不能カテゴリでは control（no-change）や train mean を代替参照とするかはプロジェクト方針で決定が必要。

## 18. Unconfirmed items（未確認事項）
1. Table 4 の列（1 Unseen / 0/2 / 1/2 / 2/2 Unseen）と GEARS サブグループ（unseen_single, combo_seen2/1/0）の正式対応（本文に定義なし）。
2. 使用データファイル（scFoundation figshare 版か）・単独/組合せ数・細胞数。
3. split 方式・train_gene_set_size・seed（scFoundation スクリプトは simulation/0.75/seed=1 だが AIDO.Cell での採用は未記載）。
4. "MSE on DEGs" の DEG 数（top-20 か）・平均の取り方・正規化空間。
5. AIDO.Cell 表現の抽出方法（最終層か、frozen か finetune か）と GEARS への注入点、epoch 数、最終採用 HP（30/60 × 1e-2/1e-3 のどれか）。
6. 実行環境・GPU・実行時間。
7. 650M 重みの公開状況（HF 401; 非公開か gated private か不明）。
8. 査読版の存在（2026-12-10 時点で確認できず）。
9. HF README の 100M hidden "650" 表記は論文 Table 2・config.json の 640 と不一致（README の誤記と思われるが公式訂正は未確認）。

## 19. Notes / candidate related papers / future research candidates
- **GenBio の別論文（摂動専用）**: Cole, Huizing, Addagudi, Ho, ... Bar-Joseph, Xing, "Foundation Models Improve Perturbation Response Prediction", bioRxiv doi:10.64898/2026.02.18.706454 (v2 posted 2026-10-22), code: github.com/genbio-ai/foundation-models-perturbation。AIDO.Cell 100M を含む600超の embedding–task ペアを評価。ただし **Norman は単独摂動105のみ使用**し "Our work considers only single perturbation prediction"（同論文 §4.3.1, A.1.2）と明記 → 多重摂動ベンチマークの関連ソースとしては該当しない。なお同論文は Ahlmann-Eltze et al. の code/splits/metrics でも比較（Fig. A9）しており、単独摂動の線形ベースライン比較の参考になる。
- **PertAdapt**（Bioinformatics 2025/26 Supplement_1, btag307）: GEARS perturbation encoder を AIDO.Cell 3M/10M/100M 上に載せ Norman と Replogle RPE1 で評価する第三者手法（GenBio 外と思われるが著者所属未確認）。Norman 組合せで AIDO.Cell を backbone とした評価がある可能性 → RBA の追加候補。
- scFoundation（ID別論文として扱われているなら）と AIDO.Cell の Table 4 は同一プロトコル・同一 GEARS fork に依存しており、scFoundation の監査結果（split/DEG 定義）を流用・照合すると効率的。
- CZI Virtual Cell Models に GB.Cell が登録（[MG] backbones docstring）。
- Tahoe-100M 薬剤分類（ModelGenerator `pert_classification.yaml`）は化学摂動の「分類」タスクであり、発現予測ベンチマークではない。

## 20. Sources consulted
- bioRxiv PDF: https://www.biorxiv.org/content/10.1101/2024.11.28.625303v1.full.pdf（本文全体、§2–3.4, Table 1–4, References [22][51][53]）
- bioRxiv API: https://api.biorxiv.org/details/biorxiv/10.1101/2024.11.28.625303
- Crossref works search（タイトル検索, 2026-12-10）
- CMU 掲載PDF: https://www.cs.cmu.edu/~epxing/papers/2025/AIDO.Cell.pdf
- NeurIPS 2024 workshop page: https://neurips.cc/virtual/2024/102812
- HF: https://huggingface.co/genbio-ai/GB.Cell-100M （README, config.json）, GB.Cell-3M, GB.Cell-10M（API siblings size）; genbio-ai/AIDO.Cell-650M, GB.Cell-650M（API 401）
- GitHub: genbio-ai/ModelGenerator（commit bda6f2d; `Dockerfile`, `pyproject.toml`, `LICENSE`, `experiments/GB.Cell/*`, `modelgenerator/backbones/__init__.py` L322-372, L617-619, `modelgenerator/data/data.py` L2114- `PertClassificationDataModule`, `huggingface/gb.cell/pyproject.toml`, `README.md`; 全履歴 blobless clone）
- GitHub: genbio-ai org repo 一覧, code search "gears"; https://github.com/genbio-ai/AIDO → Research-Overview へリダイレクト
- GitHub: biomap-research/scFoundation `GEARS/README.md`, `GEARS/run_sh/run_singlecell_norman.sh`, `GEARS/run_sh/run_singlecell_maeautobin-0.1B-res0-norman.sh`
- figshare API: https://api.figshare.com/v2/articles/24049200
- bioRxiv PDF: https://www.biorxiv.org/content/10.64898/2026.02.18.706454v2.full.pdf
- Web search 結果（PertAdapt: academic.oup.com/bioinformatics/article/42/Supplement_1/btag307/8726320）— 本文は未読
