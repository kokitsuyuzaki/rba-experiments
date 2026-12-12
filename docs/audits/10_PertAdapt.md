# 10 PertAdapt — Phase 2/3 監査報告（初期コホート）

作成: 2026-12-10 / 担当: 論文別サブエージェント / Notebook: `notebooks/10_PertAdapt.ipynb`（保存済み結果を読み込む表示用、実行済み）/ 結果: `results/10_PertAdapt/`
文献監査: `docs/literature/10_PertAdapt.md`。判定基準: `docs/experiment_plan.md` v0.3。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 対象 | Table 1（Norman, top-20 DE 遺伝子での pseudobulk MSE / Pearson, Overall・seen 0/2・1/2・2/2, 5 split 平均） |
| データ・重み取得 | **完了**。著者 OneDrive の「リンクを知っている全員」共有に**匿名で**アクセスでき（ログインなし、ゲスト cookie のみ）、Norman h5ad・go.csv・go_mask・models.ckpt を取得 |
| 環境 | **完了**（`rba-pertadapt`） |
| 分割 | **完了**（公式 `DataSplitter`、seed 1–5） |
| scFoundation+PertAdapt（提案手法）の学習・評価 | **実行不能（計算資源）— ユーザー判断（2026-12-12）により本学習を実施しない**。GPU 計測のみ実施（batch 4 fp32 で動作、1 epoch ≈ 4.7 h、seed 1 で約 97 GPU 時間、5 seed で約 485 GPU 時間） |
| AIDO.Cell+PertAdapt | **未実行**（ModelGenerator への手作業組み込みが必要。今回の範囲外） |
| No-Change（原著比較手法） | **実行済み**（独自再実装だが自明: 原著評価コードに PertAdapt と同じ対照細胞ペアを入力）。seed 1 で報告値とほぼ一致 |
| Linear / GEARS / scGPT / GeneCompass / native scFoundation / native AIDO.Cell | **未実行**（ベースラインのコードは非公開。報告値のみ参照） |
| Additive-Single / Additive-Regression | **実行済み**（公式評価関数に差し込み、seed 1–5、train / train+val） |
| 暫定 Claim Audit | **確定: 判定不能（再現未完了: 提案手法の再現値なし、ユーザー判断により本学習を実施せず）**。報告値参照比較（§6.3、副次）は残す |
| 状態 | **Baseline Audit完了**（加法モデル・No-Change・適用率・報告値参照比較まで。提案手法の再現は行わない） |

## 2. 環境
- `envs/10_PertAdapt.yml` → `rba-pertadapt`（lock: `envs/10_PertAdapt.lock.yml`）: Python 3.12.12, torch 2.9.1+cu130, torch-geometric 2.7.0, scanpy 1.12, anndata 0.12.6, numpy 2.4.2, scipy 1.17.1, scikit-learn 1.8.0, dcor 0.7, local-attention 1.11.2, omegaconf 2.3.0, einops 0.8.2。
- 原著 `environment.yml` との差: (a) **pandas 2.3**（原著 3.0.1。conda-forge の anndata 0.12.6 が pandas<3 を要求し解決不能だったため）、(b) チャネルは conda-forge のみ（原著は tuna ミラーの defaults を含む）、GUI 系パッケージとビルド文字列のピンは削除、(c) torch は PyTorch 公式 cu130 wheel。ドライバ 620.70（CUDA 13.5 対応）、L40S（sm_89）。
- 公式コード: github.com/BaiDing1234/PertAdapt @ 63882d6 を `/data/rba/raw/pertadapt_repo/repo` に clone、作業コピー `/data/rba/runs/10_PertAdapt/code/scFoundation/`。修正は `scripts/papers/10_PertAdapt/official_code.patch`（58 行）:
  1. `gears/model_new.py`: GO mask のハードコードパス `/root/autodl-tmp/data/go_mask_19264.npz` と予測記録先を環境変数で上書き可能に（既定値は元のまま）。
  2. `gears/gears_ddp.py`: test 評価直後に、`compute_metrics` の結果と条件別 pseudobulk（予測・真値）を `rba_test_results.pkl` に保存（評価処理は不変）。加法モデルと同一部分集合で再集計するため。
- 1 GPU 化: 原著は DDP 4 GPU × batch 4 × accumulation 2（実効 32）。1 GPU では `torchrun --nproc_per_node 1`、batch 4 × accumulation 8 で実効 32 を保つ予定（`scripts/papers/10_PertAdapt/run_norman_rba.sh`）。DDP の 4 rank 勾配平均×2 累積と、1 rank の 8 累積は数学的に同じ勾配になるが、`clip_grad_value_` が累積途中の局所勾配に適用される点、validation 指標の rank 平均の取り方（`get_reduced`）が異なる点が残る。**完全再現としては扱わない**。VRAM 実測後に確定する（§5.3）。

## 3. データ（`results/10_PertAdapt/provenance.tsv`）
| データ | 取得元・md5 | 照合結果 |
|---|---|---|
| Norman `gse133344_k562gi_oe_pert227_84986_19264_withtotalcount/perturb_processed.h5ad` | 著者 OneDrive（匿名共有）, md5 c41783c1… | 84,986 細胞 × 19,264 遺伝子、float32、log1p 正規化値（最大 6.55）、227 条件（ctrl 7,275 細胞、単独 101、2 重 125）。論文 Table A1（101 / 125 / 84,986）と一致。**05 scFoundation が figshare から取得した同名 h5ad と X・obs_names・var_names・condition・non_zeros_gene_idx・top-20 DE が完全一致**（ファイルの md5 は異なる。DE の 21 位以降は一部異なる） |
| `models.ckpt`（scFoundation 100M） | 著者 OneDrive backup, md5 626b6c67… | **05 scFoundation が公式 SharePoint から取得した models.ckpt と md5 一致** |
| `go.csv` | 著者 OneDrive, md5 9d241d73… | 05 scFoundation の公式 go.csv と md5 一致 |
| `go_mask_19264.npz` | 著者 OneDrive, md5 ed5961c2… | adapter の注意マスク。照合対象なし |
| `gene2go.pkl` | OneDrive に無い。GEARS Dataverse 6153417（= `pertdata.py` L25 のコメントの URL）, md5 77c9af0c… | scFoundation リポジトリ `GEARS/data/gene2go.pkl` と md5 一致 |
| Fig.3 / Fig.4 の値 | OneDrive `norman_magnitude_mse.csv`, `scaling_trend.pkl` | 今回は未使用 |
- GO フィルタ（`pertdata.py` load）で IER5L（gene2go に無い）を含む `IER5L+ctrl`, `LYL1+IER5L` が除外され、225 条件・84,143 細胞。
- cell graph（`data_pyg/cell_graphs.pkl`, 13 GB）は公式 `create_dataset_file` で作成。各摂動細胞に対照細胞を 1 個ランダムに対応させる（`np.random` に seed 指定なし → **著者の対応とは一致しない**）。PertAdapt・No-Change・加法モデルはすべてこの同じファイルの対照ペアを使う。作成時間 10 分、ピーク RAM 29 GB。

## 4. 分割
- 公式 `gears/data_utils.py` `DataSplitter.split_data`（GEARS simulation split と同じ処理）、`train_gene_set_size=0.75`（argparse 既定値。シェル変数は渡されていない）、`combo_seen2_train_frac=0.75`、train→val は 0.9/0.9。
- 配布スクリプト `run_sh/run_norman.sh` は **seed=1 のみ**。論文は「5 つのランダム分割の平均」（§2.4.3）だが seed 値は記載なし。本監査では 1–5 と仮定して生成（未確認）。
- 公式学習コード経路（`PertData.prepare_split`）で生成した seed 1 と、事前に同じ関数で生成した分割は完全一致。

| seed | train / val / test 条件 | test: seen0 / seen1 / seen2 / unseen single | val: seen1 / seen2 / unseen single |
|---|---|---|---|
| 1 | 99 / 17 / 109 | 10 / 60 / 14 / 25 | 5 / 4 / 8 |
| 2 | 105 / 27 / 93 | 7 / 42 / 19 / 25 | 14 / 5 / 8 |
| 3 | 104 / 24 / 97 | 6 / 48 / 18 / 25 | 11 / 5 / 8 |
| 4 | 102 / 25 / 98 | 11 / 45 / 17 / 25 | 11 / 4 / 8（+seen0 2） |
| 5 | 113 / 16 / 96 | 7 / 46 / 18 / 25 | 2 / 5 / 8（+seen0 1） |

- seed 1 の test 構成（10/60/14/25）は 05 scFoundation 文献監査の値と一致（同一データ・同一分割関数のため）。
- validation の使われ方: 毎 epoch、val の top-20 DE MSE（`mse_de`）が最小の epoch のモデルを保存し、test はその最良モデルで評価（`gears_ddp.py` train, L515–518 付近）。**モデル選択のみ**で、学習データには入らない。論文は "early stopping based on the validation loss" と書くが、コードは 20 epoch 全部回して最良 epoch を選ぶ（StepLR γ=0.5 で毎 epoch lr 半減）。
- 原著定義と実際の train 観測の乖離: seed 1 の seen2 14 条件のうち 5 条件（TBX2+TBX3, CEBPE+FOSB, FOSB+UBASH3B, FOSB+IKZF3, FOSB+OSR2）は構成遺伝子の単独摂動が val 側に移っており train に無い。seed 2–5 では 5 / 5 / 7 / 0 条件。

## 5. 原著再現

### 5.1 区分
- scFoundation+PertAdapt: **実行不能（計算資源）**。L40S 1 枚で seed 1 約 97 GPU 時間（§5.3 の計測）、論文どおり 5 split で約 485 GPU 時間。2026-12-12 のユーザー判断（統括エージェント経由）により、seed 1 を含めて本学習を実施しない。環境・データ・分割・計測までは完了しており、`scripts/papers/10_PertAdapt/run_norman_rba.sh` で再開可能。
- No-Change: **非公開部分の独自再実装**（定義が自明。予測 = 入力の対照細胞。原著評価関数 `compute_metrics` をそのまま使用）。
- その他の比較手法: **原著の報告値を参照した比較**のみ。

### 5.2 Table 1 — No-Change（seed 1、公式評価関数、MSE / Pearson, top-20 DE）
| サブグループ | n | 報告（5 split 平均） | 再現 seed 1 | 相対差 MSE / Pearson | 再現 seed 1–5 平均（SD） |
|---|---|---|---|---|---|
| Overall | 109 | 0.380 / 0.726 | 0.380 / 0.722 | 0.0% / −0.5% | 0.362 (0.041) / 0.753 (0.030) |
| seen 0/2 | 10 | 0.443 / 0.538 | 0.451 / 0.535 | +1.8% / −0.6% | 0.484 / 0.768 |
| seen 1/2 | 60 | 0.413 / 0.679 | 0.412 / 0.677 | −0.3% / −0.3% | 0.403 / 0.702 |
| seen 2/2 | 14 | 0.377 / 0.769 | 0.376 / 0.754 | −0.2% / −2.0% | 0.363 / 0.721 |

- seed 1 の値は全サブグループで報告値と 5% 以内（Pearson seen2 のみ −2.0%）。一方、seed 1–5 平均は報告値から離れる（Overall MSE −4.8%、seen0 Pearson +43%）。**報告値は seed 1 の値に近く、「5 split 平均」が seed 1–5 で計算されたかは疑わしい**（seed 値の違い、あるいは No-Change は 1 split のみの可能性。未確認）。
- No-Change は対照細胞のランダム対応に依存するため、著者の対応とは異なる（それでも差は小さい）。
- 評価の照合: 加法モデル・No-Change の評価は、条件ごとの細胞平均を 1 行として `compute_metrics` に渡した（同関数は条件内の細胞平均だけを使うので数学的に同一）。PertAdapt の学習後には、パッチで保存した条件別 pseudobulk で同じ再集計を行い、ログの値と一致することを確認する予定。

### 5.3 scFoundation+PertAdapt（計測のみ。本学習はユーザー判断により実施せず）
- GPU 計測ジョブ: `tmux 10_profile_bs4` → `scripts/gpu_run.sh 10_PertAdapt profile_bs4_fp32 -- scripts/papers/10_PertAdapt/profile_step.py 4 30 0`（batch 4, fp32, 30 学習ステップ + 5 評価ステップ）。ログ `/data/rba/logs/10_PertAdapt/profile_bs4_fp32.log`。2026-12-10 13:38 投入、GPU キュー待ち。
- 規模: seed 1 の train 45,359 細胞（ctrl 含む）→ batch 4 で 11,340 micro-step/epoch、val 5,301 細胞、test 33,483 細胞。20 epoch。原著は 4 GPU。1 GPU では原著の約 4 倍の時間がかかる。
- 1 回目の計測ジョブ `profile_bs4_fp32`（2026-12-10 22:50Z 開始）は **rc=1 で失敗**: `modules/encoders.py` L17 の `import torchvision` で `ModuleNotFoundError`。原因は環境ファイル作成時に torchvision を落としたこと（原著 `environment.yml` には torchvision 0.24.1+cu130 がある）。`envs/10_PertAdapt.yml` に torchvision==0.24.1+cu130 を追加し、環境へ pip で追加インストール（conda ロック下）、lock を再出力した。原著の実験条件の変更ではない。CPU 上で scFoundation エンコーダの読み込み（`MAEAutobinencoder`, `torch.load` を含む）が通ることを確認してから `profile_bs4_fp32_r2` として再投入した。失敗ジョブのピーク RSS は 42 GB（cell graph 13 GB の読み込みと co-expression ネットワーク計算。brief の常用上限 40 GB をわずかに超えたので記録。空きは 227 GB）。
- **計測結果（`profile_bs4_fp32_r2`, 2026-12-12 02:47–02:49Z, rc=0, ログ `/data/rba/logs/10_PertAdapt/profile_bs4_fp32_r2.log`）**: batch 4・fp32（原著の GPU あたり batch と同じ）で L40S に載る。ピーク VRAM allocated 16.0 GB / reserved 43.4 GB（46 GB 中。キャッシュ込みで余裕は小さい）、ピーク RSS 32.5 GB。学習 1 micro-step（forward+backward+optimizer）中央値 1.395 s、評価 1 step 0.919 s。trainable 98.5M params（scFoundation 本体は凍結）。
  - 見積もり（seed 1）: 学習 11,340 step × 1.395 s = 4.39 h、val 1,326 step × 0.919 s = 0.34 h → **1 epoch ≈ 4.7 h（284 分）**。20 epoch ≈ 95 h、test 評価（8,371 step）≈ 2.1 h → **約 97 GPU 時間**。5 seed で約 485 GPU 時間。checkpoint は full state_dict で約 0.8 GB（推定）。
  - 文献監査の「47 GB fp32」の単純推定より VRAM は小さい（masked MHA が N×N の注意行列を保持しない実装で動いている可能性。未確認）。batch 縮小・混合精度の逸脱は不要。残る逸脱は 1 GPU 化（batch 4 × accumulation 8）のみ。
  - 計測は optimizer を毎 step 実行し DDP ラッパー無しのため、本番の時間はこれよりわずかに短い可能性がある。
- 本番の予定設定: lr **0.01**（配布スクリプトの値。論文本文は 1e-3）。論文の数値を生んだ設定はスクリプト側だと判断する根拠はなく（未確認）、公式スクリプトを優先した（experiment_plan §6.3）。他の論文とコードの差（StepLR、loss×5、L_all の非ゼロ遺伝子限定、val `mse_de` でのモデル選択）はコードどおり。
- 文献監査の VRAM 推定（全遺伝子 masked attention 47 GB fp32 at batch 4）は、`nn.MultiheadAttention` に float マスクを与えた場合に PyTorch 2.9 が memory-efficient SDPA を使えばはるかに小さくなる可能性がある。実測で確認する。batch 4 が載らない場合は batch 縮小 + 累積増 / bf16 を逸脱として記録する。

## 6. Baseline Audit

### 6.1 適用率（`results/10_PertAdapt/applicability_summary_seeds1-5.tsv`, `seed*/applicability.tsv`）
| seed | seen2 条件数 | Single / Regression 適用（train） | 同（train+val） | seen0・seen1・unseen single |
|---|---|---|---|---|
| 1 | 14 | 9 / 9 (64%) | 14 / 14 | 0 件（比較不能） |
| 2 | 19 | 14 / 14 (74%) | 19 / 19 | 0 件 |
| 3 | 18 | 13 / 13 (72%) | 18 / 18 | 0 件 |
| 4 | 17 | 10 / 10 (59%) | 17 / 17 | 0 件 |
| 5 | 18 | 18 / 18 (100%) | 18 / 18 | 0 件 |
- Overall（109 条件, seed 1）に対する適用率は 9/109 = 8%（train）。Overall の加法比較は「適用可能部分集合 = seen2 の適用可能条件」と同じになる。
- `mode="set"`（PertAdapt のモデル入力は遺伝子集合。本データに `ctrl+A` 形式の重複ラベルは無い）。
- Additive-Regression: train のデザイン行列はフルランク（seed 1: 68 パラメータ = ランク 68, train+val 76 = 76）。λ は train 内部 CV で全 seed 0.1（train+val の seed 5 のみ 1.0）。推定可能集合は Additive-Single と一致。

### 6.2 加法モデルの値（公式評価関数、PertAdapt と同じ対照細胞 + 予測シフト）
| 手法 | 情報範囲 | seed 1（n） MSE / Pearson | seed 1–5 平均（SD） MSE / Pearson |
|---|---|---|---|
| Additive-Single | train | 0.033 / 0.876（9） | 0.025 (0.014) / 0.790 (0.065) |
| Additive-Regression | train | 0.019 / 0.879（9） | 0.018 (0.011) / 0.816 (0.068) |
| Additive-Single | train+val | 0.031 / 0.917（14） | 0.025 (0.013) / 0.822 (0.068) |
| Additive-Regression | train+val | 0.018 / 0.920（14） | 0.022 (0.021) / 0.838 (0.065) |
| No-Change（同じ部分集合） | — | 0.326 / 0.730（9, train 適用集合）; 0.376 / 0.754（14） | — |

- 副解析（pseudobulk を直接評価、`per_condition_metrics_direct_seeds1-5.tsv`）でも seen2 の MSE は 0.017–0.025 で同程度。
- 図: `results/10_PertAdapt/figures/` は PertAdapt の再現値が出た後に作成する（`scripts/papers/10_PertAdapt/analyze.py`）。

### 6.3 報告値参照比較（副次。主判定には使わない）
報告 Table 1 の seen2（全 seen2 条件, 5 split 平均）: scFoundation+PertAdapt 0.070 / 0.902、AIDO.Cell+PertAdapt 0.080 / 0.890、最良の原著比較手法 Linear 0.122 / 0.877。
加法モデル（適用可能な seen2 部分集合, seed 1–5 平均）: Additive-Single 0.025 / 0.790、Additive-Regression 0.018 / 0.816（train）。
**MSE では加法モデルが報告値の PertAdapt より約 3–4 倍小さく、Pearson では低い**。ただし部分集合（適用可能条件のみ）・split・対照ペアが異なるため、この並置から順位逆転を主張しない（experiment_plan §8.3）。

### 6.4 評価尺度に関する観察（Phase 4 で扱う。ここでは記録のみ）
- 細胞数の少ない条件（例 FOXA3+FOXL2 97 細胞, CEBPB+CEBPA 50 細胞）では、top-20 DE（全データでの t 検定、|score| 順）が「対照で平均 0.03–0.07、当該条件で全細胞 0」の遺伝子で占められる。真値が定数なので Pearson は NaN → 0 となり、全手法で同じ 0 が入る。Pearson top-20 DE の平均が MSE と異なる序列を示しうる一因。
- 発現値（Δ ではない）での Pearson のため No-Change でも 0.7 前後になる（文献監査 §10 の指摘どおり）。

## 7. 暫定 Claim Audit（2026-12-12 確定）
判定は機械的に適用した（experiment_plan v0.3 §8.3）。提案手法の再現値が無いため、加法モデルとの同一部分集合比較・bootstrap は実施していない（`analyze.py` は未実行のまま保存）。§6.3 の報告値参照比較は副次として残し、主判定には使わない。

| 主張 | 尺度 | サブグループ | 加法モデル | 判定 | 注記 |
|---|---|---|---|---|---|
| C1/C2（Table 1 で全シナリオ最良、seen2 で最大の改善） | MSE, Pearson | seen2 | Additive-Single | **判定不能（再現未完了: 提案手法の再現値なし、ユーザー判断により本学習を実施せず）** | 報告値参照比較では MSE で加法が小さく Pearson で大きい PertAdapt（§6.3）。同一部分集合での比較は未実施 |
| 同上 | MSE, Pearson | seen2 | Additive-Regression | 判定不能（再現未完了: 提案手法の再現値なし、ユーザー判断により本学習を実施せず） | 同上 |
| 同上 | MSE, Pearson | Overall | 両モデル | 判定不能（再現未完了: 提案手法の再現値なし、ユーザー判断により本学習を実施せず）。適用率 8% | 適用可能部分集合は seen2 の適用可能条件と同じ |
| 同上 | MSE, Pearson | seen0, seen1 | 両モデル | **判定不能（加法比較不能）**: 適用 0 件 | — |
| C3（single-gene） | — | — | — | 対象外（多重摂動ではない） | — |
不確かさの方法（判定前に指定）: PertAdapt は 1 split・1 学習 seed のため、split 内で test 条件単位の対応付き bootstrap（10,000 回）と遺伝子クラスター bootstrap（感度）を使う（`analyze.py`）。split 間変動は含まない。提案手法の本学習を実施しないため、この方法は適用していない。

## 8. 問題と対応、未確認事項、ユーザー判断事項
- 問題と対応: (1) 原著 env の pandas 3.0.1 が解決不能 → 2.3（§2）。(2) GO mask のハードコードパス → 環境変数化（パッチ）。(3) gene2go.pkl が配布物に無い → GEARS Dataverse 版（scFoundation と md5 一致）。(4) conda 作成のロック待ちが約 35 分、GPU キュー待ちが継続中。
- 未確認: 5 split の seed 値（No-Change は seed 1 の値が報告値に近い）、著者の対照ペア、lr 0.01（スクリプト）と 1e-3（論文）のどちらで Table 1 を出したか、Linear Model の 2 重摂動への適用法、ベースラインのエポック数・early stopping 規則、Bioinformatics 版 Supplementary。
- ユーザー判断（2026-12-12、統括エージェント経由）: **PertAdapt 本学習は seed 1 を含めて実施しない**（見積もり seed 1 約 97 GPU 時間 / 5 seed 約 485 GPU 時間）。これにより (b) seed 2–5 の学習、(c) AIDO.Cell+PertAdapt も実施しない。`status.json` の `user_decisions` に記録。

## 9. 次の作業
- 本論文の Phase 2/3 は上記の範囲で完了（state: Baseline Audit完了）。GPU ジョブは投入しない。
- 将来、計算資源の判断が変わった場合の再開手順: `scripts/papers/10_PertAdapt/run_norman_rba.sh 1 4 8`（`gpu_run.sh` 経由）→ `eval_additive.py 1 results/10_PertAdapt/seed1 /data/rba/runs/10_PertAdapt/results/seed1_bs4_acc8` → `analyze.py` で同一部分集合比較・bootstrap・図を作り Claim Audit を再判定。
