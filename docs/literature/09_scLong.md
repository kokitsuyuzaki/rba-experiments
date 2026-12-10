# 09 scLong — Literature Audit (Phase 0)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。

略号: **Main** = Nat Commun "Article in Press" 版 PDF（Ideker lab ミラー; 本文・Methods・Fig 凡例）、**SI** = Supplementary Information (41467_2026_69102_MOESM1_ESM.pdf)、**PRF** = Peer Review File (MOESM3)、**Repo** = github.com/BaiDing1234/scLong @ commit 41b7202（2025-11-03）。行番号は Repo の shallow clone に基づく。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | scLong: a billion-parameter foundation model for capturing long-range gene context in single-cell transcriptomics | Main p.1 |
| Authors | Ding Bai*, Shentong Mo*, Ruiyi Zhang*, Yingtao Luo, Jiahao Gao, Jeremy Parker Yang, Qiuyang Wu, Hamidreza Rahmani, Tiffany Amariuta, Danielle Grotjahn, Sheng Zhong, Nathan Lewis, Wei Wang, Trey Ideker, Pengtao Xie & Eric Xing（*equal contribution; 責任著者 Xie, Xing） | Main p.1–2 |
| Year / Venue | 2026 / Nature Communications（Received 2025-03-24, Accepted 2026-01-23, published 2026-02-05。監査に用いたのは "Article in Press"（unedited）版で、最終組版版との差異は未確認） | Main p.1; nature.com 記事 HTML の datePublished |
| DOI | 10.1038/s41467-026-69102-y | Main p.1 |
| Preprint (if any) | bioRxiv 10.1101/2024.11.09.622759（v1 2024-11-11, v2 2024-11-12; bioRxiv API で published DOI が上記 Nat Commun にリンク）。Research Square rs-5420259 も存在（PRF に「previously reviewed at another journal」と記載）。プレプリント版と出版版の数値差は未確認 | api.biorxiv.org; PRF p.1 |
| Official code | https://github.com/BaiDing1234/scLong（Zenodo アーカイブ: https://zenodo.org/records/17510567, "scLong v1.0", 2025-11-03, 338 KB zip, CC-BY-4.0） | Main "Code availability"; Zenodo API |
| Code license / last commit | Repo ルートに LICENSE ファイルなし（GRN_inference/LICENSE のみ存在、内容は DeepSEM 由来と推測されるが未確認）。Zenodo 上のライセンス表記は CC-BY-4.0。最終コミット 41b7202 "Show individual data points in barplots"（2025-11-03） | Repo; Zenodo API |

## 2. Method overview（提案手法の概要, 3–6行）
- 48M ヒト細胞 × 27,874 遺伝子で事前学習した約 1B パラメータの scRNA-seq foundation model（Main Results/Methods; SI Table 10）。
- 遺伝子表現 = Gene2Vec 初期化 + Gene Ontology グラフ上の GCN、発現値はそのまま連続値で埋め込み（Main Methods）。
- 細胞内で発現上位 4,096 遺伝子を large Performer（42 層, 32 heads, hidden 1,280）、残り 23,778 遺伝子を mini Performer（2 層, 8 heads, hidden 200）で処理し、全 27,874 要素に full-length Performer（2 層）をかける（Main Methods p.12）。
- 事前学習は masked expression reconstruction（MSE）（Main Methods 式(2)）。
- 遺伝子摂動予測では、scLong で control 細胞の各遺伝子表現を出し、GEARS の摂動埋め込み（二重摂動は単一摂動ベクトルの **和**）を加算 → ReLU → 3 層 MLP → GEARS decoder で摂動後発現を予測（Main Methods p.13; SI Fig 4; Repo GEARS/gears_reduce/model.py L284–298 で `pert_embeddings.sum(1)`）。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの。可能なら原文を短く引用）
- "scLong outperformed the seven baseline methods in most cases, across both Pearson correlation and MSE metrics, and under various test scenarios, including Seen 0/2, Seen 1/2, Seen 2/2, and Seen 0/1"（Main Results p.4）。7 baselines = GEARS, Geneformer, scGPT, scFoundation, UCE, ALM, No-Change。
- "The improvement of scLong was particularly notable in the Seen 0/1 and Seen 0/2 scenarios"（Main p.4）。
- ALM について: "the superior performance of scLong over the additive linear model (ALM) stems from its ability to learn comprehensive representations ... resulting in substantial gains over the ALM, particularly in the Seen 0/2 and Seen 1/2 scenarios"（Main Discussion p.8; SI §2.1 にも同文）。
- "scLong consistently outperformed the additive model across all evaluation metrics"（SI §2.1）。
- GI 分類: scLong の magnitude score は GEARS より ground truth との PCC が高く、top/bottom 15 の synergy/suppressor の overlap も GEARS より大きい（Main p.5; Fig. 2c,d）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| Main Fig. 2b | Seen 0/2, 1/2, 2/2（二重摂動）および Seen 0/1（未見単一）ごとの棒グラフ（n=5 runs, mean±SD, 各 run の点） | Norman (GEARS 前処理) | MSE (top20 DE), Pearson (top20 DE; 式(6)では delta) | GEARS, Geneformer, scGPT, scFoundation, UCE（ALM/No-Change は誤差が大きいため図から除外） |
| SI Table 1 | Fig 2b の数値表 + ALM と No-Change | 同上 | 同上 | No-change, Additive model(ALM), GEARS, Geneformer, scGPT, scFoundation, UCE, scLong |
| SI Table 11 / PRF Response Table 1 | scLong vs 各 FM/GEARS の two-sided t-test（BH 補正, Cohen's d）。**ALM/No-Change の行は無い** | 同上 | 同上 | GEARS, Geneformer, scGPT, scFoundation, UCE |
| Main Fig. 2c, 2d | 二重摂動の GI magnitude score（∆ij = α∆i + β∆j + c の √(α²+β²)）の PCC と top/bottom 15 overlap | Norman テスト二重摂動 | PCC, overlap 数 | GEARS のみ |
| Main Fig. 2e; SI Table 2 | 誤差の大きい 40 条件 × 90 遺伝子のヒートマップ（定性的） | Norman | MAE | なし |
| Main Fig. 7a,b; SI Table 6, 8, 15 | アブレーション（w/o LEG, Random LEG, w/o GO, Random GO）を Seen 4 カテゴリで | Norman | MSE, Pearson | scLong 変種 |

→ 多重遺伝子摂動（二重のみ）は **定量評価あり**（Fig. 2b, SI Table 1, Fig. 2c–d）。三重以上の組合せは評価対象外（Norman に存在しないため）。

主要数値（SI Table 1; mean±SD, n=5。ALM/No-change は SD 記載なし）:

| Model | Seen0/2 MSE | Seen0/2 P | Seen1/2 MSE | Seen1/2 P | Seen2/2 MSE | Seen2/2 P | Seen0/1 MSE | Seen0/1 P |
|---|---|---|---|---|---|---|---|---|
| No-change | 0.503 | 0.017 | 0.689 | 0.031 | 0.604 | −0.016 | 0.912 | −0.012 |
| Additive (ALM) | 0.346 | 0.716 | 0.343 | 0.765 | 0.135 | 0.846 | 0.233 | 0.509 |
| GEARS | 0.218±0.011 | 0.862±0.010 | 0.221±0.007 | 0.819±0.012 | 0.130±0.007 | 0.855±0.015 | 0.191±0.005 | 0.561±0.013 |
| scGPT | 0.199±0.010 | 0.885±0.010 | 0.217±0.006 | 0.820±0.013 | 0.126±0.007 | 0.877±0.017 | 0.170±0.005 | 0.577±0.013 |
| scFoundation | 0.190±0.006 | 0.860±0.008 | 0.193±0.025 | 0.806±0.010 | 0.119±0.001 | 0.809±0.033 | 0.172±0.003 | 0.581±0.013 |
| scLong | 0.170±0.004 | 0.893±0.005 | 0.204±0.005 | 0.834±0.001 | 0.123±0.011 | 0.884±0.007 | 0.167±0.002 | 0.625±0.005 |

（Geneformer, UCE は SI Table 1 参照。Seen 2/2 MSE では scFoundation 0.119 が scLong 0.123 より低い。）

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019 (GEARS 前処理版) | GEARS (https://github.com/snap-stanford/GEARS) の dataverse から初回実行時に自動 DL（`pert_data.load(data_name='norman')`） | CRISPRa (Perturb-seq) — 方式の記載は scLong 論文中に無く Norman 原著依存 | K562（scLong 論文中に明記なし。Norman 原著依存） | 105 | 131（二重のみ） | 91,205（5,045 遺伝子） | 未確認（GEARS dataverse の norman アーカイブサイズは本監査で未取得） | Main Methods p.13; Repo GEARS/train_dual_ddp_reduce_dec.py L40–46; README "Gene perturbation effects prediction" |
| 追加ファイル `gears_data` | 著者 SharePoint（README リンク） | — | — | — | — | — | 未確認（SharePoint は認証/ブラウザ前提で内容・サイズ未取得） | Repo README |
| （参考）事前学習データ 48M cells | CELLxGENE, Cell Blast, HCA。前処理済みチャンクは SharePoint `release_cells` | — | — | — | — | 48,024,242 | 未確認 | Main Data availability; README |

## 6. Preprocessing
- 遺伝子フィルタリング: GEARS 前処理済み Norman（5,045 遺伝子）をそのまま使用（Main Methods p.13）。scLong 入力時は 27,874 遺伝子リストに再インデックスし、Norman に無い遺伝子は 0 で埋める（Repo GEARS/gears_reduce/model.py `SCFM_different_genes`, `reindex_tensor_universal` filler='0'; 出力は Norman 遺伝子に戻す際 'mean' filler, embed.py L153–157 と同様）。Norman と 27k リストの重なり数はログ出力のみ（train_dual_ddp_reduce_dec.py L58–60）で論文に記載なし → 未確認。
- 正規化・変換: GEARS 前処理（log1p 正規化）に依存。README の Embed 節は "expressions are log1p normalized" を要求。Norman 固有の追加処理は記載なし。
- HVG数 / 遺伝子数: 5,045 遺伝子（GEARS 版）。
- その他: 入力 x はランダムに選んだ control 細胞 1 個、y は摂動細胞（GEARS 標準; Repo pertdata.py L374–385）。

## 7. Data split
- 方式: GEARS "simulation" split（`--split simulation` デフォルト, `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`）（Repo train_dual_ddp_reduce_dec.py L104–112; pertdata.py L162–211; data_utils.py L233–291）。論文は "We adopted the data split used in GEARS" のみ（Main Methods p.13）。
- train/val/test の構成: 細胞数 train 58,134 / val 6,792 / test 26,279（Main p.4, p.13）。摂動条件数の内訳（各 Seen カテゴリの条件数）は論文に記載なし → 未確認（split seed から再計算可能）。
  - アルゴリズム（コード）: 摂動遺伝子の 75% を train 遺伝子として抽出 → train 遺伝子の単独摂動は train、両方 train 遺伝子の combo は 75% train / 25% test(Seen 2/2)、片方のみ train 遺伝子の combo は test(Seen 1/2)、どちらも非 train の combo は test(Seen 0/2)、非 train 遺伝子の単独は test(Seen 0/1)。その後 **train 集合に再度 simulation split（0.9, 0.9）をかけて val を作る**（data_utils.py L153–163）。
- 単独摂動がtrainに含まれるか: Seen 2/2 では両構成遺伝子が第 1 段階の train 遺伝子だが、第 2 段階の val 分割で一部遺伝子の単独摂動が **val に移る** 可能性がある（コード上の挙動; 実際に何件が該当するかは未確認）。Seen 1/2 は 1 遺伝子、Seen 0/2 は 2 遺伝子とも単独摂動が train に無い（test に unseen single として存在）。Seen 0/1 は単一摂動。
- seed / 反復: Fig/Table は "n = 5 independent training runs with different random seeds"（Main Fig. 2 legend; SI §6）。ただし Repo の `--seed` は `prepare_split` に渡される（L64）ため seed を変えると split も変わる一方、図スクリプト出力名は `norman_split_1_mse_pearson.svg`（results_process/norman_mse_pearson.py L83）で split seed=1 固定を示唆。5 runs が split を変えたのかモデル初期化のみ変えたのかは **未確認**。gears_ddp.py L28 に `torch.manual_seed(0)` がモジュールレベルで固定されている点も要確認。README の実行例は `--seed=1` と `--seed=${seed}` を重複指定。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS | 20 epochs（"to replicate their reported results"）。他は未記載 | Main Methods p.13 |
| scGPT, scFoundation | 各自の提供 fine-tuning コードを直接使用。設定詳細未記載 | Main Methods p.13 |
| Geneformer, UCE | scLong と同じ方式（FM 表現 + GEARS 摂動表現 + GEARS decoder）で fine-tune。詳細未記載 | Main Methods p.13 |
| ALM (additive linear model) | Ahlmann-Eltze et al. bioRxiv 2024 (ref 28) の additive model と記載。**Seen 0/2, 1/2, 0/1（構成遺伝子の単独効果が train に無い）でどう予測したかの記述は本文・SI・コードのいずれにも無い**（Main は "(Methods)" と書くが Methods に ALM 節は存在しない）。実装コードは Repo に無い（grep で該当なし） | Main p.4; SI §2.1, §2.2; Repo |
| No-Change | 入力（control）発現をそのまま予測とする | Main p.4; SI §2.2 |
| 全手法共通 | validation 性能が下がり始めたら early stopping | Main Methods p.13 |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- "mostly the same as those used in GEARS"。GEARS encoder/decoder hidden 1024, ReLU。Adam(β=(0.9,0.999), ε=1e-8, weight decay 5e-4, lr 1e-3)。4 GPU × batch 16 × grad accumulation 8 = 実効 512。16 epochs（Main Methods p.13）。
- コード: `StepLR(step_size=1, gamma=0.5)`（gears_ddp.py L397–398、論文未記載）。best model は val `mse_de` 最小で選択（gears_ddp.py L461–463）。
- **backbone の扱い**: README 実行例は `--finetune_method frozen`（scLong の重みを凍結: gears_ddp.py L387–390; model.py L79–103）。論文は "fine-tuning" と表現するが backbone 全体を更新したかは明記なし → README とは "frozen" で一致、論文本文との整合は未確認。
- ハイパーパラメータ選択手順（探索の有無）: 記載なし → 未確認。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| MSE (top20 DE) | 論文式(5): MSE(ŷ[Dc], y[Dc])。コード `compute_metrics`: 条件ごとに予測/真値の細胞平均を取り、その DE20 上の MSE（`mse_de`） | Dc = top 20 DE | 条件ごとに算出 → Seen カテゴリ内で平均 | Main Methods p.14 式(5); Repo inference.py L174–231, gears_ddp.py L512–530 |
| Pearson (top20 DE) | 論文式(6): PCC(ŷ[Dc]−x[Dc], y[Dc]−x[Dc])（delta, x=pre-perturbation 細胞）。コードには (a) 絶対発現の `pearson_de`（compute_metrics）と (b) control 平均からの delta `pearson_delta_de` 系（deeper_analysis L583–600）の両方が出力される。Fig 2b/SI Table 1 がどちらのキーかは **未確認**（図スクリプトは前処理済み pkl `norman_mse_pod_pearson.pkl` を読むのみ） | 同上 | 同上 | Main 式(6); Repo results_process/norman_mse_pearson.py L28–29 |
| DE 遺伝子の定義 | **論文**: "20 genes with the highest variance across the expression vectors in Sc"（Main p.14）。**コード**: GEARS 前処理の `rank_genes_groups_cov_all`（scanpy rank_genes_groups による DE 上位 20; pertdata.py L361–373）。論文記述とコードが相違 | — | — | Main p.14; Repo pertdata.py, data_utils.py L15–66 |
| GI magnitude score | 予測/真値の平均摂動効果で ∆ij = α∆i + β∆j + c を解き √(α²+β²)。scLong/GEARS/真値間の PCC と top/bottom15 overlap | 未確認（解く際の遺伝子集合は本文に記載なし; Repo results_process/GI_analysis.py を Phase 1 で確認要） | 二重摂動ごと | Main Methods p.14 式(8); Fig 2c,d |

## 11. Replicates, seeds, statistical tests
- n = 5 independent training runs with different random seeds（Fig. 2 legend; SI §6）。
- scLong vs 各 baseline: two-sided t-test（n=5 vs 5）、Benjamini–Hochberg 補正、Cohen's d（SI Table 11; PRF Response Table 1 は査読対応で追加）。
- Main 本文は ALM・No-Change に対しても P 値（例: Seen 0/1 ALM P<0.001）を記載しているが、SI Table 1 の ALM/No-change には SD がなく、SI Table 11 にも ALM/No-Change の行がない → ALM の反復数・検定の詳細は未確認。
- 統計的に有意でない比較も存在（例: Seen 2/2 scGPT MSE adj P=0.649, Pearson adj P=0.401; Seen 0/2 scGPT Pearson adj P=0.162; SI Table 11）。

## 12. Ablations
- 内容: (1) 低発現遺伝子（LEG）: w/o LEG（top 4,096 のみ, mini encoder 除去）, Random LEG（mini encoder をランダム重み）、(2) GO グラフ: w/o GO（Gene2Vec のみ）, Random GO（ランダムグラフ）。摂動タスクでの数値は SI Table 6, 8、検定は SI Table 15（Main Fig 7a,b）。例: Seen 2/2 では w/o LEG Pearson 0.891 > full 0.884、w/o GO MSE 0.114 < full 0.123。
- 非加法効果を学習する構成要素を除いた比較の有無: **なし**。二重摂動の表現は GEARS 同様に単一摂動埋め込みの和で、その後の非線形 decoder を除く/線形化するアブレーションはない。事前学習なし（ランダム初期化 scLong）＋同じ head の比較も無い（GEARS 自体が「事前学習なし」の比較対象として扱われている; Main Discussion）。

## 13. Additive model comparison
- 原著に加法モデル比較はあるか: **あり**。ALM（Ahlmann-Eltze et al. 2024 bioRxiv, 本論文 ref 28）と No-Change を SI Table 1 で比較。Main 本文でも言及し、ALM/No-Change は "errors ... are considerably larger" として Fig. 2 から除外（Main p.4）。
- ある場合の結果: Seen 2/2（加法モデル本来の適用範囲）で ALM MSE 0.135 / Pearson 0.846 vs scLong 0.123 / 0.884、GEARS 0.130 / 0.855、scFoundation 0.119 / 0.809（SI Table 1）。Seen 0/2, 1/2, 0/1 では ALM が大きく劣る（Pearson 0.716, 0.765, 0.509）。
- 注意点（事実のみ）:
  - SI §2.1 は Ahlmann-Eltze の設定は Seen 2/2 のみと述べたうえで Seen 0/2, 1/2, 0/1 にも ALM 値を報告しているが、未見遺伝子の単独効果をどう扱ったか（0 とした / 何らかの埋め込みで補った等）の記述がない。特に単一未見摂動（Seen 0/1）で加法モデルが Pearson 0.509 を出す機序は文書から判断できない → 未確認。
  - ALM の学習データ（train のみか、val も含むか）、集計単位、DE 遺伝子の扱いが scLong と同一かも未記載 → 未確認。
  - ALM の SD・検定詳細なし（§11）。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- Seen 4 カテゴリ × 2 指標（MSE, Pearson on top20 DE）の平均値（n=5）比較と、FM/GEARS に対する BH 補正済み t-test（SI Table 11）。"in most cases" と限定付き。ALM/No-Change に対しては平均値の大小（および本文の P 値）。GI 分類は GEARS との PCC/overlap 比較のみ（検定の有無は Fig 2c 凡例で "significantly higher" とあるが検定方法の詳細は未確認）。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（GitHub + Zenodo v1.0） | https://github.com/BaiDing1234/scLong ; https://zenodo.org/records/17510567 | repo 132 files; Zenodo zip 338,293 B |
| Processed data | Norman: GEARS 経由で自動 DL。`gears_data`（GO グラフ等と推測されるが中身未確認）: SharePoint | README; https://mbzuaiac-my.sharepoint.com/:f:/g/personal/ding_bai_mbzuai_ac_ae/EpvKzQW4hI5Bnb88-iM7vE0B_e2_U5r_ZGXb_FILCLTw3Q | 未確認 |
| Pretrained weights | 公開（SharePoint）: `gocont_4096_48m_pretrain_1b_mix_2024-02-05_16-23-37.pth` + ハイパラ pkl `gocont_4096_48m_pretrain_1b_mix.pkl` + `selected_genes_27k.txt`, `selected_gene2vec_27k.npy`。HuggingFace 等のミラーは未確認 | 同上 SharePoint | 未確認（~1B params → fp32 で約 4 GB、bf16 で約 2 GB が下限の目安。ckpt に optimizer state 等が含まれる場合はそれ以上。実ファイルサイズは未確認） |
| Split files | 公開ファイルとしては無し（GEARS コードで seed から再生成; pertdata.py L182–241 が `splits/norman_simulation_{seed}_0.75.pkl` を生成）。SharePoint の `gears_data` に含まれるかは未確認 | — | — |
| Reported raw numbers (source data) | Source Data zip（MOESM4, 558,304 B）が Nature 上で公開。予測結果 `results` ディレクトリも SharePoint で公開と README 記載 | https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-026-69102-y/MediaObjects/41467_2026_69102_MOESM4_ESM.zip | 0.56 MB（Source Data）; results は未確認 |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中**
- 主な障害:
  1. 重み・補助ファイルが SharePoint（MBZUAI 個人 OneDrive）のみで、自動 DL・長期保存性・サイズが未確認。
  2. ALM の Seen 0/2, 1/2, 0/1 における実装が不明（§13）。原著の ALM 数値を再現できない可能性。
  3. 5 runs の seed が split を変えるのか不明（§7）。Fig 2b 用 pkl の metric キー（pearson vs pearson_delta）が未確認（§10）。
  4. 論文の DE 定義（最大分散）とコード（rank_genes_groups）の相違。
  5. 学習スクリプトは DDP 前提（`dist.init_process_group(backend='nccl')`; train_dual_ddp_reduce_dec.py L27–31）。単一 GPU では torchrun nproc=1 で走る可能性はあるが未検証。
  6. 各 baseline（scGPT, scFoundation, Geneformer, UCE）の fine-tuning 設定が論文に記載なく、Repo にも baseline 用スクリプトは見当たらない（GEARS 以外）。
  7. Repo 内にハードコードされた著者環境パス（例: train_dual_ddp_reduce_dec.py L121–133 のデフォルト, results_process/*.py の `/l/users/ding.bai/...`）。
- 必要計算資源の見積り: 原著の摂動 fine-tune は 4 GPU × batch 16（GPU 機種は摂動タスクについて未記載; 事前学習は 12 ノード × 8 A100 80GB, 35 GPU days）（Main Methods p.12–13）。frozen backbone なら 1B 重み（約 2–4 GB）＋ 27,874 トークンの Performer forward（no grad）で、48 GB L40S 1 枚・batch 16 が収まるかは **未確認**（Phase 1 でメモリ計測要）。実効 batch 512 は accumulation 増で再現可能と考えられるが、学習時間は未確認。ストレージ: Norman（GEARS）+ 重み + gears_data で数 GB〜十数 GB 程度と見込むが実サイズ未確認。
- 環境: `sclong.yml` で Python 3.9.19, PyTorch 2.3.1 (pytorch-cuda 11.8; cuda-runtime 11.8.0), cell-gears 0.1.2, scanpy 1.10.1, anndata 0.10.8, torch-geometric 2.5.3, numpy 1.26.4（Repo sclong.yml L19–25, L86–90, L114–236）。README 本文は Python 3.7.16 / PyG 2.3.0 / scanpy 1.9.3 を列挙しており yml と矛盾（README "Install"）。yml には清華ミラーのチャネルが含まれる。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single: **Seen 2/2 のみ適用可能（条件付き）**。両構成遺伝子が train 遺伝子だが、GEARS の二段階 split で一部の単独摂動が val に入る可能性があり（data_utils.py L153–163）、その場合 train のみでは単独効果が欠ける。train+val を使うか、該当 combo を除外するかの方針決定が必要。Seen 1/2・0/2・0/1 は構成遺伝子の単独効果が学習データに無いため厳密には適用不能（未見遺伝子の効果を 0 とする変種は定義可能だが、それは「加法」ではなく部分的 No-Change）。
- Additive-Regression: train の単独＋二重摂動から遺伝子主効果を回帰推定可能。Seen 2/2 は適用可能。Seen 1/2 では「片方の遺伝子が train combo にも登場しない」ため（simulation split の定義上、非 train 遺伝子を含む combo は全て test）その遺伝子の主効果は推定不能 → Seen 1/2・0/2・0/1 は適用不能。
- 想定される適用不能条件: 未見遺伝子を含む全カテゴリ（Seen 0/1, 0/2, 1/2）。原著の評価の主張（"particularly notable in Seen 0/1 and Seen 0/2"）の大部分はこれらのカテゴリにあるため、RBA の加法比較が有効なのは主に Seen 2/2 となる。

## 18. Unconfirmed items（未確認事項）
1. ALM の Seen 0/2, 1/2, 0/1 における実装・学習データ・反復数（論文・SI・コードに記載なし）。
2. 5 runs の seed が split を変えるか否か、各 Seen カテゴリの条件数。
3. Fig 2b / SI Table 1 の Pearson が絶対発現か delta か（コードは両方出力; 論文式(6)は delta）。
4. DE20 の定義（論文: 最大分散 vs コード: rank_genes_groups）のどちらが実際に使われたか（コード上は後者）。
5. 重み ckpt・`gears_data`・results ディレクトリの実サイズと中身（SharePoint 未取得）。
6. 摂動タスクの fine-tune GPU 機種・時間、および L40S 48GB 単体での VRAM 適合性。
7. 論文の "fine-tuning" で backbone を更新したか（README は frozen）。
8. Seen 2/2 test combo の構成単独摂動が val に入る件数。
9. baseline（scGPT, scFoundation, Geneformer, UCE）の fine-tune 設定・コード。
10. Repo ルートのライセンス（ファイル無し; Zenodo は CC-BY-4.0）。
11. Article in Press 版と最終版、bioRxiv 版間の数値差。
12. GI magnitude score の計算に使う遺伝子集合と Fig 2c の検定方法。

## 19. Notes / candidate related papers / future research candidates
- scLong は原著自体が Ahlmann-Eltze et al.（bioRxiv 2024 版）の additive model・No-Change を比較対象に含めており、RBA 対象の中でも「加法比較を原著が実施済み」の例。RBA では、原著 ALM の未見遺伝子カテゴリでの定義を明らかにした上で、Seen 2/2 に限定した Additive-Single / Additive-Regression との比較が焦点になると考えられる。
- 二重摂動の表現が GEARS と同じく単一摂動埋め込みの和であるため、「和の後の非線形 decoder がどれだけ非加法成分を捉えるか」を、予測値の加法残差（pred_AB − pred_A − pred_B + ctrl）と真の残差の相関で評価する解析が将来研究候補。Repo の results_process/NA_analysis.py, detail_analysis.py に "non-additive figures for seen_2_2" という未発表と思われる解析コードがあり（論文本文に対応図は見当たらない）、参考になる可能性。
- 追加候補論文: Ahlmann-Eltze et al. 2025 Nat Methods（ref 28 の出版版）; SC-MAMBA2 (bioRxiv 10.1101/2024.09.30.615775, 長系列 scFM。摂動ベンチの有無は未確認)。
- 同一 GEARS simulation split を用いる scGPT / scFoundation / GEARS の RBA 監査と split 生成コード（cell-gears 0.1.2 vs scLong 同梱 fork）を共通化できる可能性。

## 20. Sources consulted
- Nat Commun Article in Press PDF: https://idekerlab.ucsd.edu/wp-content/uploads/2026/02/DingBai-NatCommun-2026.pdf（Results p.4–5, Discussion p.8, Methods p.12–14, Data/Code availability p.17–18, Fig. 2, Fig. 7 legends）
- nature.com 記事ページ（datePublished, ESM リンク）: https://www.nature.com/articles/s41467-026-69102-y
- SI: https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-026-69102-y/MediaObjects/41467_2026_69102_MOESM1_ESM.pdf（§2.1, §2.2, §5, §6; Tables 1, 2, 6–11; Fig 4）
- Peer Review File: .../41467_2026_69102_MOESM3_ESM.pdf
- Source Data: .../41467_2026_69102_MOESM4_ESM.zip（サイズのみ確認、未 DL）
- bioRxiv API: https://api.biorxiv.org/details/biorxiv/10.1101/2024.11.09.622759
- Zenodo API: https://zenodo.org/api/records/17510567
- GitHub repo (shallow clone, commit 41b7202): README.md, sclong.yml, GEARS/train_dual_ddp_reduce_dec.py, GEARS/gears_reduce/{pertdata.py, data_utils.py, gears_ddp.py, inference.py, model.py}, embed.py, results_process/{norman_mse_pearson.py, NA_analysis.py}
