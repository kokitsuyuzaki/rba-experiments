# C05 SC-MAMBA2 — Literature Audit (Phase 0 追補, 候補論文)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
> 位置づけ: 追加候補（C03 スクリーニングで include 推奨）。コホートへの追加はユーザー承認後。本書は C03 の SC-MAMBA2 項目を一次資料で再確認したもの。C03 と異なる点は §19 にまとめた。
>
> 略記:
> - [v1] = bioRxiv v1 full PDF（posted 2024-10-01、16 頁、`https://www.biorxiv.org/content/biorxiv/early/2024/10/01/2024.09.30.615775.full.pdf`）
> - [v2] = bioRxiv v2 full PDF（posted 2024-10-26、14 頁、`.../early/2024/10/26/2024.09.30.615775.full.pdf`）。以下、断りがなければ [v2] の節番号。
> - [API] = bioRxiv API `https://api.biorxiv.org/details/biorxiv/10.1101/2024.09.30.615775`（v1/v2 の書誌）および `/pubs/` エンドポイント
> - [code] = github.com/xtalpi-xic/SC-MAMBA2 @ 7f169a1（2024-12-13、最新コミット）。シャロークローンで読んだのみ、**実行していない**。行番号はこのコミット時点。
> - [PS] = `reproduce/Fig4_PerturbPred.py`（単一 GPU 版）、[DDP] = `reproduce/Fig4_PerturbPred_DDP.py`（分散学習版）
> - [G002] = PyPI `cell-gears==0.0.2` sdist（2022-08-17 upload）。[code] の `gears/` と diff を取るためだけに取得・読解した。
> - [Z] = Zenodo record 10.5281/zenodo.14404063（事前学習重み。API でメタデータと `args.json`（1 KB の設定ファイル）のみ取得。重み本体は**取得していない**）
> - Supplementary は bioRxiv の補足ページが 403 で取得できず**未入手**。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | SC-MAMBA2: Leveraging State-Space Models for Efficient Single-Cell Ultra-Long Transcriptome Modeling | [API]; [v1]/[v2] 表題 |
| Authors | Yalong Zhao*, Bowen Zhao*（*equal contribution; v2 で明記）, Fan Zhang, Chenfeng He, Wendao Wu, Lipeng Lai（corresponding）。所属: XtalPi Innovation Center, XtalPi (Beijing); McGill Univ.（B. Zhao）; Peking Univ.（W. Wu）。B. Zhao と W. Wu は "This work was completed during an internship at XtalPi"（v2） | [v2] p.1; [API] author_corresponding |
| Year / Venue | bioRxiv preprint（category: cell biology, type "new results"）。**査読済み版は見つからない**（bioRxiv `/pubs/` API: "no articles found for published version"; Crossref の `relation` は空; Europe PMC では PPR918417 のみ。2026-12-10 時点） | [API]; Crossref works API; Europe PMC REST |
| DOI | 10.1101/2024.09.30.615775 | [API] |
| Preprint (if any) | v1 2024-10-01（PDF 作成日 2024-09-30）, v2 2024-10-26。ライセンス "cc_no"（All rights reserved. No reuse allowed without permission） | [API]; PDF ヘッダ |
| Official code | https://github.com/xtalpi-xic/SC-MAMBA2（論文の Code availability に記載）。事前学習重み: Zenodo 10.5281/zenodo.14404063（README "Pre-trained SC-MAMBA2 Models and Checkpoints"） | [v2] Code availability; [code] README.md |
| Code license / last commit | `LICENSE` ファイルは CC BY-NC 4.0（"Attribution-NonCommercial 4.0 International"）。GitHub API の license 判定は "Other (NOASSERTION)"。Zenodo の重みは cc-by-4.0 と登録。コミットは 3 件のみ: 029fe6c "init" 2024-10-28, 28e7998 / 7f169a1 "update" 2024-12-13。リポジトリ作成 2024-10-28（**v2 の掲載後**）。Issue は 1 件（#1 重み公開時期の問い合わせ, closed 2024-12-13） | [code] LICENSE; GitHub REST API（repos, commits, issues） |

## 2. Method overview（提案手法の概要, 3–6行）
- Mamba2（SSD）層を双方向化した "BiMamba" ブロックを積んだ単一細胞基盤モデル。順方向の系列と、パディング位置を保ったまま反転した系列（"Smart Flip"）を**重み共有の**単方向 Mamba2 に通し、出力を足し合わせる（[v2] §4.2 "Training" 式(15)–(18); [code] `scmamba2/model/model.py` `EncoderLayer` L17–32（`Mamba2(d_state=64, d_conv=4, expand=2)`）, `mambaformer.smart_flip` L45–58）。
- 入力は遺伝子トークン埋め込みと発現値埋め込みの和。CELLxGENE census（2024-07-01 release）の約 5,700 万細胞で、ビン化発現のマスク予測（MSE）により事前学習（[v2] §2, §4.2 式(9)–(21), Data availability）。
- 摂動予測では、下流データの全遺伝子（ゼロ発現も含む）を入力し、ビン化せず log 正規化値を使う。各遺伝子位置に「摂動されたか」を示す二値の condition token を加える。事前学習済みの埋め込み層と BiMamba 層で初期化し、教師ありで fine-tune する（[v2] §4.5）。[v1] §4.5 は scGPT の perturb-GEP と同じく、ランダムに対応付けた control 細胞を入力、摂動細胞を target とすると明記している。コードも GEARS の `create_cell_graph_dataset`（control 細胞のランダムペアリング）に依存する（[G002] `pertdata.py` L283–323 と同一）。
- 多重摂動は、摂動フラグを複数の遺伝子位置に立てることで表現される（[PS] L272–274, L297: `pert_flags = x[:, 1]`）。組合せ専用のモジュールは無い。
- 実装は scGPT の perturbation コードをほぼそのまま流用し、`TransformerGenerator` を `MambaGenerator` に置き換えた構成である（README "Acknowledgments"; [PS] の構造と、注釈に残る `TransformerGenerator` 型名 L363, L480）。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの）
- Abstract（v2）: "Extensive bench-marking across a diverse array of downstream tasks consistently demonstrates that SC-MAMBA2 surpasses state-of-the-art models, delivering superior accuracy and enhanced computational efficiency."
- 摂動予測（[v2] §2.3）: "SC-MAMBA2 consistently outperformed other methods, achieving at least a 5% higher Pearson correlation with measured gene expression changes (Fig. 4a). Notably, SC-MAMBA2 excelled in two-gene perturbations, especially when neither gene had been seen during fine-tuning (Fig. 4b), indicating its superior generalization ability for novel perturbed genes."
  - 注: 後半の参照先 "Fig. 4b" は SAMD1+ZBTB1 の 1 例を示す図である（Fig. 4 legend b）。Seen0 の比較は Fig. 4a にある。原文の図番号の誤りとみられる。
- [v1] §2.3 は比較相手を scGPT のみと書いている: "SC-MAMBA2 consistently outperformed scGPT, achieving a higher Pearson correlation by at least 5% margins"。一方 [v1] の Fig. 4a 自体には GEARS と scFoundation も描かれている（§4 参照）。
- Discussion（[v2] §3）: 摂動モデリングを含む下流タスクで "outperforming several state-of-the-art single-cell foundation models"。
- 加法性や非加法的相互作用（GI）についての主張は無い（本文を検索して確認）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Fig. 4a**（主対象） | test 摂動を Single Unseen / Seen0 / Seen1 / Seen2 に分けた棒グラフと、"Average" パネル（[v2] Fig. 4 legend a） | Norman 2019（GEARS Dataverse 版 6154020） | pearson_delta, pearson_delta_de | **GEARS, scFoundation, scGPT**（図の凡例）。※ legend 本文は "SC-MAMBA2 scGPT and GEARS" としか書かず、scFoundation に触れていない。**加法モデルは無い** |
| Fig. 4b | SAMD1+ZBTB1（コード上の分類は未確認）の top-20 DE 遺伝子について、予測値と観測分布を比べた例 | Norman | 定性 | scGPT |
| Fig. 4c, 4d | reverse perturbation（20 遺伝子の組合せ空間、top-K hit rate） | Norman サブセット | hit rate | scGPT, GEARS（4d）。本書の対象外（未知組合せの発現予測ではない） |
| Table | **摂動予測の数値表は本文に無い**。"All detailed metrics are provided in the supplementary materials"（[v2] §4.5）とあるが、Supplement は未入手 | — | — | — |

- **多重遺伝子摂動は定量評価されている**（Seen0/1/2 は 2 遺伝子摂動。[v2] Fig. 4 legend a, §4.5）。
- **数値は図にのみある**。参考のため、[v2] p.6 を 500 dpi でレンダリングし、目視で読み取った近似値を下に示す（**読み取り誤差は ±0.01–0.02 程度。原著の報告値そのものではない**。Phase 2 で再確認が必要）。[v1] の Fig. 4a も同じ方法で読み、目視の範囲では [v2] と同一だった。

| サブグループ | 指標 | GEARS | scFoundation | scGPT | SC-MAMBA2 |
|---|---|---|---|---|---|
| Average | pearson_delta | ≈0.51 | ≈0.49 | ≈0.59 | ≈0.61 |
| Average | pearson_delta_de | ≈0.71 | ≈0.51 | ≈0.72 | ≈0.75 |
| Seen0 | pearson_delta | ≈0.54 | ≈0.54 | ≈0.57 | ≈0.59 |
| Seen0 | pearson_delta_de | ≈0.77 | ≈0.43 | ≈0.67 | ≈0.84 |
| Seen1 | pearson_delta | ≈0.56 | ≈0.44 | ≈0.64 | ≈0.65 |
| Seen1 | pearson_delta_de | ≈0.85 | ≈0.48 | ≈0.77 | ≈0.75 |
| Seen2 | pearson_delta | ≈0.58 | ≈0.54 | ≈0.75 | ≈0.80 |
| Seen2 | pearson_delta_de | ≈0.67 | ≈0.71 | ≈0.89 | ≈0.90 |
| Single Unseen | pearson_delta | ≈0.36 | ≈0.42 | ≈0.42 | ≈0.41 |
| Single Unseen | pearson_delta_de | ≈0.56 | ≈0.42 | ≈0.56 | ≈0.49 |

- 読み取り値から言えること（中立的な記録）:
  - Seen1 の pearson_delta_de と Single Unseen の両指標では、読み取った点推定で SC-MAMBA2 は最良ではない（GEARS または scFoundation/scGPT が上）。
  - Average pearson_delta の scGPT 比は約 +3%（0.61 vs 0.59）で、本文の "at least a 5% higher" とは読み取り値の範囲で一致しない。ただし「5%」の基準（相対/絶対、どの指標・サブグループか）は本文に定義が無い。
  - "Average" パネルは 4 サブグループ（Single Unseen を含む）値の**単純平均**と整合する（例: GEARS pearson_delta (0.54+0.56+0.58+0.36)/4 ≈ 0.51）。[DDP] L568–579 の `overall_average_` も、サブグループ平均を等重みで平均している。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019（主対象） | Harvard Dataverse `https://dataverse.harvard.edu/api/access/datafile/6154020`（GEARS 処理版 `norman.zip`）。原データ GEO GSE133344 | CRISPRa Perturb-seq | K562 | 本文 105（[v2] §2.3）。データ上は 152 の単独ラベル（47 遺伝子は `A+ctrl` と `ctrl+A` の両方を持つ）（`docs/gears_split_check.md` §1） | 本文 131 | 91,205（GO フィルタなし。cell-gears 0.0.2 は GO フィルタを行わない。§7 参照） | zip 168.8 MB（02_GEARS 監査 §5） | [v2] §2.3, Data availability; [code] `data/README.md`; [code] `gears/pertdata.py` L31–32 |
| Adamson 2016 | Dataverse 6154417 | CRISPRi | K562 | 未確認 | 0 | 未確認 | 140.7 MB（02_GEARS §5） | [v2] Data availability。**本文に Adamson の結果は無い**（Data availability と [PS] L97 の分岐にのみ現れる） |
| Replogle | https://gwps.wi.mit.edu/ | CRISPRi | K562 | — | 0 | — | — | [v2] Data availability にあるが、本文に結果は無い。[PS] L117–118 の `k562_1900_` 分岐は scGPT 由来のパス（`/scratch/ssd004/scratch/chloexq/...`）のまま |
| Norman サブセット（reverse perturbation） | 社内パス `/home/fan.zhang/.../norman_ctrl_500` | — | — | — | 20 遺伝子の組合せ | — | — | `reproduce/Fig4_ReversePerturb.py` L126–147。本書の対象外 |

## 6. Preprocessing
- 遺伝子フィルタリング: [v2] §4.5 は "utilizes all genes from the downstream dataset without filtering out zero-expression genes"。GEARS 版 Norman の 5,045 遺伝子（HVG 5,000 + 摂動遺伝子）をそのまま使う（[PS] L169 `genes = pert_data.adata.var["gene_name"]`; L286 `include_zero_gene="all"`）。[v1] §4.5 は "we began by selecting highly variable genes (HVGs)" と書いており、v1 と v2 で記述が違う。実際の入力は Dataverse の処理済み h5ad の遺伝子集合で、独自の HVG 選択コードは [PS] に無い。
- 語彙との対応: 事前学習語彙に無い遺伝子は `<pad>` id に写像される（[PS] L161–167, L189–191）。Norman 5,045 遺伝子のうち何個が語彙と一致するかは未確認（ログ出力のみ）。
- 正規化・変換: Dataverse の h5ad（log 正規化済み。`docs/gears_split_check.md` §1 では最大値 8.90）をそのまま使う。ビン化はしない（`n_bins=0`, [PS] L54; [v2] §4.5）。
- HVG数 / 遺伝子数: 5,045（GEARS 版 Norman。02_GEARS §6）。`max_seq_len=6000`（[PS] L48 / [DDP] L58）が 5,045 を上回るため、遺伝子のサンプリングは起きない（[PS] L292–295）。
- その他:
  - 学習用 `set2conditions` から `ctrl` 条件を除く（[PS] L140–145）。control 細胞は入力側（GEARS のランダムペアリング）でのみ使われる。[DDP] にはこの除外処理が無い（[DDP] L115–116）。
  - DE 遺伝子は GEARS の h5ad に保存済みの `rank_genes_groups_cov_all`（全データで計算。02_GEARS §6）を使う（[code] `gears/inference.py` L406）。

## 7. Data split
- 方式: **GEARS simulation split, seed 1**。`pert_data.prepare_split(split="simulation", seed=1)`（[PS] L94, L139; [DDP] L115）。既定値は `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`（[code] `gears/pertdata.py` L103–107）。
- **GEARS のバージョン: cell-gears 0.0.2**。根拠: `requirements.txt` の `cell-gears==0.0.2`、同梱の `gears/version.py` が `__version__ = '0.0.2'`。同梱の `gears/` と [G002] を diff すると、`data_utils.py`, `inference.py`, `utils.py`, `model.py`, `gears.py`, `version.py` は**同一**だった。`pertdata.py` だけが異なり、`get_dataloader` に `DistributedSampler` が追加されている（diff: [code] `gears/pertdata.py` L11, L228–244）。
  - cell-gears 0.0.2 の `load()` は GO フィルタを行わない（[code] `gears/pertdata.py` L27–68 に `filter_pert_in_go` が無い）。このため、`docs/gears_split_check.md` が作った cell-gears 0.1.2 版の分割（GO フィルタ後 89,357 細胞, 277 条件）とは**別の分割になる可能性が高い**。test 集合の件数は未確認。04 scGPT（cell-gears <0.0.3, seed 1, 同じ Dataverse ファイル）と同じ分割になると見込まれるが、未検証。
  - [v1] §2.3 は "we first fine-tuned the models using a subset (n = 138) of the perturbations" と書いている（[v2] で削除）。138 は cell-gears 0.1.2（GO フィルタ後）seed 1 の train（単独ラベル 99 + 組合せ 39。`gears_split_check.md` §2）と数が一致する。しかし SC-MAMBA2 のコードは 0.0.2 で GO フィルタが無いため、この一致が何を意味するかは**未確認**。n=138 の数え方（ラベル単位か遺伝子単位か、val を含むか）も未確認。
- train/val/test の構成: GEARS 0.0.2 の 2 段階分割（遺伝子の 75% を seen とし、train をさらに 0.9/0.9 で train/val に分ける。[code] `gears/data_utils.py` L142–198, L233–290 は [G002] と同一）。Norman seed 1 の具体的件数は論文に無く、**未確認**（Phase 2 で cell-gears 0.0.2 を使って再生成する必要がある）。
- 単独摂動が train に含まれるか（Additive-Single の適用可能性に直結）:
  - Seen2（コードの `combo_seen2`）: 定義上、両遺伝子とも第 1 段階で seen。ただし第 2 段階で一部の単独摂動が val 側に移る（cell-gears 0.1.2 seed 1 では 19 件中 4 件が train のみでは適用不能。`gears_split_check.md` §3.1）。0.0.2 版での件数は未確認。
  - Seen1 / Seen0 / Single Unseen: 構成遺伝子の少なくとも 1 つが train に出現しない。cell-gears 0.1.2 での検証では、全 seed で加法モデルの適用可能件数が 0 だった（`gears_split_check.md` §3.2）。0.0.2 でも分割の論理は同一（`data_utils.py` が同一）なので同じ構造と見込まれるが、件数は未検証。
  - 命名: 論文の "Seen0/Seen1/Seen2" は「train に含まれる遺伝子数」（[v2] Fig. 4 legend a）で、コードの `combo_seen0/1/2` と同じ向き。GEARS 原著の "k/2 unseen" とは逆向きの表記なので、取り違えに注意する（02_GEARS §7）。
- seed / 反復: split seed = 1 のみ。学習 seed は [PS] が `set_seed(0)`（L42, L64）、[DDP] が `set_seed(42)`（L50）。`set_seed` は `torch.cuda.manual_seed_all` を呼ばない（[code] `scmamba2/utils/util.py` L29–37。該当行はコメントアウト）。**論文に反復数・split 数の記載は無い**。Fig. 4a にエラーバーは無い。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS | 学習条件・バージョン・seed は**記載なし（未確認）**。リポジトリにも GEARS 学習スクリプトは無い（`GEARS(` の呼び出しは [DDP] L28 の import のみ） | [v2] Fig. 4 legend a, ref. [45]; [code] 全体を grep |
| scGPT | 記載なし（未確認）。事前学習チェックポイント、学習 epoch、split などの記載も無い | [v2] Fig. 4 legend a |
| scFoundation | **図の凡例にのみ現れ、本文と legend には記載が無い**。どのデータ版・分割で実行したか、自前実行か引用値かは未確認（scFoundation 原著は独自の再処理版 Norman, 19,264 遺伝子を使っている: 05_scFoundation 監査, `gears_split_check.md` §5） | [v2] Fig. 4a 凡例 |
| 加法モデル / no-change / mean baseline | **無い** | [v2] 全文を検索 |

- [v2] Fig. 4 の下に "Gears, scfoundation" という編集メモらしい文字列が残っている（[v2] p.6 の抽出テキスト）。比較手法の追加が改訂途中だった可能性があるが、詳細は未確認。

## 9. Hyperparameters of the proposed method（設定・選択方法）
- **論文には fine-tune のハイパーパラメータが一切記載されていない**（[v2] §4.5）。
- 公開スクリプトの値（どちらが Fig. 4a を生成したかは**未確認**）:

| 項目 | [PS] | [DDP] |
|---|---|---|
| 事前学習重み | `/mnt/nas/.../exp20-SC-MAMBA-24-BI-Smart-Flip-Share-Wholebody-2023-epoch6`（L45, 社内パス） | `/mnt/hn19storage/.../whole_body_2023_pretrain_1200_1536_36/`（L67, 社内パス） |
| lr / optimizer | 1e-4 / Adam（L48, L254） | 1e-4 / AdamW（L75, L223） |
| scheduler | StepLR(1, γ=0.9)（L255） | 同左 |
| batch | 16（L50） | 16（L76–77） |
| epochs / early stop | **1** / 10（L56–57） | **30** / 40, test_interval=5（L78–81） |
| dropout | 0（L55） | 0.2（L88） |
| AMP | bf16 autocast（L308） | bf16 autocast |
| モデル選択 | val の `pearson`（生発現の Pearson）が最大の epoch（L450–454） | **val による選択なし**。5 epoch ごと（と最終 epoch）に、その時点のモデルで test を評価して記録する（L522–579） |
| 学習 seed | 0 | 42 |

- 層数・次元は `args.json` の値で上書きされる（[PS] L172–182）。Zenodo 公開重みの `args.json` は `nlayers=12, embsize=512, d_hid=512, nheads=8, max_seq_len=1200, n_bins=51, epochs=6`（[Z] args.json）。名前は [PS] の "Wholebody-2023-epoch6" と符合するが、同一ファイルかは未確認。[DDP] のパス名 "1200_1536_36" は別モデル（1536 次元・36 層？）を示唆するが、公開されていない（未確認）。
- ハイパーパラメータの選択方法: 記載なし（未確認）。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| pearson_delta | 条件ごとに pearsonr(mean pred − mean ctrl, mean truth − mean ctrl)。ctrl 平均は**全データの ctrl 細胞**の平均。NaN は 0 | 全 5,045 遺伝子 | 条件ごと → サブグループ内で単純平均（`np.mean`） | [code] `gears/inference.py` `deeper_analysis` L372–399, L479–485（[G002] と同一）; [PS] L610–641 |
| pearson_delta_de | 上と同じ式を DE 遺伝子に限定したもの。DE は `rank_genes_groups_cov_all` の**上位 20**（dropout 除外なし） | top-20 DE | 同上 | [code] `gears/inference.py` L406, L487–491。※ 論文 legend は "pearson_delta of the all the differentially expressed genes" と書いており、**コード（top-20）と一致しない** |
| Average（Fig. 4a 左） | 4 サブグループ（Single Unseen を含む）の平均値の**等重み平均**（図の読み取り値と整合。[DDP] `overall_average_` と同じ定義） | — | サブグループ平均の平均 | [v2] Fig. 4a; [DDP] L568–579 |
| その他（ログのみ） | `pearson_delta_top20_de_non_dropout`, `mse_top20_de_non_dropout` など（[PS] L614–620）。`compute_perturbation_metrics`（pearson, pearson_de_delta など）は val 選択とログに使われる | — | — | [PS] L597–600; [code] `scmamba2/utils/util.py` L433– |

- 予測の生成: test 細胞ごとにランダムな ctrl 細胞 1 個を入力し（GEARS 0.0.2 `create_cell_graph_dataset`, `num_samples=1`）、予測を条件ごとに平均する（[PS] `eval_perturb` L362–410）。
- `pred_perturb` は `do_sample=True` を渡す（[code] `generation_model.py` L234）。ただし `explicit_zero_prob=False`（既定）では Bernoulli サンプリングは起きない（L144–148）。

## 11. Replicates, seeds, statistical tests
- split は 1 つ（seed 1）。学習の反復数は記載なし。Fig. 4a にエラーバー・CI・検定は無い（[v2] Fig. 4）。
- 手法間比較の有意性検定は無い。"consistently outperformed" は点推定の比較に基づく（[v2] §2.3）。
- RBA §7.2 では、split が 1 つの場合は test 条件単位の対応付き bootstrap と遺伝子クラスター bootstrap を使う。seed 反復は Phase 2 で別途計画する。

## 12. Ablations
- 内容: **摂動予測についてのアブレーションは無い**。事前学習の有無、Smart Flip の有無、層数などの比較も、摂動タスクについては報告されていない（[v2] 全文）。
- 非加法効果を学習する構成要素を除いた比較の有無: 無い。モデルにそもそも組合せ専用のモジュールが無い（§2）。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和 / no-perturbation / mean baseline 等）との比較はあるか: **無い**（[v1]/[v2] 全文を "additive", "linear", "baseline", "mean" で検索。該当は scVI など統合タスクの文脈だけ）。
- ある場合の結果: 該当なし。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- Fig. 4a の単一 split・単回（と推定される）点推定の棒グラフで、Average と一部サブグループの値が比較手法を上回ること（[v2] §2.3）。数値表・反復・検定は無い。
- Seen0 での優位（"especially when neither gene had been seen"）の根拠は、読み取り値では Seen0 の pearson_delta_de（≈0.84 vs GEARS ≈0.77）と pearson_delta（≈0.59 vs scGPT ≈0.57）。ただし本文の参照先は Fig. 4b（1 例の図）になっている。
- 比較手法の学習条件が記載されていないため、比較が同一条件で行われたかは**未確認**。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（CC BY-NC 4.0）。ただし**そのままでは実行できないとみられる箇所がある**（§16。コードを読んだだけで、未実行） | https://github.com/xtalpi-xic/SC-MAMBA2 | 5.7 MB（clone） |
| Processed data | GEARS Dataverse 版 Norman（共有 raw に既存: `/data/rba/raw/gears/norman/`, md5 `0b7f5cd2…`。`gears_split_check.md` §1） | https://dataverse.harvard.edu/api/access/datafile/6154020 | zip 168.8 MB。cell-gears 0.0.2 は別に `data_pyg/cell_graphs.pkl` を生成する（サイズ未確認） |
| Pretrained weights | 公開（Zenodo, 2024-12-12, cc-by-4.0, whole-body 版のみ）。`best_model.pt` 288,383,696 B（md5 5a8ae998…）, `vocab.json` 1.3 MB, `args.json` 1 KB | https://doi.org/10.5281/zenodo.14404063 | 約 290 MB |
| Fine-tuned weights（Norman） | **非公開**（README・Zenodo に無い） | — | — |
| Split files | 非公開。cell-gears 0.0.2 で再生成が必要 | — | 小 |
| Reported raw numbers (source data) | **無い**（図のみ。Supplement は未入手で、数値表があるかは未確認） | — | — |
| 比較手法の出力 / 設定 | 無い | — | — |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **低〜中**（コード・重み・データ・分割手順はそろっているが、Fig. 4a を生成した設定と重みを特定できず、公開コードには修正なしでは動かないとみられる箇所が複数ある）。
- 主な障害（すべてコードを読んだうえでの指摘で、**実行による確認はしていない**）:
  1. パッケージ名の不一致: スクリプトは `import scmamba` / `from scmamba.model import MambaGenerator`（[PS] L25–30; [DDP] L33–36）だが、リポジトリのパッケージは `scmamba2/`。
  2. `MambaGenerator._encode` は `self.mamba_encoder` を呼ぶ（[code] `scmamba2/model/generation_model.py` L100）が、`__init__` で定義されるのは `self.transformer_encoder`（L69）。
  3. `pred_perturb` と [DDP] の学習ループは `forward` に `CLS=, CCE=, MVC=, ECS=` を渡す（`generation_model.py` L225–235; [DDP] L276–279）が、`forward` の引数にこれらは無い（L106–113）。
  4. `MambaGenerator(ntoken, d_model, mamba_layer, d_hid, nlayers, …)`（L24–31）に対し、スクリプトは `(ntokens, embsize, nhead, d_hid, nlayers, …)` を位置引数で渡す（[PS] L199–205）。このため Mamba 層数 = `nheads`（args.json では 8）となり、事前学習重みの 12 層と食い違う可能性がある。読み込みは prefix 一致で `model_dict.update` 後に strict 読み込み（[PS] L216–228）なので、未定義キーがあればエラーになる。
  5. [PS] では `wandb` が import されていない（L247 ほか）。`TransformerGenerator` も未定義のまま型注釈に使われており（L363, L480）、関数定義の時点で NameError になる。[DDP] にも同じ注釈がある（L399）。
  6. 同梱の `gears/pertdata.py` は `get_dataloader` で常に `DistributedSampler` を使う（L228–244）。単一 GPU 版 [PS] がこの同梱版を import するとプロセスグループ未初期化で失敗し得る。[DDP] で world_size>1 の場合、test も `DistributedSampler(shuffle=False)` で分割される。指標は rank 0 だけで計算されるため（[DDP] L522–579）、**test 細胞の一部だけで評価される**可能性がある。どちらの gears（同梱版か pip の cell-gears 0.0.2 か）が import されたかは実行パス次第で、未確認。
  7. 設定の食い違い: [PS] は `epochs=1`。[DDP] は 30 epoch で、val による選択が無く、5 epoch ごとに test を評価する（どの epoch の値を報告したかは未確認。**test に基づく選択のリスク**がある）。重みのパスはいずれも社内パスで、[DDP] の "1200_1536_36" モデルは非公開。
  8. 比較手法（GEARS, scGPT, scFoundation）の実行コードと設定が無い。
  9. 図には数値表が無く、報告値は図からの読み取りに頼るしかない（RBA §6.1「図からの読み取りの場合はその旨と方法」）。
- 必要計算資源の見積り（GPU VRAM, 学習時間, RAM, ストレージ）と根拠:
  - **論文に GPU の種類・枚数・学習時間の記載は無い**（[v2] Acknowledgments は "computational resources" とのみ）。[PS] は `CUDA_VISIBLE_DEVICES='4'`（L5）で 1 GPU、保存先の名前に "1gpu"（L106）とある。[DDP] は multi-GPU 前提。
  - モデル規模: 論文は "over 625 million parameters"（[v2] Abstract）。しかし [v1] は Abstract で "over 150 million"、§2 で "30 million parameters" と書いており、版の間・版の中で記述が一致しない。公開重み `best_model.pt` は 288 MB。fp32 なら約 7.2×10⁷、fp16/bf16 なら約 1.4×10⁸ パラメータに相当し、**いずれも 625M とは一致しない**（保存 dtype は未確認）。`args.json` の 12 層・d=512 構成とは整合的な規模である（推定）。
  - VRAM: 入力長 5,045 トークン × batch 16、12 層（各層で重み共有 Mamba2 を順・逆の 2 回適用）、bf16 autocast。Mamba2 は系列長に対して線形のメモリなので、**単一 48 GB L40S で [PS] 設定の fine-tune が収まる可能性はある**が、根拠となる公表値は無く**未確認**。不足した場合に batch を縮小すると原著条件からの逸脱になる（§6.1 に記録が必要）。L40S（Ada, sm_89）上での mamba-ssm 2.2.2 / causal-conv1d 1.4.0 のビルドと動作は未確認。
  - 学習時間: 未確認（Norman の train は約 5 万細胞規模。cell-gears 0.1.2 の値は `gears_split_check.md` §2。epoch あたりの時間の記載は無い）。
  - ストレージ: 重み約 290 MB、Norman zip 169 MB（既存）、cell-graph pkl（未確認、GEARS 0.0.2 は全細胞の PyG オブジェクトを保存するため数 GB 規模の可能性。未確認）。
- 環境（原著指定）: `requirements.txt` で torch 2.1.2, CUDA 12.1 系 wheel（nvidia-*-cu12 12.1.x）, triton 2.1.0, mamba-ssm 2.2.2, causal-conv1d 1.4.0, flash_attn 1.0.4, cell-gears 0.0.2, torch_geometric 2.5.3, torchtext 0.16.2, scgpt 0.2.1, scanpy 1.10.1, anndata 0.10.7, numpy 1.23.2, transformers 4.45.0.dev0。Python のバージョンは記載なし（未確認）。`scgpt` パッケージにも依存する（`scmamba2/trainer.py` L13–20）。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single: **Seen2 のみ適用可能な見込み**。適用率は cell-gears 0.0.2 で seed 1 の分割を再生成して、train のみ / train+val を別々に算出する（0.1.2 GO フィルタ版では train のみ 15/19, train+val 19/19 だったが、0.0.2 では未確認）。ctrl 平均には train の ctrl 細胞を使う。SC-MAMBA2 は `set2conditions` から ctrl を除くが、ctrl 細胞を入力として参照するため、情報範囲の公平性に問題は無いと考える（§6, [PS] L140–145。最終判断は Phase 2）。
- Additive-Regression: train の組合せ（combo_seen2 の 75%）を含むデザイン行列で推定する。Seen2 の推定可能性は Additive-Single と同程度と見込まれる（0.1.2 ではフルランクで一致: `gears_split_check.md` §3.3）。Seen0 / Seen1 は推定不能の見込み。
- 想定される適用不能条件: Seen0, Seen1, Single Unseen（構成遺伝子が学習情報範囲に無い）。このため Fig. 4a の "Average" パネル（Single Unseen を含む 4 サブグループの平均）は加法モデルで再現できない。RBA では Seen2 の適用可能条件だけで原著手法と比較手法を再集計し、全条件の値と区別して併記する（experiment_plan v0.2 §5.4, §8.3「判定不能（加法比較不能）」）。
- 補足: 比較手法の値が図の読み取りしか無いため、Baseline Audit で B*（原著比較手法の最良）を再現値で決めるには、GEARS / scGPT / scFoundation を同じ分割で再実行する必要がある。scFoundation は原著のデータ版が異なるため、同じ分割での実行可能性も未確認。

## 18. Unconfirmed items（未確認事項）
1. Supplementary materials の有無と内容（数値表・計算資源）。bioRxiv の補足ページは 403 で取得できなかった。
2. Fig. 4a を生成したスクリプト（[PS] か [DDP] か）、事前学習重み（公開 Zenodo 版か、非公開の "1200_1536_36" か）、epoch 数、報告した epoch の選び方。
3. cell-gears 0.0.2・GO フィルタなしでの Norman seed 1 の train/val/test 件数とサブグループ件数（Phase 2 で CPU 上で再生成して確認）。[v1] の "n = 138" との関係。
4. 比較手法（GEARS, scGPT, scFoundation）の実行条件・バージョン・データ版。scFoundation が legend と本文に無い理由。
5. 学習の反復数（単回か）。
6. "625 million parameters" と公開重み 288 MB の関係（保存 dtype、別モデルか）。v1 の 150M / 30M の記載との関係。
7. 単一 L40S 48 GB での VRAM 使用量と学習時間。L40S での mamba-ssm のビルド可否。
8. [DDP] を multi-GPU で実行した場合に、test 評価が rank 0 の分割分だけで行われたか。
9. 査読済み版の有無（2026-12-10 時点の bioRxiv / Crossref / Europe PMC では見つからない。網羅的ではない）。
10. Norman 5,045 遺伝子と事前学習語彙の一致数。

## 19. Notes / candidate related papers / future research candidates
- **C03 スクリーニングとの差分（一次資料による訂正・追加）**:
  - 比較手法は scGPT と GEARS だけでなく **scFoundation も Fig. 4a に含まれる**（凡例。legend 本文には無い）。
  - GEARS は **cell-gears 0.0.2**（同梱コード・requirements で確認）で、GO フィルタが無い。04 scGPT と同系統の分割である。
  - 「約 625M パラメータ」は本文 v2 で確認した。ただし v1 には 150M / 30M の記載があり、公開重みのサイズとも合わない。
  - C03 の行番号の指摘（社内パス L45, epochs=1 L56, import 名の不一致 L25–30, split L94/L139）は確認できた。加えて、§16 の 3〜6 の不整合を新たに確認した。
  - pearson_delta_de はコード上 top-20 DE であり、legend の「全 DE 遺伝子」とは一致しない。
- v2 PDF には社内文書の著作権表示（中国語）、"Fig3 data", "Gears, scfoundation", 中国語の編集メモが本文中に残っている（[v2] p.4, p.6, p.7 の抽出テキスト）。[v1] にも同様の残存がある。原稿が未完成だったことを示す情報として記録する（評価への影響は判断しない）。
- **運用上の注意（Phase 2 向け）**: cell-gears 0.0.2 と 0.1.2 は分割ファイル名が同じ形式（`norman_simulation_1_0.75.pkl`; [code] `gears/pertdata.py` L123）。共有 raw ディレクトリ `/data/rba/raw/gears/norman/splits/` にある 0.1.2 版の分割を、0.0.2 が「Local copy of split is detected」として**誤って読み込む**おそれがある（L129–131）。0.0.2 用には別のデータディレクトリ（例: `/data/rba/processed/C05_SC-MAMBA2/`）を使うこと。04 scGPT も同じ問題を共有する。
- 04 scGPT 監査とは分割・評価コード（GEARS 0.0.2 の `deeper_analysis`）を共有する見込みなので、Phase 2 では分割の再生成を共通化できる（実験条件の統一ではなく、同一手順の再利用）。
- 関連候補: GeneMamba（arXiv 2504.16956, C03 で need-more-info）、scMamba（arXiv 2506.20697, 2502.19429。摂動評価の有無は未確認）。いずれも「将来の候補」として記録するにとどめる。

## 20. Sources consulted
- bioRxiv API: https://api.biorxiv.org/details/biorxiv/10.1101/2024.09.30.615775 ; https://api.biorxiv.org/pubs/biorxiv/10.1101/2024.09.30.615775
- [v1] PDF: https://www.biorxiv.org/content/biorxiv/early/2024/10/01/2024.09.30.615775.full.pdf（`pdftotext -layout` と、p.6 Fig. 4a の 500 dpi レンダリング）
- [v2] PDF: https://www.biorxiv.org/content/biorxiv/early/2024/10/26/2024.09.30.615775.full.pdf（同上）
- bioRxiv 補足ページ: https://www.biorxiv.org/content/10.1101/2024.09.30.615775v2.supplementary-material（403、未入手）
- Crossref: https://api.crossref.org/works/10.1101/2024.09.30.615775 ; Europe PMC REST 検索 "SC-MAMBA2"（PPR918417）
- GitHub: https://github.com/xtalpi-xic/SC-MAMBA2 @ 7f169a1（README.md, LICENSE, requirements.txt, reproduce/Fig4_PerturbPred.py, reproduce/Fig4_PerturbPred_DDP.py, reproduce/Fig4_ReversePerturb.py, scmamba2/model/{model,generation_model}.py, scmamba2/utils/util.py, gears/*.py, data/README.md）; GitHub REST API（repo, commits, issues #1）
- PyPI cell-gears 0.0.2 sdist: https://files.pythonhosted.org/packages/46/d6/2d226b34ba45815f9d31c9a8e71601713aca92f6f4376d3e1724d571f471/cell-gears-0.0.2.tar.gz（同梱 gears との diff のみ）
- Zenodo: https://zenodo.org/api/records/14404063（ファイル一覧・サイズ・md5、`args.json`）
- WebSearch: "SC-MAMBA2" single-cell state-space（査読版の探索。https://www.biorxiv.org/content/10.1101/2024.09.30.615775.full.pdf, https://bohrium.dp.tech/paper/arxiv/2024.09.30.615775, https://arxiv.org/pdf/2506.20697, https://arxiv.org/html/2502.19429v1）
- リポジトリ内参照: `docs/literature/02_GEARS.md`, `docs/literature/04_scGPT.md`, `docs/literature/candidates/C03_screening_others.md`, `docs/gears_split_check.md`, `docs/experiment_plan.md` (v0.2)
