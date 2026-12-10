# C02 biolord — Literature Audit (Phase 0, candidate)

> Status: Phase 0（机上調査のみ。コード実行・データ/重みのダウンロードは行っていない）
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
>
> 略記:
> - [Main] = Nat Biotechnol 本文（Europe PMC full-text XML, PMC11554562 から取得。Brief Communication 本文 + Methods + Extended Data 図の凡例）
> - [SI] = Supplementary Information PDF（41587_2023_2079_MOESM1_ESM.pdf, Supplementary Notes 1–4, Supplementary Tables）
> - [RS] = Reporting Summary（41587_2023_2079_MOESM2_ESM.pdf, 3 頁）。pdftotext でテキストが抽出できず（画像 PDF とみられる）、内容は**未確認**。
> - [pkg] = github.com/nitzanlab/biolord @ b768879 (2024-08-12 "quick fix"), version 0.0.3 (pyproject.toml)
> - [repro] = github.com/nitzanlab/biolord_reproducibility @ 16bfefc (2024-04-26 "parameters sciplex3")（[Main] Code availability で「The code to reproduce the results」と指定）
> - 行番号は上記コミット時点のもの。ノートブックはセル番号（0 始まり）で示す。

## 0. Inclusion decision（対象基準の判定）

| # | 基準 | 判定 | 根拠 |
|---|---|---|---|
| 1 | 同一細胞で 2 遺伝子以上の摂動を扱う | **満たす（ただしパイプライン上で。モデル本体は単独摂動のみ）** | Norman の 131 個の 2 遺伝子摂動を予測・評価（[Main] Results 第 4 段落, Methods "Perturb-seq (two-gene)"）。ただし「Preserving the generality of biolord we do not offer a specific module to model multi-gene perturbations, and our model provides predictions for single gene perturbations」（[SI] Note 3）。2 遺伝子予測は単独予測の外部加算 ∆(g1+g2)=∆g1+∆g2（[SI] Note 4 "Perturb-seq (two-gene)"） |
| 2 | 未観測の摂動組合せを予測する | **満たす** | GEARS simulation split（5 split）の test 組合せ（combo_seen0/1/2）はいずれも学習に含まれない（[Main] Methods "Training parameters"; [repro] `notebooks/perturbations/norman/1_perturbations_norman_preprocessing.ipynb` cell 9, 16）。さらに biolord は train 内の 2 遺伝子組合せも**学習に使わない**（単独のみで学習; [Main] Methods "Perturb-seq (two-gene)"） |
| 3 | 予測対象がトランスクリプトーム | **満たす** | 5,045 遺伝子の発現を予測し、top-20 DE 遺伝子の正規化 MSE で評価（[Main] Methods "Perturb-seq (two-gene)", Extended Data Fig. 2 凡例） |
| 4 | 原著が実データで定量評価 | **満たす** | [Main] Results 第 4 段落に数値（後述 §3）、Extended Data Fig. 2b（Norman, 0/1/2 unseen 別の箱ひげ図, GEARS と比較） |

- 区別: biolord は「原著論文自身が多重遺伝子摂動予測を定量評価している手法」である（後続研究による転用のみではない）。ただし原著自身が「多重摂動専用のモジュールは持たない」と明記し、2 遺伝子予測は**出力（発現）空間での単独効果の和**である（§2, §13）。
- **推奨: 対象に含める（ただし特殊カテゴリとして扱うことを提案）**。理由: 4 基準をすべて満たす。一方で、biolord の 2 遺伝子予測器そのものが加法モデルであり、seen2（0 unseen of 2）では RBA の Additive-Single とほぼ同一の予測式になる（§13）。したがって原著の「biolord > GEARS（2 遺伝子）」の主張は、実質的に「加法予測（+単独効果の外挿）> GEARS」の比較を原著自身が報告したものとして監査価値がある。最終判断は統括エージェント／ユーザーに委ねる。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Disentanglement of single-cell data with biolord | [Main] |
| Authors | Zoe Piran, Niv Cohen, Yedid Hoshen, Mor Nitzan（Hebrew University of Jerusalem） | [Main] |
| Year / Venue | Nature Biotechnology 42(11):1678–1683, 2024（Brief Communication; online 2024-01-15; Received 2023-03-05, Accepted 2023-11-30） | Europe PMC XML（pub-date, history） |
| DOI | 10.1038/s41587-023-02079-x（PMID 38225466, PMCID PMC11554562） | Europe PMC |
| Preprint (if any) | bioRxiv 10.1101/2023.03.05.531195 "Biological representation disentanglement of single-cell data"（2023-03-06）。本文との差分は未確認・未精査 | Europe PMC 検索; [repro] README.md |
| Official code | https://github.com/nitzanlab/biolord（docs: https://biolord.readthedocs.io）。再現用: https://github.com/nitzanlab/biolord_reproducibility | [Main] Code availability |
| Code license / last commit | [pkg] BSD 3-Clause / b768879 2024-08-12。[repro] LICENSE あり（種類は未確認・未精査）/ 16bfefc 2024-04-26 | git log; LICENSE |

## 2. Method overview（提案手法の概要）
- 既知属性（カテゴリ属性・順序属性）ごとの埋め込みと、細胞ごとの「未知属性」潜在コード（latent optimization で直接最適化、ノイズ付加＋活性ペナルティで情報漏れを抑制）を**連結（concatenate）**し、非線形デコーダで発現を生成する（[Main] Methods; [SI] Note 1; [pkg] `src/biolord/_module.py` `inference` L332–383: `latent = torch.cat(latent_vecs, dim=-1)`、`generative` L394–440）。
- 遺伝子摂動では、GEARS の GO グラフにおける摂動遺伝子の隣接（重み付きエッジ）ベクトルを**順序属性**（`perturbation_neighbors1`）として入力し、未観測遺伝子への汎化を図る（[Main] Results 第 4 段落, Methods "Perturb-seq (two-gene)"; [repro] preprocessing ノートブック cell 18–23）。
- 学習データは**単独摂動（+control）ごとの平均発現（pseudo-bulk、1 摂動 = 1 観測）**のみ（[Main] Methods "Perturb-seq (two-gene)": "For training, we consider only the averaged expression over one-gene perturbations and the control cells"; [repro] preprocessing cell 22–23 で `adata_single` を作成）。
- 2 遺伝子予測は、単独摂動の予測差分の和: ∆(g1+g2) = ∆g1 + ∆g2（[SI] Note 4 "Perturb-seq (two-gene)"; [Main] Methods "To obtain predictions over the two-gene perturbations, we approximate the difference in expression as the sum of the difference in prediction of each one-gene perturbation."）。

## 3. Original claims（原著の主要な主張）
- Abstract: "By virtually shifting cells across states, biolord generates experimentally inaccessible samples, outperforming state-of-the-art methods in predictions of cellular response to unseen drugs and genetic perturbations."
- 2 遺伝子（[Main] Results 第 4 段落）: "We show that biolord outperforms GEARS in the prediction of unseen one-gene perturbation (normalized mean squared error, one of one gene unseen; GEARS: 0.47; biolord: 0.37) and two-gene perturbations (normalized mean squared error, two of two genes unseen; GEARS: 0.53; biolord: 0.50, one of one gene unseen; GEARS: 0.39; biolord: 0.35, zero of two genes unseen; GEARS: 0.28; biolord: 0.20; ...)"
  - 注: 2 遺伝子の 2 番目の項目は原文で "one of one gene unseen" と書かれているが、文脈および Extended Data Fig. 2b・[repro] 評価ノートブックから "1 unseen of 2"（combo_seen1）の誤記と判断される（[repro] `2_perturbations_norman_evaluation.ipynb` cell 12, 14–15 の値と一致; §10）。
- 自身の限界（[SI] Note 3）: 多重摂動専用モジュールは持たず、"using a summation of our single gene perturbations, biolord predictions outperform available baselines (Extended Data Fig. 2)"。
- Discussion: 未観測組合せ予測は "may yield unpredictable results, which is a known limitation of neural networks"（[Main] Discussion）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Extended Data Fig. 2b**（主対象） | 2 遺伝子摂動予測、2/1/0 unseen of 2 別の箱ひげ図（5 split） | Norman 2019（GEARS 前処理版） | top-20 DE 遺伝子の正規化 MSE（GEARS の No-perturbation で正規化） | GEARS のみ |
| [Main] Results 第 4 段落 | 上記の数値（5 split 平均とみられる; §10） | 同上 | 同上 | GEARS |
| Extended Data Fig. 2a | 単独摂動（unseen 1 of 1）。**多重摂動ではない** | Adamson 2016 | 同上 | GEARS |
| [SI] Supplementary Tables 11, 12 | Norman 用 biolord 設定・sweep 範囲・最良設定 | Norman | — | — |
- Norman の unseen_single（単独）も [repro] スクリプトでは評価されるが（biolord 平均 0.699, GEARS 0.719; 評価ノートブック cell 14–15）、図には含まれない（cell 12 で combo のみ抽出）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman 2019（GEARS 前処理版 `norman2019`） | Harvard Dataverse datafile 6894431（`norman2019_gears.zip`） | CRISPRa Perturb-seq | K562 | 105 | 131 | 89,357（5,045 遺伝子） | 367.3 MB（zip; 02_GEARS.md §5 の Dataverse API 値） | [Main] Methods "Perturb-seq (two-gene)", Data availability; 02_GEARS.md |
| biolord 用処理済み（全細胞） | figshare article 22344253 `norman2019_biolord.h5ad`（files/39756463） | 同上 | 同上 | 同上 | 同上 | 同上 | 2,190,477,514 B（≈2.19 GB） | figshare API; [repro] README |
| biolord 用処理済み（単独 pseudo-bulk） | figshare article 22344427 `norman2019_single_biolord.h5ad`（files/39756733） | 同上 | 同上 | 単独＋ctrl の平均発現（1 条件 1 行） | 0 | — | 4,744,523 B（≈4.7 MB） | figshare API; [repro] preprocessing cell 23–25 |
- 注: 細胞数 89,357 は原著の記述。GEARS 監査（02_GEARS.md）では Norman 91,205 cells と記載されており版の差異の可能性があるが、どちらが `norman2019`（6894431）に該当するかは未確認。

## 6. Preprocessing
- 遺伝子フィルタリング / 正規化 / HVG: GEARS の前処理済み anndata をそのまま使用（[Main] Methods "Perturb-seq (two-gene)"）。独自の正規化なし（[repro] preprocessing cell 15: `adata = pert_data.adata.copy()`）。
- 遺伝子数: 5,045（[Main] Methods）。
- 摂動特徴量: `go_essential_norman.csv` から各 target について importance 上位 21 本のエッジを取り、`essential_norman.pkl` の遺伝子に限定した重みベクトル（cell 18–20）。`keep_idx1`（全摂動で合計 > 1 の列）に絞ったものが `perturbation_neighbors1`（cell 21–23）。
- 学習入力: 単独摂動条件と ctrl の**全細胞平均**（`groupby("condition").mean()`, cell 22）。
- DE 遺伝子: `adata.uns["top_non_zero_de_20"]`（GEARS 前処理物に含まれる top-20 non-zero DE）を使用（[repro] `scripts/biolord/norman/base_experiment_norman.py` L189–192）。

## 7. Data split
- 方式: GEARS simulation split（`prepare_split(split="simulation", seed=1..5)`, split ファイル名 `norman2019_simulation_{seed}_0.75.pkl` → train_gene_set_size=0.75）（[repro] preprocessing cell 9, 16; [Main] Methods "Training parameters"）。
- train/val/test: GEARS の train / val / test を biolord 側で train / test / ood に改名（cell 16 `rename`）。test（ood）を GEARS の subgroup（combo_seen0/1/2, unseen_single）に分類（cell 16）。
- seed 1 の test 構成（GEARS ログ）: combo_seen0 9, combo_seen1 43, combo_seen2 19, unseen_single 36（cell 9 出力）。他 seed の件数は未確認。
- 単独摂動が train に含まれるか: GEARS simulation split の定義どおり、seen2 は両単独が train、seen1 は片方のみ、seen0 は両方とも train にない（02_GEARS.md §7）。biolord の加算では「train 単独（split=='train'）」のみ観測平均を使い、それ以外（GEARS val 単独を含む）はモデル予測で代替（L153–156, L213–223）。
- **train 内の 2 遺伝子組合せは biolord の学習に使われない**（`adata_single` は単独＋ctrl のみ; cell 22–23）。GEARS は train の組合せで学習しており、情報量が異なる。
- 原著本文 "we make the distinction in one of five splits between perturbations for which two, one or zero ... are unseen" の "one of five splits" の意味は不明瞭（コードは 5 split すべてで subgroup 評価; L149, L183）。
- 注意: GEARS は GO グラフに無い摂動（`RHOXF2BB+ctrl`, `LYL1+IER5L` 等 7 件, cell 9 出力）を予測不能として扱うが、biolord スクリプトは adata の subgroup 列から test 条件を取得しており（L186）、これらが biolord 側の評価から除外されているか、すなわち GEARS と test 集合が完全一致するかは**未確認**。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GEARS | `GEARS(...).model_initialize(hidden_size=64)`, epochs=15, batch_size=32, seed 1–5（GEARS_misc `paper/fig2_train.py` の設定に従うと記載） | [Main] Methods "Evaluation and benchmarks"; [repro] preprocessing cell 28–29 |
| No perturbation（正規化用のみ） | GEARS `no_perturb=True`, epochs=0（入力 control を出力）。比較手法としてではなく正規化分母 | [repro] preprocessing cell 8–13; 02_GEARS.md §8 |
- 加法モデル・CPA・GRN 等の他手法は比較に含まれない（Extended Data Fig. 2 凡例, 評価ノートブック cell 11–13）。

## 9. Hyperparameters of the proposed method
- 選択方法: Weights & Biases によるランダム sweep（[SI] Supplementary Table 12; [repro] `norman_config.py` で np.random.choice）。選択基準（どの split / どの指標で最良を選んだか）の記述は**未確認**（[SI] Note 4 は "We used the same set of parameters to evaluate over all splits" のみ）。sweep 中に wandb にログされるのは test(ood) 各 subgroup の正規化 MSE（L240–263）であり、**test 指標でハイパーパラメータを選んだ可能性**があるが、確認できない（未確認）。
- 最良設定（[SI] Table 11–12）: n_latent=32, n_latent_attribute_ordered=32, n_latent_attribute_categorical=16（[repro] のみ）, decoder width 32 / depth 2, attribute_nn width 64 / depth 2, reconstruction_penalty 1e4, latent_lr 1e-1, latent_wd 1e-5, decoder_lr 1e-2, decoder_wd 1e-2, attribute_nn_lr 1e-3, wd 4e-8, dropout 0.0, activation True/True, max_epochs 200, early_stopping_patience 200, batch_size 32, gene_likelihood "normal", cosine scheduler (final 1e-5), step_size_lr 45。
- 不整合: `latent_lr` が [SI] Table 12 と [repro] `utils/parameters_norman.py` では 0.1、[repro] `scripts/biolord/norman/norman_optimal_config.py` では 0.01。どちらで報告値が得られたかは未確認。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| Normalized MSE (top-20 DE) | 各 test 摂動で MSE(真の条件平均, 予測)（top-20 DE 上）→ subgroup 内で平均 → GEARS No-perturbation の同 subgroup 平均 MSE で割る（**比の平均ではなく平均の比**） | `top_non_zero_de_20`（GEARS 前処理） | split ごとに subgroup 値 → 5 split の箱ひげ（Ext. Data Fig. 2b）。本文数値は 5 split の平均と一致 | [Main] Methods "Evaluation and benchmarks"; [repro] `base_experiment_norman.py` L227–237; 評価ノートブック cell 9–15 |
- 本文数値と [repro] 評価ノートブック出力（5 split 平均）の対応: biolord seen0/1/2 = 0.5055 / 0.3466 / 0.2014、GEARS = 0.5278 / 0.3943 / 0.2777（cell 14–15）。本文 0.50/0.35/0.20 vs 0.53/0.39/0.28 と一致（biolord seen0 の 0.5055 → 本文 0.50 は丸め方の差。中央値は 0.445 で一致しないため本文は平均と判断）。
- biolord の split 別 nMSE（cell 14）: seen0 = 0.445, 0.769, 0.516, 0.391, 0.407; seen1 = 0.424, 0.291, 0.345, 0.299, 0.373; seen2 = 0.197, 0.127, 0.210, 0.302, 0.171。
- 注意: 評価に使う GEARS の CSV（評価ノートブック cell 9, 平均 seen2 0.2777）と、前処理ノートブック内で学習した GEARS の出力（cell 34, 平均 seen0/1/2 = 0.525 / 0.408 / 0.261）が一致しない。図・本文の GEARS 値は別の実行結果とみられる（どの実行かは未確認）。
- biolord 側 MSE は `compute_metrics_cpu` で計算されるが、この関数は [repro] `utils/utils_perturbations.py` に**定義が存在しない**（同ファイルには `compute_metrics` が 2 回定義されているのみ）。GEARS の MSE 定義（予測細胞平均 vs 真の平均）と厳密に同一かは未確認。
- Pearson 等の他指標は図・本文では報告されていない。

## 11. Replicates, seeds, statistical tests
- 5 split（GEARS simulation seed 1–5）× 各 1 回学習。モデル seed は 42 固定（`norman_optimal_config.py`）。
- 統計検定: なし（Extended Data Fig. 2 凡例・本文に記載なし）。

## 12. Ablations
- 内容: なし（Norman に関しては。sweep のみ）。
- 非加法効果を学習する構成要素を除いた比較の有無: 該当なし。biolord はそもそも非加法成分を持たない（2 遺伝子予測は単独予測の和; §13）。

## 13. Additive model comparison
- 原著に加法モデルとの明示的比較: **なし**（比較は GEARS のみ）。
- **ただし biolord の 2 遺伝子予測そのものが出力空間の加法モデル**である。原著とコードの対応:
  - 原著式: ∆(g1+g2) = ∆g1 + ∆g2（[SI] Note 4）。
  - コード（[repro] `scripts/biolord/norman/base_experiment_norman.py` L210–225）:
    ```python
    for p in pert.split("+"):
        if p in train_perts:          # train 単独 → 観測平均発現（全細胞平均）
            test_predsp = df_singleperts_expression.values[df_single_pert_val.isin([p]), :]
        else:                          # 非 train 単独 → biolord デコーダの予測発現
            ... test_preds, _ = model.module.get_expression(dataset_pred)
    test_preds_delta = test_preds_add[0] + test_preds_add[1] - ctrl
    ```
    すなわち ŷ_AB = ŷ_A + ŷ_B − ȳ_ctrl（ŷ_A は train 単独なら観測平均 ȳ_A、そうでなければ f_θ(ctrl の未知属性コード, GO 特徴_A)）。`ctrl` は全 ctrl 細胞平均（L66）。
  - **加法性は出力（発現）空間で成立し、潜在空間ではない**。潜在表現は属性埋め込みの連結（`torch.cat`, [pkg] `_module.py` L373–378）で、デコーダは非線形（decoder_depth=2, activation True）。2 遺伝子を同時に属性として与える仕組みは使われていない。
  - 帰結: **seen2（0 unseen of 2）では biolord 予測 = ȳ_A + ȳ_B − ȳ_ctrl ＝ RBA の Additive-Single と同一の式**（モデル出力を一切使わない）。差異は平均の取り方（biolord は条件の全細胞平均、ctrl は全 ctrl 細胞平均）のみ。seen1 は「観測単独 + biolord 予測単独」、seen0 は「biolord 予測単独 × 2」の加算。
- 結果（原著報告値、平均 nMSE, 低いほど良い）: seen2 では加法予測（= biolord）0.20 vs GEARS 0.28。seen1 0.35 vs 0.39、seen0 0.50 vs 0.53（[Main] Results）。つまり原著は（そう名乗ってはいないが）加法的予測が GEARS を上回ることを報告している。
- Scouter 監査（08_Scouter.md §8, §13）で指摘された「biolord の combo = 単独効果の和」は、Scouter 側の再実装ではなく**biolord 原著の方法そのもの**であることを本監査で確認した。

## 14. Basis of superiority claim
- GEARS に対し Norman の 3 subgroup すべてで平均正規化 MSE が低いこと（[Main] Results; Extended Data Fig. 2b）。統計検定・split 間ばらつきに基づく判断の記述はない。seen0 は split 間ばらつきが大きく（biolord 0.39–0.77, GEARS 0.33–0.74; 評価ノートブック cell 14–15）、差 0.02 程度。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（パッケージ＋再現リポジトリ） | github.com/nitzanlab/biolord; github.com/nitzanlab/biolord_reproducibility | 3.9 MB / 17 MB（clone） |
| Processed data | 公開（figshare project 160085） | figshare.com/articles/22344253, 22344427 | 2.19 GB + 4.7 MB |
| Pretrained weights | 非公開（Norman 用学習済みモデルは見当たらない。学習は小規模） | — | — |
| Split files | GEARS split pkl から作った `split{seed}`/`subgroup{seed}` 列が h5ad に格納（preprocessing cell 16, 24）。GEARS の split pkl 自体は Dataverse zip に含まれるかは未確認 | figshare; Dataverse 6894431 | — |
| Reported raw numbers | 一部あり: `data/perturbations/norman/no_perturb_subgroup_analysis.pkl`（正規化分母、repo 同梱）、評価ノートブック出力に biolord/GEARS の split 別値。`biolord_normalized_mse_de_seeds.csv` / `gears_normalized_mse_de_seeds.csv` 自体は repo に無い | [repro] | — |

## 16. Reproducibility assessment
- 再現の見込み: **中〜高**（biolord 予測の seen2 部分は観測平均の和なので決定的に再現可能。seen0/1 部分は小規模学習で再現可能だが、スクリプトに修正が必要）。
- 主な障害（[repro] コードの読解による; 実行はしていない）:
  1. `compute_metrics_cpu` が `utils_perturbations.py` に未定義（import エラーになるはず）。
  2. `--optimal_params` 時に `from norman_config_optimal import varying_arg` だが実ファイル名は `norman_optimal_config.py`（L54）。
  3. `norman_optimal_config.py` に `unknown_attribute_penalty` キーが無い（L114 で KeyError になるはず）。
  4. `DATA_DIR` は `pathlib.Path` だが `DATA_DIR + "..."` と文字列連結（L24–33）。
  5. `latent_lr` の不整合（§9）、GEARS 報告値の出所不一致（§10）、ハイパーパラメータ選択基準不明（§9）。
  6. wandb 必須（L59, entity="biolord"）。
- 必要計算資源: Norman の学習は単独 pseudo-bulk（約 106 行）× 5,045 遺伝子で極めて小規模。Scouter 論文の計測では biolord（Norman）GPU 3 分 / 356 MB（08_Scouter.md §16 の [SD] Fig1d 引用; 別論文での測定）。CPU でも可能と見込むが未確認。ストレージ: figshare h5ad 2.2 GB（全細胞版は metric 計算にのみ必要）+ GEARS Norman zip 0.37 GB。GEARS 比較を再学習する場合は GEARS の資源（02_GEARS.md）が別途必要。
- 環境: [repro] `requirements.txt` は機械全体の pip freeze 様（sage, mailman 等を含む）で、主要バージョンは biolord==0.0.1, torch==2.0.1, scvi-tools==0.20.0, pytorch-lightning==1.9.0, lightning==2.0.2, anndata==0.9.1, scanpy==1.9.3, numpy==1.22.4, pandas==1.5.3。Python / CUDA のバージョンは未記載（nvidia-*-cu11 パッケージから CUDA 11.7 系と推測されるが未確認）。GEARS（cell-gears）のバージョンは requirements に無く未確認。[RS] の software 欄は未確認（テキスト抽出不可）。

## 17. Additive baseline applicability
- Additive-Single:
  - seen2: 適用可能。ただし **biolord の予測と同一式**であり、追加しても数値は biolord とほぼ一致するはず（差は平均の取り方のみ）。RBA 上は「原著手法 = 加法モデル」の検証（数値の一致確認）として位置付けるのが妥当。
  - seen1: 片方の単独が train に無く、厳密な Additive-Single は適用不能（RBA ルールどおり「適用不能」と記録）。biolord はこの欠損を自モデルの単独予測で補っている。
  - seen0: 適用不能。
- Additive-Regression: train の単独＋2 遺伝子組合せで遺伝子主効果を推定する方式は、GEARS simulation split の train 組合せを使えるため seen2 で適用可能、seen1/seen0 では片方／両方の遺伝子が train に一度も現れない場合は主効果が推定不能（各 split で要確認）。なお biolord 自身は train 組合せを使わないため、Additive-Regression は biolord より多くの train 情報を用いる点に注意（GEARS とは同じ情報量）。
- 想定される適用不能条件: seen0 全件、seen1 のうち未観測遺伝子を含む側。GO グラフ非収載の摂動の扱い（§7）。

## 18. Unconfirmed items（未確認事項）
- `compute_metrics_cpu` の実装（repo に存在しない）と、GEARS の mse_de 定義との厳密な一致。
- biolord と GEARS の test 摂動集合が完全一致するか（GO 非収載 7 摂動の扱い）。
- 図・本文の GEARS 値（評価ノートブックの CSV）がどの GEARS 実行に由来するか（前処理ノートブック内の実行と値が異なる）。
- ハイパーパラメータ選択に用いた指標・データ（test 指標で選んだ可能性）。
- `latent_lr`（0.1 vs 0.01）のどちらで報告値が得られたか。
- 細胞数 89,357（原著）と 91,205（GEARS 監査）の差の原因。
- seed 2–5 の subgroup 件数。
- Reporting Summary の内容（画像 PDF のためテキスト抽出不可）。
- [repro] LICENSE の種類（未精査）。
- 本文 "one of five splits" の意味。

## 19. Notes / candidate related papers / future research candidates
- Scouter（08）は biolord を比較手法として使い、biolord を「完全加法」として GI 解析から除外している（08_Scouter.md §13）。Scouter の biolord 実行（scouter_misc `run_biolord_norman.py`）は本監査で読んだ [repro] `base_experiment_norman.py` の加算ロジックを踏襲していると見られる（08_Scouter.md §8 の記述と一致。逐行比較は未実施）。
- RBA 上の論点: biolord の原著主張は「加法予測（seen2）が GEARS より良い」ことを示すデータを含む。Ahlmann-Eltze et al. (2025) の主張と整合するかを、原著条件（GEARS simulation split, 正規化 MSE top-20 DE）で確認できる好例。
- 将来の研究候補（記録のみ）: biolord に 2 遺伝子を同時入力（属性の和／連結）する非加法版は原著に無い。RBA の範囲外。

## 20. Sources consulted
- Europe PMC full text XML: https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11554562/fullTextXML（Main, Methods, Extended Data 凡例, Data/Code availability）
- Supplementary Information: https://static-content.springer.com/esm/art%3A10.1038%2Fs41587-023-02079-x/MediaObjects/41587_2023_2079_MOESM1_ESM.pdf（Supplementary Note 3, Note 4 "Perturb-seq (two-gene)", Supplementary Tables 11–12）
- Reporting Summary: 同 MOESM2_ESM.pdf（テキスト抽出不可）
- GitHub: nitzanlab/biolord @ b768879（`src/biolord/_module.py`, `pyproject.toml`, LICENSE）
- GitHub: nitzanlab/biolord_reproducibility @ 16bfefc（README.md, requirements.txt, `scripts/biolord/norman/*`, `utils/utils_perturbations.py`, `utils/parameters_norman.py`, `notebooks/perturbations/norman/1_*.ipynb`, `2_*.ipynb`, `data/perturbations/norman/no_perturb_subgroup_analysis.pkl` の存在）
- figshare API: articles 22344253, 22344427（ファイルサイズ）
- 本リポジトリ内: docs/literature/02_GEARS.md, docs/literature/08_Scouter.md
