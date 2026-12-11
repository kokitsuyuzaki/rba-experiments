# 11 TxPert — Phase 2/3 監査報告（原著再現 + Baseline Audit + 暫定 Claim Audit）

> 作成: 論文別サブエージェント / 2026-12-10 / Notebook: `notebooks/11_TxPert.ipynb`（kernel `rba-txpert`）
> 結果: `results/11_TxPert/`（`status.json`, `provenance.tsv`, `reported_values_digitized.tsv`, `subset_summary*.tsv`, `paired_differences.tsv`, `per_condition_all.tsv`, `repro.tsv`, `claims.tsv`, `figures/`）
> 補助コード: `scripts/papers/11_TxPert/`（`make_gears_split.py`, `build_cache.py`, `run_eval.py`, `aggregate.py`, `run_nobatch_loop.sh`）

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| TxPert 本体（Fig. 3B / Fig. 11 の TxPert の棒） | **実行不能**（§5.1）。報告値（図からの読み取り）を参照するのみ |
| 原著 General baseline / Experimental reproducibility | **実行済み**（公式実装の最小限の修正: `trainer.test()` 追加・キャッシュ位置変更。GEARS 版 Norman から独自にキャッシュを作成） |
| Additive-Single / Additive-Regression（train, train+val） | **実行済み**（公式評価関数 `gspp.metrics.compute_metrics` に差し込み） |
| GEARS 分割（cell-gears 0.1.2, seed 1–5） | **実行済み**（Phase 1 と md5 一致） |
| batch 定義の感度解析（単一 batch） | **実行済み**（結果は GEM group 版とほぼ同一、§6.5） |
| 暫定 Claim Audit | **判定不能（再現不能）**（TxPert の予測値が無い）。§6.4 の報告値参照比較を別記 |

主な所見（数値は §5–7）:
1. 原著の **General baseline と Experimental reproducibility は、GEARS simulation split seed 1（cell-gears 0.1.2）+ batch = GEM group で、Fig. 11 の全パネルの読み取り値と 0.001–0.007 の差で再現**された。Fig. 11 は GEARS seed 1 相当の分割で作られた可能性が高い（推定。原著に記載なし）。
2. 原著の「Additive baseline」（General baseline）は、GEARS 定義の combo_seen2 のうち**構成 single が validation 側に移った条件（seed 1 で 19 件中 4 件）で、その single を global 平均 Δ で代替**する（`gspp/models/baselines.py` L282–304）。この 4 件の Pearson Δ は 0.33–0.82 と低く、"both singles seen" の General の値（0.836）を押し下げている。真に両 single が train にある 15 件では General = Additive-Single（差の最大 0.0008、batch 対照の扱いの差のみ）で 0.921。
3. したがって原著の「TxPert（0.843）が Additive Baseline（0.832）を上回る」（Fig. 11 Both、Fig. 3B では 0.829 vs 0.822）という比較の加法側は、純粋な加法モデルではない条件を含む。同じ 19 条件で train+val から推定した Additive-Single / -Regression は 0.911 / 0.911（seed 1）であり、報告された TxPert（0.843）より高い。ただし TxPert の予測値が無いため、これは**報告値参照比較（§6.4）であり主判定ではない**。また train+val の加法モデルは validation の発現平均を推定に使っており、TxPert（validation はモデル選択のみ）より学習情報が多い可能性がある。

## 2. 環境
- `rba-txpert`（`envs/11_TxPert.yml`, `envs/11_TxPert.lock.yml`）: Python 3.12, torch 2.6.0+cu124, torch-geometric 2.6.1, torch-scatter 2.1.2, torch-sparse 0.6.18, pyg-lib 0.4.0, lightning 2.5.1, scanpy 1.11.1, anndata 0.11.4, numpy 1.26.4, pandas 2.2.3, scipy 1.15.2, scikit-learn 1.5.2, hydra-core 1.3.2。すべて原著 `pyproject.toml` のピンと同じ版。
- 原著との差: `pyproject.toml`（uv ロック）の全依存（rdkit, deepspeed, wandb 等）ではなく、`gspp/` と `main.py` が import するもののみをインストール。pytest, matplotlib を追加。
- 実行は CPU のみ（`CUDA_VISIBLE_DEVICES=""`。GPU は使っていない）。1 run あたり 6–9 分、最大 RSS 12.7 GB（gem 版）。
- 分割の再生成は `rba-gears-split`（cell-gears 0.1.2, Phase 1 環境）。

## 3. データ
- GEARS 版 Norman（Dataverse file 6154020, `perturb_processed.h5ad` md5 `0b7f5cd203a27ff6e54c242213885ccc`、共有 raw、読み取りのみ）。`/data/rba/processed/11_TxPert/gears_data/` にシンボリックリンクして使用。
- TxPert の Norman キャッシュ・前処理コードは非公開（Zenodo 15420279 は K562 single / cross-cell のみ。ダウンロードしていない）。`scripts/papers/11_TxPert/build_cache.py` で `data/onboard_dataset.ipynb` の obs 仕様（condition, batch, control, cell_line, condition_name）に変換した。
  - 発現値: GEARS の X をそのまま（log 正規化済み, 5,045 遺伝子 = 全 HVG）。TxPert README の「4000 正規化 + log1p, 5000 HVG」は Replogle 系の記述で、Norman について原著は記載なし（未確認）。`filter_cells_by_pert_effect`（CRISPRi 用）は適用していない。
  - 条件: GO フィルタ後の 277 条件（89,357 細胞、対照 7,353）。TxPert の pert2id（`data/gears_gene_set.csv`, 9,853 遺伝子）には Norman の IER5L, KIAA1804, RHOXF2BB が無く、TxPert 自身がこれらを含む条件を除外する（`datamodule.py` L256–276）。これは cell-gears 0.1.2 の GO フィルタで除かれる 3 遺伝子・7 条件と同一で、結果として single 遺伝子 102、double 128。論文 §4.3.1 の「94 single / 110 double」とは一致しない（由来は未確認）。
  - batch: 原著は "batch-matched control" と記すが Norman の batch 定義は未記載。主解析: barcode 接尾辞（-1〜-8）= 10x GEM group（各 GEM group に対照 821–1,008 細胞）。感度解析: 単一 batch。
  - cell_line: GEARS h5ad は 'A549'（誤記）。TxPert の cell type 検証を通すため 'K562' に設定（値に影響しない）。

## 4. 分割
- 原著: "for the doubles task on the Norman dataset pre-defined splits were loaded from the GEARS setup"（§4.2.1）。版・seed・反復数は未記載（未確認）。公開 config の seed は 1。
- 本監査: cell-gears 0.1.2 `PertData.prepare_split(split="simulation", seed=s)`（無修正、train_gene_set_size 0.75）, s = 1–5。pkl は Phase 1 の分割と md5 一致（`results/11_TxPert/split/gears_split_summary.json`）。TxPert は GEARS の `set2conditions` / `subgroup` の dict をそのまま `splits/train_test_split.pkl`, `splits/subgroup.pkl` として読む（`datamodule.py` L344–353）ので、無変換でコピーした。
- test サブグループ件数（seed 1–5）: combo_seen2 = 19/16/19/18/18、combo_seen1 = 43/52/51/52/56、combo_seen0 = 9/12/4/4/3、unseen_single = 36/37/35/37/40（`docs/gears_split_check.md` と同じ）。
- **原著定義と実際の train 観測の区別**: combo_seen2 のうち両構成 single が train にあるのは 15/15/9/12/13 件（計 64/90 = 71%）。残りは第 2 段階で single が validation に移った条件。原著 Fig. 3B 本文は "both individual perturbations had previously been seen in isolation during training" と書くが、General baseline の値の再現（§5.2）からは GEARS の combo_seen2 定義のまま集計されたと考えられる（推定）。
- validation の使われ方: TxPert はハイパーパラメータ選択（"selected based on the validation Pearson Δ", §4.2.1）。General baseline は train のみを使用（`prepare_baseline` は `train_ds` のみ）。
- Fig. 11 "Overall" の定義: Overall の報告値（General 0.663）は二重摂動 3 サブグループのいずれの値（0.682, 0.682, 0.832）よりも低く、二重摂動のみの平均ではあり得ない。全 test 条件（unseen single を含む）の平均＝公式 `test_pearson_delta`（seed 1: 0.669）と整合するので、**Overall = unseen single を含む全 test 条件**と解釈した（推定）。

## 5. 原著再現

### 5.1 TxPert 本体: 実行不能
- 公開コードに学習ループが無い（`main.py` の mode は baseline / inference / predict のみ）。`PertPredictor` には `training_step` と `configure_optimizers` があり Lightning の `Trainer.fit` は呼べるが、二重摂動タスクの epoch 数・学習率・スケジューラ・early stopping/モデル選択の手順・GAT-MultiLayer の設定（層数・次元・グラフの組合せ）・basal encoder の構成はいずれも論文・リポジトリに無い（公開 config は K562 single 用のみ）。
- 二重摂動の最良モデルは GO + PxMap + TxMap（Recursion の非公開 KG）を使う（§2.2）。PxMap/TxMap は入手不能。
- 公開グラフ（STRING + GO）で自作の学習ループを回すことは技術的には可能だが、ハイパーパラメータを推測で埋める必要があり、原著の数値を生んだモデルとは別物になる（「十分に特定された」独自再実装にならない）。そのため実行しない。区分: **実行不能**（理由: 非公開 KG・学習設定非公開）。報告値参照比較のみ行う。

### 5.2 General baseline / Experimental reproducibility（公式実装の最小限の修正）
- 修正点（diff 相当）: (1) `main.py` の `mode=baseline` は `prepare_baseline` を呼ぶだけで評価しないため、`mode=inference` と同様に `Trainer.test()` を呼ぶ（`run_eval.py`）。(2) `gspp.constants.CACHE_DIR` を `/data/rba/processed/11_TxPert/txpert_cache` に変更（リポジトリは読み取り専用のまま）。(3) Zenodo 自動ダウンロードは呼ばない（Norman を含まない）。モデル・評価コードは無修正。
- `Trainer.test()` が記録した `test_pearson_delta` と、`apply_baseline` → `compute_metrics` を直接呼んだ値は 5 seed すべてで一致（例 seed 1: 0.669044）。
- Experimental reproducibility は公式 `ExperimentalAccuracy(test_seen=0.5)` を 5 回（random seed 1–5）実行して平均（原著も複数 seed の平均, §4.2.4）。

報告値は図のピクセル読み取り（`results/11_TxPert/reported_values_digitized.tsv` に軸の較正と画素位置を記録。分解能 ≈0.001）。再現値は batch = GEM group。

| 図 | パネル | 手法 | 報告値（読取） | 再現 seed 1 | 差 | 再現 seed 1–5 平均 ± SD |
|---|---|---|---|---|---|---|
| Fig. 11 | Overall（全 test 条件） | General | 0.663 | 0.669 | +0.006 | 0.655 ± 0.019 |
| Fig. 11 | Both singles seen（combo_seen2） | General | 0.832 | 0.836 | +0.004 | 0.867 ± 0.034 |
| Fig. 11 | One single seen（combo_seen1） | General | 0.682 | 0.689 | +0.007 | 0.718 ± 0.024 |
| Fig. 11 | No single seen（combo_seen0） | General | 0.683 | 0.682 | −0.001 | 0.580 ± 0.080 |
| Fig. 11 | Overall | Exp. reproducibility | 0.903 | 0.905 | +0.002 | 0.895 ± 0.011 |
| Fig. 11 | Both | Exp. reproducibility | 0.945 | 0.945 | +0.000 | 0.926 ± 0.018 |
| Fig. 11 | One | Exp. reproducibility | 0.911 | 0.909 | −0.002 | 0.909 ± 0.012 |
| Fig. 11 | None | Exp. reproducibility | 0.872 | 0.872 | +0.000 | 0.924 ± 0.033 |
| Fig. 3B | both singles seen | General | 0.822 | 0.836 | +0.014 | 0.867 ± 0.034 |
| Fig. 3B | both singles seen | Exp. reproducibility | 0.951 | 0.945 | −0.006 | 0.926 ± 0.018 |

- 相対差はすべて 5% 以内（seed 1）。seed 1 の再現値が Fig. 11 の全 8 値と ≤0.007 で一致し、seed 2–5 とは一致しない（例: combo_seen0 の General は seed 2–5 で 0.51–0.65）。
- Fig. 3B の General（0.822）と Fig. 11 Both の General（0.832）は図上で異なり、TxPert も 0.829 vs 0.843 と異なる。Fig. 3B は Fig. 11 とは別の実行（別の分割・設定）による可能性がある（未確認）。
- Batch only（学習モデル）は公開コードに実装が無く、再現していない。
- batch 定義の感度解析（単一 batch）: General / Exp. reproducibility とも GEM group 版との差は全サブグループ・全 seed で ≤0.007（大半は ≤0.001）。例: seed 1 の combo_seen2 General 0.8360（GEM 0.8361）、Overall 0.6691（0.6690）。batch 定義の違いでは報告値との一致度は区別できない（Norman では GEM group 間の対照平均の差が小さい）。

## 6. Baseline Audit

### 6.1 方法
- 加法モデルは `scripts/rba_additive.py`（無修正、`mode="set"`: GEARS / TxPert はモデル入力で順序を区別せず、General baseline も `A+ctrl` と `ctrl+A` を同一 single として扱う, `baselines.py` L197–204）。
- 学習情報範囲: 主 = GEARS train の条件（対照を含む）、感度 = train+val。test の発現は一切使わない（`assert_disjoint` で確認）。
- Additive-Regression の λ: train 内 5-fold CV（多重摂動条件で fold）。選ばれた λ は train で全 seed 0.1、train+val で 0.01（seed 1）/0.1（seed 2–5）。デザイン行列はフルランク（train: 69 パラメータ、train+val: 77, seed 1）。
- 出力形式: 細胞レベル。各 test 細胞の予測 = 原著 General baseline / TxPert に与えられるのと同じ batch-matched 平均対照（`XcelltypePerturbDataset._get_control_data`）+ (ŷ(P) − ȳ_ctrl,train)。評価は公式 `compute_metrics(match_cntr=True)` の Pearson Δ（全 5,045 遺伝子、条件ごとに計算して平均）。適用不能な条件には予測を代入しない。

### 6.2 適用率（batch = GEM group、5 split 合計）
| サブグループ（GEARS 定義） | test 条件 | Additive-Single 適用（train） | Additive-Regression 推定可能（train） | 同（train+val） |
|---|---|---|---|---|
| combo_seen2 | 90 | 64 (71%) | 64 (71%) | 90 / 90 (100%) |
| combo_seen1 | 254 | 0 | 0 | 0 |
| combo_seen0 | 32 | 0 | 0 | 0 |
| unseen_single | 185 | 0 | 0 | 0 |
→ Fig. 11 の One / None single seen と Overall は加法モデルと比較不能（適用可能条件 0 件。Overall は部分的に適用可能だが全条件での比較は不可）。

### 6.3 Pearson Δ（combo_seen2 = Fig. 3B / Fig. 11 "Both"、batch = GEM group）
適用可能部分集合（両 single が train にある条件、split ごとに 15/15/9/12/13 件）:

| split (seed) | n | General（原著） | Additive-Single (train) | Additive-Regression (train) | Exp. repro |
|---|---|---|---|---|---|
| 1 | 15 | 0.9212 | 0.9211 | 0.9049 | 0.9422 |
| 2 | 15 | 0.9286 | 0.9286 | 0.9268 | 0.9359 |
| 3 | 9 | 0.9320 | 0.9320 | 0.9260 | 0.9429 |
| 4 | 12 | 0.9043 | 0.9042 | 0.9033 | 0.9264 |
| 5 | 13 | 0.9018 | 0.9017 | 0.9088 | 0.9253 |
| 平均 | | 0.9176 | 0.9175 | 0.9140 | 0.9345 |

GEARS 定義の combo_seen2 全体（Fig. 11 Both と同じ条件集合）:

| split | n | General（原著） | うち General が完全に局所 Δ | Additive-Single (train+val) | Additive-Regression (train+val) |
|---|---|---|---|---|---|
| 1 | 19 | 0.8361 | 15 | 0.9107 | 0.9107 |
| 2 | 16 | 0.9221 | 15 | 0.9256 | 0.9290 |
| 3 | 19 | 0.8486 | 9 | 0.9061 | 0.9094 |
| 4 | 18 | 0.8521 | 12 | 0.9081 | 0.9045 |
| 5 | 18 | 0.8778 | 13 | 0.9025 | 0.9055 |
| 平均 | | 0.8673 | | 0.9106 | 0.9118 |

対応のある差（`paired_differences.tsv`。split 単位の差の 5 split t 区間、split 内は条件 bootstrap 10,000 回）:
- 適用可能部分集合, Additive-Single(train) − General: −0.00004 [−0.00008, −0.00001]、条件ごとの差の最大 0.0008。**両者は実質的に同じ予測**（原著の General baseline は両 single が train にある場合 Additive-Single と同一の式。差は Δ を細胞ごとの batch 対照で計算するか全対照平均で計算するかのみ）。
- 適用可能部分集合, Additive-Regression(train) − General: −0.0036 [−0.0141, +0.0069]。
- combo_seen2 全体, Additive-Single(train+val) − General: +0.043 [+0.008, +0.079]、Additive-Regression(train+val) − General: +0.044 [+0.011, +0.078]（General は val 側 single を global Δ で代替しているため）。

図: `results/11_TxPert/figures/fig3B_fig11_with_additive.png`（棒と破線 = 原著図の読み取り値、マーカー = RBA の値。TxPert の棒は報告値）。

### 6.4 順位（点推定・参照比較のみ）
- 原著手法群（報告値, Fig. 11 Both）: TxPert 0.843 > General 0.832 > scLAMBDA 0.769 > GEARS 0.600。
- RBA の加法モデルは TxPert と同じ条件集合で評価できない（TxPert の予測が無い）。参考として、combo_seen2 全 19 条件（seed 1）での Additive-Single / Additive-Regression（train+val）0.911 / 0.911 は報告 TxPert 0.843 を上回る。train のみの加法モデルは 15 条件でしか定義されず（0.921 / 0.905）、19 条件での TxPert 値と直接比べられない（§8.3 の規則により順位逆転は主張しない）。

### 6.5 感度解析: 単一 batch
単一 batch（全対照の平均を対照とする）では、適用可能部分集合で Additive-Single(train) − General = 0.00000（5 split すべてで条件ごとに一致）となり、**原著 General baseline が両 single が train にある場合に Additive-Single と完全に同一であることを数値で確認**した（GEM group 版での差 ≤0.0008 は対照の batch 対応の差のみによる）。
その他の値（5 split 平均）: 適用可能部分集合 General 0.9175 / AS(train) 0.9175 / AR(train) 0.9139、combo_seen2 全体 General 0.8673 / AS(train+val) 0.9106 / AR(train+val) 0.9117。AR(train) − General = −0.0036 [−0.0141, +0.0069]。GEM group 版と結論は変わらない。

## 7. 暫定 Claim Audit

| Claim | 尺度 | サブグループ | 加法モデル | 適用 (train) | 判定 | 報告値参照比較（§6.4、主判定ではない） |
|---|---|---|---|---|---|---|
| C1 "outperforms the Additive Baseline" (Fig. 3B) | Pearson Δ | both singles seen | Additive-Single | 64/90 (71%) | **判定不能（再現不能）** | TxPert 0.829（Fig. 3B 読取）。RBA: 適用可能部分集合 0.918（5 split 平均, train）、combo_seen2 全体 0.911（train+val）。原著の Additive baseline の値は val 側 single の global Δ 代替を含む |
| C1 | Pearson Δ | both singles seen | Additive-Regression | 64/90 (71%) | **判定不能（再現不能）** | 同 0.914（train）、0.912（train+val） |
| C1（Fig. 11 Both） | Pearson Δ | both singles seen | Additive-Single / Regression | 同上 | **判定不能（再現不能）** | TxPert 0.843 vs seed 1 の 19 条件で AS/AR (train+val) 0.911 / 0.911 |
| C3 highly competitive（Fig. 11 One / None） | Pearson Δ | one / no single seen | 両方 | 0 / 0 | **判定不能（加法比較不能）** | — |
| C3（Fig. 11 Overall） | Pearson Δ | 全 test 条件 | 両方 | 15/107 等（部分） | **判定不能（再現不能）** | 全条件では加法モデル未定義 |
| C2（vs GEARS, scLAMBDA） | — | — | — | — | 対象外（加法モデルとの比較ではない） | — |

解釈（判定とは別欄）:
- 原著自身が「Additive baseline」と呼んで比較したものは、seed 1 相当の分割では 19 件中 4 件が加法予測ではなく global Δ 代替であり、その分だけ値が低い（0.836 vs 両 single が実在する 15 件で 0.921）。TxPert もこの 4 件の single を学習していない（validation はモデル選択のみ）ので、TxPert 側も不利な条件であり、加法側だけが不利とは言えない。TxPert の条件別の値が無いため、どちらが有利かは判定できない。
- 原著の Fig. 3B での差（0.829 vs 0.822、読取差 0.007）は図上のエラーバー（TxPert ±0.003）と同程度で、原著は検定を行っていない。

## 8. 問題と対応、未確認事項、ユーザー判断事項
- 問題と対応:
  - 公開 `main.py` の baseline モードが評価しない → `trainer.test()` を追加（最小限の修正として記録）。
  - 単一 batch 版は対照平均を細胞ごとに 7,353 細胞から計算するため 8 倍遅い → 単一 batch 版では `trainer.test()` の二重実行を省略（gem 版で直接計算と一致することを確認済み）。
  - Norman の batch・正規化・分割 seed が未記載 → GEM group を主、単一 batch を感度とし、seed 1–5 を実行。seed 1 が報告値と一致。
- 未確認事項: Norman「94 single / 110 double」の由来、TxPert が用いた GEARS 分割の版・seed（seed 1 と推定）、batch 定義（GEM group と推定）、Norman の正規化、エラーバーの定義と反復数、Fig. 3B と Fig. 11 Both が別実行か、TxPert の "both seen" が GEARS 定義か train 実観測か（General の再現からは GEARS 定義と推定）、Fig. 11 Overall が unseen single を含むか（数値から推定）。
- ユーザー判断事項: TxPert を公開グラフ（STRING + GO）で独自に再学習するか（学習設定を推測で決める必要があり、原著モデルの再現とは見なせない。実施する場合は「非公開部分の独自再実装」かつ別モデルとして扱う。GPU 時間は未見積もり）。

## 9. 次の作業
- （承認があれば）公開 KG での TxPert 独自再学習の可否検討と GPU 見積もり。
- Phase 4: Metric Audit（retrieval 等）、val 側 single を含む 4 件の条件別解析。

## 10. ユーザー判断の記録（2026-12-11）
- TxPert を公開グラフ（STRING + GO）で独自に再学習するか: **実施しない**（ユーザー判断、2026-12-11）。C1 は「判定不能（再現不能）」で確定。報告値参照比較は副次として残す。
