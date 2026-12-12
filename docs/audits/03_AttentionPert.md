# 03 AttentionPert — Phase 2/3 監査報告（暫定）

> 作成: 2026-12-10 / 更新: 2026-12-12（AttentionPert 25 run 完了後に再集計・Claim Audit 確定） / 担当: 03 AttentionPert サブエージェント
> Notebook: `notebooks/03_AttentionPert.ipynb`（生成: `scripts/papers/03_AttentionPert/build_notebook.py`、kernel `rba-attentionpert`、実行済み出力を保存）
> 結果: `results/03_AttentionPert/`（`status.json`, `provenance.tsv`, `reported_values.tsv`, `repro.tsv`, `comparison_by_set.tsv`, `claims.tsv`, `figures/` ほか）

## 1. 概要と状態

| 処理 | 状態 |
|---|---|
| 環境構築（`rba-attentionpert`） | 実行済み |
| データ取得・補助ファイル再生成（cell_graphs.pkl, gene2vec.npy, 縮約 GO graph） | 実行済み |
| 分割の再現（Split 1–5） | 実行済み（公式 `PertData.prepare_split` が GPU ジョブ内で生成した分割 = CPU 事前生成と 5 split とも完全一致） |
| Ctrl の再現（Table 1 + Supp Table 3） | 実行済み（全値一致） |
| AttentionPert の再現（5 split × 5 反復, 20 epoch） | 実行済み（smoke + split1–5 すべて rc=0、2026-12-12T02:47Z 完了） |
| CPA / GEARS の再現 | 未実行（原著 repo に実行コード・設定なし。報告値のみ参照） |
| Additive-Single / Additive-Regression（train, train+val） | 実行済み（予測・公式尺度での評価・適用率） |
| 暫定 Claim Audit | 確定（暫定）。seen 0/2・1/2: 判定不能（加法比較不能）。seen 2/2: §7 |

state = `Baseline Audit完了`。実行中ジョブなし。

## 2. 環境

| 項目 | 原著（`environment.yml`） | RBA | 差 |
|---|---|---|---|
| Python | 3.7.16（anaconda defaults） | 3.7.12（conda-forge） | defaults チャネルを使わないため。同一マイナー版 |
| PyTorch | 1.13.1（conda, CUDA 11.7, cuDNN 8.5） | 1.13.1+cu117（pip wheel） | conda の `pytorch-cuda=11.7` が solve 不能だったため同一版の pip wheel |
| PyG | 2.3.0（conda） | 2.3.0（pip） | 同一版 |
| numpy / scipy / sklearn / pandas / scanpy / anndata / networkx | 1.21.5 / 1.7.3 / 1.0.2 / 1.3.5 / 1.9.3 / 0.8.0 / 2.6.3 | 同一 | なし |
| cell-gears | 0.0.4（pip） | 未導入 | `attnpert/*.py`・`run_attnpert.py` は gears を import しない（分割コードも同梱版） |
| GPU | 記載なし | NVIDIA L40S (sm_89), driver 620.70 | torch 1.13.1+cu117 で正常に学習・評価できた（smoke と全 25 run が rc=0）。1 epoch 学習 約 2.0 分、ピーク GPU 確保 5.4 GB、1 split（5 反復×20 epoch、毎 epoch の train/val 評価込み）約 5 時間、計約 25 GPU 時間。チェックポイントは保存しない |

`envs/03_AttentionPert.yml`, `envs/03_AttentionPert.lock.yml`。最初の conda 版 yml は solve 失敗（ログ `/data/rba/logs/conda/rba-attentionpert.log` は上書き済み）。

## 3. データ

| 項目 | 内容 |
|---|---|
| Norman（GEARS 前処理版） | Dataverse 6154020 `norman.zip`（md5 `cdc41d60…` = Dataverse API 値）、`perturb_processed.h5ad` md5 `0b7f5cd2…`。共有 raw を `/data/rba/processed/03_AttentionPert/data/norman/` に symlink（GEARS の `go.csv` はリンクしない: README の指示） |
| 形状 | 91,205 細胞 × 5,045 遺伝子、float32 CSR、最大 8.90、非整数（log 正規化値と考えられる。正規化手順は本論文に記載なし）。284 条件（ctrl 1、単独ラベル 152 = 105 遺伝子、2 遺伝子 131）。Supp Table 1 と一致 |
| GO フィルタ | **なし**（AttentionPert の `PertData.load()` は `exclude_pert=set()`）。全摂動遺伝子が発現遺伝子に含まれる（遺伝子リストのパディングは発生せず） |
| gene2go_all.pkl | GEARS Dataverse 6153417（md5 `77c9af0c…`）。著者 SharePoint 版との同一性は**未確認** |
| Gene2Vec | `jingcheng-du/Gene2vec@6236e0b` `gene2vec_dim_200_iter_9_w2v.txt`（md5 `021e1141…`） |
| 著者 SharePoint（縮約 GO graph, gene2vec.npy, preds, csvs） | ログイン要求のため**未取得**（ユーザー決定に従いログインしない）。repo・issue に代替公開元なし |
| 再生成 | README が公式手順として記載する経路で再生成: `gene2vec_example.py`（無修正, `np.random.seed(0)` を先に設定）→ `gene2vec.npy` (5045×200) と `cell_graphs.pkl`（5.6 GB, control ランダムペアリング）; `attnpert.utils.get_go_auto` → `go.csv`（Jaccard>0.1, 673,899 辺, 3,127 遺伝子; top-21 で 60,993 辺）。`scripts/papers/03_AttentionPert/prep_data.py` |
| coverage の照合 | Gene2Vec 0.679（Supp Table 1: 0.689）、GO 0.620（同 0.632）。**約 1 ポイント低い** → 著者の gene2go / Gene2Vec の照合方法が異なる可能性（未確認） |

位置づけ: 縮約 GO graph と gene2vec.npy は「公式コードによる再生成」であり、著者ファイルそのものではない（逸脱として記録）。

## 4. 分割

- 原著コード: `run_attnpert.py` → `PertData.prepare_split(split='simulation', seed=split)` → 同梱 `DataSplitter`（GEARS 0.0.x 系）。`train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`、train を 0.9/0.9 で再分割して val。ctrl は train。
- 公式 `DataSplitter` を CPU で直接呼んで生成（`scripts/papers/03_AttentionPert/make_split.py`; Python 3.10 と原著環境 3.7 の両方で同一内容）。

| split | seen 0/2 | seen 1/2 | seen 2/2 | unseen single | train-val 遺伝子 | Supp Table 2 |
|---|---|---|---|---|---|---|
| 1 | 9 | 52 | 18 | 37 | 78 | 9/52/18 一致 |
| 2 | 7 | 52 | 18 | 35 | 78 | 一致 |
| 3 | 2 | 39 | 23 | 35 | 78 | 一致 |
| 4 | 6 | 44 | 21 | 38 | 78 | 一致 |
| 5 | 10 | 58 | 16 | 40 | 78 | 一致 |

- **Supp Table 2 の 5 split すべてと完全一致**。Phase 1 の cell-gears 0.1.2 seed 1（9/43/19）との差は、0.1.2 の GO フィルタ（3 遺伝子・7 条件除外）による（AttentionPert はフィルタしない）。scGenePT 公開の cell-gears 0.0.2 分割（9/52/18）とも整合。Split 番号 = seed 値。
- 分割ファイル: 公式 `prepare_split` が `/data/rba/processed/03_AttentionPert/data/norman/splits/` に書いたもの（md5 は `results/03_AttentionPert/split_meta.json`）。CPU 事前生成（`/data/rba/runs/03_AttentionPert/split_prelim/`）と内容が 5 split とも一致（Notebook §7）。
- validation の使われ方: 毎 epoch の val `mse_de`（`compute_metrics`、dropout 込み top20 DE）最小 epoch を best model として test に使用（`attnpert/attnpert.py` train()）。勾配計算には不使用 = **モデル選択のみ**。
- 原著定義と実際の train 観測（`results/03_AttentionPert/subgroup_vs_observed.tsv`）:
  - seen 2/2: train のみでは両遺伝子の単独摂動がある条件は 14/18, 13/18, 17/23, 15/21, 13/16（計 72/96）。残りは片方（または両方, split 4 で 1 件）の単独が val 側。train+val では 96/96。
  - seen 1/2: train のみでは 5–9 件/split で「seen」側遺伝子の単独も val 側（観測 0/2）。
  - seen 0/2: 全条件で 0/2。

## 5. 原著再現

### 5.1 Ctrl（公式評価関数, 決定論的）
`results/03_AttentionPert/repro.tsv`。本文 Table 1 と Supp Table 3 の Ctrl 値（5 split × 3 サブグループ × MSE(DE)/ρΔ(all)）**30 値すべてが報告値の丸め（3 桁）と一致**。例: Split 1 MSE(DE) 0.5033/0.6887/0.6036（報告 0.503/0.689/0.604）。
- Supp Table 3 Split 4 seen0/2 の Ctrl ρΔ(all) 報告値 −5.609 は値域外。再現値は −0.00006 → **誤植**と判断（原値は未確認）。
- Ctrl の ρΔ(all) は「control 平均 − control 平均」（float32 の丸め誤差）と真のシフトの相関で、性能を表す値ではない（報告値もこの丸め誤差を含めて一致）。
- この一致により、データ版・分割・評価遺伝子（top20 non-dropout DE）・集計（サブグループ内の条件平均）が原著と同一であることを確認した。

### 5.2 AttentionPert（公式実装による再現）
公式 `run_attnpert.py` を無修正で実行（`run_attnpert_rba.py` は `deeper_analysis` の前に test 予測の条件平均を保存するだけ）。`--repeat 5 --epochs 20 --batch_size 128 --valid_every 1`、他は既定。
公式ログの `test_combo_seen*_mse_top20_de_non_dropout` / `_pearson_delta`（150 値）と、保存予測から Notebook で再計算した値の差は最大 1.7e-6（一致）。

| split | サブグループ | MSE(DE) 報告 | MSE(DE) 再現 (mean±SD, 5 反復) | 相対差 | ρΔ(all) 報告 | ρΔ(all) 再現 |
|---|---|---|---|---|---|---|
| 1 | seen 0/2 | 0.159±0.012 | 0.189±0.023 | +18.9% | 0.574±0.016 | 0.560±0.022 |
| 1 | seen 1/2 | 0.193±0.003 | 0.194±0.008 | +0.6% | 0.617±0.005 | 0.622±0.007 |
| 1 | seen 2/2 | 0.097±0.008 | 0.098±0.009 | +0.9% | 0.684±0.013 | 0.688±0.010 |
| 2 | seen 0/2 / 1/2 / 2/2 | 0.329 / 0.220 / 0.088 | 0.313 / 0.227 / 0.107 | −4.7 / +3.2 / +21.1% | 0.592 / 0.623 / 0.679 | 0.597 / 0.624 / 0.665 |
| 3 | 同 | 0.532 / 0.198 / 0.137 | 0.459 / 0.185 / 0.131 | −13.8 / −6.7 / −4.6% | 0.532 / 0.584 / 0.651 | 0.590 / 0.604 / 0.673 |
| 4 | 同 | 0.275 / 0.193 / 0.099 | 0.286 / 0.196 / 0.114 | +4.2 / +1.6 / +15.2% | 0.516 / 0.622 / 0.697 | 0.498 / 0.619 / 0.682 |
| 5 | 同 | 0.338 / 0.281 / 0.205 | 0.390 / 0.293 / 0.215 | +15.3 / +4.1 / +4.9% | 0.484 / 0.578 / 0.623 | 0.455 / 0.551 / 0.602 |

- 全 45 値（MSE(DE), rel-MSE, ρΔ × 3 サブグループ × 5 split）: 相対差 5% 以内 31/45、10% 以内 34/45、20% 以内 43/45、報告 ±2SD 以内 32/45（`results/03_AttentionPert/repro.tsv`）。10% を超えたのは Split 1 seen 0/2 MSE（+19%）、Split 2・4 seen 2/2 MSE（+21%・+15%）、Split 3 seen 0/2（MSE −14%、ρΔ +11%）、Split 5 seen 0/2 MSE（+15%）とそれぞれの rel-MSE。
- 本文で最も強く主張された Split 1 seen 0/2 の 0.159 は再現されず 0.189±0.023（issue #2 の第三者報告 0.170 前後とも方向が一致）。他の Split 1 値はほぼ一致。
- 原著手法間の順位: CPA/GEARS を再現していないため、再現値での順位は確認できない。再現値を GEARS 報告値と並べると、AttentionPert は MSE(DE) では 15 セル中 13 で低い（例外: Split 2 seen 2/2 0.107 vs GEARS 0.101、Split 5 seen 0/2 0.390 vs 0.371）。ρΔ(all) では 15 セル中 14 で高い。これは報告値を参照した比較であり、結論の再現とはしない。
- 区分（§6.2）: 公式実装による再現（補助ファイルは公式コードで再生成）。数値は大半が報告値の範囲内だが、seen 0/2 の主表値（Split 1）は報告値より悪く、範囲外。
### 5.3 CPA / GEARS
原著 repo に実行スクリプト・ハイパーパラメータが無く（batch size 128 のみ記載）、実行していない（§6.2「原著の報告値を参照した比較」）。

### 5.4 逸脱
python 3.7.12・pip wheel（§2）、縮約 GO graph / gene2vec.npy / control ペアリングの再生成（§3、乱数 seed 0）、GPU 機種の違い（原著不明）。

## 6. Baseline Audit

- 共通関数 `scripts/rba_additive.py`（無変更、テスト 13 件 pass）。`mode="set"`（AttentionPert の入力は遺伝子上の 0/1 摂動指示で順序・位置を区別しない）。発現空間は GEARS 版 Norman の値そのまま（5,045 遺伝子）。
- 予測は条件平均ベクトル。公式 `non_dropout_analysis` / `deeper_analysis`（`attnpert/inference.py` を無修正でファイルから読み込み）に、原著と同じ `test_res` 形式（テスト細胞ごとの真値 + 条件平均予測）で差し込む（`scripts/papers/03_AttentionPert/ap_eval.py`）。原著指標は条件平均のみに依存するので等価。
- 主解析: train（ctrl 含む）。感度解析: train+val。`assert_disjoint` で test 条件が学習範囲に無いことを確認。
- Additive-Regression: デザイン行列はフルランク（train 71 = 切片 + 70 遺伝子、train+val 79）。λ は 5-fold CV で全 split・両 scope とも 0.1。

### 6.1 適用率（Additive-Single と Additive-Regression は全評価単位で同一）

| サブグループ | train（Split 1/2/3/4/5） | train+val |
|---|---|---|
| seen 0/2 | 0/9, 0/7, 0/2, 0/6, 0/10（0%） | 0%（34 条件） |
| seen 1/2 | 0/52, 0/52, 0/39, 0/44, 0/58（0%） | 0%（245 条件） |
| seen 2/2 | 14/18, 13/18, 17/23, 15/21, 13/16（75%） | 96/96（100%） |

### 6.2 原著尺度での値（seen 2/2、加法モデルの適用可能集合上。全手法を同一集合で再集計）

AttentionPert は各 split で 5 反復の平均（括弧内は反復間 SD）。Single と Regression の適用集合は同一。

| split | 集合 | n | Ctrl MSE | AttentionPert MSE | Single MSE | Regression MSE | AttentionPert ρΔ | Single ρΔ | Regression ρΔ |
|---|---|---|---|---|---|---|---|---|---|
| 1 | train 適用集合 | 14 | 0.479 | 0.070 (0.004) | 0.056 | 0.026 | 0.687 | 0.908 | 0.901 |
| 2 | 同 | 13 | 0.558 | 0.109 (0.010) | 0.062 | 0.032 | 0.697 | 0.901 | 0.909 |
| 3 | 同 | 17 | 0.804 | 0.132 (0.011) | 0.104 | 0.058 | 0.705 | 0.910 | 0.887 |
| 4 | 同 | 15 | 0.808 | 0.123 (0.023) | 0.079 | 0.054 | 0.734 | 0.912 | 0.907 |
| 5 | 同 | 13 | 0.726 | 0.175 (0.038) | 0.040 | 0.038 | 0.630 | 0.915 | 0.900 |
| 1 | train+val（= 全 seen 2/2） | 18 | 0.604 | 0.098 (0.009) | 0.070 | 0.043 | 0.688 | 0.912 | 0.909 |
| 2 | 同 | 18 | 0.575 | 0.107 (0.009) | 0.054 | 0.029 | 0.665 | 0.908 | 0.910 |
| 3 | 同 | 23 | 0.762 | 0.131 (0.008) | 0.086 | 0.045 | 0.673 | 0.899 | 0.891 |
| 4 | 同 | 21 | 0.727 | 0.114 (0.020) | 0.075 | 0.046 | 0.682 | 0.893 | 0.890 |
| 5 | 同 | 16 | 0.722 | 0.215 (0.032) | 0.043 | 0.034 | 0.602 | 0.918 | 0.911 |

全条件集合（原著どおり）の AttentionPert 再現値は §5.2。CPA・GEARS は報告値のみ（全条件集合）なので、この表には入れていない。

**報告値参照比較（§6.4、副次・主判定には使わない）**: train+val の適用集合は seen 2/2 の全条件と一致するため、原著報告値（同じ条件集合）と並べられる。
GEARS 報告値の MSE は 0.130 / 0.101 / 0.146 / 0.139 / 0.235、ρΔ は 0.657 / 0.643 / 0.651 / 0.621 / 0.581（Split 1–5）。加法モデル 2 種（train+val）の点推定は、5 split すべて・両尺度で CPA・GEARS・AttentionPert の報告値より良い。

図: `results/03_AttentionPert/figures/table1_supp3_additive_train.{png,svg}`, `..._trainplusval.{png,svg}`。白抜き = 報告値、塗り = 再現値、四角 = 加法モデル、× = 同一適用集合上の AttentionPert。
表: `results/03_AttentionPert/table1_with_additive.tsv`（Table 1 形式）、`comparison_by_set.tsv`、`per_split_deltas_seen2.tsv`、`split1_bootstrap_seen2.tsv`。

### 6.3 順位の変化・不確かさ（seen 2/2）
- 主: split 単位の対応のある差 Δ = M(AttentionPert) − M(D)（大きいほど良い向き。MSE は符号反転）を 5 split で t 区間にした。方法は判定前に Notebook §14.1 に記載済み。
- 順位（点推定）: 原著手法群（再現 AttentionPert ≈ 原著首位）に加法モデルを加えると、**MSE(DE)・ρΔ(all) とも、両加法モデル・両情報範囲・5 split すべてで加法モデルが AttentionPert より上位**になる（順位逆転）。

| 情報範囲 | 尺度 | D | M(A) | M(D) | Δ（向き調整） | 95% CI（t, 5 split） | D が良い split |
|---|---|---|---|---|---|---|---|
| train（主） | MSE(DE) | Single | 0.122 | 0.068 | −0.054 | [−0.113, +0.006] | 5/5 |
| train（主） | MSE(DE) | Regression | 0.122 | 0.042 | −0.080 | [−0.123, −0.037] | 5/5 |
| train（主） | ρΔ(all) | Single | 0.690 | 0.909 | −0.219 | [−0.269, −0.169] | 5/5 |
| train（主） | ρΔ(all) | Regression | 0.690 | 0.901 | −0.210 | [−0.258, −0.163] | 5/5 |
| train+val（感度） | MSE(DE) | Single | 0.133 | 0.066 | −0.067 | [−0.141, +0.006] | 5/5 |
| train+val（感度） | MSE(DE) | Regression | 0.133 | 0.039 | −0.094 | [−0.156, −0.031] | 5/5 |
| train+val（感度） | ρΔ(all) | Single | 0.662 | 0.906 | −0.244 | [−0.296, −0.192] | 5/5 |
| train+val（感度） | ρΔ(all) | Regression | 0.662 | 0.902 | −0.240 | [−0.292, −0.189] | 5/5 |

- Additive-Single の MSE(DE) は 5 split すべてで点推定が AttentionPert より良いが、Split 5 の差（−0.136）が大きく split 間のばらつきが大きいため、t 区間は 0 を含む。
- 副（Split 1 = 本文 Table 1 のみ、train、n = 14）:
  - 条件単位 bootstrap: Single MSE の Δ = −0.014、CI [−0.035, +0.012]（11/14 条件で Single が良い）。Regression MSE は Δ = −0.043、CI [−0.058, −0.028]。ρΔ は両モデルとも Δ ≈ −0.21〜−0.22 で、14/14 条件で加法モデルが良い。
  - 遺伝子クラスター bootstrap: Single MSE の CI [−0.043, +0.036]、Regression MSE [−0.067, −0.014]、ρΔ は両モデルとも CI が 0 を含まない。
  - 副解析の方向は主解析と同じ。
- 不確かさの制約:
  - 同じ test ペアが複数 split に現れるため、t 区間は独立性を過大評価しうる。
  - seed 間 SD（AttentionPert の学習乱数）は split 内変動の一部にすぎない。
  - train では適用率が 75% で、残り 25%（構成遺伝子の単独が val 側にある seen 2/2 条件）は比較に含まれない。

## 7. 暫定 Claim Audit（experiment_plan v0.3 §8.3、機械的適用）

| 主張 | 尺度 | サブグループ | Additive-Single（train / train+val） | Additive-Regression（train / train+val） |
|---|---|---|---|---|
| C1/C2/C3 | MSE(DE), ρΔ(all) | seen 0/2 | 判定不能（加法比較不能）/ 同 | 判定不能（加法比較不能）/ 同 |
| C1/C3 | MSE(DE), ρΔ(all) | seen 1/2 | 判定不能（加法比較不能）/ 同 | 判定不能（加法比較不能）/ 同 |
| C1/C3 | MSE(DE) | seen 2/2 | **明確な差なし**（順位逆転・非有意, 5/5 split で D が良い）/ 同 | **逆転** / **逆転** |
| C1/C3 | ρΔ(all) | seen 2/2 | **逆転** / **逆転** | **逆転** / **逆転** |
| C1/C3 seen 2/2（尺度まとめ） | — | seen 2/2 | **評価尺度によって異なる**（MSE: 明確な差なし、ρΔ: 逆転） | 逆転（両尺度） |
| C4（加法予測との差・NA-bias, MSE(NAG)） | MSE(NAG) | — | Phase 3 対象外（Phase 4） | 同左 |
| C5（Fig. 3, 対 GEARS 摂動別） | 摂動別 MSE | Split 1 | 判定しない（GEARS 摂動別予測なし） | 同左 |

注記（解釈。判定とは別欄）:
- 加法モデルと比較できたのは seen 2/2 だけである。原著が最も強く主張する seen 0/2（C2）と seen 1/2 は、加法モデルを構成できないため判定不能のまま。値の代入はしていない。「AttentionPert の主張が全体として否定された」とは判定しない。
- seen 2/2 では、構成遺伝子の単独摂動を観測できる条件に限ると、AttentionPert の優位性の主張は加法モデルによって維持されない（Regression は両尺度で有意に逆転、Single は ρΔ で有意に逆転し MSE では有意差なし）。この結論は train のみ（主）と train+val（感度）で変わらない。
- 「逆転」には B* は不要。train+val では、加法モデルの点推定が B*（CPA/GEARS）の報告値も上回る（`b_star = D>B*`、参考）。
- 原著主張の再現性: 本文 Table 1 の seen 0/2 MSE 0.159 は再現値 0.189±0.023 で、報告 ±2SD を外れる。ただし C2 は加法比較の対象外なので、Claim Audit の判定には影響しない。
- 判定表: `results/03_AttentionPert/claims.tsv`（scope・尺度・モデル別の M(A), M(D), Δ, CI, 判定）。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項

問題と対応:
1. conda の pytorch-cuda=11.7 が solve 不能 → 同一版の pip wheel（§2）。
2. 著者 SharePoint がログイン要求 → 公式コードで補助ファイルを再生成（§3）。coverage が Supp Table 1 と約 1 ポイント異なる。
3. 共有 scratchpad のファイル名衝突（他サブエージェントが同名ファイルを上書き）→ Notebook 生成スクリプトを `scripts/papers/03_AttentionPert/` に置いた。
4. 初回の `dcor` import で numba キャッシュの LLVM エラー（1 回のみ、再実行で解消。原因未確認）。

未確認事項:
- gene2go_all.pkl・Gene2Vec 処理の著者版との同一性。再生成ファイルの違いが Split 1 seen 0/2 の差（0.189 vs 0.159）にどの程度寄与するかは未確認。
- CPA/GEARS の実行設定（原著に記載なし）。
- Supp Table 3 Split 4 Ctrl ρΔ の正しい値（誤植と判断）。
- 本文 Table 1 と Supp Table 5/7 の AttentionPert seen 0/2 値の差（0.159 vs 0.154、文献監査 §10）。

ユーザー（統括）判断が必要な事項:
- **CPA / GEARS を AttentionPert の分割で実行するか**: 実行すれば、B* の再現値（原著手法間の順位の再現）と加法モデル適用部分集合上の B* が得られる。seen 2/2 の判定は「逆転」「明確な差なし」で B* を必要としないため、Claim Audit の判定自体は変わらない。GEARS は cell-gears 0.0.4 + 本分割 pkl で実行可能と見込むが、HP は batch size 以外不明。1 run あたり数時間規模の GPU 時間を要する見込み。

## 9. 次の作業
- Phase 3 の範囲は完了。残りは統括判断待ち（上記 CPA/GEARS）と Phase 4（MSE(NAG) を含む Metric / Ablation Audit。承認後）。
- 再実行方法: `scripts/papers/03_AttentionPert/build_notebook.py` → nbconvert（kernel `rba-attentionpert`）。予測は `/data/rba/runs/03_AttentionPert/preds/`、ログは `/data/rba/logs/03_AttentionPert/`。
