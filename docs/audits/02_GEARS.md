# 02 GEARS — Phase 2/3 監査報告（原著再現・Baseline Audit・暫定 Claim Audit）

作成: 2026-12-10 / 担当: 02 GEARS サブエージェント / Notebook: `notebooks/02_GEARS.ipynb` / 状態: `results/02_GEARS/status.json`
補助コード: `scripts/papers/02_GEARS/`（`prep_data.py`, `run_gears.py`, `run_all.sh`, `additive.py`, `gears_eval.py`, `analyze.py`, `build_notebook.py`）

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 環境 `rba-gears` | 実行済み（cell-gears 0.1.1） |
| データ・分割（seed 1–5） | 実行済み。Phase 1 の分割とバイト一致 |
| No-Perturb（原著比較手法, epochs=0） | 実行済み（CPU 評価。学習パラメータなし） |
| GEARS 本学習（15 epochs × 5 seeds） | **実行済み**（2026-12-10 16:49 完了、rc=0）。1 seed あたり学習 1,360–1,481 s（約 95 s/epoch、train/val 評価込み）、VRAM 0.91 GB、RSS 18.9 GB、ckpt 8.5 MB。pilot（1 epoch, 137 s）も実行済み |
| GRN / CPA（原著比較手法） | **未実行（統括エージェント決定）**。報告値のみ参照（§5.1） |
| Additive-Single / Additive-Regression | 実行済み（train / train+val） |
| 原著尺度での GEARS vs 加法モデル比較・暫定 Claim Audit | **実行済み**（§6–7） |

**要約**:
- Fig. 2f の再現（GEARS の正規化 MSE, 0/1/2 unseen of 2）は 0.248 / 0.386 / 0.522。図からの読み取り値 0.23 / 0.33 / 0.41 に対し +8% / +17% / +27%。順位（GEARS < CPA < GRN、CPA・GRN は報告値）は点推定で維持。
- 0/2 unseen（combo_seen2）の加法モデル適用可能集合で、Additive-Single と Additive-Regression はいずれも原著尺度（top-20 DE MSE）で GEARS より有意に良い（5 split の t 区間が 0 を含まない）。train 範囲での正規化 MSE は GEARS 0.220、Additive-Single 0.078、Additive-Regression 0.059。暫定判定は両加法モデルとも **逆転**。副次尺度（pearson_delta、逆方向率、mse_de）でも同方向。
- 1/2・2/2 unseen of 2 は加法モデル適用 0 件のため **判定不能（加法比較不能）**。
- GEARS 値は「`fig2_train.py` + cell-gears 0.1.1」による再現値である。Fig. 2f を生成したコード版（非公開 wandb run）は **未確認**。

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
- GEARS: **公式実装による再現**（`GEARS_misc/paper/fig2_train.py` + cell-gears 0.1.1。変更は設定・パスと §2 の逸脱のみ）。ただし Fig. 2f の数値を生成したコード版は未確認（§2）なので、ここでの値は「fig2_train.py + cell-gears 0.1.1 の再現値」として扱う（統括エージェント決定, 2026-12-10）。
- No-Perturb: 公式実装による再現（同スクリプトの `--model no_perturb`, epochs=0）。
- GRN, CPA: **原著の報告値を参照した比較のみ**。統括エージェントの決定（2026-12-10）により再実行しない。理由は次のとおり。
  - GRN: `paper/GRN/run_GRN_baseline.py` が、公開されていない内部モジュール（`data.PertDataloader`, `inference_new`, `utils.parse_any_pert`）と `/dfs/project/perturb-gnn/graphs/...` の SCENIC/GRNBoost グラフ・学習済み重みに依存する。再実行には非公開部分の独自再実装が必要になる。
  - CPA: 2021 年版 CPA の別環境（`paper/CPA_reproduce/`）が必要。GPU 時間に余裕があれば後日再検討する。01_CPA 監査の結果は条件が異なるため流用しない。

### 5.2 報告値と再現値

**Fig. 2f（`mse_top20_de_non_dropout` を No-Perturb で正規化、全テスト 2 遺伝子条件）**
- 報告値は図の目視読み取り（誤差 ±0.01 程度）。原著のエラーバーは seaborn の 95% CI（5 runs）で、数値は非公開。
- 再現値は 5 splits の平均 ± SD と、95% t 区間。正規化は GEARS_misc の Fig2f.ipynb と同一で、各 run のサブグループ平均を No-Perturb 5 runs のサブグループ平均で割る。

| サブグループ（論文表記） | 報告 GEARS | 再現 GEARS | 95% CI | 相対差 | 5/10/20% 以内 | 報告 CPA | 報告 GRN |
|---|---|---|---|---|---|---|---|
| combo_seen2（0 unseen of 2） | 0.23 | 0.248 ± 0.054 | [0.181, 0.315] | +7.9% | ×/○/○ | 0.34 | 0.79 |
| combo_seen1（1 unseen of 2） | 0.33 | 0.386 ± 0.102 | [0.260, 0.512] | +16.9% | ×/×/○ | 0.63 | 0.85 |
| combo_seen0（2 unseen of 2） | 0.41 | 0.522 ± 0.288 | [0.163, 0.880] | +27.2% | ×/×/× | 0.89 | 0.93 |

- いずれも再現値の 95% CI は報告値を含む。combo_seen0 は条件数が 3–12 件/split と少なく、split 間のばらつきが大きい（split ごとの値: 0.26 / 0.63 / 0.53 / 0.25 / 0.94）。
- No-Perturb の正規化定数（生 MSE, 5 runs 平均）: seen2 0.648、seen1 0.672、seen0 0.755。
- 原著結論の維持（原著手法群のみ、点推定）: 再現 GEARS は報告 CPA・報告 GRN を全サブグループで下回る（順位 GEARS < CPA < GRN は維持）。
- 報告 CPA に対する改善率は 27% / 39% / 41% で、図中の 32.4 / 47.2 / 53.8% より小さい。0/2 unseen では「30% 超」を下回る。CPA は報告値であり条件・乱数が同一ではないため、参考値。

**SI Table 6（Norman, 全テスト条件, 5 runs 平均 ± SD）**
- 表の "MSE" と "Pearson DE" がどのコード指標かは論文に定義がない（未確認）。
- No-Perturb の一致から、"MSE" は `mse_top20_de_non_dropout`（全テスト条件平均）、"Pearson DE" は `pearson_delta`（全遺伝子）と推定した。

| 手法 | 報告 MSE | 再現 MSE | 相対差 | 報告 Pearson DE | 再現 pearson_delta | 相対差 | 参考: mse_de / pearson_delta_de |
|---|---|---|---|---|---|---|---|
| No Perturb | 0.551 ± 0.029 | 0.563 ± 0.060 | +2.2% | 0.004 ± 0.006 | 0.003 ± 0.005 | — | 0.468 / 0.020 |
| GEARS | 0.216 ± 0.053 | 0.244 ± 0.062 | +12.8% | 0.556 ± 0.030 | 0.539 ± 0.012 | −3.0% | 0.211 / 0.669 |
| CPA | 0.354 ± 0.049 | 未実行 | | 0.440 ± 0.036 | 未実行 | | |

- 再現値はすべて「報告平均 ± 2SD」の範囲に入る。
- 本 Notebook の評価関数 `gears_eval.py` は、GEARS 0.1.1 の出力（GEARS 5 runs + No-Perturb 5 runs）と全尺度で最大絶対差 < 3e-7 で一致した。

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

### 6.3 原著尺度での比較（0/2 unseen = combo_seen2、加法モデル適用可能集合）
- GEARS と No-Perturb も、加法モデルと同じ条件集合で再集計した。適用集合は Single と Regression で同一。
- 値は 5 splits の「split 内平均」の平均 ± SD。正規化 MSE は Fig. 2f の定数（全 combo_seen2 の No-Perturb 平均 0.648）で割った値。
- 全テスト条件での GEARS 値（§5.2: 0.248）とは区別する。

| 情報範囲 | 条件数/split | 尺度 | GEARS | Additive-Single | Additive-Regression | No-Perturb |
|---|---|---|---|---|---|---|
| train（主） | 15,15,9,12,13 | 正規化 MSE top-20 DE | 0.220 ± 0.041 | 0.078 ± 0.017 | 0.059 ± 0.023 | 1.050 ± 0.241 |
| train | 同上 | mse_top20_de_non_dropout（生） | 0.143 | 0.051 | 0.038 | 0.680 |
| train | 同上 | pearson_delta（全遺伝子, Fig. 2c 尺度） | 0.687 | 0.917 | 0.914 | −0.012 |
| train | 同上 | 逆方向率 top-20（Fig. 2d 尺度） | 0.059 | 0.002 | 0.001 | 0.495 |
| train | 同上 | mse_de | 0.120 | 0.043 | 0.029 | 0.564 |
| train+val（感度） | 19,16,19,18,18 | 正規化 MSE top-20 DE | 0.248 ± 0.054 | 0.074 ± 0.009 | 0.053 ± 0.013 | 1.000 ± 0.135 |
| train+val | 同上 | pearson_delta | 0.662 | 0.911 | 0.912 | −0.006 |

- 図: `results/02_GEARS/figures/fig2f_reproduction_with_additive.{png,svg}`
  - 左: Fig. 2f の再現と報告値。
  - 右: 適用可能集合で、同じ集合の No-Perturb で正規化した値。
- 順位の変化（点推定）: 原著手法群のみでは GEARS が 1 位（No-Perturb 比）。いずれかの加法モデルを加えると加法モデルが 1 位、GEARS が 2 位になる。これは全尺度・両範囲で同じ。
- 報告値参照比較（§6.4、主判定ではなく条件集合も異なる）: 論文 Fig. 2f の 0/2 unseen の値は GEARS ≈ 0.23、CPA ≈ 0.34、GRN ≈ 0.79。加法モデル（適用集合）は 0.06–0.08。
- 不確かさ: 単位は split（seed 1–5。各 split で学習も別）。per-split 平均差の 95% t 区間（df = 4）を用いた。split 間で test 条件が重複し、同じ遺伝子を含む組合せ間にも依存があるため、区間は楽観的になりうる。

## 7. 暫定 Claim Audit
- 主要比較は結果を見る前に `results/02_GEARS/primary_comparisons.json` に記入した（2026-12-10T13:02Z）。
- Δ = M(GEARS) − M(加法)。M は「大きいほど良い」向きにそろえた値（MSE は符号を反転）。
- B* は再現値のある原著比較手法 = No-Perturb（CPA・GRN は報告値のみ）。
- 全行は `results/02_GEARS/claim_audit_provisional.tsv`。

| 主張 | 尺度 | サブグループ | 範囲 | 加法モデル | Δ 平均 [95% CI] | 有意差の方向 | 順位逆転（点推定） | 判定 |
|---|---|---|---|---|---|---|---|---|
| C1（主要） | mse_top20_de_non_dropout | 0/2 unseen | train | Additive-Single | −0.092 [−0.124, −0.060] | 加法が有意に良い | あり | **逆転** |
| C1（主要） | mse_top20_de_non_dropout | 0/2 unseen | train | Additive-Regression | −0.104 [−0.130, −0.078] | 加法が有意に良い | あり | **逆転** |
| C1（感度） | 同上 | 0/2 unseen | train+val | Additive-Single | −0.113 [−0.152, −0.073] | 加法が有意に良い | あり | 逆転 |
| C1（感度） | 同上 | 0/2 unseen | train+val | Additive-Regression | −0.126 [−0.161, −0.092] | 加法が有意に良い | あり | 逆転 |
| C3（副次） | pearson_delta | 0/2 unseen | train | Single / Regression | −0.230 [−0.288, −0.173] / −0.227 [−0.290, −0.163] | 加法が有意に良い | あり | 逆転 / 逆転 |
| C3（副次） | frac_opposite_direction_top20 | 0/2 unseen | train | Single / Regression | −0.057 [−0.104, −0.009] / −0.057 [−0.106, −0.009] | 加法が有意に良い | あり | 逆転 / 逆転 |
| 副次 | mse_de / pearson_delta_top20_de_non_dropout | 0/2 unseen | train | Single / Regression | すべて CI < 0 | 加法が有意に良い | あり | 逆転 |
| C1 | 全尺度 | 1/2 unseen, 2/2 unseen | — | 両方 | — | — | — | **判定不能（加法比較不能, 適用 0 件）** |
| C2（SI Table 6） | MSE / Pearson DE | 全テスト（単独含む） | — | 両方 | — | — | — | 判定不能（加法比較不能）。全テスト条件の大半は unseen 遺伝子を含み、適用は combo_seen2 の一部のみ。部分集合の結果は上の C1 行で扱った |

注記:
- 判定は experiment_plan v0.3 §8.3 を機械的に適用した暫定判定で、Phase 4 のレビュー後に確定する。
- 副次比較は多重性を調整していない。
- 「逆転」は原著の主張の範囲のうち **0/2 unseen の適用可能部分集合（47–94%、train 範囲）** に限られる。GEARS の主張の中心である unseen 遺伝子を含むサブグループ（1/2・2/2 unseen）では、加法モデルを定義できないため比較していない。
- 加法モデルは test の発現値を学習に使っていない（`ra.assert_disjoint` で確認）。評価遺伝子（top-20 DE）は著者が全データで計算したもので、全手法に同一に適用した。
- 同等性は主張しない。

## 8. 問題と対応・未確認事項・決定事項
- **決定事項（統括エージェント, 2026-12-10）**:
  - GRN・CPA は再実行しない。報告値のみ参照する（CPA は GPU 時間に余裕があれば後日再検討）。
  - GEARS 値は「fig2_train.py + cell-gears 0.1.1」による再現値として扱う。Fig. 2f を生成したコード版（非公開 wandb run）は未確認であることを明記する。
- 未確認: SI Table 6 の指標定義（No-Perturb・GEARS の一致から推定）、Fig. 2f の正確な数値（図の目視読み取り）。
- 原著は torch 乱数と対照細胞の対応付け（`cell_graphs.pkl` 作成時の `np.random.randint`）を固定しない。そのため完全な数値一致は期待できない。本監査は `torch.manual_seed(seed)` を加え、`cell_graphs.pkl` は 1 回作成して 5 split で共有した。
- 再現値は報告値より一貫して大きい（+8〜27%）。原因（コード版の違い、乱数、環境）は切り分けていない。
- B* が No-Perturb であるため、判定「逆転」は CPA の再現値がなくても変わらない（加法モデルが GEARS より有意に良いため）。
- 不確かさの区間は split 間の条件重複と遺伝子共有のため楽観的になりうる。遺伝子クラスター bootstrap は未実施（Phase 4 候補）。

## 9. 次の作業
1. 統括エージェントによる品質確認・commit。
2. Phase 4 候補: 遺伝子クラスター bootstrap による感度解析、ED Fig. 6a（LOO 非加法遺伝子 MSE）・Fig. 3c（GI precision@10）の扱いの検討、CPA 再実行の可否（GPU 時間次第）。
