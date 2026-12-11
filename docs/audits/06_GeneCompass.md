# 06 GeneCompass — Phase 2/3 監査報告（Reproduction + Baseline Audit）

- 担当: 論文別サブエージェント / 作成: 2026-12-10 / 計画: `docs/experiment_plan.md` v0.3 / 指示: `docs/subagent_brief.md`
- Notebook: `notebooks/06_GeneCompass.ipynb`（kernel `rba-genecompass`、実行済み出力を保存）
- 補助コード: `scripts/papers/06_GeneCompass/`、結果: `results/06_GeneCompass/`

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 原著手法（GEARS + GeneCompass embedding） | **実行不能（非公開）**。GEARS 用 GeneCompass embedding・生成手順・再前処理済み Norman が 2026-12-10 時点でも非公開。独自再実装は**実施しない**（2026-12-11 ユーザー判断、§8） |
| 原著データの再構成 | **実行済み**。3,040 遺伝子の集合を作者公開 config と完全一致する形で再構成（細胞選択・発現値は未確認） |
| 分割 | **実行済み**。著者の geares（GEARS 0.0.3 ベース）で simulation seed 1 を再生成 |
| 比較手法 GEARS（cell-gears 0.0.3）の再現 | **実行済み**（1 epoch 動作確認 → 10 epoch 本番、`gears003_main_ep10` rc=0、2026-12-11T00:09:59Z 終了） |
| Additive-Single / Additive-Regression | **実行済み**（train 主解析、train+val 感度解析） |
| 報告値参照比較（§6.4） | **実行済み**（図読み値。条件集合が一致しないため参考） |
| 暫定 Claim Audit | **判定不能（再現不能）**（全主張・両加法モデル。独自再実装を行わない判断により確定） |

state = `Baseline Audit完了`（2026-12-11 更新）。原著手法 GeneCompass は実行不能のまま確定（**2026-12-11 ユーザー判断: embedding の独自再生成は実施しない**）。比較手法 GEARS の再現と、加法モデル 2 種の追加（GEARS 比較・報告値参照比較）は完了。Claim Audit は全項目「判定不能（再現不能）」で確定。

## 2. 環境

`envs/06_GeneCompass.yml` → `rba-genecompass`（lock: `envs/06_GeneCompass.lock.yml`）。原著 `downstream_tasks/gears/gears.yml`（個人環境の export）に合わせた。

| パッケージ | 原著 | 使用 |
|---|---|---|
| Python | 3.10.14 | 3.10.14 |
| PyTorch / CUDA | 2.3.1 / 11.8 | 2.3.1+cu118（L40S sm_89 で動作可） |
| torch-geometric / scatter / sparse | 2.5.3 / 2.1.2 / 0.6.18 | 同じ |
| scanpy / anndata | 1.10.2 / 0.10.8 | 同じ |
| numpy / pandas / scipy | 1.26.4 / 2.2.2 / 1.14.0 | 同じ |
| scikit-learn | 1.5.0 | **1.7.2**（pip の依存解決で更新。逸脱） |
| dcor | 0.6 | 0.6 |
| GEARS | geares/（リポジトリ同梱、`version.py` = 0.0.3 の改変版） | geares（無修正）＋比較手法用に cell-gears 0.0.3 |

- gears.yml の無関係パッケージ（mne, torcheeg, pytorch-lightning 等）は geares が import しないため除外。
- 逸脱: データ前処理（CPU）は conda 作成待ちの間に `rba-gears` 環境（anndata 0.11.4, scanpy 1.10.4）で実行した。`rba-genecompass` で再計算し、
  DE 遺伝子リスト（`rank_genes_groups_cov_all` 上位 20、`top_non_dropout_de_20`）が全条件で一致し、X も完全一致することを確認（`scripts/papers/06_GeneCompass/verify_de_env.py`、ログ `/data/tmp/06_verify_de.log`）。

## 3. データ

### 3.1 公開状況の再確認（2026-12-10）
| 対象 | 確認先 | 結果 |
|---|---|---|
| GEARS 用 embedding（`id_only_emb.pickle`, `new_emb_*64.pickle`） | repo @59e5e48（Phase 0 以降の commit なし）、issue #21/#25（未回答）、fork 23 件（compare API。gears 関連の追加ファイルなし）、GitHub code search | **非公開** |
| ScienceDB | `SUZOdk1y`（API `sdb-dataset-service/shortUrl` → dataSetId 13c04819…、`gin-sdb-filetree/getAllUrl` でファイル一覧を匿名取得）: GeneCompass_Base/Small の config.json・pytorch_model.bin・training_args.bin のみ。`Z7juIn`（issue #20 で案内）: Immune-Human（geneformer 形式）、CPA 用 h5ad、`55M/id_value_fourPrior` モデル | GEARS/Norman 関連・`id_only` モデル**なし**。重みはダウンロードしていない |
| 再前処理 Norman（`yzh_file.h5ad`, `cell.pkl`, `gene.pkl`） | 同上 | **非公開** |

### 3.2 新たに判明した事実
- `downstream_tasks/gears/gears_code/model_folder/config_0617id_only_.pkl`（4.1 MB）は LFS ポインタではなく実体。pickle を実行せずに読む安全な unpickler（`scripts/papers/06_GeneCompass/inspect_config_pickle.py`）で読み取り:
  `hidden_size=64`, `num_genes=3040`, `num_perts=9853`, `damoxing_type='id_only'`, `decoder_hidden_size=16`, `num_similar_genes_{go,co_express}_graph=20`, `coexpress_threshold=0.4`, `direction_lambda=0.1`, `uncertainty=False`, `gene_list`（3,040 遺伝子）。
  同梱の `model_0617id_only_.pt` は LFS ポインタのみ（実体取得不可、issue #17）。
- **3,040 遺伝子 = GEARS 版 Norman 5,045 遺伝子のうち GeneCompass token 辞書（`prior_knowledge/human_mouse_tokens.pickle`、Ensembl ID キー）に含まれる遺伝子**。config の `gene_list` と順序まで完全一致（`results/06_GeneCompass/dataset_split_meta.json` `gene_list_equals_author_config: true`）。
- `num_perts=9853` は geares/GEARS 0.0.3 の既定 GO 摂動グラフ（gene2go_all ∩ essential_all_data_pert_genes）と一致。
- `id_only` は prior knowledge を使わない事前学習アブレーション版の名称であり、公開 checkpoint（Base/Small）とは別モデル。Fig. 5 に使われた embedding 種別は依然未確認。768 → 64 次元の変換はコード・論文・issue のいずれにも記述なし。

### 3.3 再構成データ（`scripts/papers/06_GeneCompass/prepare_data_split.py`）
| 項目 | 値 |
|---|---|
| 入力 | GEARS 版 Norman `perturb_processed.h5ad`（md5 `0b7f5cd2…`、共有 raw、変更なし） |
| 遺伝子 | 3,040（上記） |
| 発現値 | GEARS X の列部分集合（max 8.90、log 正規化値と考えられる）。**再正規化しない（仮定）** |
| 細胞 | 全 91,205 細胞（**仮定**: GeneCompass 前処理の細胞選択 `cell.pkl` は非公開。`hexincode.ipynb` cell 1/3 では per-cell layer を h5ad 全体に代入しており、入力 h5ad の細胞数と一致していたことだけが分かる） |
| DE | geares `new_data_process`（`get_DE_genes` + `get_dropout_non_zero_genes`）で 3,040 遺伝子上で再計算 |
| GO フィルタ後 | 89,357 細胞、277 条件（ctrl 1、単独ラベル 148 = 102 遺伝子、組合せ 128） |
| 出力 | `/data/rba/processed/06_GeneCompass/data/norman_by_new_propress/perturb_processed.h5ad`（md5 `7bdc3b5b…`） |

取得物・ハッシュは `results/06_GeneCompass/provenance.tsv`。

## 4. 分割

- コード: geares `PertData.load(data_path)` → `prepare_split('simulation', seed=1)`（`gears_work.py` と同じ。train_gene_set_size 0.75, combo_seen2_train_frac 0.75）。
  cell-gears 0.0.3 で独立に再生成しても分割ファイル md5 `6770e798…` が一致。Phase 1（cell-gears 0.1.2、5,045 遺伝子）の seed 1 とも条件構成が一致（遺伝子集合は分割に影響しない）。

| set | 単独ラベル | 組合せ | 細胞 |
|---|---|---|---|
| train | 99 | 39 | 49,849（対照 7,353 を含む） |
| val | 13 | 18 | 10,754 |
| test | 36 | 71 | 28,754 |

test サブグループ: combo_seen0 9 / combo_seen1 43 / combo_seen2 19 / unseen_single 36。
- validation の使われ方: `geares/gears.py` `train()`（L540 付近）で各 epoch の val top-20 DE MSE が最小のモデルを best model とする（モデル選択のみ。学習データには入らない）。
- **論文記述との不一致**: 論文の "hold-out test … for 102 one-gene and 128 two-gene perturbation predictions" は、GO フィルタ後の**全摂動**（単独 102 遺伝子、組合せ 128）と完全一致し、simulation test（組合せ 71）とは一致しない。
  著者の作図関数 `geares/gears.py` `plot_perturbation` は `predict()` で任意の摂動を予測して top-20 non-dropout DEG 上の |median(真の変化) − 予測変化| を計算する（Fig. 5g/S9h–j）。
  よって Fig. 5c–f/S9 は**学習に使われた摂動を含む全摂動で評価された可能性**がある（仮説 H_all、未確認）。Fig. 5g legend の "TGFBR2 and PRTG perturbation excluded during training" と、
  コメントアウトされた `model_gears_final_geneformer_out_ets2_and_cebpe_0731.pt` は、摂動別に除外して再学習した別の評価があった可能性も示す（未確認）。
- このため評価集合を 2 つ併記する: **E1** = simulation seed 1 の test 組合せ（71、コードどおり）、**E2** = 全 128 組合せ（論文の件数どおり。train/val 組合せを含む）。

## 5. 原著再現

### 5.1 §6.2 区分
| arm | 区分 | 理由 |
|---|---|---|
| GeneCompass（GEARS + embedding） | **実行不能** | embedding・生成手順（768→64 変換、使用 checkpoint `id_only` を含む）・細胞選択が非公開 |
| GEARS（比較手法） | 公式実装（cell-gears 0.0.3）を再構成データで実行（無修正。データは §3.3 の再構成版） | 比較手法の学習条件は論文に記載なし。GeneCompass 側 config（hidden 64）と `gears_work.py`（10 epochs, bs 16/64）に合わせた（仮定） |

### 5.2 報告値（図読み、`results/06_GeneCompass/reported_values.tsv`）
数値表・source data が無いため、Fig. 5（Springer の PNG、表示 1708 px 幅）と Supp. Fig. S9（PDF を 440 dpi でラスタ化）の棒の端の画素位置を軸目盛から線形換算した（精度 ±2 px 程度）。
本文の数値で検算: Fig. 5b は 0.201 × (1 − 0.154) = 0.170 と GeneCompass 0.171 が整合。S9f の one+two 合計は GEARS 337 / GeneCompass 290（本文 336 / 290）。

| 図 | 尺度 | サブグループ | GEARS | GeneCompass |
|---|---|---|---|---|
| Fig. 5b | Top20 DE MSE | 全摂動 | 0.201（図読み） | 0.171（図読み） |
| Fig. 5c | Spearman ρ | 全摂動 | 0.798 | 0.820 |
| Fig. 5d | 誤方向数 | 全摂動 | 336（本文） | 290（本文） |
| Fig. 5e | deviation | one-gene | 6.02 | 5.95 |
| Fig. 5e | deviation | **two-gene** | **7.24** | **6.96** |
| Fig. 5f | GEARS better / GC better / Equal | two-gene | 0.376 / 0.501 / 0.126 | （差 0.125） |
| S9b | Spearman ρ | **two-gene** | **0.854** | **0.865** |
| S9e | Spearman ρ（logFC） | two-gene | 0.832 | 0.841 |
| S9f | 誤方向数 | **two-gene** | **≈173** | **≈159** |
| S9f | 誤方向数 | one-gene | ≈164 | ≈131 |

### 5.3 再現値（GEARS comparator、cell-gears 0.0.3、単一 run）
実行: `/data/rba/logs/06_GeneCompass/gears003_main_ep10.log`（10 epoch、学習 1,047 秒 = 約 105 秒/epoch、peak VRAM 1.7 GB、peak RSS 10.5 GB）。
best epoch は val top-20 DE MSE 最小の epoch 2（0.2059）。出力: `/data/rba/runs/06_GeneCompass/gears003_seed1/`（`run_info_ep10.json`, `pred_all_perts.pkl`, `pred_test_loader.pkl`）。
GEARS 組み込みの test 指標: Top20 DE MSE 0.180（1+2 遺伝子 test 107 条件）。

| 図 | 尺度 | サブグループ | 報告値（図読み） | 再現: E2 全 128 組合せ | 再現: E1 seed1 test 71 組合せ |
|---|---|---|---|---|---|
| Fig. 5b | Top20 DE MSE | 全摂動（報告）/ test（再現） | 0.201 | — | 0.180（test 全 107 条件, −10%） |
| S9b | Spearman ρ | two-gene | 0.854 | 0.876（+2.6%） | 0.866（+1.4%） |
| S9f | 誤方向数（合計） | two-gene | ≈173 | 309（+79%） | 182（+5%） |
| Fig. 5e | deviation（median, コード） | two-gene | ≈7.24 | 8.55（+18%） | 9.32（+29%） |
| Fig. 5e | deviation（mean, 本文） | two-gene | ≈7.24 | 7.03（−3%） | 7.75（+7%） |

（`results/06_GeneCompass/repro.tsv`。E1 の値は `predict()` による予測。GEARS の test loader（ランダム対照細胞と対応付け）による予測でもほぼ同じ: ρ 0.863、誤方向 188、deviation median 9.31。）

所見:
- Spearman ρ は両評価集合で報告値の ±3% 以内。Top20 DE MSE は −10%。
- 誤方向数は合計値なので評価集合の大きさに依存する。E1（71 組合せ）の 182 が報告値 ≈173 に近く、E2（128 組合せ）の 309 は大きく離れる。
  deviation は mean 版で E2（7.03）が近く、median 版（著者コード）ではどちらも報告値より大きい。
  → **評価集合の仮説 H_all（全 128 組合せ）は誤方向数では支持されず、尺度によって近い集合が異なる。評価集合は確定できない（未確認のまま）。**
- GEARS 比較条件・細胞選択・発現値が未確認のため、数値差の原因は特定できない。単一 run（原著も反復なし）。
- 原著の結論（GeneCompass > GEARS）は、原著手法を実行できないため検証できない。

### 5.4 逸脱
scikit-learn 1.7.2、前処理環境（§2、同一性確認済み）、細胞選択なし・再正規化なし（§3.3）、GEARS 比較条件（§5.1）、GeneCompass arm 不実行。

## 6. Baseline Audit

### 6.1 評価尺度（原著コードに合わせた再実装: `scripts/papers/06_GeneCompass/evaluate.py`）
- Top20 DE MSE: GEARS `compute_metrics` の `mse_de`（`rank_genes_groups_cov_all` 上位 20、条件平均の予測 vs 真値、摂動平均）。
- deviation: 摂動ごとに top-20 non-dropout DEG で Σ|予測変化 − 真の変化|、摂動平均。真の変化は **median**（著者コード、主）と **mean**（bioRxiv 本文、感度）。摂動間の集計（平均か合計か）は未記載。Fig. 5e の目盛（5.5–7.5）は摂動平均と整合。
- 誤方向数: top-20 non-dropout DEG で予測変化と真の平均変化の符号が逆の数の合計。
- Spearman ρ: (摂動 × top-20 non-dropout DEG) の点をプールした予測変化 vs 真の平均変化（点集合は未記載のため仮定）。
- 加法モデルは `scripts/rba_additive.py`（`mode="set"`。GEARS は摂動の順序・位置をモデル上区別しないため `A+ctrl`/`ctrl+A` は学習で同一遺伝子として統合、評価は原著のラベル単位）。

### 6.2 適用率（組合せのみ。単独摂動は加法モデルの対象外）
| 評価単位 | 総数 | Single（train） | Regression（train） | Single / Regression（train+val） |
|---|---|---|---|---|
| E1 test combo_seen0 | 9 | 0 | 0 | 0 / 0 |
| E1 test combo_seen1 | 43 | 0 | 0 | 0 / 0 |
| E1 test combo_seen2 | 19 | 15 (79%) | 15 (79%) | 19 / 19 |
| E1 test 全組合せ | 71 | 15 (21%) | 15 (21%) | 19 / 19 (27%) |
| E2 全 128 組合せ | 128 | 59 (46%) | 59 (46%) | 76 / 76 (59%) |
| （内訳）train 組合せ | 39 | 39 | 39（**in-sample**） | 39 / 39 |
| （内訳）val 組合せ | 18 | 5 | 5 | 18 / 18 |

- combo_seen2 の 4 件は、GEARS の定義上「両遺伝子 seen」だが構成単独摂動が validation 側にあり、実際の train には観測されない（`docs/gears_split_check.md` と同じ現象）。
- Additive-Regression: train ではデザイン行列 rank 69 = パラメータ数 69（フルランク）、λ = 0.1（train 内 5-fold CV、`additive_regression_fit_train.json`）。train+val は rank 77 = 77、λ = 0.01。適用集合は Single と一致。

### 6.3 加法モデルの値（two-gene、`results/06_GeneCompass/metrics_summary.tsv`）
| 評価集合 | モデル（情報範囲） | n | Top20 DE MSE | deviation (median) | deviation (mean) | 誤方向数（合計 / 摂動あたり） | Spearman ρ |
|---|---|---|---|---|---|---|---|
| E1 test（=seen2 適用分） | Additive-Single (train) | 15 | 0.0428 | 4.09 | 3.34 | 1 / 0.07 | 0.956 |
| E1 test | Additive-Regression (train) | 15 | 0.0466 | 4.66 | 3.36 | 2 / 0.13 | 0.952 |
| E1 test | Additive-Single (train+val) | 19 | 0.0458 | 4.04 | 3.39 | 1 / 0.05 | 0.954 |
| E1 test | Additive-Regression (train+val) | 19 | 0.0395 | 4.08 | 2.84 | 2 / 0.11 | 0.957 |
| E2 全 128 | Additive-Single (train) | 59 | 0.0564 | 4.26 | 3.38 | 10 / 0.17 | 0.952 |
| E2 全 128 | Additive-Regression (train) | 59 | 0.0197 | 3.52 | 1.95 | 2 / 0.03 | 0.975 |

注意: E2 の Additive-Regression は train 組合せ 39 件で**当該組合せを学習に含む**（in-sample）。仮説 H_all の下では原著手法も同じ組合せを学習しているが、加法モデルの性能としては楽観的である。Additive-Single は組合せ自体を使わない。

### 6.4 同一条件での比較: 再現 GEARS（B*）vs 加法モデル
加法モデルが適用可能な組合せ上で、再現 GEARS も同じ組合せで再集計（`results/06_GeneCompass/metrics_summary.tsv` の `common_additive_applicable[...]`）。
不確かさ: 条件単位の対応付き bootstrap 10,000 回（主）、遺伝子クラスター bootstrap 2,000 回（感度）。`results/06_GeneCompass/paired_bootstrap_gears_vs_additive.tsv`。
Δ は「GEARS が良いと正」の向き（損失型尺度は符号反転）。

**E1（simulation seed1 test、主）**

| 加法モデル（情報範囲） | n | 尺度 | GEARS | 加法 | Δ | 95% CI（条件 bootstrap） | 95% CI（遺伝子クラスター） |
|---|---|---|---|---|---|---|---|
| Additive-Single (train) | 15 | Top20 DE MSE | 0.175 | 0.043 | −0.133 | [−0.177, −0.088] | [−0.204, −0.051] |
| Additive-Single (train) | 15 | deviation (median) | 8.58 | 4.09 | −4.49 | [−6.12, −3.04] | [−7.06, −1.84] |
| Additive-Single (train) | 15 | deviation (mean) | 7.21 | 3.34 | −3.86 | [−5.09, −2.64] | [−5.79, −1.57] |
| Additive-Single (train) | 15 | 誤方向数（合計） | 26 | 1 | −25 | [−54, −5] | [−81, 0] |
| Additive-Regression (train) | 15 | Top20 DE MSE | 0.175 | 0.047 | −0.129 | [−0.172, −0.087] | [−0.197, −0.052] |
| Additive-Regression (train) | 15 | deviation (median) | 8.58 | 4.66 | −3.92 | [−4.96, −2.89] | [−5.59, −2.00] |
| Additive-Regression (train) | 15 | deviation (mean) | 7.21 | 3.36 | −3.85 | [−4.91, −2.79] | [−5.44, −1.77] |
| Additive-Regression (train) | 15 | 誤方向数（合計） | 26 | 2 | −24 | [−51, −5] | [−74, 0] |
| Additive-Single (train+val) | 19 | Top20 DE MSE | 0.207 | 0.046 | −0.161 | [−0.205, −0.118] | [−0.232, −0.073] |
| Additive-Regression (train+val) | 19 | Top20 DE MSE | 0.207 | 0.040 | −0.168 | [−0.214, −0.123] | [−0.249, −0.080] |

Spearman ρ（プール, 同じ 15 組合せ）: GEARS 0.904、Additive-Single 0.956、Additive-Regression 0.952（プール相関のため bootstrap 未実施）。
train+val の deviation・誤方向数も同方向（表は TSV 参照）。

- 適用可能な 15 組合せ（GEARS 定義の combo_seen2 のうち構成単独が train にあるもの）では、両加法モデルとも全尺度で再現 GEARS より点推定が良く、
  条件単位 bootstrap の CI は全て 0 を含まない（誤方向数の遺伝子クラスター CI の上端のみ 0）。
- combo_seen0/seen1（52 件）は加法モデル比較不能。順位の比較は seen2 の適用可能部分集合に限られる。
- これは比較手法 B*（GEARS）との比較であり、原著手法 A（GeneCompass）との比較ではない。

**E2（全 128 組合せ、参考）**: Additive-Single（train, n=59）でも Δ は全尺度で負（例: Top20 DE MSE −0.069 [−0.101, −0.033]）。
ただし E2 では train 組合せを GEARS も学習しており、Additive-Regression は train 組合せで in-sample（§6.3）。

### 6.5 報告値参照比較（§6.4、主判定ではない）
図: `results/06_GeneCompass/figures/fig5e_S9bf_reference_comparison.{png,svg}`（Notebook §11。誤方向数は摂動あたりに正規化）。
報告値（two-gene）: GEARS ρ 0.854 / 誤方向 ≈173 / deviation ≈7.24、GeneCompass ρ 0.865 / ≈159 / ≈6.96。
加法モデルは適用可能な 15–59 組合せで ρ 0.95–0.98、誤方向 0.03–0.17/摂動、deviation 3.5–4.7。
条件集合・データ・評価集合が一致しないため、**この比較から順位逆転を主張しない**（experiment_plan §8.3）。

### 6.6 不確かさ
単一 split・単一 seed（原著も反復なし）。上記 CI は split 内の test 条件の標本変動のみを表し、学習乱数・split 間の変動は含まない。適用可能条件は 15–19 件と少ない。

## 7. 暫定 Claim Audit

| 主張 | 尺度 | サブグループ | Additive-Single | Additive-Regression |
|---|---|---|---|---|
| C1 Top20 DE MSE −15.4%（Fig. 5b） | Top20 DE MSE | 全摂動 | 判定不能（再現不能） | 判定不能（再現不能） |
| C2 Spearman ρ 改善（Fig. 5c, S9b） | Spearman ρ | two-gene | 判定不能（再現不能） | 判定不能（再現不能） |
| C3 誤方向数減少（Fig. 5d, S9f） | 誤方向数 | two-gene | 判定不能（再現不能） | 判定不能（再現不能） |
| C4 deviation 減少（Fig. 5e/f） | deviation / better 割合 | two-gene | 判定不能（再現不能） | 判定不能（再現不能） |

- 原著手法 A = GeneCompass embedding 版 GEARS を実行できないため、§8.3 の機械的判定は全て「判定不能（再現不能）」。
- 副次情報（主判定と区別）: E1 の加法適用可能 15 組合せでは、両加法モデルとも再現 GEARS（原著の比較手法 B*）より全尺度で有意に良い（§6.4）。仮に原著手法 A が GEARS と同程度であれば M(D) > M(B*) の状況にあたるが、A を実行できないため §8.3 の判定には用いない。combo_seen0/seen1（52/71 件）は加法比較不能。報告値参照比較（§6.5）は条件集合が異なり順位逆転としない。
- C4 の "better 割合"（Fig. 5f）は原著手法と比較手法の摂動単位の予測を必要とし、原著手法の予測が無いため計算不能。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項

### 問題と対応
1. embedding 非公開 → 公開物を全数確認（§3.1）。再生成は行わず停止。
2. 3,040 遺伝子の不明点 → 公開 config から遺伝子集合を確定し、再構成データを作成。
3. 評価集合の不一致 → E1/E2 を併記し、GEARS comparator の再現値で仮説を検証する設計にした。
4. GPU キューが長い（02 GEARS 5 seeds 等が先行） → 1 epoch 確認と本番を 1 つの tmux で連続投入、CPU 側の処理（分割・加法モデル・評価コード）を先に完了。両ジョブとも rc=0 で終了。
5. 最初に投入した smoke ジョブ（`gears003_smoke_ep1`、13:08 QUEUED）は、データ前処理を GPU ロック外で先に済ませるため開始前に取り消した。`/data/rba/logs/gpu_queue.tsv` に END の無い QUEUED 行が 1 行残る（13:08:52、pid 76055）。

### 未確認事項
1. 評価集合（全 230 摂動か、simulation test か、摂動別 leave-out か）。
2. Fig. 5 の embedding 種別（公開 config は `id_only`）、hidden size（config は 64、`gears_work.py` は 256）。
3. 768 → 64 次元変換、embedding 生成に使った checkpoint（`id_only` は非公開）。
4. GeneCompass 前処理の細胞選択と、3,040 遺伝子データの発現値（再正規化の有無）。
5. deviation の真値（median か mean か）と摂動間の集計方法、Spearman の点集合。
6. GEARS 比較条件（版・遺伝子集合・epoch・hidden）。
7. 論文 loss 記述（top20 MSE）と実装（GEARS autofocus loss）の不一致（Phase 0 と同じ）。

### ユーザー判断（記録）
- **2026-12-11 ユーザー判断: GeneCompass embedding の独自再生成は実施しない。**（統括エージェント経由で通知）
  これにより原著手法 A は「実行不能（非公開）」で確定し、Claim Audit C1–C4 は両加法モデルとも「判定不能（再現不能）」で確定する。再現 GEARS（B*）との比較（§6.4）と報告値参照比較（§6.5）は副次結果として残す。
- 判断時に提示した内容（参考として保存）: **GeneCompass embedding の独自再実装を行うか。** 行う場合に必要な仮定（すべて論文・コードに記述なし）:
  (a) checkpoint: 公開 Base（4 prior 込み）で代用（論文コードの既定は非公開の `id_only`）、
  (b) 入力: Norman 細胞を GeneCompass 前処理（正規化中央値辞書・上位 2048 遺伝子への順位付け。issue #12/#26 で辞書ファイル欠落の報告あり）で token 化、
  (c) 768 → 64 変換: PCA / ランダム射影 / 学習可能な線形層のいずれか（根拠なし）、
  (d) 細胞ごと 2048×64 の文脈依存 embedding を全細胞分保持（fp32 で約 89,357 × 2048 × 64 × 4 B ≈ 47 GB。`free -g`: total 248 / available 240 GB を確認済み、上限 100 GB 内）。
  これは「非公開部分の独自再実装」であり、結果は公式実装による再現と区別される。仮定 (c) の選択が結果を左右する可能性が高く、原著の主張の検証としての価値は限定的と考える。
- 上記を行わない場合、本論文の Claim Audit は「判定不能（再現不能）」で確定し、報告値参照比較と GEARS comparator との比較を副次結果として残す。→ この方針で確定。

## 9. 次の作業
1. （完了）GEARS comparator の 10 epoch 学習と Notebook 再実行（E1/E2 再現値・対応付き bootstrap を反映）。
2. （決定済み）GeneCompass embedding の独自再生成は実施しない（2026-12-11 ユーザー判断）。
3. 評価集合の不一致（§5.3 所見）は未確認事項として残す。著者への問い合わせ（issue）を行うかは統括・ユーザー判断。
