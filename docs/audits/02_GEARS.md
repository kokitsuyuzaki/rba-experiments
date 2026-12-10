# 02 GEARS — Phase 2/3 監査報告（原著再現・Baseline Audit・暫定 Claim Audit）

作成: 2026-12-10 / 担当: 02 GEARS サブエージェント / Notebook: `notebooks/02_GEARS.ipynb` / 状態: `results/02_GEARS/status.json`
補助コード: `scripts/papers/02_GEARS/`（`prep_data.py`, `run_gears.py`, `run_all.sh`, `additive.py`, `gears_eval.py`, `analyze.py`, `build_notebook.py`）

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 環境 `rba-gears` | 実行済み（cell-gears 0.1.1） |
| データ・分割（seed 1–5） | 実行済み。Phase 1 の分割とバイト一致 |
| No-Perturb（原著比較手法, epochs=0） | 実行済み（CPU 評価。学習パラメータなし） |
| GEARS 本学習（15 epochs × 5 seeds） | **実行中（GPU キュー待ち）**: tmux `02_main`。pilot（1 epoch）完了: 137 s/epoch, VRAM 0.91 GB, RSS 18.3 GB, ckpt 8.5 MB → 本番見積り約 3.3 GPU 時間 |
| GRN / CPA（原著比較手法） | **未実行**（§5.3。報告値のみ参照） |
| Additive-Single / Additive-Regression | 実行済み（train / train+val） |
| 原著尺度での GEARS vs 加法モデル比較・暫定 Claim Audit | **GEARS 本番完了待ち**（未判定） |


## 2. 環境

| 項目 | 版 | 原著との差 |
|---|---|---|
| Python | 3.10 | 原著未記載 |
| cell-gears | **0.1.1**（PyPI。インストール済みファイルは GEARS git 5866c6b の `gears/*.py` と完全一致） | GEARS_misc `paper/fig2_train.py` 冒頭の "Tested with GEARS v 0.1.1" に合わせた |
| torch / CUDA | 2.3.1+cu121 | 原著未記載（requirements 無固定）。L40S (sm_89) 対応のため選択 |
| torch_geometric | 2.5.3 | 同上 |
| numpy / pandas / scanpy / scikit-learn | 1.26.4 / 2.2.3 / 1.10.4 / 1.7.2 | 無固定。sklearn は pip の依存解決で 1.7.2 |

**どのコードが Fig. 2f を生成したか（調査結果）**
- GEARS_misc `paper/Fig2f.ipynb` は非公開 wandb プロジェクト `kexinhuang/pert_gnn_simulation_norman2019` の run（`gears2_seed1..5`, `No_Perturb_1..5`, `CPA_1..5`, `Linear_grnboost_top50_linear_1..5`）から作図しており、同ノートブックに印字された相対改善 0.324 / 0.472 / 0.538 は論文 Fig. 2f の −32.4 / −47.2 / −53.8 % と一致する（このノートブックが論文図を作ったことは確認できる）。
- しかし run を生成したコード版は特定できない（wandb は非公開。ログインしない）。候補は (a) GEARS_misc 同梱の `gears/`（GEARS git 0a7d43b, 2023-01-22 と実質同一。`/dfs/...` パスがハードコードされ単体では動かない。`default_pert_graph` 引数なし）、(b) `paper/fig2_train.py`（2023-11-30 更新、"Tested with GEARS v 0.1.1"、epochs 15・batch 32・hidden 64・`default_pert_graph=False`）、(c) `paper/reproduce_preprint_results.ipynb`（"pip version of GEARS (v0.0.4)"）。Fig2f.ipynb の最終 run 名（2023-01-15 コミット）と (b) の作成日は一致しない。
- **本監査は (b) を cell-gears 0.1.1 で無修正実行**した（著者が Fig. 2 用に公開した学習スクリプトであり、版が明記されているため）。論文の数値と同一コードである保証はない（§8）。
- cell-gears 0.1.1 と 0.1.2 の差は `custom` split の扱いのみ（git diff 5866c6b..df09d7a）で、simulation split と学習・評価には影響しない。

**逸脱（いずれもアルゴリズムは不変）**: wandb 記録なし（`weight_bias_track=False`）; device `cuda`（原著 `cuda:3`）; `torch.manual_seed(seed)` を追加（原著は torch 乱数を固定しない）; `make_GO` の Pool を 25→4（CPU 上限。各遺伝子の行を独立に計算するため出力同一）; No-Perturb は CPU で評価（学習パラメータなし、モデル出力 = 入力対照細胞）。

## 3. データ

- 取得元: Harvard Dataverse file 6154020（`PertData.load('norman')` の URL）。`perturb_processed.h5ad` md5 `0b7f5cd203a27ff6e54c242213885ccc`（Phase 1 と同一）。共有 raw を `/data/rba/processed/02_GEARS/data/` にシンボリックリンクし、分割・`data_pyg/cell_graphs.pkl`（3.5 GB）・GO グラフ `go_essential_norman.csv`（3,127 遺伝子, 673,899 辺）はこの論文専用ディレクトリに作成。詳細は `results/02_GEARS/provenance.tsv`。
- 読込時 91,205 細胞 × 5,045 遺伝子 → GO フィルタ後 89,357 細胞、277 条件（ctrl 1, 単独ラベル 148, 2 遺伝子 128）。除外 7 条件（IER5L+ctrl, ctrl+IER5L, KIAA1804+ctrl, RHOXF2BB+ctrl, LYL1+IER5L, RHOXF2BB+SET, RHOXF2BB+ZBTB25）は Phase 1 と同一。`default_pert_graph=False`（遺伝子集合 = データ遺伝子 + 摂動遺伝子）でも既定グラフでも GO フィルタ結果は同じだった。
- 発現スケール: GEARS 提供の処理済み値（log 正規化、最大 8.90）をそのまま使用。再処理はしていない（正規化の target sum は未確認のまま）。

## 4. 分割

- cell-gears 0.1.1 `prepare_split('simulation', seed)`（`train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`）で seed 1–5 を生成。**分割 pkl は Phase 1（cell-gears 0.1.2）と md5 一致**。
- 条件数（train/val/test）: seed1 139/31/107, seed2 140/20/117, seed3 133/35/109, seed4 140/26/111, seed5 131/29/117。
- test サブグループ（combo_seen0 / seen1 / seen2 / unseen_single）: 9/43/19/36, 12/52/16/37, 4/51/19/35, 4/52/18/37, 3/56/18/40。
  論文の表記との対応: combo_seen2 = "0 unseen of 2", combo_seen1 = "1 unseen of 2", combo_seen0 = "2 unseen of 2"。
- validation の使われ方: `GEARS.train()`（0.1.1 gears.py）で毎 epoch val の `mse_de` を計算し最小の epoch のモデルを `best_model` としてテストに用いる（**モデル選択のみ**、学習データには入れない）。
- 原著定義と実際の学習観測の差（Phase 1 と同じ）: combo_seen2 のうち seed あたり 4/1/10/6/5 件（train のみの範囲）は、構成遺伝子の単独摂動が第 2 段階で val に移っており train に存在しない。

## 5. 原著再現

### 5.1 実装区分（§6.2）
- GEARS: 公式実装による再現（fig2_train.py + cell-gears 0.1.1、設定・パスのみ変更）。**本番実行中**。
- No-Perturb: 公式実装による再現（同スクリプトの `--model no_perturb`）。
- GRN, CPA: **未実行**（原著の報告値を参照した比較のみ）。理由: GRN は `paper/GRN/run_GRN_baseline.py` が公開されていない内部モジュール（`data.PertDataloader`, `inference_new`, `utils.parse_any_pert`）と `/dfs/project/perturb-gnn/graphs/...` の SCENIC/GRNBoost グラフ・学習済み重みに依存し、グラフ生成もノートブック（SCENIC_norman.ipynb → graph_filtering.ipynb → learn_weights.py）経由で、再実行には非公開部分の独自再実装が必要。CPA は 2021 年版 CPA の別環境（`paper/CPA_reproduce/`）が必要で、本タスクの範囲では未着手（01_CPA 監査とは条件が異なるため流用しない）。

### 5.2 報告値と再現値

**SI Table 6（Norman, 5 splits, 全テスト条件）** — 表の "MSE" / "Pearson DE" がどのコード指標かは論文に定義がない（未確認）。No-Perturb の再現値は `mse_top20_de_non_dropout`（全テスト条件平均）と `pearson_delta`（全遺伝子）に最もよく一致した。

| 手法 | 報告 MSE | 再現 mse_top20_de_non_dropout（平均±SD, 5 runs） | 報告 Pearson DE | 再現 pearson_delta | 参考: mse_de / pearson_delta_de |
|---|---|---|---|---|---|
| No Perturb | 0.551 ± 0.029 | 0.563 ± 0.060（相対差 +2.2%） | 0.004 ± 0.006 | 0.003 ± 0.005 | 0.468 / 0.020 |
| GEARS | 0.216 ± 0.053 | 実行中 | 0.556 ± 0.030 | 実行中 | |
| CPA | 0.354 ± 0.049 | 未実行 | 0.440 ± 0.036 | 未実行 | |

**Fig. 2f（正規化 MSE, 原著値は図からの目視読み取り, ±0.01 程度）**: GEARS 0.23 / 0.33 / 0.41、CPA 0.34 / 0.63 / 0.89、GRN 0.79 / 0.85 / 0.93（0/1/2 unseen of 2）。読み取り値から計算した GEARS の CPA 比改善 33% / 48% / 54% は図中の 32.4 / 47.2 / 53.8% と整合。GEARS 再現値は実行中。
No-Perturb の正規化定数（再現, 5 runs 平均の生 MSE）: combo_seen2 0.648, combo_seen1 0.672, combo_seen0 0.755。

## 6. Baseline Audit

### 6.1 学習情報と設定
- 発現空間・評価遺伝子は GEARS のまま（5,045 遺伝子、`top_non_dropout_de_20` は著者が全データで計算したもの。評価遺伝子の選択にのみ使用し、全手法で同一）。
- `mode="set"`（GEARS は摂動埋め込みを和で合成し順序を区別しない）。`A+ctrl`/`ctrl+A` の細胞は同一単独摂動として平均。評価は GEARS の条件ラベルどおり。
- 予測は条件平均ベクトル。GEARS の評価尺度は予測・真値ともに条件内平均にしてから計算するため、平均ベクトルを直接評価するのと同値（`gears_eval.py` を GEARS 0.1.1 の出力と照合: No-Perturb 5 runs で全尺度の最大絶対差 < 3e-7、真値平均の差 < 1e-5）。
- Additive-Regression: λ は train 内部 5-fold CV（多重条件で fold）で 0.1（seed1 train+val のみ 0.01）。デザイン行列はフルランク（train 69/69, train+val 77/77）。

### 6.2 適用率（Fig. 2f の 2 遺伝子サブグループ）
| seed | combo_seen2 条件数 | 適用（train, Single = Regression） | 適用（train+val） | combo_seen1 / seen0 |
|---|---|---|---|---|
| 1 | 19 | 15 (79%) | 19 | 0 / 0 |
| 2 | 16 | 15 (94%) | 16 | 0 / 0 |
| 3 | 19 | 9 (47%) | 19 | 0 / 0 |
| 4 | 18 | 12 (67%) | 18 | 0 / 0 |
| 5 | 18 | 13 (72%) | 18 | 0 / 0 |

### 6.3 原著尺度での比較
GEARS 本番完了待ち。現時点で得られている値（参考）:
- 適用可能集合上の正規化 MSE（Fig. 2f の正規化定数 = 全 combo_seen2 の No-Perturb 平均で除算、5 splits 平均±SD）: Additive-Single 0.078 ± 0.017（train）/ 0.074 ± 0.009（train+val）、Additive-Regression 0.059 ± 0.023 / 0.053 ± 0.013、同じ集合上の No-Perturb 1.05 ± 0.24 / 1.00 ± 0.14。
- 報告値参照比較（§6.4, 主判定ではない。条件集合が異なる）: 論文 Fig. 2f の GEARS（0/2 unseen, 全条件）≈ 0.23、CPA ≈ 0.34。

## 7. 暫定 Claim Audit
GEARS 本番完了後に実施（主要比較は結果を見る前に `results/02_GEARS/primary_comparisons.json` に記入済み: C1 × `mse_top20_de_non_dropout` × combo_seen2 × 適用可能集合 × train 範囲、5 split の per-split 差の t 区間）。
combo_seen1 / combo_seen0（論文 "1/2 unseen of 2"）は加法モデル適用 0 件 → **判定不能（加法比較不能）**。

## 8. 問題と対応・未確認事項・ユーザー判断事項
- Fig. 2f を生成したコード版は未確認（§2）。本監査の GEARS 値は「fig2_train.py + 0.1.1」の値として報告する。
- SI Table 6 の指標定義は未確認（No-Perturb の一致から `mse_top20_de_non_dropout` 全条件平均・`pearson_delta` と推定）。
- 原著は torch 乱数・対照細胞の対応付け（`cell_graphs.pkl` 作成時の `np.random.randint`）を固定しないため、完全な数値一致は期待できない。
- GRN・CPA の再実行は未実施。必要ならユーザー判断（GRN は非公開部分の独自再実装になる）。
- 不確かさ: 5 split（各 split で学習も別）を単位とする t 区間。split 間で test 条件が重複する（GEARS 分割の性質）ため区間は楽観的になりうる。

## 9. 次の作業
1. GPU キューで GEARS 5 seeds（`02_main`）完了後、`analyze.py` → `build_notebook.py` → Notebook 実行、本報告 §5–7 を更新。
2. 必要に応じ GRN / CPA ベースラインの再実行可否をユーザーと協議。
