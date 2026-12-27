# C03: 追加候補手法のスクリーニング（GenePert, SC-MAMBA2, Phase 0 §19 由来候補, その他）

- 作成: 2026-12-10（文献調査サブエージェント, Phase 0 追補, desk research のみ）
- 方針: CLAUDE.md に従う。データ・重みのダウンロード、環境構築、コード実行、GPU 使用はしていない。コードは GitHub API またはシャロークローン（`/tmp/claude-1000/s/183012991968/scratchpad/C03/`）で読んだだけで、実行していない。
- 本ファイルは**スクリーニング**である。コホートへの追加はユーザーが判断する。全監査は承認後に `_TEMPLATE.md` に沿って行う。
- 本文の入手: bioRxiv の HTML は 403 で取得できなかった。そのため full PDF（WebFetch が保存した PDF を `pdftotext` で抽出）、Europe PMC の全文 XML（出版版がある場合）、arXiv PDF を一次資料として用いた。

## 0. スクリーニング基準

| # | 基準 |
|---|---|
| C1 | 同一細胞内の 2 遺伝子以上の摂動を扱える |
| C2 | **未観測の摂動組合せ**（学習に無い組合せ）を予測できる |
| C3 | 予測対象がトランスクリプトーム（遺伝子発現プロファイル）である |
| C4 | **原著論文自身が**、実データ上で多重摂動予測を定量評価している（後続研究による転用のみの場合は満たさない） |

判定: met（満たす） / not met（満たさない） / 部分的 / 未確認（理由を記載）。

## 1. スクリーニング表

| 手法 | 論文 | DOI | コード | C1 | C2 | C3 | C4 | 推奨 | 備考 |
|---|---|---|---|---|---|---|---|---|---|
| **GenePert** | Chen & Zou, "GenePert: Leveraging GenePT Embeddings for Gene Perturbation Prediction", bioRxiv v1 2024-10-29（DOI と書誌を bioRxiv API で確認。2026-12 時点で出版版は見つからず） | 10.1101/2024.10.27.620513 | github.com/zou-group/GenePert（最終 push 2024-10-29） | **met**: §2.1 式(2) で、2 遺伝子摂動は GenePT 埋め込みの和を正規化した特徴で表す。コード `GenePertExperiment.py` L158–191 で `'+'` を分割し、埋め込みを和にする | **met**（ただし層別は無い）: §2.2 で摂動条件の空間を 5-fold CV（80% 学習 / 20% は "unseen perturbations"）。コード L500–512 は `KFold(n_splits=5, shuffle=True, random_state=2024)` を一意の条件に適用している。テスト組合せの構成単独が学習に入っているか（seen 0/1/2）は層別されていない | **met**: 上位 5,000 HVG の摂動ごと平均発現を予測（§2.2） | **met**: Table 3 で、Norman 2019 と Wessels 2020 の 2 重摂動サブセットについて RMSE と Correlation（Pearson Δ）を報告 | **include** | 線形（ridge）。ベースラインは埋め込み違いの ridge（GPT-3.5, ESM2, Geneformer, scGPT）、training mean、PCA 線形（Adamson, Replogle のみ）。GEARS は**原著の報告値を引用して比べただけ**で、同一 split で実行していない（§3）。**加法比較は無い**（著者は加法モデルを "concurrently explored" とのみ述べる, §1）。λ∈{0.1,1,10} から「最良の CV 指標」を報告している（§2.2）。テスト fold に基づく選択の可能性がある。CPU のみで実行できるとみられる（ridge）。GenePT 埋め込みは Zenodo で公開されているが、取得元の URL はリポジトリでは未確認 |
| **SC-MAMBA2** | Zhao Y. et al., "SC-MAMBA2: Leveraging State-Space Models for Efficient Single-Cell Ultra-Long Transcriptome Modeling", bioRxiv v1 2024-10-01 / v2 2024-10-26（API で確認。出版版は見つからず） | 10.1101/2024.09.30.615775 | github.com/xtalpi-xic/SC-MAMBA2（`reproduce/Fig4_PerturbPred.py` あり）。事前学習重みは Zenodo 10.5281/zenodo.14404063（README） | **met**: §2.3 で Norman（単独 105、2 遺伝子 131）を使い、摂動フラグトークンで入力（§4.5） | **met**: §2.3, §4.5, Fig. 4a で Single Unseen / Seen0 / Seen1 / Seen2 を評価。コードは GEARS の `prepare_split(split="simulation", seed=1)`（L94, L139） | **met**: 全遺伝子の摂動後発現を予測（§4.5） | **met**: Fig. 4a に pearson_delta と pearson_delta_de（vs scGPT, GEARS）。ただし数値は図のみで、"All detailed metrics are provided in the supplementary materials"（Supplement は未入手） | **include**（再現性リスクあり） | 比較対象は scGPT と GEARS で、**加法比較は無い**。v2 PDF の Fig. 4 付近には、編集途中とみられる注記（"Fig3 data", 中国語のメモ, 社内文書の著作権表示）が残っている。再現スクリプトは `load_model` が社内パス（L45）、`epochs=1`（L56）、import 名が `scmamba` でパッケージ名 `scmamba2` と一致しない（L30）。この点はコードを読んだだけで、実行していない。モデルは約 625M パラメータ（検索結果の要約に基づく。本文では未確認）。fine-tune には GPU が必要。L40S 1 枚で足りるかは未確認 |
| **scLAMBDA** | Wang G., Liu T., Zhao J., Cheng Y., Zhao H., "Modeling and predicting single-cell multi-gene perturbation responses with scLAMBDA", bioRxiv v1 2024-12-08（出版版は見つからず） | 10.1101/2024.12.04.626878 | github.com/gefeiwang/scLAMBDA（YosefLab/scLAMBDA fork あり） | **met**: 2 遺伝子摂動の予測（本文 "Prediction of multi-gene perturbation effects", Fig. 5） | **met**: Methods "Data splitting" で GEARS プロトコルに従う（標的遺伝子を 75/25 に分け、テストは test 遺伝子を含む組合せと、両遺伝子が train の組合せの 25%）。0/1, 0/2, 1/2, 2/2 seen を層別（Fig. 5a, c–f） | **met**: 上位 5,000 HVG。細胞単位で生成し、平均変化の PCC と W2 で評価 | **met**: Norman（単独 104 + 2 遺伝子 130）。10 random splits。Fig. 5b–f, Supp. Fig. 5（DE 遺伝子）、Fig. 6（GI スコア RMSE） | **include** | ベースラインは GEARS, scGPT, GenePert で、**加法比較は無い**。報告値は全体 PCC 0.664（GenePert 0.635）、2 遺伝子 0/2, 1/2, 2/2 で 0.593 / 0.718 / 0.850。Fig. 6 の議論で GenePert の 2 重予測が単独効果の重み付き和に退化すると指摘している（本文 l.269–285）。これは RBA の加法モデル論点と直接関係する。学習は batch 500、200 epoch（Methods l.395）。計算時間は Supp. Fig. 10（未入手）。TxPert 監査（11 §19）でも競合手法として登場 |
| **biolord** | Piran Z., Cohen N., Hoshen Y., Nitzan M., "Disentanglement of single-cell data with biolord", Nat Biotechnol 42:1678–1683 (2024)（bioRxiv 10.1101/2023.03.05.531195） | 10.1038/s41587-023-02079-x | github.com/nitzanlab/biolord | **met**: 本文 "...131 two-gene perturbations and 105 one-gene perturbations"（Norman）。ただし**学習は単独摂動の平均だけ**で行い、2 遺伝子は「各単独予測の差分の和」で近似する（Methods "Perturb-seq (two-gene)"） | **met**: GEARS の 5 split に従い、"two, one or zero of the two-gene perturbations are unseen" を区別（Methods "Training parameters"）。ただし層別は「5 split のうち 1 つ」で行ったと記載 | **met**: 5,045 遺伝子の摂動後発現（GEARS 前処理 anndata） | **met**: Extended Data Fig. 2b で top-20 DE MSE（GEARS 正規化）を報告。本文では GEARS 0.53/0.39/0.28 vs biolord 0.50/0.35/0.20 | **include**（設計上ほぼ加法である点に注意） | 2 重予測は**予測された単独効果の和**で、構造上は加法モデルである。RBA の Additive-Single（観測された単独効果の和）との差は「単独効果を予測値にするか観測値にするか」に限られる。原著本文のカテゴリ表記（"two of two genes unseen" など）は Ext. Data Fig. 2 の軸と照合する必要がある（未確認）。比較対象は GEARS のみ。計算資源は未確認（scvi-tools ベースで平均発現を学習するため軽量と推測されるが、未確認）。Scouter 監査（08 §19）で比較手法として登場 |
| **scGenePT** | Istrate A.-M., Li D., Karaletsos T., "scGenePT: Is language all you need for modeling single-cell perturbations?", bioRxiv v1 2024-10-28（出版版は見つからず） | 10.1101/2024.10.23.619972 | github.com/czi-ai/scGenePT（GitHub 検索で存在を確認。preprint 時点では "will be made available upon publication"） | **met**: §4.1, Table 2（Norman two-gene 131） | **met**: GEARS v0.0.2 の split を使用（§4.1, §7）。seen 0/2, 1/2, 2/2 で層別（Table 5） | **met**: 摂動後の発現（全遺伝子と top20 DE。§4.2） | **met**: Table 3（Norman 全体）、Table 5（カテゴリ別 Pearson ΔTop20）、Table 16/17（GEARS との比較） | **include** | scGPT に言語埋め込みを加えた変種。ベースラインは scGPT と GEARS で、**加法比較は無い**。5 seeds。fine-tune は H100 で実施（§3）。scGPT 監査（04）とパイプラインの大半を共有する |
| **SAMS-VAE** | Bereket M., Karaletsos T., "Modelling Cellular Perturbations with the Sparse Additive Mechanism Shift Variational Autoencoder", NeurIPS 2023（arXiv 2311.02794） | arXiv:2311.02794（NeurIPS 2023 proceedings） | github.com/insitro/sams-vae | **met**: §4.2 で Norman の 105 guide と 131 組合せを扱い、潜在空間で摂動効果を加算 | **met**: §4.2 の `norman-ood` タスク。単独 guide と組合せの 0–100% で学習し、残りの 25% の組合せ（5 random splits）でテスト。構成単独はすべて学習に含まれる（seen 2/2 相当のみ） | **met**: 5,000 遺伝子の発現（カウント生成モデル） | **met**: Fig. 4（relative IWELBO, ATE-Pearson） | **include**（指標が特殊） | 比較対象は CPA-VAE, conditional VAE, SVAE+ で、**加法比較は無い**。数値は図のみ。ATE-Pearson は全遺伝子の DE 推定値との Pearson（§3.x, l.305–308）。尤度（IWELBO）は Additive-Single では定義できないため、適用不能の扱いが必要。計算資源は未確認 |
| **scELMo** | Liu T., Chen T., Zheng W., Luo X., (Chen Y.), Zhao H., "Embeddings from language models are good learners for single-cell data analysis", **Patterns 7(2):101431, 2026**（オンライン先行 2026-01-30、誌面 2026-02-13。Crossref `published-print` 2026-02 / PubMed PMID 41726097 で 2026-12-27 に確認。旧記載「Patterns 2025」は誤り）。プレプリント: bioRxiv 10.1101/2023.12.07.569910 v1–v4（最新 v4 は 2025-08-23、題名 "scELMo: Embeddings from Language Models are Good Learners for Single-cell Data Analysis"） | 10.1016/j.patter.2025.101431 | github.com/HelloWorldLTY/scELMo | **部分的**: scELMo は単独の予測器ではない。GEARS の遺伝子埋め込みに LLM 埋め込みを加える拡張で（Patterns 版 Methods: "we add the e_f to the original gene embeddings of GEARS. We do not modify the training process of GEARS"）、多重摂動は GEARS 本体が扱う | **未確認**: "default settings of GEARS" に従うとあり、simulation split（未観測組合せを含む）と推測されるが、本文に split の明記は無い | **met**: GEARS と同じく発現を予測 | **部分的 / 未確認**: Norman は 4 データセット（Dixit, Norman, Adamson, Replogle）を合わせた Wilcoxon 検定にだけ明示的に現れる（Results; Fig. 5D, Fig. S14A）。2 重摂動を分けた評価は本文に見当たらない。Fig. S14A の内容は未入手 | **need-more-info**（除外寄り） | 本質的には GEARS の埋め込み変種である。Scouter（08）は scELMo 埋め込みを Norman 組合せに使っているが、これは**後続研究による転用**にあたる |
| **Foundation Models Improve Perturbation Response Prediction**（GenBio） | Cole E. et al., bioRxiv v1 2026-02-19 / v2 2026-10-22 | 10.64898/2026.02.18.706454 | github.com/genbio-ai/foundation-models-perturbation | **not met**: §4.3.1 "We use only the 105 single gene perturbations"; A.1.2 "Our work considers only single perturbation prediction" | not met（単独のみ） | met（LFC 回帰） | **not met**: 多重摂動を評価していない。Fig. A9（Ahlmann-Eltze et al. の code/split で比較）も Replogle の単独摂動 | **exclude**（根拠を記録） | 07 §19 の記述と一致する。単独摂動について線形ベースラインと比較した資料としては参照価値がある |
| **GPerturb** | Xing H., Yau C., "GPerturb: Gaussian process modelling of single-cell perturbation data", Nat Commun 16 (2025)（bioRxiv 10.1101/2025.03.26.645455） | 10.1038/s41467-025-61165-7 | 未確認（本文から抽出していない） | **met**: 摂動を 103 次元の二値ベクトルで表現（Methods）。"Multi-gene perturbation analysis"（Norman 131 組合せ） | **not met**: "we randomly select 20% of the dataset as the test set"（細胞単位のランダム分割）。本文に "unlike the other methods, GEARS is able to predict perturbation outcomes of previously unseen multi-gene perturbations" とある | met | 部分的: Table 1, Fig. 5 で 2 遺伝子摂動の平均予測の Pearson を報告しているが、**既知組合せの再構成**である | **exclude** | 未観測組合せを予測していないため、C2 を満たさない |
| **GeneMamba** | Qi C. et al., "GeneMamba: An Efficient and Effective Foundation Model on Single Cell Data", arXiv 2504.16956 (v3 2026-02-11) | arXiv:2504.16956 | anonymous.4open.science/r/GeneMamba-747D（摂動実験のコードを含むかは未確認） | met（Norman の 2 遺伝子組合せ。Appendix D） | **未確認**: split の記述が無い（"follows scGPT" とのみ） | met | 部分的: Appendix D, Fig. 8, Fig. 10 で top20 DE MSE と magnitude score の相関を報告（GEARS との比較）。seen 層別は無い | **need-more-info** | 付録でだけ扱われている。主要な主張ではない |

## 2. 全 4 基準を満たした候補の要約（全監査は承認後）

### 2.1 GenePert
- **データ**: 8 個の Perturb-seq データセット。2 重摂動の評価は Norman 2019（K562 CRISPRa。表記は原著のまま "CRISPR-i"）と Wessels 2020（Cas13d）。5 データセットは GEARS 処理版、残る 3 つは独自に前処理（§2.2）。
- **Split**: 摂動条件の 5-fold CV（`KFold(5, shuffle=True, random_state=2024)`）。単独と 2 重は同じ fold 内に混在し、seen 0/1/2 の層別は無い。
- **指標**: 摂動ごとの RMSE（×10⁻²）と Pearson Δ（ctrl 平均を差し引いた全 5,000 遺伝子の PCC）を条件平均したもの（§2.2 式(4)）。Table 3 は 2 重摂動サブセットの結果（Norman: GenePert GPT-4 で RMSE 3.50, r 0.85。scGPT 埋め込みでは RMSE 3.46, r 0.79）。※ Table 3 の RMSE 列では scGPT 埋め込みが数値上最小であり、キャプションの "best RMSE" と整合しない点に注意（原著の記載どおり）。
- **ベースライン**: 他埋め込みの ridge、training mean、PCA 線形（一部データセット）、GEARS（引用値のみ）。
- **加法比較**: 無い。
- **公開状況**: コードは公開済み（デモは Replogle K562）。Norman と Wessels の再現スクリプトはリポジトリに無いとみられる（ファイルは `GenePertExperiment.py`, `utils.py`, デモ notebook のみ）。
- **計算資源**: ridge 回帰で CPU で十分と推定（未検証）。GenePT 埋め込みが必要。

### 2.2 SC-MAMBA2
- **データ**: Norman（GEARS Dataverse 版, §Data availability）。
- **Split**: GEARS simulation split（seed=1。`reproduce/Fig4_PerturbPred.py` L94, L139）。Single Unseen / Seen0 / Seen1 / Seen2。
- **指標**: pearson_delta, pearson_delta_de（Fig. 4a）。数値は図と Supplement のみ。
- **ベースライン**: scGPT, GEARS。
- **加法比較**: 無い。
- **公開状況**: コードと事前学習重み（Zenodo）は公開済み。fine-tune 済み重みは未確認。再現スクリプトには社内パスと epochs=1 がある。
- **計算資源**: GPU が必要（mamba-ssm / causal-conv1d）。所要量は未確認。

### 2.3 scLAMBDA
- **データ**: Adamson, Replogle（単独）、Norman（単独 + 2 重）。
- **Split**: GEARS 型の遺伝子単位 75/25 分割。10 random splits。0/1, 0/2, 1/2, 2/2 seen。
- **指標**: 平均変化の PCC（HVG / DEG）、W2、GI スコアの RMSE。
- **ベースライン**: GEARS, scGPT, GenePert。
- **加法比較**: 無い（GenePert を「加法的バイアスを持つ線形モデル」として議論している）。
- **公開状況**: コードは公開済み。split 生成コードは未確認。
- **計算資源**: batch 500、200 epoch。GPU 時間は Supp. Fig. 10（未入手）。

### 2.4 biolord
- **データ**: Norman（GEARS 前処理, Dataverse datafile 6894431）。
- **Split**: GEARS の 5 split。seen 層別は 1 split のみ。
- **指標**: top-20 DE MSE（GEARS の no-perturb 正規化）。
- **ベースライン**: GEARS。
- **加法比較**: 明示的には無い。ただしモデル自体が「予測単独効果の和」である。
- **公開状況**: コードとチュートリアルは公開済み（Norman の notebook があるかは未確認）。
- **計算資源**: 未確認。

### 2.5 scGenePT
- **データ**: Norman、Adamson。
- **Split**: GEARS v0.0.2 の split（Norman two-gene の train/val/test = 36/16/69, Table 2）。
- **指標**: Pearson ΔTop20, Pearson Δall, MSE_Top20, MSE_all。5 seeds。
- **ベースライン**: scGPT, GEARS（Table 16–17）。
- **加法比較**: 無い。
- **公開状況**: github.com/czi-ai/scGenePT（内容は未精査）。
- **計算資源**: H100 で fine-tune。

### 2.6 SAMS-VAE
- **データ**: Norman（GEARS 前処理, 111,255 細胞, 5,000 遺伝子）。
- **Split**: `norman-ood` は組合せの 25% を held-out、5 random splits。学習に入れる組合せの割合を 0–100% で変える。
- **指標**: test IWELBO（相対値）、ATE-Pearson。
- **ベースライン**: CPA-VAE, conditional VAE, SVAE+。
- **加法比較**: 無い。
- **公開状況**: コードは公開済み。
- **計算資源**: 未確認。

## 3. ユーザー判断が必要な事項
1. include 推奨 6 件（GenePert, SC-MAMBA2, scLAMBDA, biolord, scGenePT, SAMS-VAE）のうち、どれをコホートに追加するか。
2. biolord は構造上ほぼ加法モデルである。RBA で「比較される側」として扱うか、加法系ベースラインの一種として位置付けるか。
3. SAMS-VAE の主指標（IWELBO）は加法ベースラインでは計算できない。ATE-Pearson のみで主解析とするかを決める必要がある（事前登録基準との整合）。
4. scELMo と GeneMamba は追加の情報（Supplement, split）を得てから再判定する。

## 4. 未確認事項
- SC-MAMBA2, scLAMBDA, scGenePT の Supplementary 資料（数値表、計算時間）。bioRxiv の補足ページは 403 で取得できなかった。
- 各 preprint の出版版の有無（2026-12-10 時点の Web 検索では見つからなかったが、網羅的な確認はしていない）。
- GPerturb のコード URL。
- GenePert の Norman / Wessels で、2 重摂動のテスト組合せの seen 内訳。

## 5. 出典
- bioRxiv API: https://api.biorxiv.org/details/biorxiv/<DOI>（各 DOI の書誌、版、日付）
- GenePert PDF: https://www.biorxiv.org/content/biorxiv/early/2024/10/29/2024.10.27.620513.full.pdf ; コード: https://github.com/zou-group/GenePert（`GenePertExperiment.py`）
- SC-MAMBA2 v2 PDF: https://www.biorxiv.org/content/biorxiv/early/2024/10/26/2024.09.30.615775.full.pdf ; コード: https://github.com/xtalpi-xic/SC-MAMBA2（README, `reproduce/Fig4_PerturbPred.py`）
- scLAMBDA PDF: https://www.biorxiv.org/content/biorxiv/early/2024/12/08/2024.12.04.626878.full.pdf
- GenBio v2 PDF: https://www.biorxiv.org/content/biorxiv/early/2026/10/22/2026.02.18.706454.full.pdf
- scELMo (Patterns) 全文: Europe PMC PMC12921509
- biolord (Nat Biotechnol) 全文: Europe PMC PMC11554562
- GPerturb (Nat Commun) 全文: Europe PMC PMC12215016
- scGenePT PDF: https://www.biorxiv.org/content/biorxiv/early/2024/10/28/2024.10.23.619972.full.pdf
- SAMS-VAE: https://arxiv.org/pdf/2311.02794
- GeneMamba: https://arxiv.org/html/2504.16956v3（Appendix D）
