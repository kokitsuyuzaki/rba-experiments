# 05 scFoundation — Phase 2/3 監査報告（再現・Baseline Audit・暫定 Claim Audit）

- 担当: 論文別サブエージェント / 作成: 2026-12-10
- Notebook: `notebooks/05_scFoundation.ipynb`（kernel `rba-scfoundation`。`scripts/papers/05_scFoundation/build_notebook.py` で生成・nbconvert で実行）
- 結果: `results/05_scFoundation/`（status.json, provenance.tsv, 各 TSV, figures/）
- 文献監査: `docs/literature/05_scFoundation.md`（以下 [LA]）

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 環境構築 | **完了**（`rba-scfoundation`） |
| データ・重み取得 | **完了**（Norman scFoundation 版 figshare md5 一致。重みは公式 SharePoint から匿名取得、sha256 は HF ミラーと一致） |
| 前処理（fork の `new_data_process`、DE 再計算、cell graph 作成） | **完了** |
| 分割 | **完了**。Plot.ipynb のサブグループ件数（seen0 10 / seen1 60 / seen2 14 / unseen_single 25）と**完全一致** |
| GPU 計測（1 step の時間・VRAM） | **実測済み**。GEARS baseline: 1 epoch 6.7 分、計 1.7 GPU h。scFoundation: 1 epoch 353 分、原著設定で計 90.3 GPU h（GI 込み約 94 h）、案 1 で約 50 h |
| GEARS baseline 本学習 | **完了**（2026-12-12T06:55Z rc=0、2.0 GPU h） |
| scFoundation 本学習 | **完了**（原著設定のまま。2026-12-17T03:03Z rc=0、91.8 GPU h。実測見積もり 90.3 h とほぼ一致） |
| Additive-Single / Additive-Regression | **実行済み**（train 主解析、train+val 副解析） |
| 原著評価関数での加法モデル評価 | **実行済み** |
| 原著手法との同一条件比較・Claim 判定 | **実行済み**（§6.2・§7） |
| CPA（Supp. Fig. 6c） | **未実行**（2026-12-17 統括判断で実施しない。§7・§8） |

## 2. 環境

| 項目 | 原著 | RBA |
|---|---|---|
| コード | scFoundation `GEARS/` fork | 同 @ `397631c`（無修正。`/data/rba/raw/scfoundation/repo`、`git status` clean） |
| Python | 3.10.10（Plot.ipynb kernel `gnew`） | 3.10 |
| PyTorch / CUDA | 未記載 | 2.1.2+cu121（L40S sm_89 対応のため） |
| PyG | 未記載 | 2.3.1（fork が使う `torch_geometric.data.DataLoader` が残る最終系列） |
| scanpy | 1.9.1（Reporting Summary） | 1.9.1（matplotlib 3.7 と import 不可のため matplotlib 3.6.3 に固定） |
| cell-gears PyPI | README で依存取得のためにインストール | 未インストール（fork 同梱 `gears/` のみ使用） |

- 環境定義: `envs/05_scFoundation.yml`、ロック: `envs/05_scFoundation.lock.yml`。
- 実行ラッパー `scripts/papers/05_scFoundation/run_fork.py` は `GEARS/train.py` の `main()` と同じ手順で fork を呼び、次だけを追加する: (i) データ処理前の `np.random.seed(0)`（原著は対照細胞割り当てに seed なし）、(ii) `GEARS.train()` 内の test `evaluate()` 結果の保存（monkeypatch で戻り値を保存するだけ）、(iii) 学習後の `GI_predict`（Plot.ipynb cell 40–44 と同じ）、(iv) prep / profile モード。

## 3. データ

| 項目 | 値 | 出典 |
|---|---|---|
| Norman（scFoundation 再処理版） | figshare 24049200 file 44477939、zip 614,079,631 B、md5 `f9c76065…`（figshare 記載と一致）、h5ad sha256 `20a67e0e…` | provenance.tsv |
| shape | 84,986 細胞 × 19,264 遺伝子（float32 CSR）。GO フィルタ後 84,143 細胞、225 条件 | Notebook §6 |
| 遺伝子順 | `OS_scRNA_gene_index.19264.tsv` と完全一致 | Notebook §6 |
| 発現スケール | log1p 正規化値（expm1 の行和 ≈ 9,300。19,264 遺伝子へ制限する前に正規化されたと考えられる。正規化定数は未確認） | Notebook §6 |
| 条件数 | 227（ctrl + 単独 101 + 組合せ 125）。論文の 105 + 131 と不一致（原因未確認、[LA] §5 と同じ） | |
| go.csv | GEARS/README の Dropbox `go.csv.zip`（`data/demo/go.csv`、30,119,337 行）。GEARS dataverse 版 Norman の go.csv とは別物 | provenance.tsv |
| 重み | `models.ckpt` 1,432,587,886 B、sha256 `9f40bf32…`（公式 SharePoint 匿名ゲストリンク。ログインなし。HF `genbio-ai/scFoundation` の LFS oid と一致） | provenance.tsv |

DE 遺伝子（評価対象 top-20）は fork の `get_DE_genes` が test を含む全データで再計算する（原著どおり。加法モデルにも同じ遺伝子を使う。学習・予測には使わない）。

## 4. 分割

- fork の `DataSplitter`（GEARS simulation、seed 1、train_gene_set_size 0.75、combo_seen2_train_frac 0.75）。
- **重要な発見**: `train.py` の初回実行パス（`load()` 失敗 → `new_data_process`）では GO フィルタ前の 227 条件で分割され、test は seen0 10 / seen1 55 / seen2 15 / unseen 26 となり Plot.ipynb と一致しない。
  2 回目以降の `load()` パス（GO フィルタで `LYL1+IER5L`, `IER5L+ctrl` を除く 225 条件）で作ると **10 / 60 / 14 / 25（計 109）で完全一致**した。原著の数値は後者の分割によると判断し、後者を使用した（前者は `/data/rba/processed/05_scFoundation/data/splits_firstrun_unfiltered_NOT_USED/` に保存、不使用）。
- train / val / test 条件数: Notebook §7 `split_tab`（train 99 + ctrl、val 17、test 109）。分割 pkl の sha256 は `results/05_scFoundation/split_meta.json`。
- validation の使われ方（fork `gears/gears.py` `GEARS.train`）: 各 epoch 後に val の `mse_de` を計算し、最小 epoch のモデルを test 評価に使う（モデル選択のみ。early stopping なし、学習損失には不使用）。

### 加法モデルの適用可能性（`results/05_scFoundation/applicability.tsv`）
| サブグループ（原著定義） | n | Single 適用（train） | Regression 推定可能（train） | Single / Regression（train+val） |
|---|---|---|---|---|
| combo_seen2 | 14 | 9（64%） | 9（64%） | 14 / 14（100%） |
| combo_seen1 | 60 | 0 | 0 | 0 / 0 |
| combo_seen0 | 10 | 0 | 0 | 0 / 0 |
| unseen_single | 25 | 0 | 0 | 0 / 0 |

- combo_seen2 のうち 5 件（TBX2+TBX3, CEBPE+FOSB, FOSB+UBASH3B, FOSB+IKZF3, FOSB+OSR2）は、構成遺伝子（FOSB、TBX2/3 等）の単独摂動が第 2 段階で val に移ったため、train に単独も組合せも存在しない（原著の「seen2」定義と実際の学習観測が一致しない。`applicability_per_condition_train.tsv`）。GEARS/scFoundation モデル自身もこれらの遺伝子の摂動を学習で観測していない。
- train の設計行列: 条件 100、パラメータ 68、ランク 68（フルランク）。train+val: 76 / 76。

## 5. 原著再現

### 5.1 報告値
本文・SI に数値表なし。Plot.ipynb（著者の保存出力）から取得:
- 印字値: test 全体 `mse_de` scFoundation 0.18269 / baseline 0.23348、全遺伝子 `mse` 0.00869 / 0.00318、magnitude PCC 0.184（p=0.094）/ 0.088（p=0.425）、synergy top-20 重なり 7 / 5、suppressor 3 / 1。
- Fig. 5b/5c のサブグループ値: 保存 PNG（cell 28/36）を `scripts/papers/05_scFoundation/digitize_bars.py` で読み取り（y 軸目盛で線形較正、±1px ≈ ±0.0011 MSE）。読み取り値のサブグループ加重平均は scFoundation 0.1832 / baseline 0.2340 で印字値 0.1827 / 0.2335 と一致。

| 尺度 | サブグループ | scFoundation（報告） | GEARS baseline（報告） |
|---|---|---|---|
| MSE top-20 DE（Fig. 5b） | unseen_single | 0.191 | 0.224 |
| | combo_seen2 | 0.113 | 0.160 |
| | combo_seen1 | 0.188 | 0.253 |
| | combo_seen0 | 0.234 | 0.248 |
| frac_in_range_45_55（Fig. 5c） | unseen_single | 0.084 | 0.063 |
| | combo_seen2 | 0.117 | 0.071 |
| | combo_seen1 | 0.056 | 0.036 |
| | combo_seen0 | 0.067 | 0.040 |

（全行: `results/05_scFoundation/reported_values.tsv`）

### 5.2 再現値（公式実装による再現。GEARS baseline 2026-12-12 rc=0 / scFoundation 2026-12-17 rc=0、いずれも seed 1 の 1 run）
| 図 | 尺度 | サブグループ | 手法 | 報告値 | 再現値 | 差 | 相対差 | 5%内 | 10%内 | 20%内 |
|---|---|---|---|---|---|---|---|---|---|---|
| Fig5b | mse_de | unseen_single | scFoundation | 0.1910 | 0.1912 | +0.0002 | +0.1% | ○ | ○ | ○ |
| Fig5c | frac_in_range_45_55 | unseen_single | scFoundation | 0.0842 | 0.0703 | -0.0139 | -16.5% | × | × | ○ |
| Fig5b | mse_de | combo_seen2 | scFoundation | 0.1129 | 0.1273 | +0.0144 | +12.7% | × | × | ○ |
| Fig5c | frac_in_range_45_55 | combo_seen2 | scFoundation | 0.1171 | 0.1162 | -0.0009 | -0.8% | ○ | ○ | ○ |
| Fig5b | mse_de | combo_seen1 | scFoundation | 0.1876 | 0.2018 | +0.0142 | +7.6% | × | ○ | ○ |
| Fig5c | frac_in_range_45_55 | combo_seen1 | scFoundation | 0.0560 | 0.0430 | -0.0130 | -23.3% | × | × | × |
| Fig5b | mse_de | combo_seen0 | scFoundation | 0.2335 | 0.2369 | +0.0034 | +1.4% | ○ | ○ | ○ |
| Fig5c | frac_in_range_45_55 | combo_seen0 | scFoundation | 0.0672 | 0.0577 | -0.0095 | -14.1% | × | × | ○ |
| Fig5b | mse_de | all_test | scFoundation | 0.1827 | 0.1930 | +0.0103 | +5.7% | × | ○ | ○ |
| NB17/21 | mse_all_genes | all_test | scFoundation | 0.0087 | 0.0092 | +0.0005 | +5.9% | × | ○ | ○ |
| Fig5e | mag_pearson | all_test_combos(84) | scFoundation | 0.1837 | 0.2476 | +0.0638 | +34.7% | × | × | × |
| Fig5f | synergy_top20_overlap | all_test_combos(84) | scFoundation | 7.0000 | 8.0000 | +1.0000 | +14.3% | × | × | ○ |
| Fig5f | suppressor_bottom20_overlap | all_test_combos(84) | scFoundation | 3.0000 | 3.0000 | +0.0000 | +0.0% | ○ | ○ | ○ |
| Fig5b | mse_de | unseen_single | GEARS (baseline) | 0.2243 | 0.2234 | -0.0009 | -0.4% | ○ | ○ | ○ |
| Fig5c | frac_in_range_45_55 | unseen_single | GEARS (baseline) | 0.0629 | 0.0523 | -0.0106 | -16.8% | × | × | ○ |
| Fig5b | mse_de | combo_seen2 | GEARS (baseline) | 0.1600 | 0.1581 | -0.0019 | -1.2% | ○ | ○ | ○ |
| Fig5c | frac_in_range_45_55 | combo_seen2 | GEARS (baseline) | 0.0714 | 0.0787 | +0.0073 | +10.2% | × | × | ○ |
| Fig5b | mse_de | combo_seen1 | GEARS (baseline) | 0.2530 | 0.2504 | -0.0026 | -1.0% | ○ | ○ | ○ |
| Fig5c | frac_in_range_45_55 | combo_seen1 | GEARS (baseline) | 0.0364 | 0.0308 | -0.0056 | -15.3% | × | × | ○ |
| Fig5b | mse_de | combo_seen0 | GEARS (baseline) | 0.2484 | 0.2486 | +0.0002 | +0.1% | ○ | ○ | ○ |
| Fig5c | frac_in_range_45_55 | combo_seen0 | GEARS (baseline) | 0.0401 | 0.0467 | +0.0066 | +16.5% | × | × | ○ |
| Fig5b | mse_de | all_test | GEARS (baseline) | 0.2335 | 0.2322 | -0.0013 | -0.5% | ○ | ○ | ○ |
| NB17/21 | mse_all_genes | all_test | GEARS (baseline) | 0.0032 | 0.0026 | -0.0006 | -18.3% | × | × | ○ |
| Fig5e | mag_pearson | all_test_combos(84) | GEARS (baseline) | 0.0881 | 0.0770 | -0.0111 | -12.6% | × | × | ○ |
| Fig5f | synergy_top20_overlap | all_test_combos(84) | GEARS (baseline) | 5.0000 | 3.0000 | -2.0000 | -40.0% | × | × | × |
| Fig5f | suppressor_bottom20_overlap | all_test_combos(84) | GEARS (baseline) | 1.0000 | 1.0000 | +0.0000 | +0.0% | ○ | ○ | ○ |

**順位の一致**: 13 比較のうち 13 件で報告値と再現値の優劣が一致。

相対差 |Δ|≤20% は 23/26 件（88%）、≤10% は 13/26、≤5% は 10/26。
全行: `results/05_scFoundation/repro.tsv`。

### 5.3 計算量（GPU 計測 2026-12-10T22:45–22:50Z、ログ `/data/rba/logs/05_scFoundation/profile.log`）
**GEARS baseline（実測、`/data/rba/runs/05_scFoundation/profile_gears_baseline/profile.json`）**: batch 30、train 1,511 / val 177 / test 1,117 batch。
学習 step 0.219 s、評価 step 0.042 s（中央値、20 step）→ 1 epoch ≈ **6.7 分**（学習 5.5 分 + fork の毎 epoch の train/val 再評価 1.2 分）、15 epoch + test 評価 ≈ **1.7 GPU 時間**（GI_predict を加えて 2 h 未満の見込み）。
ピーク VRAM 6.5 GB（reserved 7.7 GB）、計測時 RSS 32 GB。本学習では `evaluate(train)` が 45,359 細胞 × 19,264 遺伝子の pred/truth（float32 各 3.5 GB、stack 時に一時的に倍）を保持するため、**RAM ピークは 45–50 GB 程度と推定**（未実測）。チェックポイント（hidden 128）は数十 MB 程度（未実測）。

**scFoundation（再計測で実測、2026-12-12T04:52–04:55Z、ログ `/data/rba/logs/05_scFoundation/profile_scfoundation.log`、`/data/rba/runs/05_scFoundation/profile_scfoundation/profile.json`）**
初回計測（2026-12-10）は `ModuleNotFoundError: local_attention`（環境定義の漏れ）で失敗した。`local-attention==1.4.4` を追加し、`profile_both.sh` が最後のコマンドの rc しか返さない問題も `set -e` で修正して再計測した。
- 学習 step（batch 6、frozen encoder forward + GEARS forward/backward）: **1.365 s**、評価 step（batch 6 forward）: **1.289 s**（中央値、各 20 step）。encoder forward が支配的。
- 1 epoch（原著設定。fork は毎 epoch に train 全体と val を再評価）: 7,559 × 1.365 s + (7,559 + 884) × 1.289 s ≈ **353 分（5.9 h）**。
- **原著設定の総 GPU 時間**: 15 epoch 88.3 h + test 評価 2.0 h = **90.3 h**。学習後の GI_predict（84 組 + 単独、各 300 対照細胞）を加えると**約 93–94 h**（GI 部分は評価 step からの推定）。
- **案 1（train 再評価を省略）適用時**: 1 epoch ≈ 7,559 × 1.365 + 884 × 1.289 s ≈ 191 分 → 15 epoch 47.7 h + test 2.0 h ≈ **49.7 h**（GI 込みで約 53 h）。
- VRAM: ピーク allocated **28.5 GB**、reserved **44.5 GB**（L40S 46 GB の 97%）。断片化による OOM の余地は小さい（発生時は `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` の設定が候補。数値は変わらない）。
- RAM: 計測時 RSS 32.0 GB。本学習では `evaluate(train)` が 45,359 細胞 × 19,264 遺伝子の pred/truth（各 3.5 GB、stack 時に一時的に倍）を保持するため、**ピーク 45–55 GB と推定**（未実測。案 1 では train 再評価がないので 40 GB 前後）。初回失敗時の RSS 43.8 GB は失敗前のデータ読み込み段階の値で、再計測では 32.0 GB だった（差の原因は未確認）。
- チェックポイント: `model.pt` は frozen の scFoundation（119.3 M パラメータ）を含む state_dict なので **約 0.6 GB** と推定（未実測）。

**縮小案（いずれも逸脱。採用はユーザー/統括の承認後）**
1. **毎 epoch の train 全体再評価を省略**（fork `GEARS.train` の `evaluate(train_loader)`。結果は log 出力のみでモデル選択に不使用）。評価 forward の約 9 割（7,559/8,443 step）を削減。学習・モデル選択は不変だが、train_loader（shuffle=True）の反復を 1 回減らすため torch 乱数列が変わり、以降のミニバッチ順が原著と異なる（軽微な逸脱）。
2. **scFoundation 埋め込みのキャッシュ**: 本体は frozen・eval モードで、埋め込みは入力の対照細胞（≤7,275 個）だけで決まる。fp32 で約 287 GB（fp16 で約 143 GB）を `/data` に保存すれば、学習時の encoder forward を読み込みに置き換えられる（fp32 なら数値は同一、fork へのパッチが必要）。I/O 律速となるため効果は要計測。
3. **混合精度（bf16 autocast）で encoder forward**: 数値が変わる逸脱。
4. **epoch 数の削減**（例 5 epoch。StepLR γ=0.5/epoch で 6 epoch 目以降の lr は初期値の 1/32 以下）: 原著設定からの実質的な逸脱であり、主解析には推奨しない。
推奨: 実測の原著設定は約 94 h（100 h 未満）なので、原著設定のままの実行を第一候補とする。GPU 占有を短縮する必要がある場合のみ案 1（約 53 h）を逸脱として採用する。

### 5.3.1 ユーザー判断（2026-12-12、統括経由）
- scFoundation 本学習は**原著設定のまま**実施（約 94 GPU h）。案 1（train 再評価の省略）は**不採用**。投入は `scripts/gpu_run_heavy.sh` 経由。
- OOM 対策として `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` を最初から付与（CUDA メモリアロケータの設定のみで、計算結果の数値は変わらない。逸脱には当たらない設定として記録）。
- 2026-12-10: scFoundation 再計測と GEARS baseline 本学習の投入を統括が承認。

### 5.4 逸脱（`results/05_scFoundation/deviations.tsv`）
1. torch/PyG/CUDA 版（原著未記載）。2. cell-gears PyPI 未インストール。3. `np.random.seed(0)`（原著は seed なしなので、対照細胞の割り当ては原著と同一にはならない）。4. 分割は GO フィルタ後パスで作成（§4）。
5. GEARS baseline は Plot.ipynb のモデルパス（hidden 128 / epochs 15 / batch 30 / lr 既定 1e-3）に合わせた。`run_singlecell_norman.sh` の epochs 20 / batch 10 とは異なる。
6. scFoundation の epochs は 15（論文・`run_singlecell_maeautobin-0.1B-res0-norman.sh`・NB パスすべて 15。「run script は 20」は baseline 用 run_sh の値）。
7. `GI_genes_file` は `GEARS/gears/genes_with_hi_mean.npy` を明示（既定は cwd 相対）。
8. fork は baseline（hidden 128, lr 1e-3）と scFoundation（hidden 512, lr 0.01, 実効 batch 30）で容量・最適化条件が異なる（原著どおり再現。比較の公平性は Phase 4 の論点）。

## 6. Baseline Audit

### 6.1 加法モデルの設定
- 発現空間: fork の 19,264 遺伝子 log1p 値。摂動平均から推定。mode=`set`（`ctrl+A` ラベルなし。GEARS は順序を区別しない）。
- 対照: train に属する（`DataSplitter` が ctrl を train に入れる）。
- Additive-Regression の λ: train 内部 5-fold CV（多重摂動で fold）→ train / train+val とも λ=0.1（`additive_regression_fit.json`）。
- 原著評価関数（`gears/inference.py` `compute_metrics`, `deeper_analysis`）に、各 test 摂動の全細胞へ加法の平均予測を並べた per-cell 形式で入力（これらの尺度は予測の細胞平均だけに依存するので値は変わらない）。

### 6.2 結果（原著尺度、combo_seen2 の適用可能条件。全手法を同一条件集合で再集計）
| 情報範囲 | 尺度 | 部分集合 | n | Additive-Single | Additive-Regression | scFoundation | GEARS baseline |
|---|---|---|---|---|---|---|---|
| train | mse_de ↓ | Additive-Single 適用可 | 9/14 | 0.0321 | — | 0.0784 | 0.0929 |
| train | mse_de ↓ | Additive-Regression 適用可 | 9/14 | — | 0.0184 | 0.0784 | 0.0929 |
| train | frac_in_range_45_55 ↑ | Additive-Single 適用可 | 9/14 | 0.3750 | — | 0.1492 | 0.0793 |
| train | frac_in_range_45_55 ↑ | Additive-Regression 適用可 | 9/14 | — | 0.4095 | 0.1492 | 0.0793 |
| — | mse_de ↓ | combo_seen2 全条件（原著手法のみ） | 14 | — | — | 0.1273 | 0.1581 |
| train+val | mse_de ↓ | Additive-Single 適用可 | 14/14 | 0.0303 | — | 0.1273 | 0.1581 |
| train+val | mse_de ↓ | Additive-Regression 適用可 | 14/14 | — | 0.0172 | 0.1273 | 0.1581 |
| train+val | frac_in_range_45_55 ↑ | Additive-Single 適用可 | 14/14 | 0.3786 | — | 0.1162 | 0.0787 |
| train+val | frac_in_range_45_55 ↑ | Additive-Regression 適用可 | 14/14 | — | 0.3371 | 0.1162 | 0.0787 |

（frac_in_range_45_55 は top-20 DE がすべて 0 の条件（FOXA3+FOXL2）で原著コードが値を返さないため、その条件を除いた平均。）

**報告値参照比較（§6.4、副次）**: `results/05_scFoundation/reported_reference_comparison.tsv`。報告値は図からの読み取りであり、主判定は上表（再現値どうしの同一部分集合比較）で行う。

- combo_seen1 / combo_seen0 / unseen_single: 適用可能 0 件 → 「判定不能（加法比較不能）」。
- 図: `results/05_scFoundation/figures/fig5b_with_additive.png`, `fig5c_with_additive.png`（左: 報告値、右: combo_seen2 の適用可能部分集合で全手法を再集計）。原著 PNG: `figures/original_plot_ipynb/`。

### 6.3 GI magnitude（Fig. 5e/5f）
- Additive-Single: δ_ab = δ_a + δ_b が恒等的に成立し、mag ≡ √2（数値誤差 1e-5 以内）→ PCC は**定義不能**。
- Additive-Regression: 予測 single = μ̂+β̂、ctrl は観測平均なので mag は 1.07–1.32 でわずかに変動。PCC（真値 mag との）: train 9 組 r=−0.57（p=0.11）、train+val 14 組 r=−0.08（p=0.80）。部分集合の PCC であり原著（84 組）と直接比較しない。
- Fig. 5f（top/bottom-20 との重なり）: 適用可能 9–14 組 < 20 で定義が成立しない。
（`results/05_scFoundation/gi_magnitude.tsv`）

### 6.4 不確かさ（§7）
split 1・学習 1 run（原著と同じ）。test 条件単位の対応付き bootstrap（10,000 回）を主、遺伝子クラスター bootstrap を感度解析とする（事前指定、Notebook §11.1）。学習乱数の変動は推定できない。combo_seen2 の適用可能条件は train で 9、train+val で 14 と少なく、CI は広い。

| 情報範囲 | 尺度 | 加法モデル | n | Δ=M(A)−M(D)（大きいほど原著有利） | 95% CI（条件 bootstrap） | 95% CI（遺伝子クラスタ） |
|---|---|---|---|---|---|---|
| train | mse_de | Additive-Single | 9 | -0.0463 | [-0.0802, -0.0082] | [-0.1052, +0.0390] |
| train | mse_de | Additive-Regression | 9 | -0.0600 | [-0.0898, -0.0271] | [-0.1048, +0.0110] |
| train | frac_in_range_45_55 | Additive-Single | 8 | -0.2258 | [-0.4865, -0.0338] | [-0.7045, +0.0588] |
| train | frac_in_range_45_55 | Additive-Regression | 8 | -0.2603 | [-0.5107, -0.0629] | [-0.7139, +0.0479] |
| train+val | mse_de | Additive-Single | 14 | -0.0970 | [-0.1782, -0.0319] | [-0.2552, -0.0032] |
| train+val | mse_de | Additive-Regression | 14 | -0.1101 | [-0.1913, -0.0463] | [-0.2728, -0.0207] |
| train+val | frac_in_range_45_55 | Additive-Single | 13 | -0.2624 | [-0.4670, -0.0945] | [-0.5881, -0.0141] |
| train+val | frac_in_range_45_55 | Additive-Regression | 13 | -0.2209 | [-0.3894, -0.0783] | [-0.5630, +0.0137] |

全行（他サブグループ・GEARS baseline との差を含む）: `results/05_scFoundation/paired_differences.tsv`。

### 6.5 退化条件（top-20 DE がすべてゼロ）の扱い — Phase 4 疑義への回答（2026-12-22）

**事実**: test 109 条件のうち **15 条件**で、`rank_genes_groups_cov_all` の上位 20 DE 遺伝子が**その条件の全細胞で厳密に 0**（`degenerate_de_check.tsv`: `n_de_nonzero=0`、`truth_de_mean_std=0`、`n_de_idx=20` なので遺伝子名の不一致ではない）。内訳: combo_seen1 10、combo_seen0 3、combo_seen2 1（FOXA3+FOXL2）、unseen_single 0。該当 15 条件は細胞数 49–97 と少なく、対照での発現も低い（上位 DE 遺伝子の ctrl 平均 0.02–0.23）。`rank_genes_groups`（rankby_abs）が「対照で低発現 → その条件で完全にゼロ」の遺伝子を上位に選ぶために生じる。データセット全体でゼロの遺伝子は選ばれていない（0/20）。

**0.0 は原著コードの挙動**（当方の集計によるものではない）:
- `pearson_de`: `gears/inference.py` `compute_metrics` L103–106 — `val = pearsonr(...)[0]; if np.isnan(val): val = 0`。真値側が定数 0 なので `pearsonr` が NaN を返し、**0 に置換されて平均に含まれる**。
- `frac_in_range_45_55`: `gears/inference.py` `deeper_analysis` L441–445 — `nonzero_des` が空のとき `pass` で**キーが書かれない**。本 Notebook はこれを NaN として扱い、平均から除外している（§6.2 の注記）。
- 原著自身も同じ状態で集計していた: [NB] cell 68 の保存出力に `JUN+CEBPB`・`CEBPB+CEBPA`・`JUN+CEBPA` が `pearson_de = 0.000000`（baseline・scFoundation とも）、`mse_de` 0.0259 / 0.0052 / 0.0141 と表示されている。

**疑義 2（FOXA3+FOXL2 の mse_de が 1–2 桁小さい）**: 同じ原因。真値が全遺伝子 0 なので、0 に近い予測ほど MSE が小さくなる（Additive-Single 0.00048 / Additive-Regression 0.00047 / GEARS 0.00137 / scFoundation 0.00964）。**手法の良否ではなく、評価対象遺伝子が退化していることの反映**である。15 条件すべてで同様に MSE は小さくなり、原著尺度の平均を下げる方向に働く。

**除外した場合の影響**（`degenerate_de_impact.tsv`。原著条件は「0 として含める」なので主解析は変更しない）:

| 手法 | サブグループ | mse_de（15 条件を含む=原著条件） | 同（除外） | pearson_de（含む） | 同（除外） |
|---|---|---|---|---|---|
| scFoundation | all_test (109→94) | 0.1930 | 0.2199 | 0.7859 | 0.9113 |
| GEARS baseline | all_test (109→94) | 0.2322 | 0.2681 | 0.7711 | 0.8941 |
| scFoundation | combo_seen2 (14→13) | 0.1273 | 0.1363 | 0.8593 | 0.9254 |
| GEARS baseline | combo_seen2 (14→13) | 0.1581 | 0.1702 | 0.8518 | 0.9173 |

除外すると両手法とも MSE は増え pearson_de は上がるが、**scFoundation < GEARS の大小関係は全サブグループで不変**。`repro.tsv` の報告値照合は原著条件（0 を含む）で行っており、報告値（図・[NB] の印字値）も同じ扱いなので、照合には除外版を使わない。

**主解析（MSE top-20 DE, combo_seen2）の判定への影響**: 退化条件は combo_seen2 に 1 件（FOXA3+FOXL2）のみ。除外しても 4 組合せ（Additive-Single / Additive-Regression × train / train+val）すべてで対応 bootstrap 95% CI は 0 未満のままで、**判定は「逆転」で変わらない**（`degenerate_de_claim_sensitivity.tsv`。例: train・Additive-Single vs scFoundation Δ −0.0463 [−0.0802, −0.0082] → 除外後 −0.0509 [−0.0871, −0.0076]）。したがって §7 の暫定 Claim Audit は変更しない。

**記録**: 追加ファイル `degenerate_de_check.tsv`（条件別診断）、`degenerate_de_impact.tsv`（0 扱い vs 除外の平均）、`degenerate_de_claim_sensitivity.tsv`（判定の感度）。スクリプト `scripts/papers/05_scFoundation/degenerate_de_check.py`。既存ファイルは上書きしていない。
**限界**: この 15 条件では top-20 DE 上の MSE・pearson が手法の予測性能をほとんど反映しない。原著尺度の設計上の問題として Phase 4（Metric Audit）で扱うべき事項であり、本 Phase 3 では原著条件のまま集計している。

## 7. 暫定 Claim Audit（experiment_plan v0.3 §8.3 を機械的に適用）
A = scFoundation（再現値）、B* = GEARS baseline（再現値）、D = 各加法モデル。比較は D の適用可能条件集合上で、全手法を同一条件で再集計した値による。

| Claim | 尺度 | サブグループ | 情報範囲 | 加法モデル | n | 判定 | 点推定での順位逆転 |
|---|---|---|---|---|---|---|---|
| C1 | mse_de | combo_seen2 | train | Additive-Single | 9 | 逆転 | あり |
| C1 | mse_de | combo_seen2 | train | Additive-Regression | 9 | 逆転 | あり |
| C2 | frac_in_range_45_55 | combo_seen2 | train | Additive-Single | 9 | 逆転 | あり |
| C2 | frac_in_range_45_55 | combo_seen2 | train | Additive-Regression | 9 | 逆転 | あり |
| C3 | mag_pearson | test combos | train | Additive-Single | 9 | 判定不能（評価尺度が加法モデルに定義不能） | — |
| C4 | top20 GI overlap | test combos | train | Additive-Single | 9 | 判定不能（評価尺度が加法モデルに定義不能） | — |
| C3 | mag_pearson | test combos | train | Additive-Regression | 9 | 副解析表 gi_magnitude.tsv 参照（主判定は未定義: 部分集合 PCC） | — |
| C4 | top20 GI overlap | test combos | train | Additive-Regression | 9 | 判定不能（加法比較不能） | — |
| C1 | mse_de | combo_seen2 | train+val | Additive-Single | 14 | 逆転 | あり |
| C1 | mse_de | combo_seen2 | train+val | Additive-Regression | 14 | 逆転 | あり |
| C2 | frac_in_range_45_55 | combo_seen2 | train+val | Additive-Single | 14 | 逆転 | あり |
| C2 | frac_in_range_45_55 | combo_seen2 | train+val | Additive-Regression | 14 | 逆転 | あり |
| C3 | mag_pearson | test combos | train+val | Additive-Single | 14 | 判定不能（評価尺度が加法モデルに定義不能） | — |
| C4 | top20 GI overlap | test combos | train+val | Additive-Single | 14 | 判定不能（評価尺度が加法モデルに定義不能） | — |
| C3 | mag_pearson | test combos | train+val | Additive-Regression | 14 | 副解析表 gi_magnitude.tsv 参照（主判定は未定義: 部分集合 PCC） | — |
| C4 | top20 GI overlap | test combos | train+val | Additive-Regression | 14 | 判定不能（加法比較不能） | — |
| C1/C2 | 同 | combo_seen1 / combo_seen0 / unseen_single | train・train+val | 両方 | 0 | 判定不能（加法比較不能） | — |

- C3（Fig. 5e, mag PCC）: Additive-Single は mag ≡ √2 で PCC 定義不能。Additive-Regression は部分集合でのみ計算可能（`gi_magnitude.tsv`、副解析）。
- C4（Fig. 5f）: 適用可能条件が 20 未満で top/bottom-20 の定義が成立しない。
- C5（Supp. Fig. 6c, CPA）: **今回は再現しない**（2026-12-17 統括判断。GPU 時間の優先順位による）。判定は「判定不能（再現不能: 未実行）」として分母に残す。
- 判定は Phase 3 時点の暫定（Phase 4 の副解析・レビュー後に確定）。同等性は主張しない。
- 退化条件（top-20 DE が全ゼロ、combo_seen2 に 1 件）を除外しても C1 の判定は「逆転」のまま（§6.5）。

## 8. 問題と対応・未確認事項・ユーザー判断事項
- **分割パスの不一致**（§4）: 原著 train.py 初回実行で作られる分割は図の件数と一致しない。図に一致する GO フィルタ後の分割を採用（逸脱ではなく、原著の数値を生んだ分割の特定。Notebook §3 に記録）。
- **評価遺伝子に test 情報を使用**（原著の DE 計算）: 原著どおり全手法共通に適用。
- **計算量**: scFoundation 本学習は原著設定で実測 90.3 GPU h（GI 込み約 94 h、約 4 日）、案 1 で約 50 h。§5.3 の縮小案を参照。GPU 1 枚を長時間占有するため、投入順序は統括エージェントの判断が必要。
- **RAM**: fork は 13 GB の `cell_graphs.pkl` を読み込む（計測時 RSS: baseline 32 GB、scFoundation 43.8 GB）。学習中は各 epoch に train/val 全細胞の予測を CPU に保持するため、baseline 45–50 GB、scFoundation 55–60 GB と推定（40 GB 超、100 GB 以内）。
- **環境の不備**: `local-attention` が環境に入っておらず scFoundation の計測が失敗した。1.4.4 を追加（yml・lock 更新）。
- CPA（Supp. Fig. 6c）は未実行（2026-12-17 統括判断で今回は実施しない）。Claim C5 は「判定不能（再現不能: 未実行）」として分母に残す。
- **退化条件**: test 109 条件中 15 条件で top-20 DE がすべてゼロ（§6.5）。原著コードは pearson_de を 0 に置換し、frac_in_range は値を書かない。原著も同じ状態で集計していた（[NB] cell 68）。主解析の判定は不変。
- 未確認: 原著の torch/PyG/CUDA 版、対照細胞割り当て（seed なし）、出版版 Methods（購読制）、Fig. 5b/5c の正確な数値（図読み取りのみ）、摂動数 236 vs 227 の理由。
- **ユーザー判断事項**: (1) scFoundation 本学習: 2026-12-12 に原著設定での実施が決定済み（§5.3.1）。(2) 学習中の RAM が 40 GB を超える見込み（実測後に status.json へ記録して実行予定、上限 100 GB 以内の見込み）。(3) CPA（Supp. Fig. 6c）の再現: 2026-12-17 に「実施しない」と統括が判断（GPU 時間の優先順位）。

## 9. 次の作業
1. （完了）GPU ジョブ完了後の Notebook 再実行、§5.2・§6.2・§6.4・§7 の記入。
2. （提供可能）07 AIDO.Cell へ GEARS baseline の予測を提供（`/data/rba/runs/05_scFoundation/gears_baseline_seed1/`: `config.pkl`, `model.pt`, `params.csv`, `test_res_best/`, `gi_best/`。設定は `scripts/papers/05_scFoundation/train_gears_baseline.sh`）。
