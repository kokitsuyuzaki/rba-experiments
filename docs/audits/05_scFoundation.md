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
| GEARS baseline 本学習 | **実行中**（統括承認済み。tmux `05_gears_base`、2026-12-12T04:55Z 開始、約 2 GPU h） |
| scFoundation 本学習 | **投入済み・実行待ち/実行中**（2026-12-12 ユーザー判断で原著設定のまま実施。`gpu_run_heavy.sh` 経由、tmux `05_scf_main`、約 94 GPU h） |
| Additive-Single / Additive-Regression | **実行済み**（train 主解析、train+val 副解析） |
| 原著評価関数での加法モデル評価 | **実行済み** |
| 原著手法との同一条件比較・Claim 判定 | **未実行**（原著手法の学習完了待ち。判定は「判定保留」） |
| CPA（Supp. Fig. 6c） | **未実行**（範囲外。§8） |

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

### 5.2 再現値
**未実行**。GPU 計測ジョブが共有キューで待機中のため、本学習は未投入（brief §2-7: 計測前の長時間ジョブ投入はしない）。再現区分（§6.2）は現時点で付けない。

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

### 6.2 結果（原著尺度、combo_seen2 の適用可能条件）
| 情報範囲 | 尺度 | n | Additive-Single | Additive-Regression | scFoundation（同一部分集合） | GEARS（同一部分集合） |
|---|---|---|---|---|---|---|
| train（主） | MSE top-20 DE ↓ | 9/14 | 0.0321 | 0.0184 | 未実行（GPU キュー待ち） | 未実行（GPU キュー待ち） |
| train（主） | frac_in_range_45_55 ↑ | 9/14 | 0.375 | 0.410 | 未実行（GPU キュー待ち） | 未実行（GPU キュー待ち） |
| train+val（副） | MSE top-20 DE ↓ | 14/14 | 0.0303 | 0.0172 | 未実行（GPU キュー待ち） | 未実行（GPU キュー待ち） |
| train+val（副） | frac_in_range_45_55 ↑ | 14/14 | 0.379 | 0.337 | 未実行（GPU キュー待ち） | 未実行（GPU キュー待ち） |

（frac_in_range_45_55 は top-20 DE がすべて 0 の条件（FOXA3+FOXL2）で原著コードが値を返さないため NaN を除いた平均。）

**報告値参照比較（§6.4、副次）**: train+val の適用集合は combo_seen2 の全 14 条件であり、原著の報告値（Fig. 5b の combo_seen2 棒）と**同じ条件集合**である。
報告値 MSE: scFoundation 0.113、GEARS 0.160 に対し、Additive-Single 0.030、Additive-Regression 0.017（いずれも train+val 推定）。frac_in_range: 報告 0.117 / 0.071 に対し 0.379 / 0.337。
ただし (a) 報告値は図からの読み取り、(b) 加法モデルは val の発現値を使った感度解析スコープ（原著手法は val をモデル選択にのみ使用）であり、主判定ではない。主判定は再現値どうしの同一条件比較で行う。

- combo_seen1 / combo_seen0 / unseen_single: 適用可能 0 件 → 「判定不能（加法比較不能）」。
- 図: `results/05_scFoundation/figures/fig5b_with_additive.png`, `fig5c_with_additive.png`（左: 報告値、右: combo_seen2 の適用可能部分集合）。原著 PNG: `figures/original_plot_ipynb/`。

### 6.3 GI magnitude（Fig. 5e/5f）
- Additive-Single: δ_ab = δ_a + δ_b が恒等的に成立し、mag ≡ √2（数値誤差 1e-5 以内）→ PCC は**定義不能**。
- Additive-Regression: 予測 single = μ̂+β̂、ctrl は観測平均なので mag は 1.07–1.32 でわずかに変動。PCC（真値 mag との）: train 9 組 r=−0.57（p=0.11）、train+val 14 組 r=−0.08（p=0.80）。部分集合の PCC であり原著（84 組）と直接比較しない。
- Fig. 5f（top/bottom-20 との重なり）: 適用可能 9–14 組 < 20 で定義が成立しない。
（`results/05_scFoundation/gi_magnitude.tsv`）

### 6.4 不確かさ
split 1・学習 1 run（原著と同じ）。test 条件単位の対応付き bootstrap（10,000 回）を主、遺伝子クラスター bootstrap を感度解析とする（事前指定、Notebook §11.1）。学習乱数の変動は推定できない。n=9（train）と小さいため CI は広くなると予想される。 原著手法の出力がないため未計算。

## 7. 暫定 Claim Audit

| Claim | 尺度 | サブグループ | Additive-Single | Additive-Regression |
|---|---|---|---|---|
| C1（MSE、Fig. 5b） | MSE top-20 DE | combo_seen2 | 判定保留（原著手法の再現未実行）。点推定: 加法の値は報告値より大幅に良い（§6.2 参照、ただし部分集合/報告値参照） | 判定保留（原著手法の再現未実行）。点推定: 加法の値は報告値より大幅に良い（§6.2 参照、ただし部分集合/報告値参照） |
| C1 | 同 | combo_seen1 / combo_seen0 / unseen_single | 判定不能（加法比較不能） | 判定不能（加法比較不能） |
| C2（Fig. 5c） | frac_in_range_45_55 | combo_seen2 | 判定保留（原著手法の再現未実行）。点推定: 加法の値は報告値より大幅に良い（§6.2 参照、ただし部分集合/報告値参照） | 判定保留（原著手法の再現未実行）。点推定: 加法の値は報告値より大幅に良い（§6.2 参照、ただし部分集合/報告値参照） |
| C2 | 同 | その他 | 判定不能（加法比較不能） | 判定不能（加法比較不能） |
| C3（Fig. 5e） | mag PCC | test combos | 判定不能（評価尺度が加法モデルに定義不能） | 判定保留（原著手法の再現未実行）。部分集合 PCC は副解析表のみ |
| C4（Fig. 5f） | top-20 重なり | test combos | 判定不能（評価尺度が加法モデルに定義不能） | 判定不能（加法比較不能: 適用 <20 組） |
| C5（Supp. Fig. 6c, CPA） | MSE | — | 未実行 | 未実行 |

（`results/05_scFoundation/claims.tsv`。判定は Phase 3 時点の暫定。）

## 8. 問題と対応・未確認事項・ユーザー判断事項
- **分割パスの不一致**（§4）: 原著 train.py 初回実行で作られる分割は図の件数と一致しない。図に一致する GO フィルタ後の分割を採用（逸脱ではなく、原著の数値を生んだ分割の特定。Notebook §3 に記録）。
- **評価遺伝子に test 情報を使用**（原著の DE 計算）: 原著どおり全手法共通に適用。
- **計算量**: scFoundation 本学習は原著設定で実測 90.3 GPU h（GI 込み約 94 h、約 4 日）、案 1 で約 50 h。§5.3 の縮小案を参照。GPU 1 枚を長時間占有するため、投入順序は統括エージェントの判断が必要。
- **RAM**: fork は 13 GB の `cell_graphs.pkl` を読み込む（計測時 RSS: baseline 32 GB、scFoundation 43.8 GB）。学習中は各 epoch に train/val 全細胞の予測を CPU に保持するため、baseline 45–50 GB、scFoundation 55–60 GB と推定（40 GB 超、100 GB 以内）。
- **環境の不備**: `local-attention` が環境に入っておらず scFoundation の計測が失敗した。1.4.4 を追加（yml・lock 更新）。
- CPA（Supp. Fig. 6c）は未実行（GEARS_misc CPA_reproduce を要する。必要なら別途指示を）。
- 未確認: 原著の torch/PyG/CUDA 版、対照細胞割り当て（seed なし）、出版版 Methods（購読制）、Fig. 5b/5c の正確な数値（図読み取りのみ）、摂動数 236 vs 227 の理由。
- **ユーザー判断事項**: (1) scFoundation 本学習: 2026-12-12 に原著設定での実施が決定済み（§5.3.1）。(2) 学習中の RAM が 40 GB を超える見込み（実測後に status.json へ記録して実行予定、上限 100 GB 以内の見込み）。(3) CPA（Supp. Fig. 6c）の再現を行うか。

## 9. 次の作業
1. GPU ジョブ完了後、本 Notebook を上から再実行（`build_notebook.py` → nbconvert）し、§5.2・§6.2 の同一部分集合比較、§6.4 の CI、§7 の判定を埋める。
2. 07 AIDO.Cell へ GEARS baseline の予測を提供（`/data/rba/runs/05_scFoundation/gears_baseline_seed1/`: `config.pkl`, `model.pt`, `params.csv`, `test_res_best/`, `gi_best/`。設定は `scripts/papers/05_scFoundation/train_gears_baseline.sh`）。
