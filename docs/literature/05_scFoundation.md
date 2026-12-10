# 05 scFoundation — Literature Audit (Phase 0)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。

**略記**
- [NM] = 出版版 Hao et al. 2024 Nat Methods（本文は購読制で全文未閲覧。閲覧できたのは abstract、Data/Code availability、図の legend（`/figures/N` ページ）、Supplementary Information、Reporting Summary、Peer Review File）
- [BX] = bioRxiv preprint 10.1101/2023.05.29.542705 v4（2023-06-21。査読前の版。出版版とは図番号・記述に差がある）
- [SI] = Supplementary Information（MOESM1）、[RS] = Reporting Summary（MOESM2）、[PR] = Peer Review File（MOESM3）
- [code] = github.com/biomap-research/scFoundation @ `397631c`（2025-11-23）。shallow clone: `/tmp/claude-1000/s/183012991968/scratchpad/05_scFoundation/repo`
- [NB] = `GEARS/Plot.ipynb`（著者が保存したセル出力を含む。実行はしておらず、保存済み出力を読んだだけ）

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Large-scale foundation model on single-cell transcriptomics | [NM] |
| Authors | Minsheng Hao, Jing Gong, Xin Zeng, Chiming Liu, Yucheng Guo, Xingyi Cheng, Taifeng Wang, Jianzhu Ma, Xuegong Zhang, Le Song（責任著者: J. Ma, X. Zhang, L. Song） | [NM] 著者情報、Europe PMC |
| Year / Venue | 2024 / Nature Methods 21(8):1481–1491（受理 2024-05-10、出版 2024-06-06）、PMID 38844628。Open Access ではない（Europe PMC で isOpenAccess=N） | [NM] "Cite this article"、Europe PMC API |
| DOI | 10.1038/s41592-024-02305-7 | [NM] |
| Preprint (if any) | bioRxiv 10.1101/2023.05.29.542705（v1 2023-05-31 から v4 2023-06-21 まで） | bioRxiv API |
| Official code | https://github.com/biomap-research/scFoundation（摂動タスクは `GEARS/` 以下）。Zenodo 10.5281/zenodo.8330924 | [NM] Code availability、[RS] |
| Code license / last commit | コード: Apache-2.0。モデル重み: 別の "scFoundation License"（非商用研究のみ、取り消し可能、準拠法は中国法）。last commit `397631c` 2025-11-23 | [code] `LICENSE`、`MODEL_LICENSE`、`README.md` "Copyright Notice"、`gh api` |

## 2. Method overview（提案手法の概要, 3–6行）
scFoundation は xTrimoGene 系の非対称 encoder–decoder（約 1 億パラメータ、19,264 遺伝子、ヒト scRNA-seq 約 5,000 万細胞で事前学習、read-depth-aware の masked regression）である（[NM] Abstract、Fig. 1）。摂動予測では GEARS（Roohani et al.）に組み込む。GEARS がもともと持つランダム初期化の遺伝子埋め込み（`gene_emb`）を、scFoundation decoder が出力する細胞ごとの gene context embedding（19,264×512）で置き換え、co-expression GNN、GO-based perturbation GNN、decoder などの GEARS 構造は残す（[code] `GEARS/gears/model.py` L112–152、著者回答 issue #35）。scFoundation 本体は frozen とし、GEARS 側のパラメータだけを学習する（[BX] Methods "GEARS"、[code] `gears.py` L349–353、`run_sh/run_singlecell_maeautobin-0.1B-res0-norman.sh` `finetune_method=frozen`）。入力は「ランダムに選んだ対照細胞」の発現と total count（`pre_in`）で、出力はその細胞の摂動後発現である（[code] `pertdata.py` L345–354）。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの。可能なら原文を短く引用）
- Abstract: scFoundation は "single-cell perturbation prediction" を含む多様なタスクで "state-of-the-art performances" を達成した（[NM] Abstract）。
- [BX] Results（出版版でもおそらく同趣旨だが、本文は未閲覧）: "For 2-gene perturbations, the model achieved the lowest MSE in the 0/2 unseen case and outperformed across all cases." 1-gene データセットでも "lower MSE values on all 1-gene perturbation datasets compared to the original GEARS baseline"。
- GI 分類: "the scFoundation-combined model achieved a higher PCC [of magnitude score] compared to the baseline (Fig. 5E)"、"identified a higher number of true perturbations for both synergy and suppressor types"（[BX] Results、出版版 Fig. 5e,f legend）。
- Discussion: "yielding the most accurate perturbation predictions to date"（[BX] Discussion）。出版版の文言は未確認。
- 査読対応で CPA との比較を追加した。"CPA achieved a similar performance when predicting the response of 2-gene perturbations that two individual perturbations were seen in the training set (0/2 Unseen), but CPA had a higher prediction error in other cases"（[PR] Reply 1.11、[SI] Supp. Fig. 6c）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| [NM] Fig. 5b（[BX] Fig. 5B） | 予測と正解の摂動後発現の MSE。サブグループ unseen_single / combo_seen2 / combo_seen1 / combo_seen0 別の棒グラフ（[NB] cell 28） | Norman（+ 1-gene データ。どのデータセットを主図に載せたかは出版版本文が未閲覧のため未確認） | MSE（top20 DE、摂動ごとの平均発現） | GEARS baseline |
| [NM] Fig. 5c | top20 DE の予測平均が真の分布の 45–55% 分位区間に入る割合（期待値 10%） | Norman | frac_in_range_45_55 | GEARS baseline |
| [NM] Fig. 5d | ETS2+CEBPE の top20 DE、ctrl からの変化量の箱ひげ図（n=313 cells） | Norman | 定性 | GEARS baseline |
| [NM] Fig. 5e | test の全 2-gene 組合せについて magnitude score の予測値と真値の散布図、PCC | Norman | magnitude score の PCC | GEARS baseline |
| [NM] Fig. 5f | 予測 magnitude の上位/下位 20 と、既知の synergy/suppressor GI 集合の Venn 図 | Norman | top-20 の重なり数 | GEARS baseline |
| [SI] Supp. Fig. 6c | Norman の MSE、scFoundation vs GEARS vs CPA（査読で追加） | Norman | MSE | GEARS、CPA |
| [SI] Supp. Fig. 6a,b | Adamson（1-gene）の MSE と ±5% の割合 | Adamson | MSE ほか | GEARS |

多重遺伝子摂動の定量評価は **あり**（Norman、2-gene、seen0/1/2 別の MSE と GI magnitude）。表形式の数値表（Table）は本文にも SI にもない（[SI] Supp. Table 1–10 に摂動関係の表なし）。数値は図と [NB] の保存出力からしか得られない（§15 参照）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman 2019 | 処理済み: figshare 10.6084/m9.figshare.24049200 の `gse133344_k562gi_oe_pert227_84986_19264_withtotalcount.h5ad.zip`（GSE133344）。原著は "Perturbation dataset (https://github.com/snap-stanford/GEARS)" と記載 | CRISPRa（Perturb-seq、過剰発現） | K562 | 論文: 105 | 論文: 131 | ファイル名から 84,986（19,264 genes） | zip 614.1 MB（展開後は未確認） | [SI] Note 5、[BX] Results、figshare API |
| Adamson 2016 | figshare `gse90546_k562_63587_19264_10k_log1p.h5ad.zip`（GSE90546） | CRISPRi | K562 | 87 | 0 | ファイル名から 63,587 | zip 424.4 MB | 同上 |
| Dixit 2016 | figshare `gse90063_k562_ko_tf20_37160_19264.h5ad.zip`（GSE90063） | CRISPR KO | K562 | 24 | 0 | ファイル名から 37,160 | zip 253.2 MB | 同上 |

**注意（論文と実データの不一致の可能性）**: 論文は Norman を「131 two-gene + 105 one-gene」= 236 摂動と書いている。一方、処理済みファイル名は `pert227` である。[NB] cell 4/11 では GO フィルタ後の condition が 225 種（ctrl を含む。`LYL1+IER5L` と `IER5L+ctrl` は GO graph にないため除外）。したがって実際に使われた摂動数は 224 と見られ、論文の数と一致しない。原因は未確認。

## 6. Preprocessing
- 遺伝子フィルタリング: GEARS 原版の HVG 5,000 前後ではなく、scFoundation の遺伝子リスト 19,264 遺伝子に揃えている（"We reprocessed the gene numbers to the full gene length of 19,264"、[SI] Note 5、[BX] Methods "GEARS"）。リストにない遺伝子の扱いは `model/get_embedding.py` `main_gene_selection` にある（0 埋め。GEARS データに適用したかどうかは未確認）。
- 正規化・変換: `pre_normalized=A` は "normalized+log1p with the total count appended ... This mode is used for the GEARS task" と記載されている（[code] `model/README.md`）。h5ad の `obs['total_count']` を入力末尾に付ける（[code] `pertdata.py` L349–352）。Adamson はファイル名に `10k_log1p` とある。Norman と Dixit の正規化定数はファイル名から読めず、未確認。
- HVG数 / 遺伝子数: 19,264（全遺伝子）。
- その他: (a) DE 遺伝子は `sc.tl.rank_genes_groups`（scanpy デフォルト、rankby_abs=True）で、**test を含む全データ**に対して ctrl と比較して計算する（[code] `data_utils.py` L15–70。GEARS 原版と同じ）。(b) co-expression graph は train の single 摂動細胞から Pearson |r|>0.4、top-20 で作る（[code] `utils.py` L178–209）。(c) 各摂動細胞に対照細胞を 1 つランダムに対応させて入力とする（`np.random.randint`。seed は明示されていない、[code] `pertdata.py` L347）。(d) scFoundation 側の T/S indicator は各細胞の total count にする（[BX] Methods "GEARS"）。

## 7. Data split
- 方式: GEARS の `simulation` split（`train_gene_set_size=0.75`、`combo_seen2_train_frac=0.75`、seed=1）。scFoundation 論文は 2-gene の test を "0/2, 1/2, 2/2" と表記するが、**分子は「unseen の遺伝子数」**である（0/2 unseen = GEARS の combo_seen2）（[SI] Note 5、[code] `pertdata.py` L134–221、`data_utils.py` L236–294、[NB] cell 5、run_sh の `seed=1`）。
- train/val/test の構成:
  - 摂動遺伝子の 75% を train gene とする。train gene だけからなる single と combo（combo は 75%）を train に入れ、残りを test にする。test の内訳は [NB] cell 5 で **combo_seen0: 10、combo_seen1: 60、combo_seen2: 14、unseen_single: 25**（test combo は計 84。[NB] cell 47 の 84 と一致）。
  - val は train をさらに同じ simulation 手順（gene 0.9 / combo 0.9）で分けて作る（[code] `data_utils.py` L161–164）。train/val の摂動数は保存出力に表示がなく、未確認。
- 単独摂動が train に含まれるか（Additive-Single の適用可能性に直結）:
  - combo_seen2: 2 遺伝子とも初回分割では train gene だが、2 回目の val 分割で約 10% の遺伝子が val に移る。このため、構成 single が **train ではなく val にある場合がありうる**（コード構造からの帰結。実際の件数は split pkl を生成しないとわからず、未確認）。
  - combo_seen1: 片方の single は train または val にあり、もう片方は test（unseen_single）にある。
  - combo_seen0: 両方の single が test にある。
  - 84 個の test combo のすべてで両 single がデータセット内に存在することは、[NB] cell 46–55 で観測 single 平均から GI 真値を計算し、PCC が NaN にならずに出ていることから間接的に示唆される（直接は未確認）。
- seed / 反復: seed=1 の 1 回のみ（run_sh、[NB] cell 5）。`torch.manual_seed(0)` はモジュールレベルで固定（[code] `gears.py` L23）。対照細胞の対応付けには seed がない。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS（scFoundation なし、同じリポジトリの改変版 GEARS、19,264 遺伝子） | 論文: "epoch to 15 and batch size to 30"。[NB] の baseline モデルパスは `hidden_128_epochs_15_batch_30`。**ただし** `run_sh/run_singlecell_norman.sh` は epochs=20, batch_size=10, hidden=128, lr=1e-3（default）で、論文・NB と食い違う | [BX] Methods、[NB] cell 7、[code] run_sh |
| CPA | GEARS_misc の CPA_reproduce コードを使用。2-gene は one-hot の和で表現。同じ split | [PR] Reply 1.5/1.11、[SI] Supp. Fig. 6c |
| 加法モデル / no-change / mean baseline | **なし** | §13 |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- Norman 用 `run_sh/run_singlecell_maeautobin-0.1B-res0-norman.sh`: epochs=15, batch_size=6, accumulation_steps=5（実効 30）, test_batch_size=6, hidden_size=512（scFoundation decoder dim と一致することが assert で要求される、[code] `modules/encoders.py` L231）, lr=0.01, mode=v1, highres=0, bin_set=autobin_resolution_append, finetune_method=frozen, `singlecell_model_path=../model/models/models.ckpt`。[NB] cell 9 のパスもこの設定と一致する。
- GEARS 共通: weight_decay=5e-4、StepLR(gamma=0.5/epoch)、grad clip 1.0、direction_lambda=0.1、GNN 層 1、k=20、co-expression の閾値 0.4（[code] `gears.py` L93–147、L338–366）。
- 損失: GEARS の autofocus loss（(pred−y)^4）+ direction loss（[code] `utils.py` L251–277）。
- model selection: val の `mse_de` が最小の epoch を採用（[code] `gears.py` L435–441）。
- ハイパーパラメータの選択方法の記述: 未確認（[BX] に記載なし。出版版 Methods は未閲覧）。**baseline と提案手法で hidden（128 vs 512）と lr（1e-3 vs 0.01）が異なる**。
- コードの注意: `finetune_lr_1` 用の差分 lr optimizer が L365 で上書きされる（[code] `gears.py` L354–365）。論文設定は frozen なので結果には影響しない。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| MSE（Fig. 5b） | 摂動ごとに予測細胞の平均と真の細胞の平均の MSE（sklearn）。delta ではなく発現値そのものだが、top20 上の MSE は ctrl を引いても同じ値 | top 20 DE（`rank_genes_groups_cov_all` の上位 20、全データで計算） | 摂動ごとに計算し、サブグループ内で単純平均（errorbar なし） | [code] `inference.py` `compute_metrics` L63–118、[NB] cell 27–28 |
| frac_in_range_45_55（Fig. 5c） | 予測平均が真の細胞分布の 45–55% 分位区間に入る top20 DE の割合（全細胞で 0 の遺伝子は除く） | top 20 DE | 摂動ごと → サブグループ平均 | [code] `inference.py` `deeper_analysis` L431–459、[NB] cell 36。[BX] の旧記述は「±5% of true mean」で、出版版で変更されている |
| magnitude score（Fig. 5e,f） | δ_{a+b} = c_a δ_a + c_b δ_b を Theil-Sen（切片なし）で当てはめ、mag=√(c_a²+c_b²)。予測側の δ_a, δ_b, δ_{a+b} はすべてモデル予測（single も予測値）、真値側はすべて観測平均 | `genes_with_hi_mean.npy` の遺伝子サブセット | 84 test combo で予測 mag と真値 mag の Pearson r。上位 20 を synergy、下位 20 を suppressor とし、Norman/GEARS の既知 GI ラベルとの重なり数を数える | [BX] Methods、[code] `utils.py` `get_coeffs` L317–340、`gears.py` `GI_predict` L266–292、[NB] cell 40–65 |
| （その他、計算されるが図にない） | pearson、pearson_delta、frac_opposite_direction、mse_top20_de_non_dropout など | — | — | [code] `gears.py` L465–524 |

## 11. Replicates, seeds, statistical tests
- 反復: 1 split（seed=1）、1 学習 run（[NB]、run_sh）。errorbar なし（[NB] cell 28/36 `errorbar=None`）。
- 統計検定: magnitude PCC の p 値は [NB] に出力されている（scFoundation r=0.184, p=0.094。baseline r=0.088, p=0.425）。図に p 値が載っているかは未確認。MSE 差の検定はない。
- [RS] の Statistics チェック欄の一部は未チェック（画像で確認。どの項目かは主に検定・効果量関連）。
- [NB] cell 66 に "#different random seed from different computational nodes" というコメントがあり、計算ノードによって乱数が異なる可能性を著者自身が示唆している。

## 12. Ablations
- 内容: [SI] Note 1 の ablation は事前学習側（埋め込み方式、損失など。PBMC3k クラスタリングで評価）だけである。摂動タスクに関する ablation（frozen vs finetune、mode v1/v2、文脈なし gene embedding との比較など）は報告されていない（[SI]、[NB]）。コードには `mode` v1/v2 と `finetune_lr_1` のオプションがあるが、結果の報告はない。issue #35 で第三者が「文脈なしの gene name embedding で条件付けた比較」を質問しているが、回答はない（2024-06）。
- 非加法効果を学習する構成要素を除いた比較の有無: **なし**。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和 / no-perturbation / mean baseline 等）との比較はあるか: **なし**。比較対象は GEARS と CPA だけ（[BX]、[NM] Fig. 5 legend、[SI] Supp. Fig. 6、[PR]）。CPA は 2-gene を one-hot の和で表すため構造は加法的だが、学習型モデルであり、「single 効果の和」という baseline ではない。
- ある場合の結果: 該当なし。参考として、magnitude score の定義上、純加法の予測（δ_{a+b}=δ_a+δ_b）は c_a=c_b=1、すなわち mag=√2 の定数になる（[code] `utils.py` `get_coeffs` からの帰結。原著には記載なし）。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- 単一 seed、単一 split における GEARS baseline との平均 MSE（top20 DE）の比較（Fig. 5b）。[NB] cell 17/21 の test 全体の `mse_de` は **baseline 0.2335 vs scFoundation 0.1827**（サブグループ別の値は保存出力にない）。なお全遺伝子 `mse` は baseline 0.0032 vs scFoundation 0.0087 で、scFoundation の方が悪い。全遺伝子 `pearson` も 0.9906 vs 0.9765 で同じ傾向（[NB] cell 17/21）。本文はこの点に触れていない（[BX]）。
- Magnitude PCC が 0.184 vs 0.088（いずれも p>0.05、[NB] cell 55/56）。
- Synergy 上位 20 に入った既知 synergy の数: 7 vs 5（test 内の synergy ラベル 20 件中）。Suppressor 下位 20 に入った既知 suppressor の数: 3 vs 1（10 件中）（[NB] cell 60/64）。
- 検定、反復、加法・no-change baseline による裏付けはない。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（Apache-2.0）。GEARS 改変版を同梱 | https://github.com/biomap-research/scFoundation（`GEARS/`）、Zenodo 10.5281/zenodo.8330924 | repo は小さい（demo.h5ad 5 MB、gene2go.pkl 9.5 MB を含む） |
| Processed data | 公開（figshare v3、2024-02-10）。figshare API 上の license 欄は空（null） | https://doi.org/10.6084/m9.figshare.24049200 | Norman zip 614.1 MB、Adamson 424.4 MB、Dixit 253.2 MB。ほかに `go.csv.zip` を Dropbox から取得する必要あり（サイズ未確認、`GEARS/README.md`） |
| Pretrained weights | **公開（申請不要のようだ）**。経緯: 初回投稿時は API のみ（申請制、token が必要。旧 platform は 2024-04-30 に終了し、https://aigp.biomap.com/ へ移行）。査読者が強く要求し、改訂時に重みを公開した（[PR] L1548–1563、L1676、L1759）。repo への掲載は 2024-03-01（commit 948a8ccb）。リンクは SharePoint で 3 回変わっている（2024-12、2025-02、2025-11）。現在のリンク https://hopebio2020.sharepoint.com/:f:/s/PublicSharedfiles/IgBlEJ72TBE5Q76AmgXbgjXiAR69fzcrgzqgUYdSThPLrqk は HEAD で 302 が返り、匿名 FedAuth cookie が付いた共有フォルダへ redirect される（ログインは要求されない。中身は取得していない）。ファイル名は `models.ckpt`（issue #76 の著者回答）。リンク切れの issue が繰り返し出ている（#20, #46, #58, #65, #76）。利用条件は MODEL_LICENSE（非商用研究のみ、取り消し可能、商用・軍事利用禁止、中国法準拠）。第三者ミラーとして HF `genbio-ai/scFoundation` に `models.ckpt`（gated=False）がある。公式と同一かどうか、GEARS が必要とする decoder を含む `gene` key があるかどうかは未確認（HF README は "We only include scFoundation's encoder in ModelGenerator. The decoder is disabled." と記載。これは ModelGenerator 側の話で、ckpt の中身は未確認） | `model/models/download.txt`、`model/README.md`、`MODEL_LICENSE`、HF API | HF ミラーの `models.ckpt` は 1,432,587,886 B（約 1.43 GB）。公式 SharePoint 版のサイズは未確認 |
| Split files | 公開されていない。`prepare_split` が初回実行時に pkl を生成する（seed=1 で決定的に生成されるはず。ただし生成物は adata の condition 順に依存） | — | — |
| Reported raw numbers (source data) | 本文の Source Data は確認できなかった（購読制のため。出版版ページの Supplementary 一覧に Source Data はない）。[NB] の保存出力に全体 MSE、magnitude PCC、overlap 数、per-pert の表（一部）がある。`Norman_results/*.pkl` は repo に含まれていない | `GEARS/Plot.ipynb` | — |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中**
- 主な障害:
  1. 計算コストが非常に大きい。19,264 遺伝子 × 512 次元の文脈埋め込みを毎 batch、frozen scFoundation の forward で生成する（埋め込みは大きすぎて保存されていない、`README.md` "GEARS"）。第三者の報告では L40S で 1 epoch 約 8 h、5 epoch で 72 h（issue #47、2024-08）、A100-80GB で 15 epoch に約 55 h の見積り（issue #68）。著者は「A100 で 1 epoch に数時間」と回答（issue #47）。
  2. 重みのリンクが頻繁に切れる。ライセンスは非商用限定。
  3. 論文、run_sh、NB の間で baseline ハイパーパラメータが食い違う（§8）。摂動数も 236 vs 224/227 と食い違う（§5）。
  4. seed は 1 個だけで、対照細胞の対応付けに seed がない。そのため数値が完全には一致しない可能性が高い。
  5. 出版版本文（Methods）が未閲覧なので、記述差分を確認できない。
  6. issue #79 によると bin_set によって shape mismatch が起きる（論文設定の `autobin_resolution_append` で起きるかどうかは未確認）。
- 必要計算資源の見積り（GPU VRAM, 学習時間, RAM, ストレージ）と根拠:
  - GPU: A100 クラス（著者が A100 を使用、issue #47）。scFoundation は "Due to the GPU memory limiation, we used 'frozen'"（`GEARS/README.md`）。VRAM の具体値は未確認（issue #68 の A100-80GB では実行できている）。
  - 学習時間: Norman で 1 run あたり 1–3 日（issue #47/#68）。baseline GEARS は 20 epoch でその半分以下の時間（issue #47）。
  - RAM/ストレージ: `cell_graphs.pkl` は細胞ごとに dense な x（19,265）と y（19,264）を float32 で持つ（[code] `pertdata.py` L298–373）。Norman 84,986 細胞では x と y だけで約 13 GB（84,986×19,265×4 B×2 からの試算。実測ではない）。加えて h5ad（zip 614 MB）と重み約 1.4 GB。
- 環境（Python / PyTorch / CUDA / 主要ライブラリのバージョン、原著指定）: requirements や environment ファイルは repo にない。[RS] の記載は "For model pre-training: torch==1.10.0 mmf==1.0.0rc12 ... For perturbation prediction: GEARS==0.1.0 ... scanpy==1.9.1"。[NB] の kernel は `gnew`、Python 3.10.10。`GEARS/README.md` は "Install PyG, and then do pip install cell-gears"（バージョン指定なし）。CUDA と PyG のバージョンは未確認（issue #51 で環境を問われているが、記録上の回答は未確認）。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single: **combo_seen2（論文表記 0/2 unseen、[NB] で 14 combo）に限って適用可能**。ただし構成 single の一部が val に入っている可能性がある（§7）。「training data」を train のみとするか train+val とするかを決める必要がある。combo_seen1（60）は片側の single が test にしかないため、厳密な Additive-Single は適用できない（片側の効果を 0 とするなどの変法が必要）。combo_seen0（10）は適用できない。
- Additive-Regression: train の single と combo から遺伝子の main effect を推定する。combo_seen2 には適用可能。combo_seen1/0 の未見遺伝子は train に一切現れないので（simulation split の定義上、test gene を含む combo はすべて test）、main effect を推定できない。
- 想定される適用不能条件: (a) single 摂動しかない Adamson/Dixit は多重摂動の評価対象外。(b) 原著の指標 MSE（top20 DE）は「摂動ごとの平均予測」に対して計算されるので、加法予測（ctrl 平均 + Σδ）をそのまま流し込める。GEARS の `evaluate` は per-cell 予測を前提とするので、per-cell 形式に合わせるラッパーが必要になる（実装は Phase 1 以降）。(c) GI magnitude の比較では、純加法予測の mag は定数 √2 になり PCC を定義できない。Fig. 5e の加法版は退化するので、扱い方を決める必要がある。(d) DE 遺伝子が test を含む全データで計算されている点は、原著どおりにすべての手法で共通に扱う必要がある。

## 18. Unconfirmed items（未確認事項）
1. 出版版本文（Results/Methods）の正確な文言、ハイパーパラメータ記述、Fig. 5b に載っているデータセット構成（購読制で未閲覧）。
2. Norman の摂動数の不一致（論文 105+131=236 vs ファイル pert227 / GO フィルタ後 224）の原因。
3. Norman h5ad の正規化手順（normalize_total の target sum、log1p の有無）。
4. train/val の摂動数と、test combo_seen2 の構成 single が val に入る件数。
5. 公式 SharePoint 版 `models.ckpt` のサイズとハッシュ、HF ミラーとの同一性、decoder を含むかどうか。
6. PyTorch、PyG、CUDA の正確なバージョン（GEARS タスク用）。
7. 必要 VRAM の実数。
8. サブグループ別の MSE 数値（[NB] には図のみで数値は出力されていない）。
9. figshare データのライセンス（API の license は null）。
10. Fig. 5f の "verified perturbation set" の正確な由来（[NB] cell 75 の `GIs` dict は GEARS/Norman 由来と見られるが、出典の記載はない）。

## 19. Notes / candidate related papers / future research candidates
- Ahlmann-Eltze, Huber & Anders 2025 Nat Methods（10.1038/s41592-025-02772-6）は scFoundation を比較対象の foundation model の一つに含めているようだ（PREreview に scFoundation の fine-tuning 記述への批判がある。検索結果からの情報で詳細は未確認）。issue #47 の投稿者 `const-ae` は L40S で Norman の学習を報告しており、同研究の再現作業と見られる（推測を含むため要確認）。RBA 側でもこの先行再現の設定（epoch 数を減らしたかなど）を確認するとよい。コード: https://github.com/const-ae/linear_perturbation_prediction-Paper。
- 関連する反論: Miller et al.（Huber のトークで言及、"well-calibrated metrics" では DL が uninformative baseline に勝つと主張）。書誌情報は未確認。
- 研究アイデア: (a) scFoundation 文脈埋め込みの寄与と、hidden 128→512・lr 1e-3→0.01 といった容量/最適化の差を分ける ablation（同じ hidden の GEARS baseline）。(b) 全遺伝子 MSE では baseline が優れる（[NB]）ことを踏まえた、指標選択への感度分析。(c) magnitude score が加法予測で退化（定数 √2）する問題と、GI 評価指標の設計。
- issue #35: ランダムに選んだ対照細胞の文脈埋め込みがなぜ効くのかという疑問が出ている（著者の説明は定性的）。

## 20. Sources consulted
- Nature Methods 記事ページ（abstract、availability、author information）: https://www.nature.com/articles/s41592-024-02305-7 、図 legend: `/figures/1`–`/figures/5`
- Supplementary Information（MOESM1）、Reporting Summary（MOESM2）、Peer Review File（MOESM3）、Supplementary Data 3（MOESM6）: https://static-content.springer.com/esm/art%3A10.1038%2Fs41592-024-02305-7/MediaObjects/41592_2024_2305_MOESM{1,2,3,6}_ESM.*
- bioRxiv 10.1101/2023.05.29.542705 v4 full PDF、bioRxiv API（版履歴）
- Europe PMC REST API（PMID 38844628、OA ステータス）
- GitHub biomap-research/scFoundation @397631c: `README.md`、`LICENSE`、`MODEL_LICENSE`、`model/README.md`、`model/models/download.txt`、`GEARS/README.md`、`GEARS/train.py`、`GEARS/gears/{gears,model,pertdata,data_utils,inference,utils}.py`、`GEARS/modules/encoders.py`、`GEARS/run_sh/*.sh`、`GEARS/Plot.ipynb`（保存出力）
- GitHub API: commit history（`model/README.md`、`download.txt`）、issues #35, #37, #39, #47, #51, #60, #68, #76, #79
- figshare API: article 24049200（ファイル一覧とサイズ）
- Hugging Face API / README: genbio-ai/scFoundation
- SharePoint 重みリンク（HTTP HEAD のみ。ダウンロードはしていない）
- Web 検索: Ahlmann-Eltze et al. 2025 関連（nature index、sciety、GitHub const-ae）
