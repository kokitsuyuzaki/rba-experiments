# 06 GeneCompass — Literature Audit (Phase 0)

> Status: Phase 0（机上調査のみ。コード実行・データ/重みのダウンロードなし）
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
>
> 略記: **[CR]** = Cell Research 2024 版本文（PMC11615217 から取得）, **[BX]** = bioRxiv v1（2023-09-28）PDF, **[S9]** = Supplementary information Fig. S9（MOESM9_ESM.pdf）, **[repo]** = github.com/xCompass-AI/GeneCompass（commit 59e5e48, 2026-09-04 に `--depth 1` で clone、LFS 未取得）。コードのパスは [repo] からの相対パス。GEARS 改変コードの起点は `downstream_tasks/gears/gears_code/geares/`（以下 `geares/`）。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | GeneCompass: deciphering universal gene regulatory mechanisms with a knowledge-informed cross-species foundation model | [CR] 表題 |
| Authors | Xiaodong Yang, Guole Liu, Guihai Feng, Dechao Bu, Pengfei Wang, Jie Jiang, Shubai Chen, Qinmeng Yang（以上 equal contribution）ほか、X-Compass Project Consortium。責任著者: Yi Zhao, Yuanchun Zhou, Fei Li, Jing Liu, Yiqiang Chen, Ge Yang, Xin Li ほか | [CR] 著者欄・Footnotes |
| Year / Venue | Cell Research 34(12):830–845, 2024（Received 2024-01-27, Accepted 2024-09-13, online 2024-10-08）。PMID 39375485, PMCID PMC11615217 | [CR] ヘッダ |
| DOI | 10.1038/s41422-024-01034-y | [CR] |
| Preprint (if any) | bioRxiv 10.1101/2023.09.26.559542（v1, 2023-09-28）。摂動予測の記述・数値が Cell Research 版と一部異なる（§3, §18 参照） | [BX] |
| Official code | https://github.com/xCompass-AI/GeneCompass | [CR] "Data and code availability" |
| Code license / last commit | リポジトリに LICENSE ファイルなし（GitHub API の license = null）。最新 commit 59e5e485（2026-09-04, "Revise citation"）。論文本体は CC BY 4.0 | [repo] ルート, GitHub API, [CR] |

## 2. Method overview（提案手法の概要）
- 12-layer / 12-head / hidden 768 の Transformer（>100M パラメータ）を、ヒト・マウス計 101.76M 細胞（scCompass-126M）で自己教師あり事前学習した cross-species foundation model（[CR] Methods "Model architecture"/Supplementary Table S1）。
- 入力は細胞ごとに発現順位上位 2048 遺伝子。各遺伝子トークンに gene ID・発現値・4 種の prior knowledge（promoter 配列, GRN, gene family, co-expression）の埋め込みを付与（[CR] Methods）。
- 遺伝子摂動予測では、**GeneCompass 自体を摂動予測器として fine-tune するのではなく**、GEARS（Roohani et al. 2024 Nat Biotechnol）の「co-expression graph 由来の gene embedding」を GeneCompass の gene embedding に置き換えて GEARS を学習する（[CR] Results "Pre-trained gene embedding improves gene perturbation prediction", Fig. 5a; Methods "In silico perturbation"）。
- コード上は、GeneCompass で事前計算した**細胞ごと・遺伝子ごとの文脈依存 embedding**（64 次元と思われるファイル名 `*64.pickle`）を、GEARS の base gene embedding として直接差し替えている（`geares/model.py` L83–86, L235–249）。

## 3. Original claims（原著の主要な主張）
- [CR]: "This led to a decrease of 15.4% in the mean squared error (MSE) for the top 20 differentially expressed genes (DEGs) when training on Norman perturb-seq dataset"（Fig. 5b）。
- [CR]: "We then ran a hold-out test to evaluate the GeneCompass performance for 102 one-gene and 128 two-gene perturbation predictions. The Spearman's rho … showed that GeneCompass had an improvement of 2.2% compared to GEARS, increasing from 79.8% to 82.0% (Fig. 5c). This enhancement was observed in both one-gene and two-gene perturbations (Supplementary information, Fig. S9a–e)."
- [CR]: 誤方向 top20 DEG 数が "a decrease of 13.7% from 336 to 290"（Fig. 5d; S9f）。
- [CR]: "GeneCompass provided a deviation reduction of 5.9% for one-gene perturbations and 12.5% for two-gene perturbations compared with GEARS (Fig. 5f)"。
- [CR]: TGFBR2+PRTG で "17/20 DEGs … more accurate than those from GEARS"（Fig. 5g; S9h–j に FOSB+ctrl, ETS2+CEBPE, JUN+CEBPA）。
- 版間差異: [BX] では相関を "Pearson correlation coefficient (cor)" と記載（値は同じ 79.8%→82.0%）、誤方向数は "decreases by 19.4%, from 356 to 287"（[BX] Results）。[CR] では Spearman ρ、336→290（13.7%）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| [CR] Fig. 5b | 全体の top20 DE MSE（棒グラフ1本ずつ、図読みで GEARS ≈0.20, GeneCompass ≈0.17。数値表なし） | Norman | Top 20 DE MSE | GEARS |
| [CR] Fig. 5c | 予測 vs 真の発現変化の散布図（1+2 gene 混合） | Norman（"102 one-gene and 128 two-gene"） | Spearman ρ（GEARS 0.798 / GeneCompass 0.820） | GEARS |
| [CR] Fig. 5d | top20 DEG の誤方向数合計 | Norman | count（336→290） | GEARS |
| [CR] Fig. 5e | **one-gene / two-gene 別**の top20 DEG deviation（図読みで two-gene: GEARS ≈7.2, GeneCompass ≈7.0; one-gene: ≈6.0 vs ≈5.9。数値表なし） | Norman | Top 20 DE deviation | GEARS |
| [CR] Fig. 5f | **one-gene / two-gene 別**に「GeneCompass better / GEARS better / Equal」の摂動の割合（差 0.059 / 0.125） | Norman | 割合 | GEARS |
| [CR] Fig. 5g | TGFBR2+PRTG の top20 DEG の予測値（"TGFBR2 and PRTG perturbation excluded during training", n=205 cells） | Norman | 発現変化（定性） | GEARS |
| [S9] a,b | one-gene / **two-gene** 別散布図: two-gene で GEARS ρ=0.854, GeneCompass ρ=0.865（one-gene 0.668 vs 0.717） | Norman | Spearman ρ（発現変化） | GEARS |
| [S9] c–e | log fold change 散布図: all 0.778 vs 0.797; one-gene 0.648 vs 0.691; **two-gene 0.832 vs 0.841** | Norman | Spearman ρ（logFC） | GEARS |
| [S9] f,g | one/two-gene 別の誤方向数、gene 単位 better/worse | Norman | count | GEARS |
| [S9] h–j | FOSB+ctrl, ETS2+CEBPE, JUN+CEBPA の例 | Norman | 定性 | GEARS |

判定: **partial（yes, ただし限定的）**。two-gene（2 遺伝子組合せ）摂動予測は Fig. 5e/5f と Fig. S9b/e/f/g で one-gene と分けて定量評価されている。ただし (i) データセットは Norman 1 つのみ、(ii) 比較対象は GEARS のみ、(iii) 数値表・source data なし（図からの読み取りのみ）、(iv) 反復・誤差棒なし、(v) GEARS の seen0/1/2 サブグループ別の結果は報告されていない、(vi) hold-out の定義が不明確（§7）。
- 主張の中心は「gene embedding の置換で GEARS が改善」であり、組合せ特異的（非加法的）効果の予測精度を直接評価した図表（GI score 等）は**ない**（[CR] Fig. 5, [S9] を通読）。コードには GEARS 由来の `GI_predict`（`geares/gears.py` L298）が残るが論文中での使用記述なし。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019 (Science 365:786) — "the Norman dataset provided by GEARS" | GEARS の Harvard Dataverse（`geares/pertdata.py` L100–101: datafile/6154020）を起点とするが、**GeneCompass 用に再前処理した h5ad を使用**（`norman_already_pre/perturb_processed.h5ad` → `yzh_file.h5ad`; `downstream_tasks/gears/gears_code/hexincode.ipynb` cell 1,3）。再前処理版は非公開 | CRISPRa Perturb-seq | K562 | 論文上の評価対象: 102 one-gene（[CR]）。GEARS 版 Norman 全体は 105 single（二次情報、本論文では未記載） | 論文上の評価対象: 128 two-gene（[CR]）。GEARS 版全体は 131 combos（二次情報） | GeneCompass 使用版は**未確認**。GEARS 版は 89,357 cells / 5,045 genes とする二次情報あり（未検証）。TGFBR2+PRTG は n=205（[CR] Fig. 5g legend） | GEARS 版 Norman zip: 未確認（数百MB〜1GB 程度と思われるが未確認） | [CR] Results/Methods, [BX] Methods, code |

- 遺伝子数の不一致: コードは 1 細胞あたり遺伝子数 **3040** をハードコード（`geares/model.py` L242, L244; `hexincode.ipynb` cell 1 の `range(3040)`）。別ノートブック `downstream_tasks/gears/preprocess_data.ipynb` cell 1 では **3248**。GEARS 版 Norman（5,045 genes とされる。`model.py` 内コメント "[0,1,2,....,5043,5044…]" L216 付近とも整合）とは異なり、GeneCompass の遺伝子・細胞フィルタ（`cell.pkl`, `gene.pkl`）後のサブセットと推定されるが**未確認**。
- 事前学習コーパス（摂動予測の評価には直接不要）: 101,768,420 cells（human 53,568,337 / mouse 48,200,083）（[CR] Supplementary Table S1）。

## 6. Preprocessing
- 遺伝子フィルタリング: GeneCompass の前処理で細胞・遺伝子が選別され、その選択結果（`cell.pkl`, `gene.pkl`）を GEARS 用 h5ad に反映（`hexincode.ipynb` cell 0–1 の中国語コメント「genecompass生成编码的流程中，存在对于细胞和基因的筛选」）。具体的基準は GEARS タスクについては**未確認**（`preprocess/preprocess.py` は事前学習用）。
- 正規化・変換: GEARS 版 `perturb_processed.h5ad` を起点（GEARS 既定は log-normalized と思われるが、GeneCompass 再前処理版での処理は**未確認**）。
- HVG数 / 遺伝子数: コード上 3040（または 3248）。論文に記載なし（**未確認**）。
- その他:
  - 各細胞・各遺伝子について、GeneCompass 入力の上位 2048 トークン中の位置を `adata.layers['new_layers']` に格納。2048 に入らない遺伝子は「最後の非ゼロ位置」の embedding で代用（`hexincode.ipynb` cell 1: `mid[j]=last`）。[BX] Methods の "we rank the genes and use the embedding of the gene that precedes gene A in the sorted list" と整合。
  - DE 遺伝子は GEARS 既定どおり `rank_genes_groups_by_cov`（全遺伝子ランキング）で計算（`geares/data_utils.py` L74–88; `new_data_process` `geares/pertdata.py` L161–196）。
  - GeneCompass embedding（768 次元）→ 64 次元（ファイル名 `*64.pickle`）への変換方法は**未確認**（コード・論文とも記載なし。[BX] は "default parameter which set the length of gene embedding as 64" とのみ記載）。

## 7. Data split
- 方式: コードは GEARS `simulation` split, `seed=1`, `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`（`downstream_tasks/gears/gears_code/gears_work.py` L28; `geares/pertdata.py` L198–201; 実装 `geares/data_utils.py` L261–316 は原 GEARS と同等）。
- **論文記述との不整合（要注意）**:
  - [CR] は "a hold-out test … for 102 one-gene and 128 two-gene perturbation predictions"。GEARS simulation split（seed=1, 0.75）の test 集合は全摂動の一部（unseen_single + combo_seen0/1/2）であり、102+128=230（GEARS 版 Norman の 105+131=236 のほぼ全体）とは規模が合わない可能性が高い。評価対象 230 摂動がどの split のどの集合か**未確認**。
  - Fig. 5g legend は "with TGFBR2 and PRTG perturbation excluded during training"、またコード中のコメントアウトされたファイル名に `model_gears_final_geneformer_out_ets2_and_cebpe_0731.pt`（`geares/gears.py` L230–233）があり、**摂動ごとに除外して再学習する leave-out 型**の評価が行われた可能性がある（未確認）。
  - [BX] Methods: "evaluated … on the perturbation of one or two genes whose data had been held out at the time of training, and thus those genes had not been seen experimentally perturbed during training"。これが「組合せ条件を held out」か「構成遺伝子の単独摂動も held out」かは文面から確定できない（**未確認**）。
- train/val/test の構成: simulation split なら train = train 遺伝子の single + seen2 combos の 75%、test = combo_seen1 + 残り 25% の seen2 + unseen_single + combo_seen0、val は train から分割（原 GEARS 仕様、`geares/data_utils.py` L170–200）。論文の実際の構成は**未確認**。
- 単独摂動がtrainに含まれるか: simulation split では combo_seen2 のみ両構成単独が train に含まれる。combo_seen1 は片方、combo_seen0 は両方とも train に含まれない（`geares/data_utils.py` L288–313）。論文はサブグループ別の結果を報告せず、two-gene をまとめて報告（Fig. 5e/f, S9）。
- seed / 反復: split seed=1、`torch.manual_seed(0)`（`geares/gears.py` L23）。論文に反復・seed 数の記載なし（単一 run と思われるが**未確認**）。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS（原版の co-expression graph 由来 gene embedding） | 同一データでの再学習と思われるが、epoch・hidden size・split が GeneCompass 版と同一かは論文に明記なし（**未確認**） | [CR] Fig. 5, Methods |
| Geneformer embedding を差し込んだ GEARS | コードに `damoxing_type='geneformer'` 選択肢あり（`geares/gears.py` L145; `geares/model.py` L93–95）。**論文の Fig. 5/S9 には結果なし** | code |
| GeneCompass の prior 別 embedding（id_only, id+value, +coexp, +genefam, +peca, +promoter, fourPrior_Att/All） | コードの選択肢として存在（`geares/gears.py` L138–146; `geares/model.py` L53–95）。**論文に摂動予測での比較結果なし** | code |
| 加法モデル / no-change / mean baseline | **なし** | [CR] Fig. 5, [S9] |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- 論文: "finetuned the model (epoch = 10)"、loss は "MSE of the top 20 DEGs"（[CR] Methods "In silico perturbation"）。[BX]: gene embedding 長 64（GEARS 既定）。
- コード（`gears_code/gears_work.py`）: `hidden_size=256`, `epochs=10`, `batch_size=16`, `test_batch_size=64`, `damoxing_type='id_only'`（L1, L28–34）。`downstream_tasks/examples/gears_work.py` は `hidden_size=64`, `epochs=1`。`hexincode.ipynb` cell 5 は `hidden_size=64`, `epochs=10`, `damoxing_type='id_value_genefam'`。**論文の Fig. 5 に用いた設定がどれか未確認**。
- optimizer: Adam lr=1e-3, weight_decay=5e-4, StepLR(gamma=0.5)（`geares/gears.py` L484–502, GEARS 既定）。
- **論文と実装の相違**: 論文は loss = top20 DEG MSE と記載するが、コードの `loss_fct` は GEARS 既定の autofocus loss（非ゼロ遺伝子上の (pred−y)^4 + direction loss, `direction_lambda=0.1`）（`geares/utils.py` L357–388; `geares/gears.py` L104–108）。top20 DE MSE は**validation でのモデル選択基準**として使用（`geares/gears.py` L573–575）。
- モデル選択: val top20 DE MSE 最小 epoch を best model とする（同上）。
- 実装上の改変: 原 GEARS の `base_emb + 0.2*pos_emb`（co-expression GNN）経路は計算されるものの、`base_emb` が事前計算 embedding で上書きされ、pos_emb は加算されていない（`geares/model.py` L225–249）。GO graph による perturbation embedding 側は原 GEARS のまま。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| Top 20 DE MSE | 予測と真の摂動後発現の MSE（top20 DEG 上）。GEARS の `compute_metrics` の `mse_de` | 各摂動の top20 DEG（GEARS の DE ランキング、対 ctrl） | 摂動平均と思われる（GEARS 既定）。論文に明記なし | [CR] Fig. 5b legend; `geares/inference.py` compute_metrics |
| Spearman ρ（発現変化） | 予測変化 vs 真の変化の散布図上の Spearman 相関。変化の基準（対 ctrl 平均か）は明記なし。[BX] では Pearson と記載 | 図の点は "Each dot represents a specific gene"。top20 DEG に限るか全遺伝子かは**未確認** | 全摂動の点をプール（Fig. 5c）／one-gene, two-gene 別（S9a,b） | [CR] Fig. 5c; [S9] |
| Spearman ρ（log fold change） | 予測 vs 真の logFC | 未確認 | all / one / two-gene 別 | [S9] c–e |
| 誤方向 DEG 数 | top20 DEG のうち予測変化の符号が真と逆の数の合計 | top20 DEG | 全摂動合計（S9f は one/two 別） | [CR] Fig. 5d; [S9] f |
| Top 20 DE deviation | [BX] Methods: Σ_{i=1}^{20} \|P_i − T_i\|、P_i=予測発現変化, T_i=実験の平均発現変化 | top20 DEG | 摂動ごとに算出し one/two-gene 別に集計（平均か合計かは**未確認**） | [BX] Methods; [CR] Fig. 5e |
| "GeneCompass better" 割合 | 摂動ごとに deviation を比較し、GeneCompass の方が小さい摂動の割合 | top20 DEG | one/two-gene 別 | [CR] Fig. 5f |

注: [CR] 本文は Fig. 5f の 0.059 / 0.125 を "deviation reduction of 5.9% … 12.5%" と表現しているが、Fig. 5f 上は「GeneCompass better の割合 − GEARS better の割合」の差として描かれている（図読み）。

## 11. Replicates, seeds, statistical tests
- 摂動予測の図（Fig. 5b–f, S9）に誤差棒・反復数・統計検定の記載なし（[CR] Fig. 5 legend, [S9] legend）。Fig. 5g の誤差棒は真値の細胞間 SD（n=205）。
- コード上は split seed=1, torch seed=0 の単一設定（§7）。複数 seed の実施は**未確認**。

## 12. Ablations
- 内容: 事前学習・prior knowledge のアブレーション（Supplementary Tables S3, S4）は cell type annotation, dosage-sensitive TF, GRN inference, drug dose response, gene expression profiling のみで、**摂動予測（GEARS）タスクは含まれない**（[CR] Tables S3/S4 PDF を確認）。コードには prior 別 embedding の切替があるが結果は論文になし（§8）。
- 非加法効果を学習する構成要素を除いた比較の有無: **なし**。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和 / no-perturbation / mean baseline 等）との比較はあるか: **なし**（[CR] Results・Fig. 5・[S9] に該当なし）。
- ある場合の結果: 該当なし。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- GEARS（原 embedding）との単一比較における、top20 DE MSE（−15.4%）、Spearman ρ（0.798→0.820）、誤方向 DEG 数（336→290）、deviation／better 割合（one-gene +5.9pt, two-gene +12.5pt）、および個別例（TGFBR2+PRTG で 17/20 DEG）（[CR] Results, Fig. 5b–g, [S9]）。単一 run・数値表なし・統計検定なし。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（GEARS 改変版 `geares/` 含む）。ただしハードコードされた絶対パス多数（`/disk1/xCompass/data/gears/yzh_file.h5ad` `geares/model.py` L103, `gears_work.py` L7; embedding パス `geares/gears.py` L138–146）。GitHub issue #21, #25 で「そのままでは実行不可」と報告、未回答 | https://github.com/xCompass-AI/GeneCompass | repo 約 160MB（GitHub API size=162069 KB） |
| Processed data | **GEARS 用 Norman 再前処理 h5ad（yzh_file.h5ad）・`cell.pkl`・`gene.pkl`・`my_gene_sort_layers.pickle` は非公開**。GEARS 原版 Norman は Harvard Dataverse で公開 | Dataverse datafile/6154020（`geares/pertdata.py` L101） | 未確認 |
| Pretrained weights | GeneCompass_Small（6-layer）/ Base（12-layer）を ScienceDB で公開（README）。**GEARS 用事前計算 embedding（`id_only_emb.pickle`, `new_emb_*64.pickle` 等）は非公開**（issue #21）。repo 内 `model_folder/model_0617id_only_.pt` は LFS ポインタ（実体 8,276,175 bytes）だが issue #17 によりリポジトリの LFS が無効で取得不能の可能性 | https://www.scidb.cn/en/anonymous/SUZOdk1y ; prior knowledge: Google Drive（README） | Checkpoint サイズ未確認（ScienceDB ページが JS 描画で取得できず）。Base は >100M params（[CR] Methods）。prior_knowledge LFS 実体は計 約 0.78GB（LFS ポインタの size 合計） |
| Split files | 非公開（GEARS が実行時に生成する `*_simulation_1_0.75.pkl` は repo に含まれない） | — | — |
| Reported raw numbers (source data) | **なし**（Nature/Springer 掲載ページに Source Data なし。Supplementary は Fig. S1–S10, Table S1–S5 の PDF のみ。本文が参照する "Supplementary Methods" は掲載ファイル一覧に見当たらない） | https://www.nature.com/articles/s41422-024-01034-y | — |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **低**
- 主な障害:
  1. GEARS に投入する GeneCompass 事前計算 embedding とその生成スクリプト（768→64 次元化を含む）が非公開（issue #21 未回答）。
  2. GeneCompass 用に再前処理した Norman h5ad（3040 genes）、細胞・遺伝子選択ファイルが非公開。
  3. 評価プロトコル（"102 one-gene and 128 two-gene" の hold-out 定義、per-perturbation leave-out か simulation split か）が不明確。Fig. 5 で使われた embedding 種別（id_only か fourPrior か）・hidden size も不明。
  4. 論文の loss 記述（top20 MSE）とコード（GEARS autofocus loss）が不一致。
  5. LFS 無効（issue #17）で repo 内の pickle/pt の実体が取得できない可能性。
  6. 数値表・source data なし、単一 run → 再現値との照合は図読みに依存。
- 必要計算資源の見積り:
  - GeneCompass 事前学習の再実施は不要（論文: 4×8 NVIDIA A800, 9 日, [CR] Methods）。
  - embedding 生成: ~9 万細胞 × 2048 tokens の 12-layer Transformer 推論（GPU 1 枚で可能と思われるが VRAM・時間は**未確認**）。
  - GEARS 学習時のメモリ: コードは全細胞の (2048 × dim) embedding を一つの pickle として RAM に保持（`geares/model.py` L83–86, L233–249）。dim=64・fp32 で 1 細胞約 0.5MB → 約 9 万細胞で**約 45–50GB RAM**（コード構造からの推定、細胞数は未確認）。768 次元のままなら約 10 倍。
  - GEARS 本体の学習は単一 GPU（10 epochs）で可能と思われる（未確認）。
- 環境（原著指定）:
  - README: PyTorch 1.13.1, CUDA 11.7（"Other version could be also compatible"）。`requirements.txt`: transformers==4.30.0, torch>=1.13.1, scanpy>=1.9, anndata>=0.9 ほか（下限指定のみ）。
  - GEARS タスク用 `downstream_tasks/gears/gears.yml`: Python 3.10.14, pytorch 2.3.1 (py3.10_cuda11.8_cudnn8.7.0), pytorch-cuda 11.8, torch-geometric 2.5.3, torch-scatter 2.1.2+pt23cu118, torch-sparse 0.6.18+pt23cu118, pyg-lib 0.4.0+pt23cu118, scanpy 1.10.2, anndata 0.10.8, numpy 1.26.4, pandas 2.2.2, scipy 1.14.0（無関係パッケージ mne, torcheeg 等も含む個人環境 export）。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single: Norman は単独・二重摂動を共に含むため原理的には適用可能。ただし GEARS simulation split の場合、**combo_seen2 のみ**両構成単独が train に存在し適用可。combo_seen1（片方のみ）/ combo_seen0（両方なし）は単独効果が不足し、そのままでは適用不可（片側のみ加算や 0 埋め等の代替は原著外の設計判断になる）。論文の実際の hold-out が「組合せのみ除外・単独は学習」（Fig. 5g の記述はこの解釈とも整合）であれば 128 two-gene 全てに適用可能だが、**未確認**。
- Additive-Regression: train に含まれる single + combo から遺伝子主効果を回帰推定可能。train で一度も観測されない遺伝子（unseen）を含む組合せには主効果が推定できない（simulation split の seen0/seen1 の一部）。
- 想定される適用不能条件: (a) 原著の test 集合定義が確定できない、(b) 原著データが 3040 遺伝子の非公開再前処理版であり、GEARS 原版 Norman（5045 genes）で代替すると「原著と同一ベンチマーク」にならない、(c) one-gene の unseen_single には加法モデルは定義できない（control 予測のみ）。

## 18. Unconfirmed items（未確認事項）
1. "102 one-gene and 128 two-gene" の評価集合の定義（simulation split の test か、per-perturbation leave-out の集積か）と、two-gene の seen0/1/2 内訳。
2. Fig. 5 に使用した embedding 種別（`id_only` / `id_value_*` / `fourPrior_*`）、hidden size（64 か 256 か）、epoch 以外のハイパーパラメータ。
3. 768 次元 GeneCompass embedding から 64 次元 embedding への変換方法、および embedding 生成に使ったチェックポイント（Small/Base）。
4. 使用 Norman データの細胞数・遺伝子数（コードは 3040 / 別ノートブック 3248）と前処理内容。
5. GEARS ベースラインの学習条件が GeneCompass 版と同一か（同 split・同遺伝子集合・同 epoch）。
6. Spearman ρ の計算対象遺伝子（top20 DEG のみか全遺伝子か）と「変化」の基準。
7. Top 20 DE deviation の摂動間集計（平均か合計か）。
8. 論文 loss 記述（top20 DE MSE）と実装（GEARS autofocus loss）のどちらが Fig. 5 の結果に用いられたか。
9. ScienceDB 上の checkpoint の実ファイルサイズ、GEARS 版 Norman zip のサイズ。
10. 本文が参照する "Supplementary Methods" の所在（Nature 掲載の Supplementary ファイル一覧に存在しない）。
11. 単一 run か複数 seed か。
12. bioRxiv 版と Cell Research 版で誤方向数（356→287 vs 336→290）と相関種別（Pearson vs Spearman、値は同一）が異なる理由。

## 19. Notes / candidate related papers / future research candidates
- 本論文の「摂動予測」は GeneCompass 単体の手法ではなく「GEARS + GeneCompass embedding」であり、RBA での比較対象は事実上 GEARS 変種となる。05 系（GEARS 本体）の監査結果と共有できる部分（split, metrics, Additive の適用）が多い。
- コードに Geneformer embedding 版 GEARS の分岐があり、foundation model embedding 差し替え GEARS 系（scGPT, scFoundation 等の GEARS 統合実験）と共通の評価枠組みで比較する将来研究候補。
- 関連候補（未精査、検索結果に出現のみ）: "Do Perturbation Predictors Learn Gene Interactions? Diagnosing Extrapolation in Agentic Screening"（arXiv 2610.18880）; scCompass データベース論文（GeneCompass の事前学習コーパス）。
- 将来研究アイデア: embedding 差し替えの効果を、加法ベースラインとの差分（非加法成分の予測精度）で評価する設計。

## 20. Sources consulted
- Cell Research 本文（PMC）: https://pmc.ncbi.nlm.nih.gov/articles/PMC11615217/ （Results "Pre-trained gene embedding improves gene perturbation prediction", Fig. 5 legend, Methods "In silico perturbation", "Data and code availability"）
- Nature 掲載ページ: https://www.nature.com/articles/s41422-024-01034-y （Fig. 5 画像 41422_2024_1034_Fig5_HTML.png, Supplementary 一覧）
- Supplementary: Fig. S9（MOESM9_ESM.pdf）, Table S1（MOESM11）, Table S3（MOESM13）, Table S4（MOESM14） — https://static-content.springer.com/esm/art%3A10.1038%2Fs41422-024-01034-y/MediaObjects/41422_2024_1034_MOESM{9,11,13,14}_ESM.pdf
- bioRxiv v1 PDF: https://www.biorxiv.org/content/10.1101/2023.09.26.559542v1.full.pdf （Results p.10–11, Methods "In silico perturbation", Fig. 5 legend）
- GitHub repo（commit 59e5e48）: README.md, requirements.txt, downstream_tasks/gears/gears.yml, downstream_tasks/gears/preprocess_data.ipynb, downstream_tasks/gears/gears_code/{gears_work.py, hexincode.ipynb, model_folder/}, downstream_tasks/examples/gears_work.py, downstream_tasks/gears/gears_code/geares/{gears.py, model.py, pertdata.py, data_utils.py, utils.py, inference.py}
- GitHub issues #17（LFS disabled）, #21（GEARS embedding files missing）, #25（gears_code の不足データ）: https://github.com/xCompass-AI/GeneCompass/issues
- GitHub API（license, size）: https://api.github.com/repos/xCompass-AI/GeneCompass
- ScienceDB checkpoint ページ（内容取得不可）: https://www.scidb.cn/en/anonymous/SUZOdk1y
- Norman/GEARS 版のデータ規模に関する二次情報（Web 検索結果、未検証）
