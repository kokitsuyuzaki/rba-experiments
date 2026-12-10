# 15 scGenePT — Phase 2/3 監査報告（Reproduction + Baseline Audit, 暫定）

> 担当: 論文別サブエージェント / 作成: 2026-12-10 / Notebook: `notebooks/15_scGenePT.ipynb`（kernel `rba-scgenept`、実行済み）
> 文献監査: `docs/literature/candidates/C06_scGenePT.md` / 結果: `results/15_scGenePT/` / 補助コード: `scripts/papers/15_scGenePT/`
> 状態: `results/15_scGenePT/status.json`。**完了していない処理を完了と書かない。**

## 1. 概要と状態

| 処理 | 状態 |
|---|---|
| 環境構築（`rba-scgenept`、flash-attn 1.0.4 ソースビルド） | **実行済み** |
| データ取得（S3 匿名、Dataverse 共有 raw） | **実行済み** |
| 分割の再生成（cell-gears 0.0.2, seed 1）と同梱 pickle との照合 | **実行済み**（バイト単位で一致） |
| Additive-Single / Additive-Regression（train, train+val）と原著評価関数での評価 | **実行済み** |
| 公開 seed-42 checkpoint 6 本の再評価（`evaluate-perturbation.py` 経路） | **GPU キュー待ち**（`published_eval`） |
| 1 epoch の計測（scGPT / scGenePT_GO-all, seed 42） | **GPU キュー待ち**（`timing_ep1`） |
| 5 seed × 3 モデル（scGPT, GO-all, NCBI+UniProt）の再学習 15 本 | **未投入**（計測後、見積もりを status.json に書いて統括エージェントの了承を得てから投入。brief §9） |
| 残り 4 変種（NCBI, GO-F, GO-C, GO-P）× 5 seed の再学習 20 本 | **未実行**（優先度低。GO-F/C/P は公開 seed-42 checkpoint の再評価のみ予定。NCBI は Norman の公開重みも無い） |
| 原著比較手法 GEARS / random perturbation / non-ctrl-mean | **未実行**（コード・設定が非公開。報告値参照のみ） |
| 暫定 Claim Audit | **未確定**: 加法モデルの値は確定。原著手法の値を同じ部分集合で再集計するには GPU 結果が必要（§7） |

再現区分（§6.2）: 現時点では「原著の報告値を参照した比較」のみ成立。GPU ジョブ完了後に「公式実装による再現（公開 checkpoint の再評価 / 公式 train.py の再学習）」を記録する。

## 2. 環境
- `envs/15_scGenePT.yml`（lock: `envs/15_scGenePT.lock.yml`）。公式 `requirements_conda.txt`（pip freeze）をそのままピン: Python 3.10.22, torch 2.1.2+cu121, torch_geometric 2.5.3, torchtext 0.16.2, torchdata 0.7.1, cell-gears 0.0.2, scgpt 0.2.1, numpy 1.26.4, scanpy 1.10.3, anndata 0.10.9 ほか。
- flash-attn 1.0.4（sdist のみ）: L40S（sm_89）向けに**ビルド成功**。ビルド用に conda-forge の CUDA 12.1 nvcc/ヘッダ、gcc/g++ 11、`setuptools==69.5.1`（setuptools 84 は `pkg_resources` を欠き torch 2.1.2 の cpp_extension が失敗）を追加。生成コードは sm_75/sm_80/sm_90（sm_80 コードを sm_89 で実行）。`FlashMHA` の import を確認。GPU 上での数値動作は計測ジョブで確認予定（未確認）。
- 原著との差: GPU（H100 → L40S 48GB）、上記ビルド用ツール。ハイパーパラメータ・batch size は変更していない。

## 3. データ
- Norman（GEARS 処理版）: cell-gears 0.0.2 `PertData.load('norman')` が使う Dataverse 6154020。共有 raw `/data/rba/raw/gears/norman/perturb_processed.h5ad`（md5 `0b7f5cd203a27ff6e54c242213885ccc`）を `/data/rba/processed/15_scGenePT/data/norman/` にシンボリックリンクして使用（`splits/`, `data_pyg/` は論文専用ディレクトリに生成）。
- 91,205 細胞 × 5,045 遺伝子、float32、最大 8.90、284 条件（ctrl 含む）、ctrl 7,353 細胞。**GO フィルタなし**（0.0.2 の `load` にはフィルタが無い）。scGPT vocab との一致 4,547/5,045（tutorial 出力と一致）。
- S3 ミラー `training_data/norman_pert_data_adata.h5ad.gz`（md5 は異なる）と、X（最大差 0.0）・obs_names・var_names・condition・uns キーが一致することを確認。
- S3 バケット `czi-scgenept-public` は匿名 HTTPS で取得可能。取得物（7.8 GB、`/data/rba/models/15_scGenePT/s3/`）と md5 は `results/15_scGenePT/provenance.tsv`。Norman の fine-tuned 重みは seed 42 の 6 本（scGPT, NCBI+UniProt, GO-all, GO-C, GO-F, GO-P）。scGenePT_NCBI の Norman 重みは S3 に無い。
- 正規化の詳細（log1p(CP10k) か）は未確認（expm1 の行和は 2,248–8,991 で一定でない）。

## 4. 分割
- `scripts/papers/15_scGenePT/prep_split.py` で `train.py` と同じ手順（`set_seed(42)` → `PertData("data/").load("norman")` → `prepare_split("simulation", seed=1)`、既定 `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`）で生成。
- **生成した `norman_simulation_1_0.75_subgroup.pkl` は同梱 `tutorials/norman_pert_data_subgroups.pkl` とバイト単位で同一**（md5 `66b492317c3a05a89f4dc970c67920c3`）。test/val の各サブグループは集合・順序とも一致。
- 構成: train 138 条件（ctrl 含む, 51,283 細胞; two-gene 36、単独 70 遺伝子）、val 30 条件（8,024 細胞; two-gene 16、単独 8 遺伝子 / 14 ラベル）、test 116 条件（31,898 細胞）= single 37 ラベル（27 遺伝子）/ seen 0/2: 9 / seen 1/2: 52 / seen 2/2: 18。
- 原著 Table 2 の test two-gene「69」は 79（9+52+18）の誤記の可能性が高い（未確認として記録）。他の数（train 36/70, val 16/8, test single 27 遺伝子）は一致。
- 他論文との照合（ハッシュのみ、ファイル共有なし）: `04_scGPT/precheck_split/subgroup.pkl`、`09_scLong`・`16_SC-MAMBA2` の seed1 subgroup pkl が同一 md5。cell-gears 0.1.2 + GO フィルタの seed 1（`8cda8419…`、9/43/19/36）とは異なる。03 AttentionPert の Split 1（9/52/18）と件数が一致する点は gears_split_check §5 の仮説（GO フィルタの有無）を支持。
- **validation の使われ方**: 各 epoch 後に val MSE（ランダム 1,536 遺伝子, `do_sample=True`）を計算し、最小の epoch を `best_model` として保持（patience 10, 20 epochs; `models/scGenePT.py` `train_model`）。学習データには統合しない。**ただし `train.py` L262 の test 評価は最終 epoch の `model`**。公開 checkpoint（`best_model_*`）は best_model 経路（`evaluate-perturbation.py`）に対応する。RBA の再学習ラッパー（`train_eval.py`）は train.py の評価（最終 epoch）に加えて best_model も同じ関数で評価し、どちらが報告値に近いかを比較する。
- **原著定義 vs 実際の学習データ**: seen 2/2 の 18 条件のうち 4 条件（`ETS2+CNN1`, `ETS2+IKZF3`, `ETS2+MAPK1`, `CNN1+UBASH3A`）は、ETS2・UBASH3A の単独摂動が val 側にあり、train には単独摂動もそれらを含む組合せも存在しない（GEARS の「seen」定義と一致しない）。

## 5. 原著再現
**未完了（GPU キュー待ち）。** 現時点で報告値 vs 再現値の表は作れていない。計画:
1. 公開 seed-42 checkpoint 6 本を `evaluate-perturbation.py` と同じ経路で評価（`eval_published.sh`）。Table 5/17（Pearson ΔTop20 × 4 サブグループ）と Table 3/16（4 指標、116 条件の単純平均）を計算し、報告値（5 seed 平均）と並べる（1 seed なので報告値の ± と比較）。
2. 1 epoch 計測 → 総 GPU 時間を見積もり → 了承後に 3 モデル × 5 seed を再学習。最終 epoch モデル（train.py どおり）と best_model の両方で評価。
- 指標の対応: Pearson ΔTop20 = GEARS 0.0.2 `deeper_analysis` の `pearson_delta_de`、Pearson Δall = `pearson_delta`、MSE_Top20 = `compute_metrics` の `mse_de`、MSE_all = `mse`。サブグループ値は条件の単純平均（`utils/evaluation.py`）。Table 3 の全体値の原著集計方法は未確認（116 条件の単純平均と仮定）。
- 予定している逸脱: flash-attn ビルド環境、GPU、`cell_graphs.pkl`（control 対応付け）を作成した RNG 状態（原著不明。RBA は seed 42 の初回実行と同じ状態で作成）。

## 6. Baseline Audit
### 6.1 適用率（Table 5/17, 3/16; split seed 1）
| サブグループ | 条件数 | Single / Regression 適用（train） | Single / Regression 適用（train+val） |
|---|---|---|---|
| single | 37 | 0 / 0 | 0 / 0 |
| seen 0/2 | 9 | 0 / 0 | 0 / 0 |
| seen 1/2 | 52 | 0 / 0 | 0 / 0 |
| seen 2/2 | 18 | **14 / 14（78%）** | **18 / 18（100%）** |
| test 全体 | 116 | 14（12%） | 18（16%） |

- 加法モデルは `mode="set"`（scGPT/scGenePT の入力は perturbation flag の集合で順序を区別しない）。Additive-Regression は train-CV で λ=0.1（train: 107 正準条件、rank 71/71; train+val: 131 条件、rank 79/79。フルランク）。適用集合は Single と同一。
- 評価は scGenePT の `compute_test_metrics` と同じ GEARS 0.0.2 関数（`compute_metrics`, `deeper_analysis`）に、条件平均予測を各 test 細胞に複製して渡した（`rba15.gears_eval`）。

### 6.2 加法モデルの値（seen 2/2 の適用可能条件）
| モデル | 範囲 | n | Pearson ΔTop20 | Pearson Δall | MSE_Top20 | MSE_all |
|---|---|---|---|---|---|---|
| Additive-Single | train | 14 | 0.967 | 0.908 | 0.0553 | 0.00150 |
| Additive-Regression | train | 14 | 0.970 | 0.901 | 0.0256 | 0.00100 |
| Additive-Single | train+val | 18 | 0.966 | 0.912 | 0.0673 | 0.00150 |
| Additive-Regression | train+val | 18 | 0.970 | 0.909 | 0.0412 | 0.00110 |

### 6.3 報告値参照比較（§6.4。**条件集合が異なるため順位逆転の根拠にしない**）
原著 Table 17 の seen 2/2（18 条件, 5 seed 平均）: scGenePT_GO-all 0.874、NCBI+UniProt 0.872、GEARS 0.869、scGPT 0.844、non-ctrl-mean 0.640、random 0.619。加法モデル（14 または 18 条件）は 0.966–0.970。train+val 範囲の 18 条件は原著の seen 2/2 と同じ条件集合だが、加法モデルは val の単独摂動を使うため学習情報量が原著手法と異なる（原著手法は val を best model 選択にのみ使用）。原著手法を同じ条件集合で再集計した比較は GPU 結果待ち。

図: `results/15_scGenePT/figures/table5_with_additive.png`（GPU 結果が入った時点で Notebook 再実行により生成される。現時点では未生成）。

### 6.4 不確かさ（判定前に設定済み）
split は 1 つ。原著手法の条件ごとの値を seed 平均し、適用可能条件単位の対応のある bootstrap（10,000 回）で Δ = M(A) − M(D) の 95% CI。感度解析として遺伝子クラスター bootstrap。seed 間変動は別記。適用可能条件は 14–18 件と少ない。

## 7. 暫定 Claim Audit
主要比較（事前指定）: C1/C3 × Pearson ΔTop20 × seen 2/2（train 範囲 14 条件）、A = scGenePT_GO-all と scGenePT_NCBI+UniProt、D = Additive-Single / Additive-Regression（別々に判定）、B* = scGPT（再現した唯一の比較手法）。

| 主張 | 尺度 × サブグループ | Additive-Single | Additive-Regression |
|---|---|---|---|
| C1/C3 scGenePT > scGPT（言語の上乗せ価値） | Pearson ΔTop20 × seen 2/2 | **判定保留**（原著手法の部分集合再集計が GPU 待ち） | **判定保留**（同左） |
| C1 | single / seen 0/2 / seen 1/2 | 判定不能（加法比較不能, 0 件） | 判定不能（加法比較不能, 0 件） |
| C2 seen 0/2 で最大の改善 | seen 0/2 | 判定不能（加法比較不能） | 判定不能（加法比較不能） |
| C1 Table 3 全体 | 116 条件 4 指標 | 全体値では比較不能。適用可能 14/18 条件での再集計（副次的）を GPU 後に実施 | 同左 |
| C4 GEARS に匹敵 | 全 | GEARS 未実行。報告値参照のみ | 同左 |

参考（判定ではない）: 加法モデルの seen 2/2 値（0.966–0.970）は、原著報告の全手法の seen 2/2 値（≤0.874）を上回る。原著手法を同一条件集合で再集計して差が維持されるかは未確認。

## 8. 問題と対応、未確認事項、ユーザー判断事項
- 問題と対応: conda の nvidia チャンネル指定で解決不能 → conda-forge の CUDA 12.1 パッケージに変更。flash-attn ビルドで `pkg_resources` 欠如・`g++` 未検出・CUDA ヘッダ未検出 → setuptools 69.5.1、conda gcc の symlink（`/data/rba/cache/15_scGenePT/bin`）、`CPATH` 指定で解決。同梱 pickle は numpy スカラーを含むため、`numpy.core.multiarray.scalar` と `numpy.dtype` のみ許可する制限 unpickler で読み込んだ。
- 未確認: 論文値を生んだ評価経路（最終 epoch か best_model か）、Table 3 全体値の集計方法、表中 ± の定義、GEARS/random/non-ctrl-mean の実装、Table 2 の「69」、正規化方法、flash-attn の sm_89 上の数値動作、control 対応付けの RNG 状態。
- ユーザー（統括）判断が必要: (1) 計測後の再学習 15 本（3 モデル × 5 seed）の投入了承（見積もりは計測後 status.json に記載）。(2) 残り 4 変種 × 5 seed（20 本）を実行するか。(3) GEARS / random / non-ctrl-mean を独自再実装するか（現状は報告値参照のみ）。

## 9. 次の作業
1. `published_eval` と `timing_ep1` の完了後、`/data/conda/envs/rba-jupyter/bin/python scripts/papers/15_scGenePT/build_notebook.py` → nbconvert で Notebook を再実行（kernel `rba-scgenept`）し、§5・§6・§7 を更新。
2. timing から総 GPU 時間を見積もり status.json に記録 → 了承後 `scripts/papers/15_scGenePT/run_queue.sh "42 23 89 30 12" "scgpt scgenept_go_all_gpt_concat scgenept_ncbi+uniprot_gpt"` を tmux で投入（各 run が個別の gpu_run.sh ジョブ）。
3. 再学習完了後に主要比較の Claim Audit を確定。
