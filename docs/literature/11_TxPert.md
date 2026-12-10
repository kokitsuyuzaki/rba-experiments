# 11 TxPert — Literature Audit (Phase 0)

> Status: Phase 0（机上調査のみ。コード実行・データダウンロードはしていない）
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
> 略記: [P] = arXiv:2505.14919v1 HTML版 (https://arxiv.org/html/2505.14919v1)、[C] = github.com/valence-labs/TxPert @ commit 08d82ee（2026-01-09、`git clone --depth 1` で読んだだけ。実行していない）、[Z] = Zenodo record 15420279。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | TxPert: Leveraging Biochemical Relationships for Out-of-Distribution Transcriptomic Perturbation Prediction | [P] タイトル |
| Authors | Frederik Wenkel†, Wilson Tu†, Cassandra Masschelein, Hamed Shirzad, Cian Eastwood, Shawn T. Whitfield, Ihab Bendidi, Craig Russell, Liam Hodgson, Yassir El Mesbahi, Jiarui Ding, Marta M. Fay, Berton Earnshaw, Emmanuel Noutahi, Alisandra K. Denton（Valence Labs / Recursion / UBC） | [P] 著者欄 |
| Year / Venue | 2025 / arXiv preprint（cs.LG, q-bio.QM）。査読付き版は今回の調査範囲では見つからず＝**未確認**（Web検索で会議・雑誌版はヒットせず） | arXiv abs ページ、Web検索 (2026-12-10) |
| DOI | 10.48550/arXiv.2505.14919（arXiv DOI）。データ/重み: 10.5281/zenodo.15420279 | arXiv abs、[Z] |
| Preprint (if any) | arXiv:2505.14919 v1（2025-05-20 投稿。2026-12-10 時点で v1 のみ） | arXiv abs ページ "Submission history" |
| Official code | https://github.com/valence-labs/TxPert（README が論文を参照、Zenodo README が "official GitHub" と記載） | [C] README.md、[Z] Readme.md |
| Code license / last commit | Recursion Non-Commercial End User License Agreement（`license.pdf`）。最終コミット 08d82eea（2026-01-09）。README Changelog は "May 2025: initial release" | [C] README.md 末尾, license.pdf, git log |

## 2. Method overview（提案手法の概要, 3–6行）
- Basal state encoder（batch-matched 対照細胞の発現 → MLP 等で潜在表現 z_b、または encoder 無しで raw 発現をそのまま用いる変種）と、Perturbation encoder（遺伝子-遺伝子知識グラフ上の GNN で摂動遺伝子の埋め込み z_p を学習）を「latent shift」で結合し、decoder で摂動後 log 発現を予測、MSE で学習（[P] §2.2, §4.1, Fig. 2A, Algorithm 1）。
- 多重摂動は埋め込みの加算的・合成的設計で扱う（"naturally integrates with single, double and more general multi-perturbation settings ... via the additive and compositional design"、[P] §4.1）。すなわち潜在空間で摂動埋め込みを足し合わせ、非線形 decoder を通す構造。
- GNN 変種: GAT(v2)、Exphormer（graph transformer）、GAT-Hybrid、Exphormer-MG、GAT-MultiLayer（[P] §4.1.2, Appendix A）。
- 知識グラフ: STRINGdb、GO（GEARS 由来）、および Recursion **プロプライエタリ**の PxMap（HUVEC 画像フェノミクス）と TxMap（scRNA-seq 摂動スクリーン）（[P] §2.2, §4.3.2）。
- 二重摂動タスクで報告された最良モデルは **GAT-MultiLayer（GO + PxMap + TxMap）**、basal encoder 無し（raw controls）構成と記述（[P] §2.2, §4.1.3 "GAT-MultiLayer always performed best with no learned basal state model"）。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの）
- Abstract: 3つの OOD 設定（unseen single / unseen double / unseen cell line）を扱う。"TxPert achieves state-of-the-art performance in predicting unseen single perturbation effects within cell types and for OOD transfer to unseen cell lines, while showing **highly competitive** performance in predicting the effects of double-gene perturbations."（[P] Abstract/§1 末尾）。二重摂動については「SOTA」ではなく「highly competitive」という表現。
- §2.4 見出し: "TxPert outperforms existing models, as well as the additive baseline in predicting the effect of multi-gene perturbations"。本文: "At this task, TxPert achieves a remarkably higher Pearson Δ than GEARS and scLAMBDA, and outperforms the Additive Baseline as seen in Fig. 3B."（[P] §2.4）。
- §2.2: "our proposed framework consistently outperforms existing methods such as GEARS, scLAMBDA, and a general baseline, which predicts perturbation effects based on the strongest combination of additive and mean as appropriate for the task"（[P] §2.2）。
- Appendix A（GAT-MultiLayer）: "for double perturbations, the model effectively captures the complex non-linear effects that emerge from simultaneous modifications of multiple genes"（[P] Appendix A）。ただしこれを直接検証する非加法性の定量解析（GI score 等）は見当たらない（§12 参照）。
- 単独摂動について、K562・Jurkat で experimental reproducibility と同等（[P] §2.3, Fig. 3A）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Fig. 3B**（主対象） | "Predicting double perturbations out of seen single perturbations"（両 single が train に既出の二重摂動） | Norman 2019 (K562, CRISPRa) | Pearson Δ | GEARS, scLAMBDA, TxPert（棒）＋水平線: General baseline（=本タスクでは Additive baseline）, Batch only, Experimental reproducibility |
| **Fig. 11**（Appendix B） | 二重摂動を Overall / Both singles seen / One single seen / No single seen に分割 | Norman 2019 | Pearson Δ | 同上 |

図からの**目視読み取り値（概数。数値表は論文に無い＝未確認の正確値）**:
- Fig. 3B: GEARS ≈0.62, scLAMBDA ≈0.77, TxPert ≈0.83, General(additive) baseline ≈0.82, Batch only ≈0.48, Exp. reproducibility ≈0.95。→ TxPert と additive baseline の差は ≈0.01 程度に見える。
- Fig. 11: Overall: GEARS ≈0.56, scLAMBDA ≈0.69, TxPert ≈0.70, General ≈0.66, Exp.repro ≈0.90。Both seen: GEARS ≈0.60, scLAMBDA ≈0.77, TxPert ≈0.84, General ≈0.83, Exp.repro ≈0.95。One seen: GEARS ≈0.58, scLAMBDA ≈0.72, TxPert ≈0.74, General ≈0.68。No single seen: GEARS ≈0.64, **scLAMBDA ≈0.80 > TxPert ≈0.76**, General ≈0.68。
- Fig. 3B と Fig. 11 "Both singles seen" は同じ設定と思われるが、同一実行かは**未確認**。
- 二重摂動のリトリーバル指標の結果は見当たらない（Fig. 9 は single のみ）＝二重摂動での retrieval は**未報告**。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019（二重摂動タスク） | 論文に URL 記載なし。GEARS setup の split を使用と記述 → GEARS 版 Norman (Harvard Dataverse) を用いた可能性が高いが**未確認**。公開 Zenodo [Z] には含まれない | CRISPRa | K562 | 論文記載 94 | 論文記載 110 | 未確認 | 未確認（Zenodo に無し） | [P] §4.3.1, §4.2.1 |
| Replogle 2022 K562 essential | GEARS 前処理ノートブック準拠 / [Z] K562_single_cell_line.zip | CRISPRi | K562 | >2000（"more than 2000 perturbation types per cell line"） | 0 | 未確認 | 678.1 MB（zip） | [P] §2.3, §4.3.1; [C] README; [Z] |
| Replogle 2022 RPE1 essential | 同上（公開 Zenodo では cross-cell zip に内包と README 記載） | CRISPRi | RPE1 | >2000 | 0 | 未確認 | — | [P] §2.3; [C] README |
| Nadig 2025 HepG2 / Jurkat | GEO GSE264667 | CRISPRi | HepG2, Jurkat | >2000 | 0 | 未確認 | — | [P] §4.3.1; [C] data/onboard_dataset.ipynb |
| Cross-cell cache（K562, RPE1, HepG2, Jurkat, K562_adamson） | [Z] K562_cross_cell_lines.zip | CRISPRi | 上記 | — | 0 | 未確認 | 1750.7 MB（zip） | [C] README; [Z] |

注意: 論文記載の Norman「94 single / 110 double」は、GEARS 論文で一般に言及される Norman 版（約105 single / 131 combo）と一致しない可能性がある。どのフィルタで 94/110 になったかは**未確認**（論文に説明なし）。

## 6. Preprocessing
- 遺伝子フィルタリング: Replogle 系は GEARS 前処理（GEARS_misc の Replogle_2022_preprocess.ipynb）に準拠、"Filtering to retain strong perturbation signals"（[C] README "Data Description"）。Norman の前処理は論文に記載なし → GEARS 版をそのまま使用したかは**未確認**。
- 正規化・変換: library size 4000 に正規化 + log1p（[P] §4.2.2; [C] README）。
- HVG数 / 遺伝子数: Replogle 単一細胞株は top 5000 HVG（[C] README）。cross-cell は test 細胞株 HVG ∩ train 細胞株全遺伝子（[C] README）。Norman の遺伝子数は**未確認**。
- その他: **batch-matched control**（同じ cell line・batch の対照、さらに平均化 "basal averaging"）を学習・評価の標準とする（[P] §2.1, §4.1.1, §4.1.3; [C] configs/config-gat.yaml `match_cntr: true`, `avg_cntr: true`, `match_cntr_for_eval: true`）。Norman で batch として何（gem_group 等）を用いたかは**未確認**。

## 7. Data split
- 方式: 単独摂動タスクは摂動単位グループ分割（train/val/test = 0.5625/0.1875/0.25）。**二重摂動 Norman タスクのみ "pre-defined splits were loaded from the GEARS setup"**（[P] §4.2.1）。GEARS の simulation split（combo_seen0/1/2, unseen_single のサブグループ）と推定される根拠: Fig. 11 の Both/One/No single seen の区分、および [C] data/preprocessing_utils.py L68–75 の subgroup キー（`combo_seen0/1/2`, `unseen_single`）が "use same placeholder keys as for doubles / from gears standard" とコメント。ただし GEARS の split seed・train_gene_set_size 等の具体値は**未確認**。
- train/val/test の構成: Norman についての具体的件数は**未確認**。
- 単独摂動がtrainに含まれるか: **Fig. 3B（主結果）は "both individual perturbations had previously been seen in isolation during training" に限定**（[P] §2.4）→ 該当サブセットでは Additive-Single 適用可能。Fig. 11 の One/No single seen サブセットでは構成 single の一部/全部が train に無い。
- seed / 反復: エラーバーがあるが反復数・seed 数は**未確認**（論文本文に記載なし）。公開 config は `seed: 1`（[C] configs/*.yaml）。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS (Roohani 2024) | 詳細未記載（**未確認**）。GEARS のみ指標は GEARS コードの "Pearson Correlation (Delta Expression)" をそのまま使用 | [P] §2.3, §4.2.2 |
| scLAMBDA (Wang 2024; genePT 埋め込み) | 詳細**未確認**。cross-cell タスクでは著者らが実装を改変 | [P] §2.3, §2.5 |
| General baseline（非学習） | test 細胞株の対照平均 + 摂動特異的平均 Δ（train に既出）または global 平均 Δ（未出）。二重摂動は、まず完全一致の組合せを train で探し、無ければ構成 single の Δ を順次加算（local Δ があれば使用、無ければ global Δ）。**両 single 既出の二重摂動では = Additive baseline**（脚注2） | [P] §4.2.3, §2.4 脚注2; [C] gspp/models/baselines.py `MeanBaseline` L41–343（特に apply_baseline L257–329） |
| Batch only（"a learned model making predictions on the basis of batch information"） | 詳細（アーキテクチャ・学習条件）**未確認**。公開コードにも該当実装は見当たらない（baselines.py は MeanBaseline と ExperimentalAccuracy のみ） | [P] Fig. 3/4/11 キャプション; [C] gspp/models/baselines.py |
| Experimental reproducibility（split-half） | 各 perturbation×cell line×batch ごとに test 細胞を半分に分け、半分の平均を「予測」、残り半分を「正解」として指標計算。複数 seed で平均 | [P] §4.2.4, §2.3 脚注1; [C] baselines.py `ExperimentalAccuracy` L346–（`test_seen=0.5`） |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- 選択方法: "Optimal hyperparameters for each model were selected based on the validation Pearson Δ"; 各アーキテクチャを個別にチューニングしタスク毎の最良変種を本文で報告（[P] §4.2.1, §2.2）。basal encoder の有無・種類もハイパーパラメータ扱い（[P] §4.1.3）。
- 二重摂動用 GAT-MultiLayer の具体ハイパーパラメータ（層数・次元・lr・epoch 等）: **未確認**（論文・公開 config に無い）。
- 参考: 公開 K562 single 用 config-gat.yaml: hidden_dim 512, latent_dim 64, dropout 0.2, GATv2 4層, hidden 128, heads 2, STRING top_20 等（[C] configs/config-gat.yaml）。optimizer は AdamW, lr 既定 0.001（[C] gspp/predictor.py L63, L238）。epoch 数は公開 config に無し（**未確認**）。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| Pearson Δ（主指標） | corr( mean_cells(pred − ctrl_batch), mean_cells(truth − ctrl_batch) )。ctrl は **batch-matched 対照平均**（GEARS の global control 平均と異なる） | 全 HVG（DE 上位絞り込み無し。論文は top-DE 絞り込みは retrieval を下げると主張） | 摂動ごとに計算し摂動間で平均（"weighted averages, i.e., the mean of the mean across cells subjected to each unique perturbation"） | [P] §4.2.2, §2.1, Fig. 8; [C] gspp/metrics.py `pearson_delta` L224–237, `metrics_calculation` L452– |
| Pearson Δ（GEARS のみ） | GEARS コードの "Pearson Correlation (Delta Expression)"（global control 基準）をそのまま使用。著者は差は小さいと主張 | 同 | 同 | [P] §4.2.2 |
| Retrieval（normalized / fast） | 予測 Δ と全 test 摂動の真 Δ の Pearson で順位付け、真の摂動の相対順位（1=完全, 0.5=ランダム）。fast は seed 固定の 100 摂動参照集合 | 全 HVG | 摂動平均 | [P] §4.2.2; [C] metrics.py `RetrievalMetric` L387–434 |
| その他（MSE, R², Spearman Δ, Pharos breakdown 等） | コードに登録あり。二重摂動での報告は無し | — | — | [C] metrics.py L145–300 |

二重摂動（Fig. 3B / 11）で報告されているのは Pearson Δ のみ。

## 11. Replicates, seeds, statistical tests
- Fig. 3B / 11 にエラーバーあり。何を表すか（SD / SE / CI）と反復数は**未確認**。
- 統計検定: Fig. 4D の graph 統合比較で T-test、Fig. 1A で U-test 等。二重摂動の TxPert vs additive の有意性検定は**見当たらない**（[P] §2.4 は記述のみ）。
- Experimental reproducibility は複数 seed の split-half を平均（[P] §4.2.4）。seed 数**未確認**。

## 12. Ablations
- 内容: STRINGdb エッジの rewiring/downsampling（Fig. 4A, 12）、単一グラフ比較（Fig. 4B）、グラフ統合戦略比較（Fig. 4C）、グラフ段階的追加（Fig. 4D）、1層 vs 4層 GAT（Fig. 13）、basal matching/averaging と basal encoder 選択（Fig. 7、cross-cell K562）。**いずれも単独摂動（K562 unseen pert）または cross-cell タスク**（[P] §2.6, §2.7, §4.1.3）。
- 非加法効果を学習する構成要素を除いた比較の有無: **無し**。二重摂動タスクでのアブレーション（例: 潜在加算を出力空間加算に置換、グラフ除去）は見当たらない。GI（genetic interaction）・synergy 等の非加法成分に特化した評価も無い。

## 13. Additive model comparison
- 原著に加法モデルとの比較はあるか: **あり**。General baseline が、両 single 既出の二重摂動では "Additive Baseline"（test 対照平均 + Δ_A + Δ_B）として機能すると脚注2で明記（[P] §2.4 脚注2, §4.2.3）。コード上も、二重摂動が train に無い場合は構成 single の per-pert 平均 Δ を順次加算（[C] baselines.py L282–329）。対照は `test_ds._get_control_data(idx)`（config により batch-matched・平均化された対照）を使用（L311）。
- ある場合の結果: Fig. 3B（Both singles seen）で TxPert ≈0.83 vs additive ≈0.82（目視）。Fig. 11 Both seen で ≈0.84 vs ≈0.83。差は小さい（数値表なし、有意性検定なし）。One/No seen では General baseline（未出 single は global Δ で代替＝純粋な additive ではない）を TxPert が上回る（≈0.74 vs 0.68、≈0.76 vs 0.68）。
- 注意: Additive baseline に使われた single の Δ は train の Norman single 平均（CRISPRa）。回帰型（Additive-Regression）や「no-change」baseline は二重摂動では報告されていない。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- Norman Fig. 3B の Pearson Δ（全 HVG・batch-matched control・摂動平均）の棒グラフ比較のみ。数値表・検定なし。GEARS/scLAMBDA に対しては差が大きい（≈0.2/≈0.06）、additive に対しては目視で ≈0.01。Abstract では二重摂動について "highly competitive" と控えめに表現（[P] Abstract, §2.4, Fig. 3B）。
- 最良二重摂動モデルはプロプライエタリ PxMap/TxMap を使用（[P] §2.2）。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（非商用ライセンス）。ただし **推論 (inference/predict) と baseline のみ**。main.py の mode は baseline / inference / predict の3つで学習ループ（trainer.fit）無し（[C] main.py L63–108）。**二重摂動 (Norman) タスク・GAT-MultiLayer 用 config は無し**（README: "We focus on the K562 cell type here as well as models that only rely on public data sources"） | https://github.com/valence-labs/TxPert | リポジトリ ~1.9 MB + STRING parquet 38.8 MB + GO csv 12.8 MB |
| Processed data | K562 single / cross-cell のみ公開。**Norman は非公開（Zenodo に無し）** | https://doi.org/10.5281/zenodo.15420279 | 678.1 MB + 1750.7 MB |
| Pretrained weights | K562 unseen-pert (gat, exphormer, exphormer-mg[STRING+GO のみ]) と K562 unseen-cell (gat) の ckpt（config 名より）。**Norman 二重摂動用 ckpt は無し**。論文の best model は proprietary KG 使用のため非公開と README 明記 | [Z] checkpoints.zip | 291.7 MB |
| Split files | K562 single: Zenodo zip 内 `splits/train_test_split.pkl`, `splits/subgroup.pkl`（[C] gspp/data/datamodule.py L344–353）。Norman 二重摂動の split は GEARS 由来と記載のみで、本リポジトリには同梱されていない | [Z] | 小 |
| Reported raw numbers (source data) | **非公開**。論文に数値表なし、source data ファイルも見当たらない（Fig. 3B/11 は図のみ） | — | — |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **低**（本監査の対象である二重摂動ベンチマークについて）。単独摂動 K562 の推論再現のみは中〜高。
- 主な障害:
  1. **二重摂動 (Norman) タスクのコード・config・チェックポイント・前処理済みデータがいずれも未公開**。公開範囲は K562 single-cell-line と cross-cell のみ（[C] README "Experiments" 節）。
  2. **学習コードが無い**（main.py は inference/predict/baseline のみ、Trainer.fit 呼び出し無し）。TxPert を Norman で一から学習するには学習ループを自作する必要がある。
  3. 本文最良モデル（二重摂動は GAT-MultiLayer + GO/PxMap/TxMap）が **Recursion プロプライエタリ KG に依存**し再現不能。公開可能なのは STRING+GO までで、著者自身「論文のモデルの方が高性能」と明記（[C] README）。
  4. GEARS split の具体的設定（seed, train_gene_set_size, subgroup 定義）が論文に記載されず**未確認**。
  5. 数値表が無く、図の目視値としか比較できない。
  6. "Batch only" baseline の実装が公開コードに無い。
  7. ライセンスが Recursion 非商用 EULA（コード・重み）。学術利用の可否は要確認。
- 必要計算資源の見積り: 論文・README に GPU 種別・学習時間・VRAM の記載は**無し（未確認）**。README は "Make sure you are on a system with compatible NVIDIA GPUs and CUDA drivers (typically a compute node)" とのみ記述し、バッチサイズを下げれば VRAM を減らせると示唆（`datamodule.batch_size=32`）。ストレージは公開データ zip 計約 2.7 GB（展開後はそれ以上）+ Norman データ（別途）。Norman は約 10 万細胞規模なので単独 GPU（16–40 GB）で学習可能と推測されるが**根拠なし＝未確認**。
- 環境（原著指定）: Python **3.12**（`.python-version`, README）、torch **2.6.0** / torchvision 0.21.0 / torchaudio 2.6.0、**CUDA 12.4**（README `module load CUDA/12.4.0`、pyproject の index `pytorch-cu124`, `data.pyg.org/whl/torch-2.6.0+cu124.html`）、lightning/pytorch-lightning 2.5.1、torch-geometric 2.6.1、torch-scatter 2.1.2、torch-sparse 0.6.18、scanpy 1.11.1、anndata 0.11.4、hydra/omegaconf、uv によるロック（`uv.lock` 同梱 ≒ 完全ピン留め）。([C] pyproject.toml, README.md, uv.lock)

## 17. Additive baseline applicability（Phase 0時点の見込み）
- **Additive-Single**: 適用可能性 **高**（概念上）。Fig. 3B の主設定は「両構成 single が train に既出」であり、train から各 single の mean Δ（batch-matched control 基準）を取り、test 対照平均に加算すればよい。実際、原著の General baseline がまさにこれを実装済み（[C] gspp/models/baselines.py L282–329）ので、**原著コードを流用して再計算できる**。ただし Norman 用データキャッシュと split が未公開のため、GEARS 版 Norman からキャッシュを自作する必要がある（[C] data/onboard_dataset.ipynb が onboarding 手順を提供）。Fig. 11 の "One/No single seen" サブセットでは構成 single が train に無いため Additive-Single は原理的に適用不可（原著は global Δ で代替）。
- **Additive-Regression**: 適用可能 と見込む。Norman の train には single と combo の両方が含まれる（GEARS simulation split では combo も train に入る）ので、遺伝子主効果を回帰で推定できる。ただし TxPert の評価系に合わせるには、batch-matched control 基準の Δ 表現と摂動レベル平均集計を踏襲する必要がある。train に含まれる combo 数は**未確認**。
- 想定される適用不能条件:
  - Norman の前処理済みデータ・split が公開されていないため、原著とまったく同一の train/test 分割を再現できない可能性（GEARS 公式 split と一致すれば解消）。
  - 原著 TxPert の二重摂動予測値を再現できない（重み・学習コード無し）ため、「加法 vs TxPert」の直接比較は、TxPert 側を再学習するか、図の目視値と比較するしかない。
  - Batch 情報（gem group 等）が Norman のどの obs 列に対応するか不明なら、batch-matched control が組めない → global control での近似になる。

## 18. Unconfirmed items（未確認事項）
1. 査読付き版の有無（arXiv v1 のみ確認、会議採択情報は検索で得られず）。
2. Norman の "94 single / 110 double" の正確な由来・フィルタ条件、細胞数、遺伝子数。
3. GEARS split の具体的設定（seed, train_gene_set_size, subgroup の定義、各 subgroup の摂動数）。
4. Fig. 3B / 11 の正確な数値、エラーバーの定義、反復（seed）数、TxPert vs additive の統計的有意性。
5. 二重摂動タスクで使用した TxPert のハイパーパラメータ（層数・次元・lr・epoch 等）と basal encoder 構成（§4.1.3 の記述から raw control と推測されるが明記なし）。
6. "Batch only" baseline の実装詳細（公開コードに無い）。
7. GPU 種別・VRAM・学習時間・総計算コスト。
8. Norman の batch 定義と batch-matched control の具体的運用。
9. GEARS / scLAMBDA のハイパーパラメータと学習条件。
10. 二重摂動での retrieval 指標（未報告）。
11. Fig. 3B と Fig. 11 "Both singles seen" が同一の実行結果かどうか。

## 19. Notes / candidate related papers / future research candidates
- 本論文は Ahlmann-Eltze et al. を含む複数の批判的ベンチマーク研究を §3 で明示的に引用し、「strong baselines を含めた厳密なベンチマーク」を自認している。RBA の観点では「加法 baseline を自ら置いた稀な例」であり、かつ **Fig. 3B での TxPert vs Additive の差が目視で ≈0.01** という点が最重要の監査ポイント。
- 関連候補論文: scLAMBDA (Wang et al. 2024, genePT ベース) — Norman 二重摂動で TxPert と拮抗し、Fig. 11 "No single seen" では TxPert を上回る。RBA の対象候補になりうる。
- 関連候補データ: Nadig et al. 2025 (Nat Genet, GSE264667) HepG2/Jurkat CRISPRi — 単独摂動のみで combinatorial 無し。
- 関連ツール: PerturBench（retrieval/Rank Average 指標の出典）、CausalBench（前処理）。
- 将来研究アイデア: (a) TxPert の潜在空間加算設計（z_{p1}+z_{p2} → 非線形 decoder）が、実際にどれだけ出力空間の非加法性を生んでいるかの測定。(b) Norman の GI score 高い組合せ（synergy/suppression）に層別した Pearson Δ 比較。原著はこの層別を行っていない。(c) Fig. 11 "No single seen" で scLAMBDA が TxPert を上回る現象の検証。
- UBC の修士論文（Lin Shuan (Wilson) Tu, open.library.ubc.ca item 1.0449273）が TxPert を扱っている可能性があるが、サイトのアクセスブロックで内容未確認。追加情報源になりうる。

## 20. Sources consulted
- arXiv:2505.14919v1 HTML 全文（https://arxiv.org/html/2505.14919v1）および abs ページ（投稿履歴）。2026-12-10 取得。
- 図 PNG: `figures/agency/benchmark_results.png`（Fig. 3）, `figures/agency/doubles-combined.png`（Fig. 11）を目視確認。
- GitHub: https://github.com/valence-labs/TxPert を `git clone --depth 1`（commit 08d82eea86746b044cf7531f4ec8c5f60e1cb73f, 2026-01-09）。読んだファイル: README.md, main.py, pyproject.toml, .python-version, configs/*.yaml, gspp/models/baselines.py, gspp/metrics.py, gspp/predictor.py, gspp/constants.py, gspp/data/datamodule.py, data/preprocessing_utils.py, data/onboard_dataset.ipynb。**実行していない**。
- Zenodo record 15420279 の API メタデータとファイル一覧・Readme.md（HTTP GET のみ）。
- Web 検索（査読版の有無の確認、2026-12-10）。
- ローカル作業ディレクトリ: /tmp/claude-1000/s/183012991968/scratchpad/11_TxPert/
