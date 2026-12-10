# 10 PertAdapt — Literature Audit (Phase 0)

> Status: Phase 0（デスクリサーチのみ。コードは実行しておらず、データもダウンロードしていない）
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目には出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
> 略記: 「bioRxiv」= bioRxiv v1 PDF（2025-11-21 掲載、全15ページ、本文と Appendix A–D を含む）。「Bioinf」= Bioinformatics 42(Suppl_1) btag307 の出版版（OUP の HTML 本文を WebFetch で要約経由で確認。Supplementary PDF は取得できず）。「code」= github.com/BaiDing1234/PertAdapt の HEAD 63882d6（2026-10-01）を shallow clone したもの。コード上のパスは `scFoundation/PertAdapter/` を基準にする（AIDOCell 側もほぼ同じ構成）。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | PertAdapt: Unlocking Single-Cell Foundation Models for Genetic Perturbation Prediction via Condition-Sensitive Adaptation | bioRxiv p.0 / Bioinf |
| Authors | Ding Bai, Le Song†, Eric P. Xing†（MBZUAI。Xing は CMU にも所属。†は責任著者） | bioRxiv p.0 |
| Year / Venue | 2026, *Bioinformatics* 42(Supplement_1), btag307（ISMB proceedings 号。2026-07-07 出版。Open Access, CC BY-NC 4.0） | Bioinf のページ / code README "Cite Us" |
| DOI | 10.1093/bioinformatics/btag307 | Bioinf |
| Preprint (if any) | bioRxiv 10.1101/2025.11.21.689655（v1, 2025-11-21, CC-BY 4.0） | bioRxiv ヘッダ |
| Official code | https://github.com/BaiDing1234/PertAdapt | bioRxiv Abstract "Availability" / Bioinf |
| Code license / last commit | LICENSE ファイルなし（GitHub API の license=null）。HEAD 63882d6 は 2026-10-01、commit 数19、repo 作成日 2025-11-19 | `gh api repos/BaiDing1234/PertAdapt` |

**同定について**: 「PertAdapt」という名前の論文は、検索した範囲（WebSearch 2回）ではこの1本（preprint と出版版の2版）しか見つからなかった。似た名前・テーマの別論文は §19 にまとめた。いずれも別手法なので、ID 10 はこの論文と判断した。同じ研究は Ding Bai の MBZUAI 博士論文（2026, irep.mbzuai.ac.ae）にも1章として収録されているらしい（検索結果の要約による。原文は未確認）。

## 2. Method overview（提案手法の概要）
- 事前学習済み single-cell FM（scFoundation 100M、または AIDO.Cell 3M/10M/100M）を **frozen** のまま使い、ランダムにペアリングした control 細胞の全19,264遺伝子の表現 F(x)∈R^{N×D} を得る（bioRxiv §2.1, §2.2.1）。
- 摂動条件は GEARS の GNN encoder（GO graph, 1層, hidden 512）を scratch から学習して埋め込む。2遺伝子摂動の埋め込みは単独の埋め込みの和 p({j1,j2})=p({j1})+p({j2}) として定義（bioRxiv §2.2.1）。コード上は和の後に `pert_fuse` MLP を通す（`gears/model_new.py` L200–214）。
- 「Perturbation adapter」は、F(x) の各行に p(c) を加えたものに masked MHA（遺伝子同士が GO term を1つも共有しなければ mask=−∞。D=512, H=8）、LayerNorm、FF を順にかける（bioRxiv §2.2.2, Fig.2a）。その後、遺伝子ごとの MLP head が Δ を出し、control 発現に足して予測値とする（ŷ_j = x_j + MLP_j(e_j)。§2.2.3）。
- 「Adaptive loss」は全遺伝子 MSE と top-k(=20) DE 遺伝子 MSE の和で、各項の重みを stopgrad で動的に決める（α_all=(L_all+L_DE)/L_all など。§2.3, Fig.2b）。

## 3. Original claims（原著の主要な主張。多重摂動予測に関するものを中心に）
- "Extensive experiments across seven perturbation datasets, including both single- and double-gene settings, demonstrate that PertAdapt consistently outperforms non-pretrained and FM baselines."（Abstract）
- "PertAdapt demonstrates strong capacity for modeling multiplexed gene interactions"（Abstract）
- Norman について: "Across all evaluation scenarios, PertAdapt consistently outperforms prior baseline models, regardless of the chosen backbone."; seen 0/2 では native scFoundation / AIDO.Cell に対して MSE を約11.5%/11.2% 改善; "The largest gain ... seen 2/2 scenario, where PertAdapt with the scFoundation backbone reduces MSE by 42.6% and increases the Pearson correlation by 2.9%."（bioRxiv §3.1）
- GI 指標（magnitude=synergy, model fit=neomorphism）の予測 MSE で全手法中最小（§3.1, Fig.3）。
- Linear model について: "the simple linear model performs competitively with most nonlinear baselines, including the pretrained foundation models ... In contrast, PertAdapt substantially surpasses the linear baseline"（§3.2。single-gene の文脈）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Table 1**（bioRxiv / Bioinf とも Table 1。数値は両版で同一） | Overall / Seen 0/2 / Seen 1/2 / Seen 2/2 | Norman（K562 CRISPRa） | top-20 DE 遺伝子での pseudobulk MSE と Pearson（5 split の平均） | No-Change, Linear Model (PCA-based, [Ahlmann-Eltze 2025]), GEARS, scGPT, GeneCompass, scFoundation(native), AIDO.Cell(native), scFoundation+Ours, AIDO.Cell+Ours |
| **Fig.3** a/b | GI 指標 magnitude と model fit（dCor）の、予測値と GT の MSE | Norman の double（どの subset が対象か: 未確認。コード上は seen2 用の関数 `get_test_set_results_seen2` があるが、Fig.3 の値を出したスクリプトはリポジトリにない） | MSE（error bar: bioRxiv の caption は SD、Bioinf の caption は 95% CI。`results_process/magnitude_dcor_mse_plot.py` は std×t_{0.975,4}/√5 で 95% CI を描く） | No-Change 以外の8手法（`results_process/csv/norman_magnitude_mse.csv`） |
| **Table A2**（bioRxiv Appendix D） | Overall（全テスト摂動）を top-50/100/200 DE と全遺伝子で評価 | Norman | MSE, Pearson | Table 1 と同じ |
| **Table 3**（bioRxiv。Bioinf では Table 4） | ablation（Norman Overall と RPE1） | Norman | MSE, Pearson（top-20 DE） | FM/PA/AM/L_adapt の組合せ |
| **Fig.4a** | AIDO.Cell 3M/10M/100M でのスケーリング（Norman Overall MSE） | Norman | MSE | AIDO.Cell native と +Ours の比較 |

多重摂動は定量評価されている（yes）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman 2019 | 原著 Norman et al. Science 2019（GSE133344。ファイル名 `gse133344_k562gi_oe_pert227_84986_19264_withtotalcount` から判断）。scFoundation の前処理済み版を著者の OneDrive で配布 | CRISPRa（OE） | K562 | 101 | 125 | 84,986（1-gene 細胞 45,342、2-gene 細胞 32,369。残りは control と思われるが未確認） | 未確認。h5ad は未計測。GEARS 形式の `cell_graphs.pkl` は細胞ごとに dense 19,265 次元の X と y を持つ（`gears/pertdata.py` L321–337）ので、概算で 84,986×19,265×4B×2 ≈ 13 GB（コードからの推定） | bioRxiv Table A1, README |
| Replogle RPE1 | Replogle 2022 | CRISPRi | RPE1 | 1,543 | 0 | 162,733 | 未確認 | Table A1 |
| Replogle K562 | Replogle 2022 | CRISPRi | K562 | 1,092 | 0 | 162,751 | 未確認 | Table A1 |
| Nadig HepG2 | Nadig 2025 | CRISPRi | HepG2 | 1,615 | 0 | 118,877 | 未確認 | Table A1 |
| Nadig Jurkat（Table A1 の表記は "Nadig K562"） | Nadig 2025 | CRISPRi | Jurkat（本文と README）/ K562（Table A1 の表記）。**表記の不一致あり** | 1,580 | 0 | 141,428 | 未確認 | Table A1 vs §2.4.3, README |
| Adamson 2016 | scFoundation の前処理版 | CRISPRi | K562 | 78 | 0 | 63,857 | 未確認 | Table A1 |
| Dixit 2016 | scFoundation の前処理版 | CRISPR KO | K562 | 20 | 0 | 37,160 | 未確認 | Table A1 |

注: Norman の double 数は本文中で揺れている。§1 は "125 double-gene perturbations"、§2.4.3 は "∼200 double-gene perturbations"（Bioinf も同じ揺れ）。Table A1 とファイル名（pert227 = 101+125+ctrl）から見て125が正しいと考えられる。

## 6. Preprocessing
- 遺伝子フィルタリング: scFoundation/AIDO.Cell の入力遺伝子リスト19,264個に揃える（bioRxiv Appendix A。`preprocess/preprocess.py` と `OS_scRNA_gene_index.19264.tsv`）。HVG 選択はしない。
- 正規化・変換: 論文には "normalized the raw count matrices using log1p" とだけある（Appendix A）。コードは `sc.pp.normalize_total`（target_sum は既定値。つまり細胞ごとの総カウントの中央値）の後に `sc.pp.log1p` を実行している（`preprocess/preprocess.py` L84–85）。総カウントは `obs['total_count']` に保存し、scFoundation の入力に連結する（L77–80, `pertdata.py` L370–373）。
- HVG数 / 遺伝子数: 19,264遺伝子すべて。
- その他: 非ゼロ遺伝子が200個以上の細胞だけを残す（`BasicFilter qc_min_genes=200`）。細胞数30以上の摂動条件だけを残す（Appendix A。コードでの実装箇所は未確認）。GO graph に含まれない摂動遺伝子を持つ条件は除外する（`pertdata.py` L81–89）。DE 遺伝子は GEARS と同じ方法で決める。`sc.tl.rank_genes_groups`（scanpy の既定 t-test、rankby_abs、reference=ctrl）を**テスト条件を含む全データ**に対して実行する（`gears/data_utils.py` L15–70 `get_DE_genes`）。Norman / Adamson / Dixit は scFoundation が前処理したデータを使用。control 細胞は摂動細胞1個ごとに一様ランダムに1個を選んで組にする（`pertdata.py` L366–368, `num_samples=1`。bioRxiv §2.1）。

## 7. Data split
- 方式: GEARS の **simulation split** を実装そのままに近い形で使っている（`train_ddp.py` `--split simulation`、`train_gene_set_size=0.75`、`gears/data_utils.py` `DataSplitter.get_simulation_split` L236–293。`combo_seen2_train_frac=0.75`）。論文は「25% of the perturbations → test」と書いているが（§2.4.3）、実装ではまず**摂動遺伝子**の75%を train 候補に選び、次の規則で振り分ける。
  - test = unseen_single（train 候補外の遺伝子の single）+ combo_seen1 + combo_seen0 + combo_seen2 の25%。
  - train = train 候補遺伝子の single + combo_seen2 の75%。
  - train 部分を同じ関数で再分割する（遺伝子90%、seen2 combo 90%）。これが train/val（L161–164）。ctrl は train に入る。
- train/val/test の構成: Norman の各 subgroup の具体的な件数は論文に記載がない（未確認。split pkl は配布データに含まれる可能性があるが未確認）。
- 単独摂動が train に含まれるか:
  - **seen 2/2**: 2遺伝子とも train 候補遺伝子なので、通常は single も train-level に入る。ただし train/val の再分割で一部の遺伝子が val 側（val の unseen_single）に回ることがある。また Norman には single が存在しない遺伝子の combo もありうる。両方の single が厳密に train にある combo の割合は未確認。
  - **seen 1/2**: 片方の single は test にある（unseen）。
  - **seen 0/2**: 両方の single が test にある。
  - **Overall**: 上記3つに加えて unseen_single（single のテスト摂動）も含む。`compute_metrics` はすべてのテスト摂動で平均するため（`gears/inference.py` L63–118）。論文は Overall を「all tested perturbations」と書くだけで、single を含むことを明記していない。
- seed / 反復: 「five independent train/validation/test sets」の平均（§2.4.3）。配布スクリプトは `seed=1` だけ（`run_sh/run_norman.sh`）で、残り4つの seed の値は未確認（1–5 と考えられるが、根拠となる記載はない）。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| No-Change | control の入力発現をそのまま予測とする | §2.4.2 |
| Linear Model | 「PCA-based linear model [24]」（Ahlmann-Eltze 2025）。2遺伝子摂動への適用方法、とくに seen 0/2 の扱いの記載なし。実装もリポジトリにない（未確認） | §2.4.2 |
| GEARS | 原著のハイパーパラメータで epoch を延長し、統一した early stopping を適用 | §2.4.2 |
| scGPT / GeneCompass / scFoundation / AIDO.Cell（native） | 各手法の native な finetune 手順と公開重みを使用（scFoundation / AIDO.Cell / GeneCompass の native 版は GEARS 型のデコーダを使う） | §2.4.2, §1 |
| Additive（単独効果の和） | **なし** | §2.4.2 |
ベースラインの学習コードと出力はリポジトリにない（`grep` で該当なし）。各 baseline の具体的な epoch 数と early stopping 規則は未確認（Bioinf の Supplementary C 以降に記載がある可能性あり。Supplementary PDF は未取得）。

## 9. Hyperparameters of the proposed method
- 論文の記載: k=20, D=512, H=8, head dim 64。最大20 epoch、validation loss で early stopping。DDP 4 GPU、GPU あたり batch 4 × accumulation 2 で実効 batch 32。Adam lr 1e-3（§2.4.3）。Norman の validation で grid search を実施（k∈{20,50,100,200}, D∈{64,256,512,1024}, H∈{2,4,8,16}。Appendix C）。
- **論文とコードの差異**:
  - (a) `run_sh/run_norman.sh` は `lr=0.01`（論文は1e-3）。
  - (b) `StepLR(step_size=1, gamma=0.5)` で毎 epoch 学習率を半減させる（`gears/gears_ddp.py` L433–434, L493）。論文には記載なし。
  - (c) `--ddp_loss_weight=5.0` で loss を5倍にしている（L466/480）。
  - (d) L_all はコード上、摂動ごとの**非ゼロ遺伝子**（`dict_filter` = `non_zeros_gene_idx`）だけで計算する（`gears/utils.py` L305–348）。論文の定義は全 N 遺伝子。
  - (e) モデル選択は validation の top-20 DE MSE（`mse_de`）が最小の epoch（`gears_ddp.py` L515–518）。
  - (f) `train_gene_set_size=0.75` は shell 変数として定義されているが、torchrun には渡しておらず、argparse の既定値 0.75 がそのまま使われる。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| MSE (top-20 DE) | 予測 pseudobulk（条件内の細胞平均）と GT pseudobulk の、**発現値そのもの**の MSE（Δ ではない） | 条件ごとの top-20 DE（t-test、\|score\| 順、全データで計算） | 条件ごとに計算してから、Overall / seen subgroup 内で平均。5 split で平均 | Appendix B, `inference.py` `compute_metrics` L63–118 |
| Pearson (top-20 DE) | 発現値（Δ ではない）の pseudobulk 同士の Pearson。NaN は0にする | 同上 | 同上 | 同上 |
| MSE/Pearson（50/100/200 DE、全遺伝子） | 同上 | 各集合 | 同上 | Table A2, `deeper_analysis` |
| Magnitude MSE / Model-fit MSE | Δ_ij=α̂Δ_i+β̂Δ_j+c を Theil-Sen で fit し、magnitude=√(α̂²+β̂²)、model fit=dCor(Δ_ij, α̂Δ_i+β̂Δ_j)。予測と GT の値の MSE。Δ_i, Δ_j に予測値を使うのか GT を使うのかは未確認 | 未確認（GEARS の慣例では high-UMI 遺伝子。コードは `get_high_umi_idx` を持つ） | 摂動平均、5 split | Appendix B, Fig.3 |
注: 発現値での Pearson は control の発現構造に支配されやすい。そのため No-Change でも0.73と高い（Table 1）。

## 11. Replicates, seeds, statistical tests
- 5つのランダム split の平均（§2.4.3）。Table 1 には SD を載せていない（Bioinf では 95% CI が Supplementary Section F / Table S4 にあるとされる。未確認）。
- 有意性検定はない（Bioinf のページ要約による）。
- Fig.3 / Fig.4 の error bar の記載が版で異なる。bioRxiv は SD、Bioinf は 95% CI。コードは CI を描画している。

## 12. Ablations
- 内容: Table 3（Bioinf では Table 4）。scFoundation と AIDO.Cell それぞれについて、FM（ランダム初期化の frozen FM で置換）、PA（backbone の元の perturbation decoder で置換）、AM（mask なし）、L_adapt（元の loss で置換）の6構成を比較。対象は Norman Overall と Replogle RPE1。例: scFoundation では native が 0.210、+PA+AM が 0.183、+L_adapt が 0.178、full が 0.156（MSE）。
- 非加法効果を学習する構成要素を除いた比較: **なし**。combo の摂動埋め込みは和をとったあと MLP を通す構造。加法的に制約したモデルや、相互作用項を除いた比較は行っていない。

## 13. Additive model comparison
- 原著に加法モデルとの比較はあるか:
  - 単独効果の和（Additive）: **なし**。
  - No-Change: あり。
  - PCA-based Linear Model [Ahlmann-Eltze]: あり。ただし double への適用方法は未記載。
  - Ahlmann-Eltze 2025 を引用しているにもかかわらず、同論文の "additive" baseline は採用していない。
- 結果（Table 1, MSE / Pearson）:
  - Linear Model: seen 2/2 で 0.122 / 0.877。native FM（0.124–0.158）と同等以上で、PertAdapt（0.070 / 0.902）より劣る。
  - Linear Model の Overall: 0.231 / 0.780。
  - Fig.3 の magnitude MSE: Linear 0.773、GEARS 0.852（`results_process/csv/norman_magnitude_mse.csv`）。PertAdapt 2種の値はこの csv にある（未転記）。

## 14. Basis of superiority claim
Table 1 で、top-20 DE の MSE / Pearson の5 split 平均が、Overall・seen 0/2・1/2・2/2 のほぼすべてで最良か2位（太字・下線）であること。加えて Fig.3（GI 指標の MSE が最小）と Table A2（DE 集合を変えても概ね最良）。有意性検定や split ごとのばらつきとの比較は本文にない。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（ライセンス表記なし） | github.com/BaiDing1234/PertAdapt | 16 MB（clone） |
| Processed data | 著者の OneDrive（MBZUAI SharePoint）で公開。7データセット、`go.csv`、`go_mask_19264.npz`、`scfoundation_genes.txt` | README "Dataset Download" | 未確認（h5ad 合計で数 GB 規模と思われるが未計測。GO mask は 19,264² の疎行列で、約8.1%が非ゼロ） |
| Pretrained weights | scFoundation `models.ckpt`（biomap の SharePoint と著者による backup）。AIDO.Cell 3M/10M/100M（HF `genbio-ai`）。**PertAdapt の学習済み重みは非公開**（README に記載なし） | README, `scFoundation/model/models/download.txt` | パラメータ数（約100M / 3M / 10M / 100M）× fp32 から概算して約0.4 / 0.012 / 0.04 / 0.4 GB。実際のファイルサイズは未確認 |
| Split files | リポジトリにはない。GEARS 方式で seed から再生成する（`pertdata.py` L164–233）。配布データに含まれるかは未確認 | — | — |
| Reported raw numbers | Fig.3 の値（`results_process/csv/norman_magnitude_mse.csv`）と Fig.4 の値（`pkl/scaling_trend.pkl`）はある。Table 1/2 の split ごとの値や予測値はない | repo | KB 規模 |

## 16. Reproducibility assessment
- 再現の見込み: **中**。
- 主な障害:
  - (1) baseline（Linear, GEARS, scGPT, GeneCompass, native FM）の実行コードがなく、Linear Model の double への適用方法も不明。
  - (2) 5 split の seed 値が不明。
  - (3) 論文とコードの不一致（lr、StepLR、loss の遺伝子集合）。
  - (4) スクリプトに著者環境の絶対パスが直書きされている（`/l/users/ding.bai/...`、`model_new.py` の `/root/autodl-tmp/data/go_mask_19264.npz`）。
  - (5) AIDO.Cell 版は ModelGenerator への手作業の組み込みが必要（README）。
  - (6) Bioinf の Supplementary（A–K）を未取得。
- 必要計算資源の見積り:
  - 論文の記載は「DDP on 4 GPUs」だけで、GPU 種は未記載（未確認）。
  - adapter は N=19,264 の masked MHA を torch `MultiheadAttention` で実行する（`model_new.py` `PertAdapterNew` L218–）。attention 行列は batch 4 × 8 head × 19,264² × 4 B ≈ 47 GB（fp32 の単純推定）となり、80 GB 級の GPU が4枚必要になる可能性が高い（コードからの推定。実測なし）。
  - scFoundation 100M の forward も全遺伝子で行う。
  - RAM: GEARS 形式の dense cell graph で Norman だけでも 10 GB 超（推定）。
  - 学習時間: 未確認（Bioinf の Supplementary Table 12 に計算コストの記載があるとされる）。
- 環境:
  - `environment.yml`（scFoundation 版）: Python 3.12.12、torch 2.9.1+cu130（CUDA 13.0）、torch-geometric 2.7.0、scanpy 1.12、numpy 2.4.2、pandas 3.0.1、anndata 0.12.6、dcor 0.7、local-attention 1.11.2、omegaconf 2.3.0。
  - README は「the environment is not strict」とし、下限バージョン（Python ≥3.7.16, scanpy ≥1.9.3, PyG ≥2.3.0 など）だけを示している。
  - AIDO.Cell 版は ModelGenerator 環境（バージョン未確認。run script は `miniconda3/envs/aido` を `LD_PRELOAD` で参照）。
  - 論文中に環境バージョンの記載はない。

## 17. Additive baseline applicability
- **Additive-Single**: 部分的に適用できる。Norman simulation split の **seen 2/2** subset では、両 single が train（または val）に存在するので適用できる。ただし train/val 再分割で val に回った single を「training data」とみなすかどうか、single が存在しない遺伝子の扱いは、実際の split を生成して確認する必要がある。seen 1/2・0/2 と Overall（unseen single を含む）には、test 側の single 効果が観測されていないので直接は適用できない。
- **Additive-Regression**: seen 2/2 では適用できる（train の single と combo から遺伝子主効果を fit）。seen 1/2 と 0/2 では未観測遺伝子の主効果を推定できないため適用できない（0 とするなどの規則を定めれば Linear/No-Change に近い fallback になる）。
- 想定される適用不能条件: seen 0/2 と 1/2。single-gene データセット6つ（Table 2）は多重摂動ではないので対象外。評価指標が発現値（Δ ではない）の top-20 DE MSE/Pearson であるため、加法予測は x_ctrl_mean + ΣΔ_single の形で発現値に戻して評価する必要がある。

## 18. Unconfirmed items（未確認事項）
- Bioinf の Supplementary Sections A–K（baseline の詳細、95% CI、計算コストの Table 12、data efficiency）の内容。PDF を取得できなかった。
- Bioinf 本文と bioRxiv の数値以外の差分。Table 1 は一致を確認。GSEA（Dixit）と data efficiency は Bioinf で追加されている。
- Linear Model の double 摂動への適用方法。
- 5 split の seed 値。Norman の各 subgroup のテスト件数。
- Fig.3 の評価 subset、遺伝子集合、Δ_i に予測値と GT のどちらを使うか。
- 細胞数30以上という条件フィルタのコード上の実装箇所。
- GPU 種、VRAM、学習時間。データと重みの実ファイルサイズ。
- Table A1 の "Nadig K562" と本文の "Nadig Jurkat" の不一致。Norman の double 数（125 か ~200 か）。
- PertAdapt の学習済み重みが公開されているか（README に記載なし）。

## 19. Notes / candidate related papers / future research candidates
- 名前やテーマが近い別論文（PertAdapt とは別手法。参考として記録）:
  - arXiv 2412.13478 "Efficient Fine-Tuning of Single-Cell Foundation Models Enables Zero-Shot Molecular Perturbation Prediction"（薬剤摂動向けの FM adapter）。
  - arXiv 2602.18885 "Learning Adaptive Perturbation-Conditioned Contexts"（内容未確認）。
- 同じ著者グループ（MBZUAI / GenBio, Le Song, Eric Xing）は AIDO.Cell の開発元でもある。AIDO.Cell の native 版を自前で実行した結果が比較に含まれている。
- 監査上の観点:
  - Linear Model の seen 2/2 MSE（0.122）が native FM 群（0.124–0.158）と同等以上である。Additive を加えた場合に PertAdapt（0.070）との差がどう変わるかを見る価値がある。
  - 評価は発現値の Pearson で行われており、Δ ベースの指標では序列が変わる可能性がある。

## 20. Sources consulted
- bioRxiv v1 PDF: https://www.biorxiv.org/content/10.1101/2025.11.21.689655v1.full.pdf（本文と Appendix A–D を全文テキスト化して精読）
- Bioinformatics 出版版: https://academic.oup.com/bioinformatics/article/42/Supplement_1/btag307/8726320（WebFetch による要約経由。Supplementary は未取得）
- GitHub: https://github.com/BaiDing1234/PertAdapt（HEAD 63882d6 を clone。README.md, environment.yml, `scFoundation/PertAdapter/{train_ddp.py, run_sh/run_norman.sh, gears/{pertdata.py,data_utils.py,inference.py,gears_ddp.py,utils.py,model_new.py}}`, `AIDOCell/PertAdapter/run_sh/run_norman.sh`, `preprocess/preprocess.py`, `results_process/{magnitude_dcor_mse_plot.py, csv/norman_magnitude_mse.csv}` を確認）
- GitHub API（license, commit 情報）
- WebSearch: "PertAdapt single-cell foundation model genetic perturbation prediction"、"PertAdapt OR Pert-Adapt"（sciety, irep.mbzuai.ac.ae の検索結果を含む）
