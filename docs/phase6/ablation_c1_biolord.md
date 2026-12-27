# Phase 6 C1 — 13 biolord の追加アブレーション（GO 特徴の除去 / 乱数化 / 線形デコーダ）

- 対象論文: Piran et al. (2024) *Disentanglement of single-cell data with biolord*, Nat Biotechnol 42:1678（doi:10.1038/s41587-023-02079-x）
- 既存監査: `docs/audits/13_biolord.md`（Phase 2/3）、`docs/phase4b_ablation_audit.md` §2.3・§4.1（C1 の由来）
- 事前登録: `docs/experiment_plan.md` v0.4 §9.3（Ablation Audit）／本ファイル §1（数値を見る前に記入）
- 実行: CPU のみ（GPU 不使用）。担当: Phase 6 C1 サブエージェント、2026-12-27。

---

## 1. 事前登録（数値を見る前に記入。以後書き換えない）

記入日時: 2026-12-27（本番計算の開始前。小規模テストより前）。

### 1.1 原著の評価条件（変更しない）

`scripts/papers/13_biolord/base_experiment_norman.py`（原著 `biolord_reproducibility` の
`scripts/biolord/norman/base_experiment_norman.py` に RBA の最小限の修正を加えたもの、
diff: `scripts/papers/13_biolord/biolord_reproducibility_16bfefc.diff`）の評価をそのまま使う。

| 項目 | 内容 |
|---|---|
| データ | `/data/rba/raw/biolord/norman2019_biolord.h5ad`（89,357 細胞 × 5,045 遺伝子）、`norman2019_single_biolord.h5ad`（149 行の pseudo-bulk） |
| 分割 | figshare h5ad の `split1..5` / `subgroup1..5`（GEARS simulation split, seed 1–5。Phase 2 で GEARS aa1e003 から再生成して完全一致を確認） |
| 評価遺伝子 | 条件ごとの `adata.uns["top_non_zero_de_20"]`（上位 20 非ゼロ DE 遺伝子） |
| 尺度（主） | 条件平均発現に対する top-20 DE MSE → サブグループ内平均 → `no_perturb_subgroup_analysis.pkl` の同サブグループ値で割る（正規化 MSE）。低いほど良い |
| サブグループ | `combo_seen0` / `combo_seen1` / `combo_seen2`（主）、`unseen_single`（副） |
| 反復 | 5 split（原著と同じ）。model seed は原著 42 |
| 比較対象 | 原著構成（既存再現値 `cpu_lr0.1_seed42` ほか）、GEARS（Phase 2 の再現値）、Additive-Single / Additive-Regression（`results/13_biolord/`） |

アブレーションは**モデル構成のみ**を変える。データ・分割・評価遺伝子・尺度・サブグループ・no_perturb 分母は変えない。

### 1.2 アブレーションの定義

biolord の Norman 設定では、摂動の表現は**GO アノテーション由来の特徴（ordered attribute
`perturbation_neighbors1`, 149×155）だけ**である。`categorical_attributes_keys=None`、
`unknown_attributes=False` のため潜在コードは `RegularizedEmbedding.forward` で 0 倍される
（biolord 247f205 `_module.py` L36–46、`docs/audits/13_biolord.md` §5.1）。
予測経路は `GO 特徴(155) → FCLayers(depth2, width64, bias=False, activation) → 32 次元
 → concat(0 倍の潜在コード 32) → Decoder(FCLayers depth2, width32, activation) → mean_decoder Linear(32→5045)`
（`biolord/_module.py` L195–250、`scvi/nn/_base_components.py` `class Decoder`）。

| 記号 | 名称 | 変更点 | 変更しないもの |
|---|---|---|---|
| ABL0 | 対照（none） | なし（原著構成の再実行） | — |
| ABL1 | GO 特徴の除去 | `adata_single.obsm["perturbation_neighbors1"]` を同形状のゼロ行列に置換 | 次元 155、層構成、学習設定 |
| ABL2 | GO 特徴の乱数化 | 同行列の行を**遺伝子名単位で置換（シャッフル）**。102 個の単独摂動遺伝子に割り当てる GO ベクトルを並べ替える。`ctrl` 行は固定。両ガイド向き（`A+ctrl`/`ctrl+A`）は同じ置換後ベクトルを共有させる | 次元・行の多重集合（= 周辺分布）・層構成・学習設定 |
| ABL3 | 線形デコーダ | `decoder_activation = False`（Decoder の FCLayers から活性化を除去 → デコーダ全体が線形写像） | GO 特徴、attribute NN（非線形のまま）、幅・深さ・学習設定 |
| ABL3b | 全経路線形（追加） | `decoder_activation = False` かつ `attribute_nn_activation = False`（GO→発現の経路全体が線形） | GO 特徴、幅・深さ・学習設定 |

- ABL1 の補足: この構成では GO 特徴が摂動の唯一の表現なので、除去すると**デコーダ出力は全摂動で
  同一の定数ベクトルになる**ことが構造上予想される（入力が全ゼロ、attribute NN は `bias=False`）。
  「GO を外しつつ摂動の同一性は残す」one-hot 版は、**未観測の摂動を表現できない**ため
  本論文の評価設定（ood に未観測単独が含まれる）には適用できない。この点は結果欄ではなく設計上の制約として記す。
- ABL2 を遺伝子単位にする理由: 行単位の置換だと同一遺伝子の 2 つのガイド向きに別々の GO ベクトルが
  付き、「遺伝子とアノテーションの対応を壊す」以外の変化（向きごとに別特徴になる）が混入するため。
- ABL3 の `decoder_activation=False` は原著のハイパーパラメータ辞書に存在する正規の引数
  （`norman_optimal_config.py` の `"decoder_activation": True`）。

### 1.3 反復と seed

- ABL0/ABL1/ABL3: model seed 42（原著）, 0, 1 の 3 通り × 5 split。
- ABL2: model seed 42 × 置換 seed 1, 2, 3（3 通りの乱数化）× 5 split。
- ABL3b: model seed 42 × 5 split（追加解析）。
- 原著構成の比較相手は**同じ model seed** の既存再現値（`cpu_lr0.1_seed{42,0,1}`）を使い、対応のある比較にする。
- `latent_lr` は 0.1（主解析。Phase 2 で 0.01 と完全一致することを確認済み）。

### 1.4 比較の方法

- M = −（正規化 MSE）、Δ = M(ABLx) − M(ABL0)。split ごとの対応差の t 区間（n = 5, 95%）を付す。
- 主比較: `combo_seen0` / `combo_seen1` / `combo_seen2`（原著分母、全条件）。
- 副比較: `unseen_single`、および seen2 を biolord の予測経路で分けた部分集合
  （`obs+obs`＝両単独が train で観測済み／`≥1 decoder`＝少なくとも一方がデコーダ予測）。
- 加法モデルとの比較: Additive 適用可能な seen2 部分集合（train 64 条件-split / train+val 90 条件-split）で
  全構成を再集計する（分母は再実行 no_perturb の同集合平均。Phase 3 と同じ手続き）。
- 不確かさ: split 単位の対応差の t 区間に加え、条件単位のペア差（ABLx − ABL0）の平均と 95% t 区間も出す。
- seed 間 SD（model seed 42/0/1 または置換 seed 1/2/3 の間の SD）を併記する。

### 1.5 事前の予測（検証可能な構造的予測）

P1. **Additive 適用可能な seen2 集合（train, 64 条件-split）では、ABL1/ABL2/ABL3/ABL3b の予測は
    ABL0 と完全に一致する**（最大絶対差 < 1e-5）。理由: この集合では biolord の 2 遺伝子予測が
    「観測済み単独平均の和 − ctrl」で決定論的に決まり、デコーダも GO 特徴も関与しない
    （`base_experiment_norman.py` L236–251、`docs/audits/13_biolord.md` §6.3）。
    → 一致しなければ実装の誤りとして調査する（結論を出さない）。
P2. seen2 のうち `obs+obs` の条件（5 split 合計 64 件）も同様に完全一致する。
P3. アブレーションの影響は `combo_seen0`（両項デコーダ）、`combo_seen1`（片項デコーダ）、
    `unseen_single`（デコーダ）、および seen2 の `≥1 decoder` 部分集合にのみ現れる。
P4. 21 個の単独ラベル（+ctrl）は GO ベクトルが既に全ゼロである（データ確認済み: 149 行中 22 行が
    全ゼロ、うち 1 行は ctrl）。これらの摂動については ABL1 でも表現は変わらない。

### 1.6 判定基準（事前設定）

サブグループごと・アブレーションごとに次で判定する。基準は結果を見た後に変えない。

| 判定 | 条件 |
|---|---|
| **その要素が効いている（寄与あり）** | Δ = M(ABLx) − M(ABL0) < 0（= 正規化 MSE が悪化）で、split 単位の 95% t 区間が 0 を含まない、**かつ**正規化 MSE の相対悪化が 10% 以上 |
| **効いている可能性（弱い証拠）** | 上の 2 条件の片方のみ満たす |
| **明確な差が確認できない** | Δ の 95% t 区間が 0 を含み、かつ相対変化が 10% 未満 |
| **逆に改善** | Δ > 0 で 95% t 区間が 0 を含まない |

- 「明確な差が確認できない」を「同等」とは書かない（同等性マージン・TOST は設定しない。CLAUDE.md §2）。
- 複数サブグループ・複数アブレーションを見るため多重性がある。p 値による二分法は用いず、
  区間と点推定の大きさを併記して判断する（事前にそう決める）。
- **GO 特徴が効いているという結果も、効いていないという結果も、同等に重要な成果として報告する。**
- 参照点として、各サブグループの正規化 MSE = 1.0 は GEARS no_perturb（無変化予測）に相当する。

### 1.7 やらないこと

- 原著の分割・前処理・評価遺伝子・尺度・分母の変更。
- アブレーション側のハイパーパラメータ再最適化（`docs/phase4b_ablation_audit.md` §2.2 で
  「原著がやっていない」と指摘した項目だが、本作業の範囲外。未実施として記録する）。
- GPU の使用。
- test 指標を見てのモデル選択（原著どおり最終 epoch を使う。early stopping は patience 200 で実質無効）。

---

## 2. 実施した設定

### 2.1 コードと差分

| ファイル | 内容 |
|---|---|
| `scripts/papers/13_biolord/phase6_ablation_experiment.py` | `base_experiment_norman.py` の複製に `--ablation` / `--perm_seed` フックを 1 箇所追加したもの（新規ファイル。既存ファイルは変更していない） |
| `scripts/papers/13_biolord/phase6_ablation.diff` | 上記と `base_experiment_norman.py` の diff（アブレーション以外の変更がないことの証拠） |
| `scripts/papers/13_biolord/phase6_run.sh` | 1 構成を CPU で実行（`CUDA_VISIBLE_DEVICES=""`, `OMP_NUM_THREADS=4`。`scripts/gpu_run.sh` は使っていない） |
| `scripts/papers/13_biolord/phase6_all.sh` | 本番 11 run（同時 4 並列） |
| `scripts/papers/13_biolord/phase6_aggregate.py` | 原著評価条件での再集計（`analysis.py` をそのまま import。Phase 2/3 と同じ評価関数） |
| `scripts/papers/13_biolord/phase6_figure.py` | 図 |

変更点は次の 3 箇所のみ（diff 参照）:
1. `apply_go_ablation()` を追加し、`setup_anndata` の直前に `adata_single.obsm["perturbation_neighbors1"]` を置換。
2. `module_params["decoder_activation"]` / `["attribute_nn_activation"]` をアブレーション指定時に `False` にする。
3. `ablation_manifest.json`（GO 行列の md5、変更行数、置換 seed、固定点数、model seed など）の保存。

データ・分割・評価遺伝子・尺度・分母・epoch 数・最適化設定・early stopping は一切変更していない。

### 2.2 環境・資源

- Conda 環境 `rba-biolord`（`envs/13_biolord.lock.yml`。biolord git 247f205, torch 2.0.1+cu118, scvi-tools 0.20.0）。
- **CPU のみ**（`CUDA_VISIBLE_DEVICES=""`）。1 run あたり 4 threads、同時 4 run。1 run = 5 split。
- ピーク RSS 約 4.8 GB/run（`/usr/bin/time -v`、ログ `/data/rba/logs/13_biolord/phase6/*.log`）。
- 中間成果物: `/data/rba/runs/13_biolord/phase6_ablation/<label>/`。

### 2.3 実行した構成（本番、各 5 split）

| ラベル | ablation | model seed | perm seed | GO 行列 md5 | 変更行数 |
|---|---|---|---|---|---|
| `none_seed42` | none（対照） | 42 | — | 1fe26970…（原著と同一） | 0 |
| `go_zero_seed{42,0,1}` | ABL1 | 42 / 0 / 1 | — | c22cbe4c… | 127 / 149 |
| `go_shuffle_perm{1,2,3}` | ABL2 | 42 | 1 / 2 / 3 | 1d681289… / 2991ee44… / 36628d1a… | 148 / 149 |
| `lin_dec_seed{42,0,1}` | ABL3 | 42 / 0 / 1 | — | 1fe26970…（不変） | 0 |
| `lin_all_seed42` | ABL3b | 42 | — | 1fe26970…（不変） | 0 |

- ABL0（原著構成）は再実行せず、Phase 2 の `cpu_lr0.1_seed{42,0,1}` を同 model seed の対応対照として使う。
  `none_seed42` はその同一性を確認するための対照 run である（§3.3）。
- ABL1 の「変更行数 127」は、149 行のうち既に全ゼロだった 22 行（21 単独ラベル + ctrl）を除いた数で、
  事前予測 P4 と一致する。
- ABL2 の置換は 3 seed とも固定点 0（どの遺伝子も自分と同一の GO ベクトルを受け取っていない）、
  多重度グループは 1 行遺伝子 56 個・2 行遺伝子 46 個、行の多重集合は厳密に保存（スクリプト内で assert）。

## 3. 小規模検証（2 epoch、本番前）

`--max_epochs 2` で 5 構成を実行し（`/data/rba/logs/13_biolord/phase6/smoke_*.log`）、
事前登録 §1.5 の構造的予測を数値で確認した（検証スクリプトの出力はログに保存）。

| 予測 | 結果 |
|---|---|
| P1/P2: Additive 適用可能／`obs+obs` の seen2 条件では ABL1/2/3/3b の予測が ABL0 と完全一致 | **確認**（64 条件-split すべてで最大絶対差 = 0、4 アブレーションとも） |
| P3: 影響はデコーダを使う条件のみ | **確認**。seen0 32/32、seen1 254/254、unseen_single 185/185 の全条件が変化。seen2 は 90 件中 **26 件のみ**変化（= `≥1 decoder` の件数） |
| ABL1 でデコーダ出力が全摂動で定数になる | **確認**。split1 の 149 ラベルのデコーダ出力は ABL1 で一意（ユニーク行 1、ラベル間の最大ばらつき 0）。ABL0 ではユニーク行 88 |
| P4: 21 単独ラベル + ctrl の GO ベクトルは既に全ゼロ | **確認**（149 行中 22 行。ABL1 の変更行数 127 と整合） |

評価関数の既知入力での検証（`utils_perturbations.compute_metrics_cpu`）:
- 乱数ベクトル（50 遺伝子、DE 添字 10 個）で `mse_de` が `sklearn.metrics.mean_squared_error(pred[idx], truth[idx])` と
  1e-12 未満で一致、`mse` も全遺伝子版と一致、`pearson_de` が `scipy.stats.pearsonr(pred[idx]-ctrl[idx], truth[idx]-ctrl[idx])` と一致。
- 予測 = 真値のとき `mse_de = 0.0`。

**小規模テストの成功を本番の成功とは扱わない。** 以下の §4 は 200 epoch の本番実行の結果である。

---

## 4. 結果

数値表: `results/phase6/13_biolord/`
（`normalized_mse_summary.tsv`, `normalized_mse.tsv`, `ablation_delta_by_split.tsv`,
`ablation_delta_by_condition.tsv`, `per_condition_mse_de.tsv`, `control_run_identity.tsv`,
`prediction_path.tsv`, `summary_by_config.tsv`, `ablation_manifests.json`, `additive_fit.tsv`）。
図: `results/phase6/13_biolord/figures/ablation_c1_biolord.{png,svg}`。

### 4.0 整合性の確認（本番）

| 確認項目 | 結果 |
|---|---|
| 対照 run `none_seed42` が Phase 2 の `cpu_lr0.1_seed42` を再現するか | **予測値の最大絶対差 = 0.0**（5 split × 4 サブグループ、全条件）、正規化 MSE CSV の最大差 = 0.0（`control_run_identity.tsv`） |
| 原著評価の真値が RBA 側の条件平均と一致するか | 最大差 4.85e-07（float32 の丸め） |
| seen2 の `obs+obs` 件数 | 64 条件-split（Phase 3 §6.3 と一致） |
| Phase 3 の既存値の再現 | Additive 適用集合 [train] で biolord 0.0964 / Additive-Single 0.0906 / Additive-Regression 0.0674 / GEARS 0.2387、train+val で 0.1585 / 0.0899 / 0.0641 / 0.2524 — いずれも `results/13_biolord/claims.tsv` と一致 |

つまり本作業のパイプラインは、アブレーションを掛けない限り Phase 2/3 の出力をビット単位で再現する。

### 4.1 主結果: 原著のサブグループ・原著の分母での正規化 MSE

run 間の平均（最小–最大）。ABL0/ABL1/ABL3 は model seed 42/0/1 の 3 run、ABL2 は置換 seed 1/2/3 の 3 run、
ABL3b は 1 run。各 run は 5 split の平均。低いほど良い。

| 構成 | seen0（2 unseen） | seen1（1 unseen） | seen2（0 unseen） | unseen_single（副） |
|---|---|---|---|---|
| **ABL0 原著構成** | **0.576** (0.549–0.617) | **0.374** (0.358–0.385) | **0.165** (0.158–0.179) | **0.723** (0.718–0.726) |
| ABL1 GO 特徴の除去 | 0.837 (0.797–0.876) | 0.445 (0.432–0.459) | 0.166 (0.164–0.168) | 0.860 (0.848–0.874) |
| ABL2 GO 特徴の乱数化 | 0.901 (0.826–0.992) | 0.484 (0.460–0.501) | 0.189 (0.176–0.210) | 0.939 (0.912–0.972) |
| ABL3 線形デコーダ | 0.652 (0.536–0.825) | 0.393 (0.362–0.427) | 0.193 (0.159–0.215) | 0.751 (0.728–0.763) |
| ABL3b 全経路線形（追加） | 0.619 | 0.410 | 0.213 | 0.745 |
| （参考）GEARS 再現値 | 0.486 | 0.392 | 0.251 | 0.682 |
| （参考）no_perturb = 無変化予測 | 1.000 | 1.000 | 1.000 | 1.000 |

- **ABL2（乱数化）は ABL1（除去）より一貫して悪い**（seen0 0.901 vs 0.837、seen1 0.484 vs 0.445、
  unseen_single 0.939 vs 0.860）。誤った遺伝子–アノテーション対応は、アノテーションが無い場合より有害である。
- **ABL2 の seen0・unseen_single は無変化予測（1.000）に接近する**（0.83–0.99、0.91–0.97）。
- 原著構成でも unseen_single は 0.723 で、無変化予測より 28% 良いだけである。

### 4.2 事前登録した判定（§1.6）

split 単位の対応差（n = 5）の 95% t 区間と相対変化 10% の両基準による、run 単位の判定の内訳
（`ablation_delta_by_split.tsv`、`set = all [original normaliser]`）。

| アブレーション | サブグループ | 寄与あり | 弱い証拠 | 明確な差なし | 逆に改善 |
|---|---|---|---|---|---|
| ABL1 GO 除去 | seen0 | 1/3 | 2/3 | 0 | 0 |
| ABL1 GO 除去 | seen1 | 0 | 3/3 | 0 | 0 |
| ABL1 GO 除去 | seen2 | 0 | 0 | 3/3 | 0 |
| ABL1 GO 除去 | unseen_single | 2/3 | 1/3 | 0 | 0 |
| ABL2 GO 乱数化 | seen0 | 0 | 3/3 | 0 | 0 |
| ABL2 GO 乱数化 | seen1 | 0 | 3/3 | 0 | 0 |
| ABL2 GO 乱数化 | seen2 | 0 | 3/3 | 0 | 0 |
| ABL2 GO 乱数化 | unseen_single | **3/3** | 0 | 0 | 0 |
| ABL3 線形デコーダ | seen0 | 0 | 1/3 | 2/3 | 0 |
| ABL3 線形デコーダ | seen1 | 0 | 1/3 | 2/3 | 0 |
| ABL3 線形デコーダ | seen2 | 0 | 2/3 | 1/3 | 0 |
| ABL3 線形デコーダ | unseen_single | 0 | 0 | **3/3** | 0 |
| ABL3b 全経路線形 | seen0 / seen1 / seen2 / unseen_single | 0 | 1 / 0 / 1 / 0 | 0 / 1 / 0 / 1 | 0 |

「弱い証拠」の多くは**相対変化は 10% を大きく超えるが、split 5 点の t 区間が 0 を含む**ものである
（例: ABL1 seen0 seed42 は +45.2%、Δ −0.248 [−0.563, +0.067]）。split 数 5 では検出力が低いため、
条件単位のペア差（§4.3）も併せて見る必要がある。

### 4.3 条件単位のペア差（未正規化 top-20 DE MSE、ABLx − ABL0。正が悪化）

`ablation_delta_by_condition.tsv`。条件数は 5 split 合計。95% t 区間は条件を独立とみなしたもの
（同一遺伝子・同一条件が複数 split に現れるため**依存を無視している**。区間は実際より狭い）。

| アブレーション | seen0 (n=32) | seen1 (n=254) | seen2 (n=90) | unseen_single (n=185) |
|---|---|---|---|---|
| ABL1 GO 除去（3 run） | +0.110〜+0.129、**3/3 で CI が 0 を除外** | +0.028〜+0.053、**3/3 で除外** | −0.007〜+0.005、3/3 で 0 を含む | +0.045〜+0.057、**3/3 で除外** |
| ABL2 GO 乱数化（3 run） | +0.129〜+0.259、**3/3 で除外** | +0.041〜+0.066、**3/3 で除外** | +0.010〜+0.028、3/3 で 0 を含む | +0.064〜+0.087、**3/3 で除外** |
| ABL3 線形デコーダ（3 run） | −0.014〜+0.079、3/3 で 0 を含む | −0.011〜+0.029、2/3 で除外（悪化側） | +0.001〜+0.026、3/3 で 0 を含む | +0.003〜+0.018、2/3 で除外（悪化側） |
| ABL3b 全経路線形 | +0.012、0 を含む | +0.013、0 を含む | +0.031、0 を含む | +0.006、0 を含む |

- 悪化は**平均的なシフト**であり、全条件で一様ではない。例えば ABL1 GO 除去 seed42 の seen1 では
  254 条件中 134 条件が悪化・120 条件が改善している。seen0 では 32 条件中 21–26 条件が悪化。
- seen2 では 90 条件中 **64 条件が完全に同一**（差 = 0）であり、残り 26 条件のみが変化する。

### 4.4 予測経路による分解（事前予測 P1–P3 の本番での確認）

biolord の 2 遺伝子予測は、各単独項を「train で観測済みなら観測平均、そうでなければデコーダ予測」で作る
（`base_experiment_norman.py` L236–251）。seen2 の 90 条件-split をこの経路で分けると:

| 部分集合 | 条件数 | ABL0 | ABL1 GO 除去 | ABL2 GO 乱数化 | ABL3 線形デコーダ | ABL3b 全線形 | GEARS | Additive-Single | Additive-Regression |
|---|---|---|---|---|---|---|---|---|---|
| `obs+obs`（両項とも観測） | 64 | 0.0964 | **0.0964** | **0.0964** | **0.0964** | **0.0964** | 0.2387 | 0.0906 [train] | 0.0674 [train] |
| `≥1 decoder`（片方以上がデコーダ） | 26 | 0.485 (0.471–0.498) | 0.462 (0.441–0.485) | 0.545 (0.503–0.610) | 0.554 (0.435–0.651) | 0.580 | 0.389 | 0.110 [train+val] | 0.084 [train+val] |

- **P1・P2 は本番でも成立した**: `obs+obs` の 64 条件-split では、4 種のアブレーションすべてで
  予測が ABL0 と**完全に一致**し（条件単位の差 = 0、`ablation_delta_by_condition.tsv` の `n_identical = 64`）、
  正規化 MSE も 0.0964 で全構成同一である。
- **P3 も成立した**: 変化したのは seen0 の 32/32、seen1 の 254/254、unseen_single の 185/185、seen2 の 26/90 のみ。
- `≥1 decoder` の 26 条件では **GO 除去がむしろ点推定で改善**している（0.485 → 0.462、3 run 中 2 run で改善、
  split 単位 CI は 3/3 で 0 を含む）。この部分集合では原著構成の biolord（0.485）は **GEARS（0.389）より悪い**。
- この部分集合に適用できる加法モデルは train+val 範囲のもののみで、Additive-Single 0.110 /
  Additive-Regression 0.084 と、どの biolord 構成（0.44–0.65）よりはるかに良い。
  ただし加法モデルは val の観測平均を使えるのに対し biolord は使えないため、**情報量が異なる参考値**である（CLAUDE.md §2）。

### 4.5 加法モデルとの比較（Phase 3 の Claim Audit への影響）

| 比較集合 | ABL0 | ABL1 | ABL2 | ABL3 | ABL3b | GEARS | Additive-Single | Additive-Regression |
|---|---|---|---|---|---|---|---|---|
| Additive 適用可能 seen2 [train]（64） | 0.0964 | 0.0964 | 0.0964 | 0.0964 | 0.0964 | 0.2387 | 0.0906 | 0.0674 |
| 全 seen2 = Additive 適用可能 [train+val]（90） | 0.1585–0.1801 | 0.1642–0.1681 | 0.1764–0.2103 | 0.1594–0.2157 | 0.2140 | 0.2524 | 0.0899 | 0.0641 |

- **主解析（train 範囲、64 条件）では、GO 特徴の除去・乱数化・デコーダの線形化のいずれも
  biolord の値を 1 ビットも変えない。** したがって Phase 3 の暫定 Claim Audit の判定
  （Additive-Single: 明確な差なし / Additive-Regression: 逆転）は、これら 3 つの構造要素に対して**完全に不変**である。
- 副解析（train+val、90 条件）でも、全構成が両加法モデル（0.064–0.090）より悪いという関係は変わらない。

---

## 5. 判定（事前登録 §1.6 に照らして）

1. **GO 特徴は効いている（寄与あり）。** 除去（ABL1）・乱数化（ABL2）のいずれも、デコーダ予測を使う
   サブグループ（seen0・seen1・unseen_single）で正規化 MSE を 12–81% 悪化させ、条件単位のペア差では
   6/6 run すべてで 95% CI が 0 を除外した。split 単位（n=5）の厳密な事前基準では「寄与あり」は
   ABL1 で 3/12・ABL2 で 3/12 のセルにとどまり、残りは「弱い証拠」（相対変化は 10% 超だが CI が 0 を含む）である。
   **GO 特徴が効いているという結論は、原著の設計を支持する結果である。**
2. **誤ったアノテーションはアノテーションが無いより悪い。** ABL2 は ABL1 より全サブグループで一貫して悪く、
   seen0・unseen_single では無変化予測（1.0）に接近する。
3. **デコーダの非線形性については、明確な劣化は確認できなかった。** ABL3 は unseen_single で 3/3 run が
   「明確な差なし」、seen0・seen1 で 2/3 run が「明確な差なし」であり、点推定の変化も −6%〜+34% と
   model seed 間の変動（ABL0 自身で seen0 0.549–0.617）と同程度である。
   **これを「線形デコーダと非線形デコーダが同等」とは書かない**（同等性マージン・TOST を設定していないため。CLAUDE.md §2）。
   seen2 の `≥1 decoder` 部分集合では seed により 0.435–0.651 と大きく振れ、**不確かさが大きいまま**である。
   これは `docs/phase4b_ablation_audit.md` §2.1 で指摘した「項目 07（非線形性の除去）の実施が 0/16」に対する、
   本研究による 1 件目の実測である。
4. **原著の主張 C1 に対する加法モデルの監査結果は、3 つの構造要素のいずれにも依存しない。**
   主解析の適用集合（seen2 の 64 条件-split）では biolord の予測が観測単独平均の和で決まるため、
   GO 特徴もデコーダも関与しない（§4.4）。
5. **H4（複雑なモデルが非加法的効果を学習できていない）への寄与**: biolord が加法モデルを上回れない集合では、
   そもそも GO 特徴もデコーダも使われていない。GO 特徴とデコーダが使われる集合（`≥1 decoder` の 26 条件、
   seen0、seen1）では、GO 特徴は確かに効いているが、到達する水準は無変化予測の 0.44–0.90 倍にとどまる。
   すなわち「biolord の構造は単独摂動効果の外挿には寄与するが、2 遺伝子の組合せの非加法性を
   担っているわけではない」。本論文に限れば H4 と整合的だが、1 論文の結果であり一般化しない。

---

## 6. 逸脱・問題・未確認事項

### 6.1 事前登録からの逸脱
- ABL2（GO 乱数化）の置換を、当初案の「行単位の置換」から**遺伝子名単位かつ向き多重度グループ内の置換**に変更した。
  理由: 行単位だと同一遺伝子の 2 つのガイド向きに別々の GO ベクトルが付き、単一因子の実験にならない。
  また多重度（1 行遺伝子 56・2 行遺伝子 46）をまたぐ置換は 149 行の多重集合を変えてしまう。
  **この変更は小規模テスト段階（数値を見る前）に行い、本ファイル §1.2 の定義に反映済みである**
  （最初の実装が `row multiset changed` の assert で停止したため。ログ `/data/rba/logs/13_biolord/phase6/smoke_goshuf_ep2.log`）。
- それ以外の事前登録（対象・反復・尺度・判定基準）からの逸脱はない。

### 6.2 問題
- 他の Phase 6 サブエージェント（14 GenePert, 11 TxPert）が同じインスタンスで同時に動いていたため、
  1 run の実時間が Phase 2 の 11:45 に対し 9:20–12:05（4 並列）となった。計算結果には影響しない
  （対照 run が Phase 2 をビット単位で再現したことで確認済み）。
- `/tmp` のスクラッチ領域に前セッションの `inspect.py` があり、検証スクリプトの import を壊した。
  検証用スクリプトは新規の空ディレクトリに置いて実行した。本番のコードには影響しない。

### 6.3 未確認事項
- **アブレーション側のハイパーパラメータ再最適化は行っていない**（事前登録 §1.7 のとおり範囲外）。
  したがって「線形デコーダで明確な劣化が無い」という結果は、*原著のハイパーパラメータのもとで* の話であり、
  線形デコーダに合わせて幅・学習率・エポック数を調整した場合にどうなるかは未確認である。
  逆に ABL1/ABL2 の劣化も、GO 特徴を失った構成に合わせた再調整をしていないという条件付きである。
  これは `docs/phase4b_ablation_audit.md` §2.2 で原著に対して指摘したのと同じ限界であり、本作業にも当てはまる。
- 「GO を外しつつ摂動の同一性は残す」one-hot 版は、未観測摂動を表現できないため本評価設定では実行していない（§1.2）。
- 本作業は CPU 実行である。Phase 2 §5.4 のとおり、デコーダ予測を含む条件の値は CPU と GPU で実質的に異なる。
  **GPU 実行でのアブレーション結果は未確認**（ユーザー指示により GPU 禁止）。ただし比較はすべて
  同一デバイス・同一 model seed の対照に対する対応差であり、デバイス差は相殺される設計である。
- ABL3b（全経路線形）は 1 run のみで、seed 間変動が不明。
- 条件単位の t 区間は、同一遺伝子・同一条件が複数 split に現れる依存を無視している（Phase 3 §7 と同じ限界）。
- 原著が GO 特徴（`perturbation_neighbors1`, 155 次元）をどの GO 階層から作ったかの詳細、および
  149 行中 22 行が全ゼロである（= GO 近傍を持たない摂動がある）ことを原著が認識していたかは未確認。

## 7. 出典

| 事項 | 出典 |
|---|---|
| 原著のベンチマーク（Norman 2 遺伝子予測、サブグループ、正規化 MSE） | Piran et al. 2024 Nat Biotechnol 42:1678, Extended Data Fig. 2b; `biolord_reproducibility` の `scripts/biolord/norman/base_experiment_norman.py` と `2_perturbations_norman_evaluation.ipynb` |
| 予測経路（観測平均 vs デコーダ予測の分岐） | `scripts/papers/13_biolord/base_experiment_norman.py` L236–251（原著と同一の論理） |
| 潜在コードが 0 倍される（GO 特徴が唯一の摂動表現） | biolord git 247f205 `_module.py` `RegularizedEmbedding.forward` L36–46; `norman_optimal_config.py` の `"unknown_attributes": False` |
| attribute NN / デコーダの構成 | biolord `_module.py` L195–250; `scvi/nn/_base_components.py` `class Decoder`（`FCLayers(dropout_rate=0, use_activation=...)` + `mean_decoder` の `nn.Linear`） |
| `decoder_activation` / `attribute_nn_activation` が正規の引数であること | `scripts/papers/13_biolord/norman_optimal_config.py`（原著の最適設定ファイル） |
| 評価尺度の実装 | `scripts/papers/13_biolord/utils_perturbations.py` `compute_metrics`（numpy 版）, `analysis.py` `mse_de` / `normalized` |
| Phase 2/3 の既存再現値・Claim Audit | `docs/audits/13_biolord.md` §5.2, §6.2, §6.3, §7; `results/13_biolord/claims.tsv` |
| アブレーション監査の事前登録 | `docs/experiment_plan.md` v0.4 §9.3; `docs/phase4b_ablation_audit.md` §2.1, §2.2, §4.1（C1） |

## 8. 次の作業の提案（実行していない）

1. アブレーション側のハイパーパラメータを再最適化した統制比較（計画 §9.3 項目 11）。biolord は CPU で
   1 構成 10–12 分なので、探索も CPU で完結しうる。実施するかはユーザー判断。
2. ABL3b（全経路線形）の model seed 追加（CPU 約 20 分）。
3. `≥1 decoder` の 26 条件で原著 biolord が GEARS より悪いという所見は、Phase 2 §5.3 の
   seen0 逆転と同じ方向である。Phase 5 の統合解析に反映するかは統括エージェントの判断。

