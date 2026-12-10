# C04 GenePert — Literature Audit (Phase 0 追補, 候補論文)

> Status: Phase 0 (desk research only; no code run, no data downloaded, no env installed)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
> 本ファイルは C03 スクリーニング（`docs/literature/candidates/C03_screening_others.md` §1, §2.1）の GenePert 項目を一次資料で検証し、全監査に拡張したものである。コホートへの追加はユーザーが判断する。
>
> 略記:
> - [Main] = bioRxiv preprint v1 全文 PDF（`https://www.biorxiv.org/content/10.1101/2024.10.27.620513v1.full.pdf`, 11 pages, PDF CreationDate 2024-10-27）。`pdftotext -layout` で抽出して読んだ。行番号は付けず、節・式・表で参照する。
> - [API] = bioRxiv API `https://api.biorxiv.org/details/biorxiv/10.1101/2024.10.27.620513` と `.../pubs/biorxiv/...`
> - [code] = github.com/zou-group/GenePert @ 31c0034 (2024-10-29 "update readme", 唯一の公開ブランチ HEAD)。`git clone --depth 1` で `/tmp/claude-1000/s/183012991968/scratchpad/C04/repo` に取得し、読んだだけで実行していない。ファイルは `GenePertExperiment.py`（582 行）, `utils.py`, `genepert-k562-demo.ipynb`（JSON をパースして保存済み出力を読んだ）, `README.md`, `figures/GenePert_fig1.png` のみ。
> - [issues] = GitHub API `repos/zou-group/GenePert/issues?state=all`（2026-12-10 取得）
> - [Zenodo] = GenePT 埋め込み Zenodo record 10.5281/zenodo.10833191（API メタデータと zip preview ページのみ参照。ダウンロードはしていない）

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | GenePert: Leveraging GenePT Embeddings for Gene Perturbation Prediction | [Main] p.1; [API] |
| Authors | Yiqun (T.) Chen, James Zou（Stanford University, Dept. of Biomedical Data Science。Zou は EE, CS 兼任）。責任著者 Yiqun T Chen | [Main] p.1; [API] `author_corresponding` |
| Year / Venue | bioRxiv preprint（"new results", category bioinformatics）, posted 2024-10-29。**査読付き出版版は見つからなかった**: bioRxiv pubs API は "no articles found for published version"、Crossref の title 検索と Europe PMC 検索（2026-12-10）でも preprint（PPR932187）のみがヒットした | [API]; Crossref `api.crossref.org/works?query.title=...`; Europe PMC REST search "GenePert" |
| DOI | 10.1101/2024.10.27.620513 | [API] |
| Preprint (if any) | 本体が preprint。バージョンは **v1 のみ**（API の collection は version "1" の 1 件だけ） | [API] |
| Official code | https://github.com/zou-group/GenePert | [Main] Abstract; [code] README |
| Code license / last commit | **LICENSE ファイルは無い**（GitHub API の `license` は null）。最終コミット 31c0034 2024-10-29（pushed_at 2024-10-29T21:53:23Z）。open issues 2 件（いずれも埋め込みファイルの提供依頼で、回答は無い） | GitHub API `repos/zou-group/GenePert`; [issues] |
| 論文ライセンス | CC-BY-NC-ND 4.0 | [Main] ヘッダ; [API] |

## 2. Method overview（提案手法の概要, 3–6行）
- 摂動遺伝子 p の特徴として GenePT 埋め込み g(p) を使う。g(p) は NCBI 遺伝子要約（あれば UniProt タンパク質要約も）の OpenAI テキスト埋め込みで、主解析では text-embedding-3-large, d=3,072（[Main] §2.1 式(1), Fig. 1b, §2.2）。
- 単独摂動は g(p)/‖g(p)‖₂、2 遺伝子摂動は (g(p1)+g(p2))/‖g(p1)+g(p2)‖₂ を特徴とする。これは置換不変性のための設計である（[Main] §2.1 式(1)(2)）。
- 摂動ごとの擬似バルク平均発現 X̄p（5,000 HVG）を目的変数にし、多出力 ridge 回帰 θ̂ = argmin ‖X − Gθ‖²_F + λ‖θ‖²_F で学習する（[Main] §2.1 式(3)）。コードは `sklearn.linear_model.Ridge(alpha=λ)` の既定値 `fit_intercept=True` を使うため、実装上は切片がある（[code] GenePertExperiment.py L290–293。式(3)には切片が無いが、本文 §3 は train mean を「切片のみ・λ=0 の特殊例」と説明しており、切片の存在を前提にしている）。
- テスト摂動は対応する正規化特徴に θ̂ を掛けて予測する（[Main] §2.1 末尾）。kNN 回帰と 2 層 MLP も試したが、ridge より劣ったと記載されている（[Main] §2.2 末尾）。
- 相互作用特徴（埋め込みの要素積）を連結するオプション `interaction` がコードにはある。既定は False で、公開コード内で True にしている呼び出しは無い（[code] GenePertExperiment.py L140, L180–188, L251–252）。論文では言及されていない。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの）
- Abstract: "Benchmarked on eight CRISPR perturbation screen datasets ... GenePert consistently outperforms all the state-of-the-art prediction models measured in both Pearson correlation and mean squared error metrics."
- Introduction（多重摂動）: "We also propose a simple method to integrate training and prediction for double gene perturbations by summing their corresponding GenePT embeddings, which leads to predictive performance that outperforms other methods."
- Introduction（加法モデルとの関係）: "the linear combination of single-gene perturbation effects to predict double-gene perturbation effects has been concurrently explored by Gaudelet et al. [2024] and Ahlmann-Eltze et al. [2024]. In contrast to their work, our approach does not rely on observing at least one perturbation in the data."
- Results（Table 3）: "We also evaluated the effectiveness of the simple additive assumption in (2) by assessing the predictive performance stratified by combinations of gene perturbations in Table 3. ... the GenePert approach often achieves the best results." 著者自身が式(2)を「単純な加法仮定」と呼んでいる点に注意。ただし加法なのは埋め込み空間であり、出力空間での意味は §17 で検討する。
- Table 3 caption: "GenePert provides best results for gene expression prediction in double gene perturbations ... GenePert (or combining GenePert and ESM2 embeddings) provides the best RMSE and correlation on both datasets."
- GEARS との比較: "GenePert also outperformed GEARS by a meaningful margin on datasets with a large number of perturbations: GEARS reported 15% held-out test set correlations of 0.52, 0.28, and 0.45 on the Replogle RPE1, Replogle K562, and Norman datasets"（[Main] §3）。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Table 3**（主対象） | 5-fold CV（摂動条件単位）の test 予測のうち、**2 重摂動サブセット**だけを集計したもの | Norman 2019（GEARS 処理版）, Wessels（Cas13d, 著者による独自前処理） | RMSE (×10⁻²), Correlation（ctrl 平均を差し引いた Pearson, 5,000 遺伝子） | 埋め込み違いの ridge（GPT-3.5 ada, ESM2, Geneformer, scGPT, GenePT+ESM2 連結）、Mean expression of training data。**GEARS と加法モデルは含まれない** |
| Table 1 | 全摂動条件（単独と 2 重の混在）の 5-fold CV | 8 データセット（Norman, Wessels を含む） | 同上 | 同上（連結は Table 2） |
| Table 2 | 埋め込みの ablation（名前のみ、GenePT+ESM2 連結） | 8 データセット | 同上 | GenePert (GPT-4) |
| Fig. 2c | 学習摂動の割合と test 性能（sample efficiency）。単独と 2 重の混在で、2 重は分けていない | Norman | RMSE, Correlation | ridge ×3 (λ), kNN ×3 |
| §3 本文 | GEARS の「報告値」（correlation 0.45, Norman）を引用して比較。同一 split での実行ではなく、2 重摂動サブセットの値でもない | Norman ほか | correlation | GEARS（引用値のみ） |

Table 3 の報告値（[Main] p.8）:

| Dataset | GenePert (GPT-4) | GPT-3.5 | ESM2 | Geneformer | scGPT | Train mean | GenePT+ESM2 |
|---|---|---|---|---|---|---|---|
| Norman RMSE(×10⁻²) / r | 3.50±0.14 / 0.85±0.02 | 4.22±0.16 / 0.80±0.02 | 3.83±0.15 / 0.77±0.03 | 4.63±0.20 / 0.71±0.02 | **3.46±0.15** / 0.79±0.03 | 6.16±0.23 / 0.53±0.02 | 3.55±0.14 / 0.85±0.02 |
| Wessels RMSE / r | 3.53±0.10 / 0.78±0.01 | 3.53±0.11 / **0.80±0.02** | 3.63±0.12 / 0.78±0.02 | 3.72±0.15 / 0.77±0.02 | 3.65±0.12 / 0.78±0.02 | 4.76±0.07 / 0.65±0.01 | 3.54±0.10 / **0.80±0.01** |

- 注 1: Norman の RMSE 列では scGPT 埋め込み（3.46）が数値上の最小値であり、キャプションの "GenePert ... provides the best RMSE ... on both datasets" と一致しない。Wessels の correlation でも GPT-4 版（0.78）は GPT-3.5 版と連結版（0.80）より低い（いずれも原著の数値をそのまま読んだもの）。
- 注 2: Table 3 の 2 重摂動条件数（n）は本文に記載が無い → 未確認。
- 多重遺伝子摂動は**定量評価されている（yes）**。ただし seen 0/1/2 の層別は無い。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019 | GEARS 処理版（"five were processed and obtained from Roohani et al. [2024]"）。GEARS 監査では Harvard Dataverse doi:10.7910/DVN/Q2ZV3E の `norman.zip`（168.8 MB）と `norman2019_gears.zip`（367.3 MB）の 2 版が確認されているが、GenePert がどちらを使ったかは未確認 | CRISPRa（原著は Table 1/3 で "CRISPR-i" と表記しており、誤記とみられる。Norman 2019 は CRISPRa） | K562 | 未確認（GenePert 側に記載なし） | 未確認（GEARS 版では 131。GenePert の Table 3 の n は記載なし） | 未確認 | 168.8 MB または 367.3 MB | [Main] §2.2; `docs/literature/02_GEARS.md` §5, §15 |
| Wessels et al. | 引用は Wessels et al. 2020 Nat Biotechnol 38:722–727 "Massively parallel Cas13 screens reveal principles for guide RNA design"、本文では "the HEK293 cell line [Wessels et al., 2020]"。**取得元の accession / URL は論文にもコードにも無い**。単一細胞の組合せ Cas13 データは Wessels et al. 2023 Nat Methods（CaRPool-seq, doi:10.1038/s41592-022-01705-x, THP-1 で組合せ摂動）にもあり、実際に使ったデータとの対応は未確認 | CRISPR-Cas13d（RNA ノックダウン） | 本文表記は HEK293（実データとの対応は未確認） | 未確認 | 未確認（2 重以外に 3 重以上が含まれるかも未確認） | 未確認 | 未確認 | [Main] §2.2, References; WebSearch（CaRPool-seq 論文の存在のみ確認） |
| （参考）他 6 データセット | Adamson, Dixit, Replogle K562/RPE1（GEARS 処理版）, Tian（neurons, CRISPRa）, Xu（THP-1, dCas9） | — | — | — | 0（本文に 2 重評価なし） | — | — | [Main] §2.2, Table 1 |
| GenePT 埋め込み | Zenodo 10.5281/zenodo.10833191 `GenePT_emebdding_v2.zip`（574.4 MB）。中身は `GenePT_gene_embedding_ada_text.pickle`（460.8 MB）, `GenePT_gene_protein_embedding_model_3_text.pickle`（909.2 MB）, NCBI/UniProt 要約 JSON（19.2 MB / 11.0 MB）。デモが参照するファイル名（`GPT_model_3_gene_and_protein.pickle`, `GPT_3_5_gene_embeddings_augment.pickle`）とは一致せず、同一物かは未確認 | — | — | — | — | — | 0.57 GB（zip）/ 展開後 約 1.4 GB | [Zenodo] API と preview; [code] demo cell 1; GenePT README |
| 比較用埋め込み（ESM2, Geneformer, scGPT, GenePT+ESM2, 名前のみ） | **公開されていない**（デモはローカルパス `/Users/yiquntchen/...` を参照。issue #1, #2 の提供依頼に回答なし） | — | — | — | — | — | 未確認 | [code] demo cell 1; [issues] |

## 6. Preprocessing
- 遺伝子フィルタリング: GEARS 処理版の 5 データセット（Norman を含む）は GEARS の前処理をそのまま使う（[Main] §2.2）。GEARS 版 Norman は 5,045 遺伝子（`02_GEARS.md` §6）。本文の "q = 5,000" との差の扱いは GenePert 側では記載が無い → 未確認。
- 正規化・変換: 独自に前処理した 3 データセット（Tian, Wessels, Xu）は、細胞ごとに total 10,000 に正規化 → log1p（[Main] §2.2）。
- HVG数 / 遺伝子数: 上位 5,000 HVG（[Main] §2.2）。HVG の flavor、batch の扱い、全データ（test 条件を含む）で HVG を選んだかどうかは未確認。前処理スクリプトはリポジトリに無い。
- 目的変数: 摂動条件ごとの細胞平均（擬似バルク）X̄p。`populate_dicts` が `np.mean(adata[cond].X, axis=0)` を計算する（[code] GenePertExperiment.py L85–90）。差分ではなく**絶対発現量の平均**を回帰し、評価時に ctrl 平均を差し引く（L117–124）。
- 条件名の扱い（重要）:
  - `clean_condition` が `+ctrl` と `ctrl+` を削除するので、GEARS 版の `A+ctrl` と `ctrl+A` は同じキー `A` になる（L82–83, L89–90）。**同じ fold 内に両方あると、後から処理した条件の平均が辞書を上書きし、もう一方は学習・評価から落ちる**（L90 は代入であり、細胞をプールしていない）。別 fold に分かれた場合は、同一特徴の条件が train と test の両方に現れる。これは単独摂動に関係する事項で、2 重摂動の評価（Table 3）への直接の影響は無い。
  - 多重摂動は `'+'` で分割し、全遺伝子に埋め込みがあれば和を L2 正規化する（L158, L170–191）。3 遺伝子以上も同じ処理になる。
  - 埋め込みの無い遺伝子（単独）または 1 遺伝子でも欠ける組合せには、**seed 固定のないランダム単位ベクトル**を特徴として与える（L165–169, L195–200。`np.random.randn` で、seed 設定はコード中に無い）。
  - 対照 `ctrl` も 1 つの条件として KFold の対象になる（L501）。`ctrl` に埋め込みがあるかは未確認で、無ければランダムベクトルになる。

## 7. Data split
- 方式: **摂動条件（`adata.obs['condition']` の一意値）に対する 5-fold KFold**。`KFold(n_splits=k, shuffle=True, random_state=2024)`（[code] GenePertExperiment.py L500–510）。k=5 は `utils.run_experiments_with_embeddings` の既定値（utils.py L171）とデモ（`k=5`）による。`run_kfold_experiments` 自体の既定値は k=10（L479）。論文は "five-fold cross-validation on the perturbation space ... trained on 80% of the perturbations and evaluated on the remaining 20%"（[Main] §2.2）。
- train/val/test の構成: train / test の 2 分割だけで、**validation split は無い**（MLP 用の `train_test_split(…, random_state=42)` はあるが、ridge/kNN では使われない。L260）。5 fold の test 予測を合わせて報告する。
- 層別: 単独と 2 重を区別せずに分割する。seen 0/1/2（test 組合せの構成遺伝子が学習に出るか）での層別も、層別抽出も無い。fold 割り当てを保存するコードはコメントアウトされている（L525–533）。
- **単独摂動が train に含まれるか（Additive-Single 適用可能性）**: 保証されない。test 2 重 A+B の構成単独 A, B（およびその `ctrl+A` 表記）が train fold に入るかは KFold の偶然で決まり、同じ test fold に入る場合もある。件数は未確認（データと fold を再生成すれば決定的に算出できる見込み。§16）。GenePert 自体は構成単独が観測されていなくても埋め込みから予測できる（[Main] §1 "does not rely on observing at least one perturbation"）。
- **対照 `ctrl` の扱い**: `ctrl` 条件も 5 fold のうち 1 つの test fold に入る。その fold では ctrl 細胞が学習に含まれない。一方、評価の中心化に使う ctrl 平均は fold に関係なく**全 ctrl 細胞**から計算されている（`get_mean_control`, L105, L110–115）。
- seed / 反復: `random_state=2024` で 1 回だけ（反復 seed なし）。fold は `adata.obs['condition'].unique()` の出現順に依存する（L501）。
- 逆順の重複（`A+B` と `B+A`）が GEARS 版 Norman にあるかは未確認。ある場合、同一特徴の 2 条件が train と test に分かれる可能性がある。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| GenePert (GPT-3.5, `text-embedding-ada-002`, d=1,536) | 同じ ridge パイプライン。λ 候補は同じ | [Main] §2.2 |
| Geneformer 埋め込み（Geneformer-6L-30M-i2048, d=256） | 同上 | [Main] §2.2 |
| scGPT 埋め込み（scGPT human, d=512） | 同上 | [Main] §2.2 |
| ESM2 埋め込み（esm2_t48_15B_UR50D の遺伝子内全タンパク質平均, d=5,120） | 同上 | [Main] §2.2 |
| GenePT+ESM2 連結 / GPT-4 の名前のみ埋め込み | 同上（Table 2, Table 3） | [Main] Table 2, 3 |
| Mean expression of training data | train 条件平均の平均（`TrainConditionModel('mean')`）。median 版もあり、良い方を test 指標で選ぶ（§9） | [Main] §2.2; [code] L54–80, L272–280 |
| PCA 線形モデル（Ahlmann-Eltze et al. 2024 の実装） | Adamson, Replogle RPE1/K562 だけ。数値表は無く、本文に "similar to the mean expression baseline" とあるのみ。**Norman/Wessels には適用されていない** | [Main] §3 |
| GEARS | **再実行していない**。"GEARS reported 15% held-out test set correlations of 0.52, 0.28, and 0.45"（RPE1, K562, Norman）を引用しただけで、引用元の図表は本文に示されていない → 未確認。GEARS の split（simulation split）と指標の定義が GenePert と異なるかどうかも本文では議論されていない。2 重摂動（Table 3）には GEARS の値が無い | [Main] §3 |
| kNN, MLP（fθ の代替） | kNN k=1,5,10（論文）。デモは k=3,10,20（[code] demo cell 1）。MLP は hidden 256/512（論文）、コード既定 128、`use_mlp=False` が既定 | [Main] §2.2; [code] L39–52, L207–209 |

## 9. Hyperparameters of the proposed method（設定・選択方法）
- λ（`alpha`）∈ {0.1, 1, 10}（[Main] §2.2; [code] L230–231; demo cell 1）。
- **選択方法: test fold 上の指標で選んでいる**。本文は "We report the best cross-validated metrics across tuning parameters λ = 0.1, 1, 10"（[Main] §2.2）。コードでは:
  1. 各 fold でハイパーパラメータごとに test 指標を計算する（L290–299）。fold 平均を取る（L565–579）。
  2. `get_best_overall_mse_corr` が、fold 平均 test RMSE が最小のものと、fold 平均 test correlation が最大のものを、**ridge・kNN・MLP・train_condition（mean/median）を全部まとめた中から**、それぞれ**別々に**選ぶ（utils.py L8–52, L213）。
  3. したがって Table 1 では、RMSE と correlation が異なる λ（あるいは異なるモデル族）から来ている可能性がある。どの λ／モデルが選ばれたかは論文に記載が無い → 未確認。
  - 内側の CV や validation fold は無い。**λ は外側の test fold の成績で選ばれている**（入れ子 CV ではない）。比較対象の埋め込み行と train mean 行（mean/median の選択）にも同じ手続きが適用されている。
- **Table 3（2 重サブセット）の集計**: `get_subset_by_perturbation_type(…, 'double')`（utils.py L55–108）は、全摂動で選んだ **best-correlation モデル**の per-perturbation 結果（`ranked_genes` = (name, corr, rmse)。L221, L111–140）から、名前に `'+'` を含む条件を抜き出して平均する。RMSE も同じ best-correlation モデルの値を使う（L92, コメント "Mean of std_corr for MSE"）。± は **std/√n（摂動間の標準誤差）**（L93, L95）。Table 1 の ± は **fold 平均値の fold 間 std**（L574–578）。両表で ± の意味が違うが、本文に説明は無い。Table 3 が実際にこの関数で作られたかは、論文用スクリプトが無いため未確認（関数の存在と名前からの推定）。
- `'+'` を含む条件はすべて "double" に入るので、3 重以上があれば混ざる（Wessels で該当するかは未確認）。
- 埋め込み: 主解析は text-embedding-3-large（d=3,072）（[Main] §2.2）。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| RMSE (×10⁻²) | 論文の式(4)は RMSE = (1/P) Σ_p ‖X̂p − X̄p‖²₂ で、平方根も 1/q も無い。**コードは摂動ごとに `sqrt(mean_squared_error(y_true − ctrl, y_pred − ctrl))`（遺伝子平均二乗誤差の平方根）を計算し、摂動間で平均する**（L117–138, L131, L299）。式とコードが一致しない。表示は ×100（utils.py L261, L274） | 全出力遺伝子（5,000 HVG。GEARS 版は 5,045 の可能性があり未確認） | 摂動ごと → fold 内平均 → fold 平均（Table 1）／2 重条件の平均（Table 3） | [Main] §2.2 式(4); [code] |
| Correlation | PCC(X̂p − X̄c, X̄p − X̄c)、全遺伝子（Pearson delta） | 同上 | 同上 | [Main] 式(4); [code] L133 |
| X̄c（中心化用 ctrl 平均） | **データセット全体の ctrl 細胞平均**（fold に依存しない）。`evaluate_performance_rowwise` の引数 `mean_expression` は無視され、常に `self.mean_expression` が使われる（L121–124） | — | — | [code] L105, L110–124 |
| MAE | 計算はされるが報告されていない | — | — | [code] L132 |
| 摂動単位の補足 | `ctrl` 条件が test fold にあると、ctrl 自身が評価行に入る。その真の差分はほぼ 0 なので PCC は不定か数値誤差になりうる。Table 1 への影響は未確認。Table 3 は `'+'` を含む行に限られるため対象外 | — | — | [code] L501, L117–138 |

## 11. Replicates, seeds, statistical tests
- 5-fold CV を 1 回（`random_state=2024`）。反復 seed は無い（[code] L504）。
- ±: Table 1/2 は fold 間 std（推定、[code] L574–578）、Table 3 は摂動間の SE（推定、utils.py L93–95）。本文では未定義（Table 1 caption は "aggregated test-fold" とだけ書いている）。
- 有意性検定: 手法比較には無い。Fig. 3a（Replogle K562）の距離と相関の関係に "Pearson r = 0.41, p < 0.001" とあるだけ（[Main] Fig. 3 caption）。
- 非決定性: 埋め込みの無い遺伝子に与えるランダムベクトルに seed が無い（L167, L198）。

## 12. Ablations
- 内容: 埋め込みの種類（GPT-4 / GPT-3.5 / ESM2 / Geneformer / scGPT、Table 1, 3）、名前のみ埋め込みと GenePT+ESM2 連結（Table 2, 3）、fθ の種類（ridge と kNN, Fig. 2。MLP は本文で言及のみ）、学習摂動の割合（Fig. 2）。
- 非加法効果を学習する構成要素を除いた比較の有無: **無い**。GenePert 自体に組合せ特有の項（相互作用）が無いからである（§17）。コードには要素積の相互作用特徴のオプション（`interaction=True`）があるが、論文では評価されていない（[code] L180–188）。

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和 / no-perturbation / mean baseline 等）との比較はあるか:
  - **観測単独効果の和（Additive-Single 相当）や Additive-Regression 相当との比較は無い**。Introduction で Gaudelet et al. 2024 と Ahlmann-Eltze et al. 2024 の「単独効果の線形結合」に触れ、"our approach does not rely on observing at least one perturbation" と差別化しているだけで、数値比較は無い（[Main] §1）。
  - mean baseline（train mean）とは比較している（Table 1, 3）。no-perturbation（ctrl 予測）は無い。
  - PCA 線形モデル（Ahlmann-Eltze 実装）は Adamson, Replogle だけで、2 重を含むデータでは比較していない（[Main] §3）。
- ある場合の結果: Table 3 の train mean は Norman RMSE 6.16 / r 0.53、Wessels 4.76 / 0.65 で、GenePert (GPT-4) はどちらでも上回る（[Main] Table 3）。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- 2 重摂動: Table 3 で、他埋め込みの ridge と train mean に対して点推定が良い（あるいは同等）ことを根拠にしている。Norman の RMSE では scGPT 埋め込みが数値上最小で、キャプションと一致しない（§4 注 1）。検定や区間に基づく判断は無い。
- 全体: Table 1 の "best performance on six out of eight benchmark datasets"（[Main] §3）。表は "rounded point estimates" に基づいて太字にしている（Table 1 caption）。
- GEARS に対する優位性: 引用した GEARS の correlation（Norman 0.45）と、自身の Table 1（Norman 0.79, 全摂動）の比較だけである。split、データ版、指標の実装、評価条件（2 重サブセットかどうか）が一致する保証は無い。
- 比較対象に加法モデルが無いため、Norman/Wessels の 2 重摂動で GenePert が「観測単独効果の和」より優れているかは原著からは判断できない。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（**ライセンスなし**）。汎用クラスとデモ（Replogle K562 のみ）。**Norman/Wessels と Table 3 を作るスクリプトは無い** | https://github.com/zou-group/GenePert | clone 約 3 MB（demo ipynb 2.9 MB） |
| Processed data | Norman は GEARS Dataverse（どの版を使ったかは未確認）。Wessels の処理済みデータと前処理スクリプトは**非公開** | doi:10.7910/DVN/Q2ZV3E | Norman 168.8 MB または 367.3 MB / Wessels 未確認 |
| Pretrained weights | 該当なし（ridge は毎回学習し、学習コストは小さい）。入力の GenePT 埋め込みは Zenodo で公開。他の比較用埋め込みは非公開 | 10.5281/zenodo.10833191 | 574 MB zip（展開後 約 1.4 GB） |
| Split files | 非公開（保存コードはコメントアウト, L525–533）。`KFold(5, shuffle=True, random_state=2024)` と条件の出現順から再生成できる見込み（未検証） | — | — |
| Reported raw numbers (source data) | Table の数値のみ。per-perturbation の結果は非公開 | — | — |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中**（Norman Table 3）/ **低〜中**（Wessels Table 3）。
- 主な障害:
  1. Norman/Wessels 用の実行スクリプトと Table 3 の集計コードが無い。`utils.get_subset_by_perturbation_type` が該当関数とみられるが未確認。
  2. Norman の GEARS データ版（norman.zip / norman2019_gears.zip）が不明。fold は条件の出現順に依存するので、版が違えば fold も変わる。
  3. Wessels は、データの出典（2020 Nat Biotechnol と 2023 Nat Methods CaRPool-seq のどちらか）、セルライン、前処理の詳細、3 重以上の有無がいずれも不明。
  4. λ とモデル族が test fold 上で選ばれ、RMSE と correlation で別々に選ばれ、Table 3 では corr 選択モデルの RMSE が使われる。この手続きをそのまま再現しないと数値は一致しない見込み。
  5. 埋め込みの無い遺伝子にはランダムベクトルが与えられ（seed なし）、`ctrl` 条件の扱いも不明確（§6, §7）。
  6. GenePT 埋め込みのファイル名が Zenodo とデモで一致しない。GPT-4 "gene_and_protein" 版が Zenodo の `..._model_3_text.pickle` と同一かは未確認。
  7. 比較用埋め込み（ESM2 15B, Geneformer, scGPT）は非公開。再生成する場合、ESM2 15B は重い（RBA の主比較には不要）。
  8. 式(4)とコードの RMSE 定義が一致しない（§10）。
  9. `populate_X_y` は、単独の埋め込みが欠けると `gene_name_X_map` に名前を追加しない（L165–169）。このため、その fold の per-perturbation 結果で条件名と行がずれる可能性がある（L283, L302 の enumerate）。Table 3 は名前（`'+'`）で抜き出すので影響しうるが、実際に起きるかは未確認（`ctrl` などに埋め込みがあるか次第）。
- 必要計算資源の見積り: **GPU 不要**（sklearn Ridge/kNN のみ。MLP も既定で無効）。根拠: [code] の import と処理内容。ridge は P≈280 条件 × d=3,072 × q≈5,000 の多出力で、1 fold あたり CPU で数秒〜数十秒程度と見込まれる（未計測）。RAM はデータを丸ごと読み込むため、データサイズの数倍（Norman で数 GB 以内と見込むが未確認）。ストレージは Norman 0.17–0.37 GB + 埋め込み 約 1.4 GB（展開後）。
- 環境: requirements ファイルや環境指定は**無い**。import は torch, numpy, scikit-learn, scipy, scanpy, tqdm, matplotlib, seaborn, umap（デモ）（[code] GenePertExperiment.py L1–16, utils.py L1–6, demo cell 0）。バージョンはすべて未確認。

## 17. Additive baseline applicability（Phase 0時点の見込み）
- **前提: 学習情報範囲**。原著には validation が無いので、主解析の学習情報範囲は「各 fold の train 条件」だけになる（experiment_plan §5.0）。感度解析（train+val）は定義できない。
- **Additive-Single**: 各 fold の test 2 重 A+B について、A と B の単独条件（`A+ctrl` または `ctrl+A` のどちらか。plan §5.0 に従って両表記を同一遺伝子の単独として扱う）がともに同じ fold の train 側にあり、かつ **`ctrl` 条件が train 側にある**場合に限り適用できる。
  - `ctrl` が test に入る 1 fold では、ȳ_ctrl を学習情報範囲から得られない。原著の評価は全 ctrl 細胞から作った X̄c を中心化に使っているが、これは評価処理であり、予測に使えば test 情報の利用になる。この fold の扱い（適用不能とするか、評価用 X̄c を予測にも使うことを例外として認めるか）は**ユーザーの判断が必要**。
  - 適用可能な条件数は fold ごとに数えて報告する。KFold は層別していないので、構成単独が test 側や同じ fold にある組合せは一定数あると見込まれる（件数は未確認）。
  - 3 重以上（Wessels で存在する場合）は、全構成単独が train にあれば同じ式で適用できる。
- **Additive-Regression**: 各 fold の train 条件（ctrl・単独・2 重）で ȳ_p = μ + Σβ_g を当てはめる。test の A+B は、x_{A+B} が train デザインの行空間に入る場合に推定可能である。単独が無くても、train の 2 重を経由して推定できる場合がある。`ctrl` が test の fold では μ と β の分離に ctrl 行が使えないが、単独と 2 重の組み合わせから推定可能な場合もある。fold ごとのランク計算で判定する。λ は fold の train 内での K=5 CV で選ぶ（plan §5.2）。原著 GenePert が test fold で λ を選んでいることとは非対称になる点を記録しておく（原著手法の再集計は原著の手続きどおりに行い、主解析として区別する）。
- 想定される適用不能条件: 構成単独が train に無い test 2 重、`ctrl` が test に入る fold（Additive-Single, 判断待ち）、埋め込みの欠損でランダム特徴を与えられた条件（GenePert 側の問題であり、加法モデルの適用可否とは別。記録だけする）。
- 表現空間: GEARS 版 Norman の log1p 正規化値（5,045 遺伝子の可能性あり。§6）で、摂動平均を出力する。評価は原著の `evaluate_performance_rowwise` と同じ（全 ctrl 平均で中心化した RMSE と PCC）。
- **GenePert 自身の 2 重予測は加法的か（数学的整理）**:
  - 定義（[Main] §2.1 式(2)(3)、[code] L170–191, L290–293）: 特徴 x̃_{AB} = (g_A + g_B)/‖g_A + g_B‖₂、予測 ŷ(AB) = b + θ̂ᵀ x̃_{AB}（b は sklearn Ridge の切片。式(3)には書かれていないがコードには存在する）。単独の予測は ŷ(A) = b + θ̂ᵀ g_A/‖g_A‖。
  - 線形性から、
    ŷ(AB) − b = w_A·(ŷ(A) − b) + w_B·(ŷ(B) − b)、ただし w_A = ‖g_A‖/‖g_A+g_B‖、w_B = ‖g_B‖/‖g_A+g_B‖。
  - g_A と g_B が単位ノルムなら（OpenAI 埋め込みは一般に長さ 1 に正規化されるが、GenePT pickle の各ベクトルが単位ノルムかは**未確認**）、w_A = w_B = c_AB = 1/√(2 + 2cos∠(g_A, g_B))。cos∈(−1, 1] に対して c_AB ∈ [1/2, ∞)、cos=0 なら 1/√2、cos→1 なら 1/2。
  - したがって出力空間では、2 重予測は「**切片 b を基準とした、モデル自身の単独予測（観測値ではない）の、組合せ依存の共通スカラー c_AB による重み付き和**」である。ctrl 基準で書き直すと、ŷ(AB) − X̄c = c_AB[(ŷ(A) − X̄c) + (ŷ(B) − X̄c)] + (1 − 2c_AB)(b − X̄c)。
  - 結論: **c_AB = 1 でない限り、単独予測効果の和（純加法）にはならない**。ctrl 基準で純加法になるのは c_AB = 1（単位ノルムなら cos = −1/2）かつ b = X̄c という特殊な場合だけである。遺伝子テキスト埋め込みどうしの cos が正で大きい場合（値は未確認）、c_AB ≈ 0.5 に近づき、出力は「単独予測効果の平均」に近い**劣加法的**な形になる。ただし、どちらにせよ**組合せに固有の相互作用項は無い**。遺伝子ごとに異なる非加法性（ある遺伝子だけで相乗的になるなど）は表現できず、出力の全遺伝子に共通のスカラー c_AB と切片の効果しか持たない。ridge は train 中の 2 重行も使って θ̂ と b を当てはめるので、c_AB 型の縮小を平均的に補正する方向に θ̂ が学習される可能性はある（未検証）。
  - Additive-Single との違いは 3 つある。(i) 単独効果に観測平均ではなくモデル予測（ridge の縮小つき）を使う。(ii) 係数が 1 ではなく c_AB になる。(iii) 基準点が ctrl ではなく切片 b になる。この整理は、scLAMBDA が GenePert の 2 重予測を「単独効果の重み付き和に退化する」と指摘していること（C03 §1 scLAMBDA 行、scLAMBDA 本文 l.269–285 の要約）と整合する。
  - 注意: 上記は `fθ = ridge` の場合である。§9 の選択手続きで kNN や train mean が「最良」として選ばれた行は線形ではない。Norman/Wessels の Table 3 で実際にどのモデル・λ が選ばれたかは未確認。

## 18. Unconfirmed items（未確認事項）
1. Norman の GEARS データ版（norman.zip / norman2019_gears.zip）と、出力遺伝子数（5,000 か 5,045 か）。理由: 論文に記載が無く、スクリプトも非公開。
2. Wessels データの出典（2020 Nat Biotechnol / 2023 Nat Methods CaRPool-seq / その他）、セルライン、accession、前処理、3 重以上の有無。理由: 論文に accession が無く、本文の記述（HEK293, 2020 年論文）と単一細胞組合せデータの既知の出典が一致しない。
3. Table 3 の 2 重条件数（Norman, Wessels）。理由: 本文に記載が無い。
4. Table 1/3 で選ばれた λ とモデル族（ridge か kNN か）。理由: 論文に記載が無く、選択は test fold 上で行われる（§9）。
5. Table 3 が `utils.get_subset_by_perturbation_type` で作られたか、± の定義。理由: 論文用スクリプトが無い。
6. GEARS 引用値（0.52/0.28/0.45, "15% held-out"）の出典となる図表。理由: 本文に明示が無い。
7. `ctrl` 条件と、埋め込みの欠けた遺伝子の扱い（ランダムベクトルの件数、名前と行のずれが起きるか）。理由: 埋め込み辞書とデータの照合が必要（ダウンロードしていない）。
8. GenePT pickle 内ベクトルが単位ノルムか（§17 の c_AB の形に関わる）。またデモのファイル名と Zenodo のファイルの対応。理由: ファイルを取得していない。
9. 各 fold で、test 2 重の構成単独と `ctrl` が train にある件数（Additive の適用率）。理由: データと fold の再生成が必要。
10. `A+B` / `B+A` の逆順重複や、`A+ctrl` / `ctrl+A` の重複が fold をまたぐ件数。理由: 同上。
11. 依存ライブラリのバージョン。理由: requirements が無い。
12. 査読付き出版版の有無。2026-12-10 時点では bioRxiv / Crossref / Europe PMC で見つからなかったが、学会 workshop 版などの網羅的な確認はしていない。

## 19. Notes / candidate related papers / future research candidates
- 評価手続き上の論点（中立的な記録）: (a) λ・モデル族・baseline の mean/median の選択が test fold 上で行われ、RMSE と correlation で別々に選ばれている。(b) GEARS は再実行されておらず、引用値と比べている。(c) seen 0/1/2 の層別が無い。(d) 単独摂動の重複表記の扱いにより、単独条件で同一特徴の条件が train と test に分かれうる。これらは RBA の主解析では**原著の手続きどおりに再現**し、修正した手続き（入れ子 CV など）は追加解析として分ける。
- GenePert の 2 重予測は構造上「予測単独効果の共通スカラー倍の和」である（§17）。そのため RBA での問いは「観測単独効果の和（係数 1、ctrl 基準）が、埋め込みに基づく縮小つき・係数 c_AB の和を上回るか」という性格になる。biolord（C02, 予測単独効果の和）と並べて整理すると有益と考えられる。
- 後続研究の利用: scLAMBDA（C01）は GenePert を比較手法として GEARS 型の split で評価している（Norman 全体 PCC 0.635。C03 §1）。これは後続研究による評価であり、GenePert 原著の条件とは異なる。
- 関連候補: GenePT（Chen & Zou, bioRxiv 2023; Zenodo 10833191）、"GenePT Revisited: Do Better Text Embeddings Make Better Gene Embeddings?"（bioRxiv 10.64898/2026.04.16.718976, 2026-04。ICLR 2026 関連。未精査）、Märtens et al. 2024（ICLR MLGenX workshop, LLM 埋め込み）、Gaudelet et al. 2024（SALT & PEPER, 単独効果の線形結合）。
- 将来の研究候補: GenePert の `interaction=True`（要素積特徴）を有効にしたときの 2 重予測の変化（原著は未評価）。

## 20. Sources consulted
- bioRxiv full PDF v1: `https://www.biorxiv.org/content/10.1101/2024.10.27.620513v1.full.pdf`（`pdftotext -layout` で全 11 ページを読んだ）。JATS XML は Cloudflare に阻まれ取得できなかった。
- bioRxiv API: `https://api.biorxiv.org/details/biorxiv/10.1101/2024.10.27.620513`, `https://api.biorxiv.org/pubs/biorxiv/10.1101/2024.10.27.620513`
- Crossref works query（title "GenePert GenePT gene perturbation"）, Europe PMC REST search "GenePert"（2026-12-10）
- WebSearch: "GenePert GenePT embeddings gene perturbation prediction Chen Zou published"; "Wessels CaRPool-seq Cas13 RNA Perturb-seq ..."（Wessels et al. Nat Methods 2023, doi:10.1038/s41592-022-01705-x の存在確認のみ）
- GitHub zou-group/GenePert @ 31c0034: README.md, GenePertExperiment.py, utils.py, genepert-k562-demo.ipynb（保存済み出力）; GitHub API（repo metadata, issues #1, #2）
- GitHub yiqunchen/GenePT README（Zenodo の案内）; Zenodo record 10833191 API と zip preview（ファイル名とサイズ）
- リポジトリ内: `docs/literature/candidates/C03_screening_others.md`（GenePert / scLAMBDA 行）, `docs/literature/candidates/C01_scLAMBDA.md`, `docs/literature/02_GEARS.md`（Norman データ版とサイズ）, `docs/experiment_plan.md` v0.2 §5
- C03 との差分（検証結果）: C03 の記載（v1 のみ・出版版なし、式(2)、KFold(5, 2024)、Table 3、GEARS は引用値、加法比較なし、λ∈{0.1,1,10} の test 選択の可能性）は一次資料で確認できた。追加・修正した点: (i) test fold での選択は λ だけでなく、ridge/kNN/train-mean を含むモデル族全体に及び、RMSE と correlation で別々に行われる。(ii) Table 3 は corr 選択モデルの RMSE を使い、± は SE とみられる。(iii) 式(4)とコードの RMSE の不一致。(iv) `ctrl` と重複単独表記の扱い。(v) リポジトリにはライセンスが無い。(vi) Wessels の出典が不明確。C03 の「GenePT 埋め込みの取得元 URL はリポジトリでは未確認」は、GenePT README 経由で Zenodo 10833191 と特定した（デモのファイル名との対応は未確認）。
