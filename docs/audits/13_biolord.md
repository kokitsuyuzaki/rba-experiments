# 13 biolord — Phase 2/3 監査報告（原著再現・Baseline Audit・暫定 Claim Audit）

- 対象: Piran et al. (2024) *Disentanglement of single-cell data with biolord*, Nat Biotechnol 42:1678（doi:10.1038/s41587-023-02079-x）。追加コホート。
- 文献監査: `docs/literature/candidates/C02_biolord.md`。Notebook: `notebooks/13_biolord.ipynb`（実行済み）。結果: `results/13_biolord/`。
- 事前指定（数値を得る前に記入）: `results/13_biolord/prespecification.md`。
- 作成: 2026-12-10, 13 biolord 担当サブエージェント。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 環境 `rba-biolord` | **完了**（§2） |
| データ取得・照合 | **完了**（figshare 2 ファイル + Dataverse 6894431、md5 記録） |
| 分割の再生成 | **完了**（GEARS git aa1e003 で 5 seed。figshare の split 列・Phase 1 の cell-gears 0.1.2 分割と完全一致） |
| biolord 再現（主設定 + latent_lr 0.01 + model seed 0/1/2） | **実行済み**（CPU） |
| GEARS no_perturb（正規化分母）再実行 | **実行済み**（CPU、epochs=0） |
| GEARS（比較手法）学習 5 seed × 15 epoch | **実行済み**（GPU、2026-12-12 04:52 終了 rc=0。1 seed 約 25 分 = 約 1.6 分/epoch（評価込み）、peak VRAM 0.92 GB。ログ `/data/rba/logs/13_biolord/gears_main_5seeds_ep15.log`） |
| biolord GPU 確認実行 | **実行済み**（2026-12-12 12:41 終了 rc=0、9 分 45 秒、RSS 4.8 GB。ログ `/data/rba/logs/13_biolord/biolord_gpu_lr0.1_seed42.log`）。§5.4 |
| Additive-Single / Additive-Regression | **実行済み**（train / train+val） |
| 暫定 Claim Audit | **実行済み**（GEARS 再現値を反映。2026-12-12 更新） |

state は `Baseline Audit完了`。

## 2. 環境

`envs/13_biolord.yml` / `envs/13_biolord.lock.yml`（conda env `rba-biolord`）。

| 項目 | 原著 | RBA | 理由 |
|---|---|---|---|
| python | 未記載 | 3.10 | — |
| torch | 2.0.1（requirements.txt, 2023-10 の pip freeze） | 2.0.1+cu118 | — |
| scvi-tools / pytorch-lightning / anndata / scanpy / numpy / pandas / scipy | 0.20.0 / 1.9.0 / 0.9.1 / 1.9.3 / 1.22.4 / 1.5.3 / 1.10.1 | 同じ | — |
| biolord | requirements: 0.0.1 | **git 247f205（2023-03-25）** | Norman ノートブック・figshare データ作成時（2023-03-27/28）の状態。PyPI 0.0.1 は `train_classifiers` 引数が無くスクリプトが動かない |
| GEARS | 版未記載 | **git aa1e003（2023-03-15）** | ノートブックの API（`PertData(gene_path=)`, `model_initialize(go_path=)`）と出力文言が一致するのは GEARS git a3e5d5f（2022-12-17）〜aa1e003 のみ（PyPI のどの版とも不一致）。simulation split のコードはこの期間および cell-gears 0.1.2 と同一 |
| scikit-learn | 0.23.2 | 1.2.2 | py3.10 wheel なし（MSE 計算のみ） |
| jax 系 | jax/jaxlib 0.4.11 | jax/jaxlib 0.4.11（conda-forge CPU）, ml-dtypes 0.2.0, orbax-checkpoint 0.2.3, tensorstore 除去 | jaxlib 0.4.11 が PyPI から削除。biolord の計算は torch のみ |
| 実行デバイス（biolord） | GPU | **CPU 4 threads（事前指定の主解析）+ GPU（原著と同じデバイスでの確認実行, §5.4）** | GPU キューが長かったため CPU で先行実行。1 run（5 split）CPU 12 分 / GPU 10 分、RSS 4.8 GB。**CPU と GPU でデコーダ予測を含む条件の値が実質的に異なる**（§5.4） |

初回の環境作成では pip が jax 0.4.30 を引き込み、`pkg_resources` 不在で import できなかったため、その場で修正した（`/data/rba/logs/conda/rba-biolord.fix.log`、yml に反映済み）。

## 3. データ

| ファイル | 取得元 | md5 | 備考 |
|---|---|---|---|
| `norman2019_biolord.h5ad` | figshare 22344253 (files/39756463) | 2f41a297…516c（figshare と一致） | 89,357 細胞 × 5,045 遺伝子、`split{1..5}`/`subgroup{1..5}` 列 |
| `norman2019_single_biolord.h5ad` | figshare 22344427 (files/39756733) | b953e083…fb06（一致） | 149 行（単独ラベル 148 + ctrl）の pseudo-bulk、GO 特徴 `perturbation_neighbors1`（155 次元） |
| `norman2019_gears.zip` | Dataverse 6894431 | d3e8184a…0124 | biolord 前処理ノートブックが使う GEARS `norman2019`。`perturb_processed.h5ad`・`essential_norman.pkl`・`go_essential_norman.csv` を展開。`cell_graphs.pkl` は展開せず GEARS コードで再生成 |

照合結果（Notebook §6）:
- figshare h5ad の X は Dataverse 6894431 の `perturb_processed.h5ad` の該当細胞と完全一致（max |ΔX| = 0）、var 順序・`top_non_zero_de_20` も一致。6894431 版と 6154020 版（Phase 1 の共有 raw）も X・obs・DE リストが同一（ファイル md5 は異なる）。
- 91,205 細胞から GO フィルタで 7 条件（1,848 細胞）を除いて 89,357 細胞。文献監査 §5 の「89,357 vs 91,205」は GO フィルタの前後の差で説明できる。
- 発現スケールは GEARS 前処理の log 正規化値（最大 8.90）。`counts` から log1p(CP10k) を再計算しても一致しない（最大差 1.49）ため、正確な正規化方法は**未確認**。
- 2 つのガイド向き（`A+ctrl` と `ctrl+A`）の両方を持つ遺伝子は GO フィルタ後 46 個。

## 4. 分割

- GEARS aa1e003 の `PertData.prepare_split("simulation", seed=1..5)`（train_gene_set_size 0.75, combo_seen2_train_frac 0.75）を `/data/rba/processed/13_biolord/gears_data/` で再生成（ログ `/data/rba/logs/13_biolord/gears_split.log`）。
- 5 seed すべてで train / val / test の条件集合と test サブグループが、figshare h5ad の `split{s}`/`subgroup{s}` 列および Phase 1 の cell-gears 0.1.2 分割と**完全一致**（`results/13_biolord/split_check.tsv`）。

| seed | train / val / test 条件 | seen0 / seen1 / seen2 / unseen_single | 細胞（train / val / test） |
|---|---|---|---|
| 1 | 139 / 31 / 107 | 9 / 43 / 19 / 36 | 49,849 / 10,754 / 28,754 |
| 2 | 140 / 20 / 117 | 12 / 52 / 16 / 37 | 51,035 / 4,050 / 34,272 |
| 3 | 133 / 35 / 109 | 4 / 51 / 19 / 35 | 48,115 / 10,972 / 30,270 |
| 4 | 140 / 26 / 111 | 4 / 52 / 18 / 37 | 52,192 / 7,705 / 29,460 |
| 5 | 131 / 29 / 117 | 3 / 56 / 18 / 40 | 48,194 / 8,068 / 33,095 |

- biolord の命名は train = GEARS train、test = GEARS val、ood = GEARS test。
- **validation の使われ方**:
  - biolord: GEARS val を `valid_split` に使うが、`early_stopping_patience=200`（検証は 5 epoch ごと）・`max_epochs=200`・`enable_checkpointing=False` のため監視のみで、最終 epoch のモデルを使う（biolord 247f205 `_model.py` `train`）。val の単独摂動は学習にも観測平均にも使われず、2 遺伝子予測ではデコーダ予測で代替される。
  - GEARS: val の top-20 DE MSE 最小の epoch を選択（aa1e003 `gears.py` L389–391）。
- 加法モデルの学習情報範囲: 主 = train、副 = train+val（val の発現平均を使うので biolord・GEARS より多い情報を持つ）。

## 5. 原著再現

### 5.1 実行内容と区分
- 区分: **公式実装の最小限の修正による再現**（biolord）。差分 `scripts/papers/13_biolord/biolord_reproducibility_16bfefc.diff`。修正は次のとおり（計算そのものは変えていない）:
  1. `compute_metrics_cpu` が `utils/utils_perturbations.py` に未定義 → 同ファイル 2 番目の numpy 版 `compute_metrics` の別名として定義。
  2. `from norman_config_optimal import` → 実ファイル名 `norman_optimal_config`。
  3. `norman_optimal_config.py` に `unknown_attribute_penalty` が無い（KeyError）→ `utils/parameters_norman.py` の 1e4。
  4. `DATA_DIR`（Path）+ str の連結 → 環境変数で明示パス。wandb は `WANDB_MODE=disabled`。
  5. 追加（指標に影響しない）: 条件ごとの予測・全単独ラベルのデコーダ出力の保存、`--latent_lr` `--model_seed` `--max_epochs` の上書き引数。
- **latent_lr の不一致（0.1 vs 0.01）は予測に影響しない**ことを確認した。両設定の結果は全 split・全サブグループで完全一致。理由: Norman の設定は `unknown_attributes=False` で、`RegularizedEmbedding.forward` が潜在コードの出力に 0 を掛けるため（biolord 247f205 `_module.py` L36–46）、潜在コードは予測に寄与しない。
- GEARS: 前処理ノートブックの `GEARS.train()` は 3 値を返すが、公開 GEARS のどの版も値を返さない（著者のローカル改変版の可能性、未確認）。本研究では学習後に GEARS 内部と同じ `evaluate`/`compute_metrics` でサブグループ平均を再計算する（`scripts/papers/13_biolord/run_gears.py`）。cell_graphs.pkl は再生成（対照細胞の割り当てを `np.random.seed(0)` で固定）。
- 正規化分母は原著リポジトリ同梱の `no_perturb_subgroup_analysis.pkl`（原著どおり）。再実行した no_perturb の値との相対差は −0.1〜−0.7%（全サブグループで報告値±2SD 内）。

### 5.2 報告値 vs 再現値（正規化 MSE, 5 split 平均。報告値は評価ノートブック cell 14–15 の split 別値の平均。本文は丸め値）

| 手法 | サブグループ | 報告値（SD） | 再現値（SD） | 相対差 | 5/10/20% 以内 | 報告平均±2SD 内 |
|---|---|---|---|---|---|---|
| biolord | seen0（2 unseen of 2） | 0.506（0.155） | 0.549（0.165） | +8.6% | ×/○/○ | ○ |
| biolord | seen1（1 unseen of 2） | 0.347（0.055） | 0.385（0.087） | +11.1% | ×/×/○ | ○ |
| biolord | seen2（0 unseen of 2） | 0.201（0.065） | 0.158（0.045） | −21.6% | ×/×/× | ○ |
| biolord | unseen_single（副） | 0.699（0.068） | 0.725（0.060） | +3.7% | ○/○/○ | ○ |
| GEARS | seen0 | 0.528（0.157） | 0.486（0.167） | −8.0% | ×/○/○ | ○ |
| GEARS | seen1 | 0.394（0.035） | 0.392（0.040） | −0.6% | ○/○/○ | ○ |
| GEARS | seen2 | 0.278（0.057） | 0.251（0.065） | −9.6% | ×/○/○ | ○ |
| GEARS | unseen_single（副） | 0.719（0.041） | 0.682（0.087） | −5.1% | ×/○/○ | ○ |

- model seed の影響（lr 0.1, seed 42/0/1/2 の 5 split 平均の範囲）: seen0 0.494–0.617、seen1 0.359–0.397、seen2 0.158–0.187（報告値 0.506 / 0.347 / 0.201）。model seed 間の変動は報告値との差と同程度。
- split 別: seen2 は split 3 で 0.2093 vs 報告 0.2100 とほぼ一致する一方、split 4 は 0.108 vs 0.302 と大きく異なる。seen2 のうち両単独が train にある条件（64/90 条件-split）は biolord の予測が観測平均の和で決定的なので、差は val に移った遺伝子を含む条件（26 条件-split、デコーダ予測を使う）から生じる。原著の条件別予測は公開されていないため、どの条件で差が生じたかは確認できない。
- GEARS の split 別再現値（seen0 / seen1 / seen2）: split1 0.372/0.380/0.283, split2 0.668/0.383/0.185, split3 0.584/0.433/0.212, split4 0.257/0.336/0.227, split5 0.547/0.430/0.349。

### 5.3 原著結論 C1（biolord は 3 サブグループすべてで GEARS より良い）の再現
split ごとの対応差（M = −nMSE、Δ = M(biolord) − M(GEARS)）の 5 split t 区間（`results/13_biolord/c1_biolord_vs_gears.tsv`）。原著自身は検定を行っていない。

| サブグループ | 報告 biolord / GEARS | 再現 biolord / GEARS | Δ [95% CI] | biolord が良い split 数 | 順位（点推定） |
|---|---|---|---|---|---|
| seen0（2 unseen） | 0.506 / 0.528 | 0.549 / 0.486 | −0.064 [−0.119, −0.009] | 0/5 | **逆転**（GEARS が良い、有意） |
| seen1（1 unseen） | 0.347 / 0.394 | 0.385 / 0.392 | +0.007 [−0.078, 0.092] | 3/5 | 原著どおり（非有意） |
| seen2（0 unseen） | 0.201 / 0.278 | 0.158 / 0.251 | +0.093 [+0.017, +0.169] | 5/5 | 原著どおり（有意） |

- biolord の model seed 0/1/2 でも、seen0 の点推定は全 4 run で GEARS が良い（ただし seed 0–2 では CI が 0 を含む）。seen2 は全 run で biolord が点推定で良い（seed 0, 2 では CI が 0 を含む）。
- 判定（§6.2）: 実装の由来 = 公式実装の最小限の修正。結果 = **実行したが一部再現できなかった（seen0 で順位が逆転）**。seen1・seen2 の順位は再現。数値は全サブグループで報告平均 ±2SD 内。GPU 実行でも同じ順位パターン（seen0 の逆転は非有意。§5.4）。
- 本研究の GEARS は 1 回学習・seed 固定・cell_graphs 再生成であり、原著 GEARS 値の出所も未確認のため、seen0 の逆転が実装差か学習乱数によるかは切り分けられていない（seen0 は split あたり 3–12 条件で、split 間のばらつきが大きい）。
- 原著の反復: 5 split × 1 学習（model seed 42）。本研究も同じ（主）。

### 5.4 biolord の GPU 実行（原著と同じデバイス、lr 0.1, model seed 42）
`results/13_biolord/repro.tsv` の `biolord[GPU]` 行。

| サブグループ | 報告値 | GPU 再現値 | 相対差 | split 別の一致 |
|---|---|---|---|---|
| seen0 | 0.506 | 0.503 | −0.5% | split 2, 3 は差 ≤3e-6、split 5 は 6e-4、split 1, 4 は 5e-3–7e-3 |
| seen1 | 0.347 | 0.343 | −1.1% | split 2, 3 は差 ≤1e-6、split 1 は 4e-4、split 4, 5 は 6e-3–1.2e-2 |
| seen2 | 0.201 | 0.188 | −6.7% | split 2, 3, 5 は差 ≤1e-5、split 1 は 1.3e-3、split 4 は 0.302 → 0.236 |
| unseen_single（副） | 0.699 | 0.689 | −1.4% | split 2, 3 は差 ≤4e-6、split 4 は 0.041 |

- **GPU 実行は split 2・3 で原著の値を小数点以下 6 桁まで再現した**（seen2 split 5 もほぼ一致）。原著の数値はこのコード・データ・設定（lr 0.1 と 0.01 は同値）・model seed 42 から GPU で生成されたものと考えられる。split 1・4 の残差の原因（GPU の非決定性、CUDA/ドライバの版など）は未確認。
- CPU 実行（§5.2）との差は、デコーダ予測を使う条件の差による（両単独が train にある seen2 の 64 条件はデバイスに依存せず同一）。CPU 実行の報告値との差（seen2 −22% など）の大部分は実行デバイスの違いで説明される。
- **GPU 実行で C1 を再判定すると**（Δ = M(biolord) − M(GEARS) の 5 split t 区間）: seen0 0.503 vs 0.486, Δ −0.018 [−0.162, 0.127]（biolord が良い split 2/5）; seen1 0.343 vs 0.392, Δ +0.049 [−0.019, 0.118]（4/5）; seen2 0.188 vs 0.251, Δ +0.063 [−0.030, 0.157]（4/5）。点推定の順位は seen1・seen2 で原著どおり、seen0 で GEARS が良い（逆転、非有意）。3 サブグループとも統計的に明確な差は確認できない。
- したがって C1 の再現判定は**実行デバイス・学習乱数に依存する**: 「seen2 で再現・seen1 で点推定のみ再現・seen0 は点推定で逆転」は CPU（主）と GPU の両方で共通。seen0 の逆転が有意か（CPU: 有意、GPU: 非有意）と seen2 の優位が有意か（CPU: 有意、GPU: 非有意）は実行により異なる。原著自身は検定をしていない。
- Claim Audit（§7）の主解析（train 適用集合）は biolord の予測が観測平均の和で決定的なので、GPU でも値は同一（0.0964）で判定は変わらない。train+val（副）では GPU の biolord 0.1885 で、両加法モデルとも「逆転」のまま（Single Δ −0.099 [−0.154, −0.043]、Regression Δ −0.124 [−0.168, −0.081]）。

## 6. Baseline Audit

### 6.1 適用率（条件数、5 split 合計）
| サブグループ | 全条件 | Additive-Single / Regression 適用（train） | 同（train+val） |
|---|---|---|---|
| seen0 | 32 | 0 / 0 | 0 / 0 |
| seen1 | 254 | 0 / 0 | 0 / 0 |
| seen2 | 90 | 64 / 64（71%; split 別 15, 15, 9, 12, 13） | 90 / 90（100%） |

- Additive-Regression のデザイン行列は全 split でフルランク（train: 69 パラメータ、train+val: 77）。適用集合は Additive-Single と一致。λ（train 内部 CV）は train で全 split 0.1、train+val で 0.01–0.1。
- seen2 のうち train で適用不能な条件は、構成遺伝子の単独摂動が GEARS val に移ったもの（Phase 1 の所見と同じ）。原著の定義（seen2 = 2/2 seen）と実際の train 観測は一致しない。

### 6.2 原著尺度での比較（seen2、正規化 MSE、5 split 平均。低いほど良い）
部分集合の分母は再実行 no_perturb の同集合平均（全手法共通）。図: `results/13_biolord/figures/ext_fig2b_with_additive.{png,svg}`。

| 比較集合 | biolord | Additive-Single | Additive-Regression | GEARS |
|---|---|---|---|---|
| 全 seen2（原著分母）| 0.158 | —（全条件には適用不能） | — | 0.251 |
| Additive 適用可能 [train]（64） | 0.0964 | 0.0906 | 0.0674 | 0.2387 |
| Additive 適用可能 [train+val]（90 = 全 seen2） | 0.1585 | 0.0899（train+val） | 0.0641（train+val） | 0.2524 |

split 別（train 適用集合）: biolord 0.074 / 0.093 / 0.131 / 0.094 / 0.092、GEARS 0.216 / 0.178 / 0.181 / 0.246 / 0.372、Additive-Single 0.076 / 0.092 / 0.114 / 0.081 / 0.090、Additive-Regression 0.081 / 0.042 / 0.095 / 0.063 / 0.057。
順位（点推定）: 原著手法のみ biolord < GEARS → 加法モデル追加後 Additive-Regression < Additive-Single < biolord < GEARS（train・train+val とも）。両加法モデルとも GEARS（B*）より良い。

### 6.3 biolord の組合せ予測と Additive-Single の関係（experiment_plan v0.3 §5.5）
- seen2 の 90 条件-split の内訳: 両項とも観測（obs+obs）64、片方デコーダ予測 25、両方デコーダ予測 1。seen1/seen0 は少なくとも片方がデコーダ予測。
- **obs+obs の 64 件でも biolord ≠ Additive-Single**（64/64 件で予測が異なる。全遺伝子での最大絶対差の中央値 0.116、最大 0.286; DE 遺伝子上の予測間 MSE 中央値 0.0016）。
  原因: biolord は各遺伝子の単独効果に、2 つのガイド向きラベルのうち `adata.obs['condition'].cat.categories` で先に来る 1 つのラベルの観測平均だけを使う（`base_experiment_norman.py` L74–92, L215–216）。Additive-Single（mode="set"）は両方の向きの細胞をまとめる。64 件すべてが 2 向きの遺伝子を 1–2 個含む。
  「先頭ラベルの観測平均の和 − ctrl」で biolord の予測を再構成すると最大差 1.0e-5（float32 の丸め）で一致し、この説明が正しいことを確認した。
- obs+obs 条件の DE MSE（未正規化）: biolord 0.0519 vs Additive-Single 0.0493。条件単位では Additive-Single の方が良い 40 件、biolord の方が良い 24 件。
- **モデル推定の単独効果は観測単独効果と大きく異なる**: デコーダ予測を使う seen2 条件（obs+model / model+obs）の DE MSE は 0.171–0.178 で、同じ条件で観測単独（先頭ラベル）を使った場合の 0.051–0.055 の約 3 倍。全項をデコーダ予測にした副解析（model-only）では obs+obs 条件でも 0.150（観測の 0.052 より悪い）。train 単独についてもデコーダ出力と観測平均の DE MSE は平均 0.113（対照との差 0.314 の約 1/3 が残る）、DE 遺伝子上の効果の Pearson 中央値 0.84。val/test 単独（未学習）では 0.219、Pearson 中央値 0.71。

## 7. 暫定 Claim Audit（experiment_plan v0.3 §8）

A = biolord（主設定）、B* = GEARS（再現値: train 適用集合 0.2387、train+val 0.2524）、D = 加法モデル（別々に判定）。M = −正規化 MSE、Δ = M(A) − M(D)。95% CI は split 単位の対応差の t 区間（n = 5）。同等性マージンは設定しない。

| 主張 | サブグループ | D | 情報範囲 | 適用（全体） | nMSE A / D | Δ [95% CI] | 統計的比較 | 判定 | 順位（点推定） |
|---|---|---|---|---|---|---|---|---|---|
| C1 | seen2 | Additive-Single | train（主） | 64/90 | 0.0964 / 0.0906 | −0.0059 [−0.0159, 0.0041] | 明確な差なし | **明確な差なし** | Additive-Single < biolord < GEARS（biolord との順位逆転、非有意） |
| C1 | seen2 | Additive-Regression | train（主） | 64/90 | 0.0964 / 0.0674 | −0.0290 [−0.0560, −0.0021] | 加法モデルが有意に優れる | **逆転** | Additive-Regression < biolord < GEARS |
| C1 | seen2 | Additive-Single | train+val（副） | 90/90 | 0.1585 / 0.0899 | −0.0686 [−0.1172, −0.0200] | 加法モデルが有意に優れる | 逆転（副） | Additive-Single < biolord < GEARS |
| C1 | seen2 | Additive-Regression | train+val（副） | 90/90 | 0.1585 / 0.0641 | −0.0944 [−0.1351, −0.0537] | 加法モデルが有意に優れる | 逆転（副） | Additive-Regression < biolord < GEARS |
| C1 | seen1 | 両方 | train / train+val | 0/254 | — | — | — | **判定不能（加法比較不能）** | — |
| C1 | seen0 | 両方 | train / train+val | 0/32 | — | — | — | **判定不能（加法比較不能）** | — |

注記（判定とは別欄）:
- 主解析（train）の適用集合では biolord の予測は観測平均の和で、学習の乱数に依存しない（model seed 0/1/2、latent_lr 0.01 でも 0.0964 で同一。`claims_sensitivity_biolord_runs.tsv`）。したがって比較は「片方の向きのみの観測平均の和」（biolord）vs「両方の向きの観測平均の和」（Additive-Single）vs「train の組合せも使う主効果回帰」（Additive-Regression）の比較になる。
- train+val の副解析では、biolord は val に移った遺伝子をデコーダで予測するのに対し、加法モデルは val の観測平均を使う。加法モデルの方が情報量が多い（§5.0 の注意どおり参考値）。model seed を変えても方向は同じ。
- Additive-Regression は train の 2 遺伝子組合せも学習に使う（GEARS と同じ情報、biolord より多い）。
- 原著自身の 2 遺伝子予測が加法（出力空間の和）であるため、本論文の Claim Audit は「加法モデル同士の実装差」の比較という性格を持つ。
- 原著の主張 C1 は seen2 では再現され（§5.3）、その seen2 で biolord は加法モデルに対し優位性を示さない（Single: 明確な差なし、Regression: 逆転）。C1 の seen0 は再現されなかった（§5.3）が、加法モデル比較は適用 0 件のため判定不能（加法比較不能）のまま。
- 不確かさ: split 数 5 の t 区間。18/71 の seen2 条件が複数 split に現れ、遺伝子の共有による依存も考慮していない。

## 8. 問題と対応、未確認事項、ユーザー判断事項

問題と対応:
- `base_experiment_norman.py` がそのままでは動かない（4 点）→ 最小限の修正（diff 保存）。
- jaxlib 0.4.11 が PyPI に無い、依存関係の自動更新 → conda-forge と pin で修正、yml に反映。
- GPU キューが長い → biolord（極小）は CPU で実行。GEARS の CPU 実行は 2.1 s/step（約 55 分/epoch）と見積もられたため断念し、GPU で実行（2026-12-12 完了、計 約 2 時間）。

未確認事項:
- 原著 GEARS 値（評価ノートブックの CSV）の出所（前処理ノートブック内の GEARS 実行とも一致しない）。
- 原著 biolord の seen2 split 4（0.302）と再現値（0.108）の差の原因（条件別の原著予測が非公開）。
- GEARS の前処理ノートブックで使われた改変版の内容。
- 発現スケールの正確な正規化方法。
- GPU 実行の split 1・4 で原著値と残差が残る原因。
- ハイパーパラメータ選択に test 指標を使ったか（文献監査 §9。sweep の wandb ログ非公開）。
- seen0 で GEARS が biolord を上回った原因（GEARS 実装差・学習乱数・biolord の学習乱数のいずれか）。

ユーザー判断が必要な事項:
- なし。

## 9. 次の作業
1. （反映済み 2026-12-12）GEARS 再現値を表・図・順位・Claim Audit に反映した。
2. （反映済み 2026-12-12）biolord GPU 確認実行を §5.4 に反映した。
3. Phase 4（未承認）: 位置情報を区別する Additive-Single（mode="positional"）や「片方の向きのみ」の加法予測を副解析として追加するか検討。
