# 03 AttentionPert — Phase 2/3 監査報告（暫定）

> 作成: 2026-12-10 / 担当: 03 AttentionPert サブエージェント
> Notebook: `notebooks/03_AttentionPert.ipynb`（生成: `scripts/papers/03_AttentionPert/build_notebook.py`、kernel `rba-attentionpert`、実行済み出力を保存）
> 結果: `results/03_AttentionPert/`（`status.json`, `provenance.tsv`, `reported_values.tsv`, `repro.tsv`, `comparison_by_set.tsv`, `claims.tsv`, `figures/` ほか）

## 1. 概要と状態

| 処理 | 状態 |
|---|---|
| 環境構築（`rba-attentionpert`） | 実行済み |
| データ取得・補助ファイル再生成（cell_graphs.pkl, gene2vec.npy, 縮約 GO graph） | 実行済み |
| 分割の再現（Split 1–5） | 実行済み（CPU で公式 `DataSplitter` を直接実行。GPU ジョブ内の `PertData.prepare_split` による再確認は未実行） |
| Ctrl の再現（Table 1 + Supp Table 3） | 実行済み（全値一致） |
| AttentionPert の再現（5 split × 5 反復, 20 epoch） | **未実行（GPU キュー待ち）**。smoke テスト（split 1, 1 epoch）も未実行 |
| CPA / GEARS の再現 | 未実行（原著 repo に実行コード・設定なし。報告値のみ参照） |
| Additive-Single / Additive-Regression（train, train+val） | 実行済み（予測・公式尺度での評価・適用率） |
| 暫定 Claim Audit | seen 0/2・1/2: 判定済み（判定不能（加法比較不能））。seen 2/2: **未判定（AttentionPert 再現待ち）** |

state = `原著再現実行中`（実際には GPU キューで待機中。実行中ジョブは §9）。

## 2. 環境

| 項目 | 原著（`environment.yml`） | RBA | 差 |
|---|---|---|---|
| Python | 3.7.16（anaconda defaults） | 3.7.12（conda-forge） | defaults チャネルを使わないため。同一マイナー版 |
| PyTorch | 1.13.1（conda, CUDA 11.7, cuDNN 8.5） | 1.13.1+cu117（pip wheel） | conda の `pytorch-cuda=11.7` が solve 不能だったため同一版の pip wheel |
| PyG | 2.3.0（conda） | 2.3.0（pip） | 同一版 |
| numpy / scipy / sklearn / pandas / scanpy / anndata / networkx | 1.21.5 / 1.7.3 / 1.0.2 / 1.3.5 / 1.9.3 / 0.8.0 / 2.6.3 | 同一 | なし |
| cell-gears | 0.0.4（pip） | 未導入 | `attnpert/*.py`・`run_attnpert.py` は gears を import しない（分割コードも同梱版） |
| GPU | 記載なし | NVIDIA L40S (sm_89), driver 620.70 | torch 1.13.1+cu117 は sm_86 までの SASS。L40S での動作は smoke テストで確認予定（未確認） |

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
- 分割ファイル: `/data/rba/runs/03_AttentionPert/split_prelim/`（md5 は `results/03_AttentionPert/split_meta.json`）。GPU ジョブでは公式 `prepare_split` が `/data/rba/processed/03_AttentionPert/data/norman/splits/` に書き、Notebook は両者の一致を確認する（未実行）。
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

### 5.2 AttentionPert
**未実行**（GPU キュー待ち）。実装の由来: 公式 `run_attnpert.py` を無修正で実行（`run_attnpert_rba.py` が `deeper_analysis` の前に test 予測の条件平均を保存するだけ。`-record_pred` は数 GB/run になるため不使用）。設定: `--repeat 5 --epochs 20 --batch_size 128 --valid_every 1`、他は既定（β=0.05, α=0.75, heads 2, head dim 64）。完了後に Notebook を再実行すれば、報告値 vs 再現値（5/10/20% 水準、報告 ±2SD）、公式ログ値と再計算値の一致、epoch 時間・ピーク VRAM が自動で表に入る。
参考（報告値）: Table 1 Split 1 MSE(DE) 0.159±0.012 / 0.193±0.003 / 0.097±0.008、ρΔ 0.574 / 0.617 / 0.684。issue #2 では第三者が seen0/2 で 0.170 前後を報告。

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

### 6.2 原著尺度での値（seen 2/2、加法モデルの適用可能集合上）

| split | 集合 | n | Ctrl MSE(DE) | Single MSE(DE) | Regression MSE(DE) | Single ρΔ | Regression ρΔ | AttentionPert（再現） |
|---|---|---|---|---|---|---|---|---|
| 1 | train 適用集合 | 14 | 0.479 | 0.056 | 0.026 | 0.908 | 0.901 | 未 |
| 2 | 同 | 13 | 0.558 | 0.062 | 0.032 | 0.901 | 0.909 | 未 |
| 3 | 同 | 17 | 0.804 | 0.104 | 0.058 | 0.910 | 0.887 | 未 |
| 4 | 同 | 15 | 0.808 | 0.079 | 0.054 | 0.912 | 0.907 | 未 |
| 5 | 同 | 13 | 0.726 | 0.040 | 0.038 | 0.915 | 0.900 | 未 |
| 1 | train+val（= 全 seen2/2） | 18 | 0.604 | 0.070 | 0.043 | 0.912 | 0.909 | 未 |
| 2 | 同 | 18 | 0.575 | 0.054 | 0.029 | 0.908 | 0.910 | 未 |
| 3 | 同 | 23 | 0.762 | 0.086 | 0.045 | 0.899 | 0.891 | 未 |
| 4 | 同 | 21 | 0.727 | 0.075 | 0.046 | 0.893 | 0.890 | 未 |
| 5 | 同 | 16 | 0.722 | 0.043 | 0.034 | 0.918 | 0.911 | 未 |

**報告値参照比較（§6.4、副次・主判定には使わない）**: train+val の適用集合は全 seen 2/2 条件と一致するので、原著報告値（同じ条件集合）と並べられる。
AttentionPert 報告値 MSE(DE) 0.097 / 0.088 / 0.137 / 0.099 / 0.205、ρΔ(all) 0.684 / 0.679 / 0.651 / 0.697 / 0.623（Split 1–5）、GEARS 報告値 MSE 0.130 / 0.101 / 0.146 / 0.139 / 0.235。
加法モデル 2 種（train+val）の点推定は 5 split すべてで両尺度とも AttentionPert・GEARS・CPA の報告値より良い。ただし train+val は validation の発現平均を加法モデルに与えており、AttentionPert は validation をモデル選択にのみ使う（情報量が異なる）。train のみの主解析は部分集合（75%）のため報告値とは直接比較しない（experiment_plan §8.3）。

図: `results/03_AttentionPert/figures/table1_supp3_additive_train.{png,svg}`, `..._trainplusval.{png,svg}`（AttentionPert 再現値は未記入）。
表: `results/03_AttentionPert/table1_with_additive.tsv`（Table 1 形式）、`comparison_by_set.tsv`。

### 6.3 順位の変化・不確かさ
seen 2/2 の主解析（AttentionPert 再現値と同一部分集合での対応比較）は未実施。不確かさの方法は判定前に Notebook §14.1 に記載済み: split 単位の対応のある差 Δ_s（AttentionPert は 5 反復平均）の t 区間（5 split）を主、Split 1 の条件単位 bootstrap と遺伝子クラスター bootstrap を副とする。

## 7. 暫定 Claim Audit

| 主張 | 尺度 | サブグループ | Additive-Single | Additive-Regression |
|---|---|---|---|---|
| C1/C2/C3（Table 1 + Supp Table 3） | MSE(DE), ρΔ(all) | seen 0/2 | 判定不能（加法比較不能）: 全 split で適用 0（train, train+val とも） | 同左 |
| C1/C3 | MSE(DE), ρΔ(all) | seen 1/2 | 判定不能（加法比較不能）: 適用 0 | 同左 |
| C1/C3 | MSE(DE), ρΔ(all) | seen 2/2 | 未判定（AttentionPert 再現待ち） | 未判定（同） |
| C4（加法予測との差・NA-bias, MSE(NAG)） | MSE(NAG) | — | Phase 3 対象外（主要比較でない、Phase 4） | 同左 |
| C5（Fig. 3, 対 GEARS 摂動別） | 摂動別 MSE | Split 1 | 判定しない（GEARS 摂動別予測なし） | 同左 |

- 原著の最も強い主張（C2: seen 0/2 = 両遺伝子未学習）は、加法モデルが原理的に構成できない（構成遺伝子の単独摂動・その遺伝子を含む条件が学習範囲に無い）ため判定不能。代入（未知遺伝子効果 = 0 等）はしていない。
- B*（CPA/GEARS）は報告値のみ。維持 / 縮小の区別は、適用集合 = 全条件集合となる train+val でのみ報告値で参考比較する（Notebook §14.1 に事前記載）。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項

問題と対応:
1. conda の pytorch-cuda=11.7 が solve 不能 → 同一版の pip wheel（§2）。
2. 著者 SharePoint がログイン要求 → 公式コードで補助ファイルを再生成（§3）。coverage が Supp Table 1 と約 1 ポイント異なる。
3. 共有 scratchpad のファイル名衝突（他サブエージェントが同名ファイルを上書き）→ Notebook 生成スクリプトを `scripts/papers/03_AttentionPert/` に置いた。
4. 初回の `dcor` import で numba キャッシュの LLVM エラー（1 回のみ、再実行で解消。原因未確認）。

未確認事項:
- L40S (sm_89) 上での torch 1.13.1+cu117 の学習動作・所要時間・VRAM（smoke 待ち）。
- gene2go_all.pkl・Gene2Vec 処理の著者版との同一性。
- CPA/GEARS の実行設定（原著に記載なし）。
- Supp Table 3 Split 4 Ctrl ρΔ の正しい値（誤植と判断）。
- 本文 Table 1 と Supp Table 5/7 の AttentionPert seen0/2 値の差（0.159 vs 0.154、文献監査 §10）。

ユーザー（統括）判断が必要な事項:
- **CPA / GEARS を AttentionPert の分割で実行するか**: B*（原著比較手法）の再現値と、加法モデル適用部分集合上の B* が無いと「優位性維持 / 縮小」を区別できない。GEARS は cell-gears 0.0.4 + 本分割 pkl（同名ファイルを読む仕組み）で実行可能と見込むが HP は batch size 以外不明。GPU 時間を要する。
- GPU キューの優先度（AttentionPert 25 run の所要時間は smoke 後に status.json に記入）。

## 9. 次の作業
1. GPU キューのジョブ完了を待つ（tmux `03_smoke` → `03_split1`–`03_split5`。`queue_after_smoke.sh` が smoke rc=0 を確認してから各 split を `gpu_run.sh` に投入）。ログ `/data/rba/logs/03_AttentionPert/{smoke_split1_ep1,split1..5}.log`、予測 `/data/rba/runs/03_AttentionPert/preds/split{S}_rep{0..4}.npz`。
2. smoke 完了時に epoch 時間・VRAM を status.json に記入。
3. 全 split 完了後、`python scripts/papers/03_AttentionPert/build_notebook.py` → nbconvert で Notebook を再実行（キャッシュ済みの Ctrl/加法モデルは再計算しない）。§8 の再現表、§14 の seen 2/2 判定（train 主 / train+val 感度、Single / Regression 別、MSE(DE)・ρΔ 別）が自動で埋まる。本報告書 §5.2, §6.2, §6.3, §7 を更新。
