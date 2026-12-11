# 12 scLAMBDA — Phase 2（原著再現）/ Phase 3（Baseline Audit・暫定 Claim Audit）報告書

- 担当: 論文別サブエージェント / 日付: 2026-12-10 / コホート: 追加（added）
- Notebook: `notebooks/12_scLAMBDA.ipynb`（kernel `rba-sclambda`、全セル実行済み・エラーなし）
- 結果: `results/12_scLAMBDA/`（`status.json`, `provenance.tsv`, `reported_values.tsv`, `repro.tsv`, `claims.tsv`, `claims_claim_level.tsv`, `applicability_*.tsv`, `baseline_subset_*.tsv`, `gi_rmse_*.tsv`, `w2_reference_check.tsv`, `figures/`）
- 補助コード: `scripts/papers/12_scLAMBDA/`（`make_splits.py`, `train_predict.py`, `run_all.sh`, `evaluate.py`, `eval_all.sh`, `aggregate.py`, `w2_reference_check.py`）
- 文献監査: `docs/literature/candidates/C01_scLAMBDA.md`

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| scLAMBDA 学習・予測（10 splits） | **実行済み**（公式実装 1916031 を無修正で実行。GPU 1.8 時間、`gpu_run.sh` 経由、rc=0） |
| 評価（PCC_delta / W2 on HVG・top-20 DEG、GI スコア RMSE） | **実行済み**（独自再実装。原著の評価・図作成スクリプトは非公開） |
| GenePert（原著の比較手法） | **実行済み**（独自再実装。公式 GenePert コードの ridge 設定に準拠） |
| GEARS, scGPT（原著の比較手法） | **未実行**（設定の記載がなく、scLAMBDA のデータ・分割への移植が必要。報告値は図の目視読み取りのみ） |
| Additive-Single / Additive-Regression | **実行済み**（train 主解析、train+val 感度解析） |
| 暫定 Claim Audit | **実行済み**（下記 §7） |
| 実行中ジョブ | なし |

state = **Baseline Audit完了**。再現区分（experiment_plan v0.3 §6.2）: scLAMBDA は「公式実装による再現」（モデル）＋「非公開部分の独自再実装」（評価）。報告値・順位・結論は再現された（§5）。

## 2. 環境

- Conda 環境 `rba-sclambda`（`envs/12_scLAMBDA.yml`, lock: `envs/12_scLAMBDA.lock.yml`）: Python 3.8.20, PyTorch 1.13.1+cu117, pandas 1.1.5, numpy 1.23.5, scipy 1.10.1, scanpy 1.9.3, anndata 0.8.0, scikit-learn 1.3.2, umap-learn 0.5.3。追加: POT 0.9.3（W2）, dcor 0.6（GI）, gdown 5.2.0（取得用）。
- 原著 `environment.yml`（1916031）の制約（python>=3.7, pytorch<=1.13.1, pandas=1.1.5, scikit-learn>=1.3.0, scipy>=1.10.1, matplotlib<3.7）をすべて満たす。著者 tutorial の出力パスが python3.8 環境だったため 3.8 を選択。
- GPU: NVIDIA L40S（driver 620.70.06）。torch 1.13.1+cu117 で問題なく動作（逸脱なし）。
- コード版: **1916031（2024-12-11, preprint 公開 3 日後）**を使用。`sclambda/` の中身は d71ea17（2024-11-25）と同一で、preprint 時点のコード。HEAD（a5be849）との差は `generate()` 既定 n_cells（1000→10000）、`train(retrain)`, `use_tg_coord`, MPS / multi-cell-line 対応。preprint の数値を生んだ可能性が最も高い版として 1916031 を採用し、`generate(n_cells=1000)` を明示した。
- 実測: 1 split あたり学習 412–750 秒（他論文のジョブと CPU を共有したため変動）、予測 66–125 秒、ピーク VRAM 4.1 GB、ピーク RSS 17 GB、チェックポイント 39 MB。

## 3. データ

| ファイル | 取得元 | md5 | サイズ |
|---|---|---|---|
| `adata_norman_preprocessed.h5ad` | 著者 Google Drive フォルダ 1koperOkF4SfGt9aJgJ1yiQnmDY6zKvLV（**匿名取得可**、gdown） | e4a5a42e443f0f3c61d78a16e17d18bb | 2.71 GB |
| `GPT_3_5_gene_embeddings_3-large.pickle` | 同上 | 1377dfe74d31f2c8bb082ccf0d9bafbe | 0.83 GB |

保存先 `/data/rba/raw/sclambda/drive/`、sha256 は `results/12_scLAMBDA/provenance.tsv`。pickle は読み込み前に pickletools で走査し、グローバル参照が numpy の `_reconstruct/ndarray/dtype` のみであることを確認した。

前処理の照合（著者配布の前処理済みデータをそのまま使用。追加の前処理なし）:
- 111,122 細胞 × **5,044 遺伝子**、235 条件（ctrl 11,855 細胞、単独 104、2 遺伝子 130）。細胞数・条件数は文献監査（tutorial 出力）と一致。遺伝子数は論文の "top 5,000 HVG" と一致しない（HVG flavor = seurat。作成スクリプトは非公開で理由は未確認）。
- `X` は float32 の log1p（自然対数）値。`expm1(X)/counts` は細胞内で一定（細胞ごとのサイズ因子正規化）。target sum は細胞間で一定でなく（約 11,000–12,000/ncounts）、正確な手順は未確認。
- 単独は `A+ctrl` 表記のみ（`ctrl+A` は 0 件）。h5ad は CPA/chemCPA 系の形式（`split_1..6`, `cov_cond`, `uns['rank_genes_groups_cov']` = 条件ごと top 200 DEG）。

## 4. 分割

- 原著コード `sclambda.utils.data_split(adata, seed=s)`（1916031、既定 simulation, 0.75/0.75、train を 0.9/0.9 で再分割して val）を無修正で呼び、seed 0–9 の 10 splits を再生成した（`/data/rba/processed/12_scLAMBDA/splits/split_seed{s}.json`。コードの commit と h5ad の md5 を記録）。
- **著者 tutorial（1916031 `demos/Norman_tutorial.ipynb` の保存出力、seed 0）の val サブグループ全体と test の combo_seen0 / combo_seen2 一覧が完全に一致**した（combo_seen1 も件数 44 と先頭 5 件が一致）。
- 論文で使った 10 splits の seed は記載がない。seed 0–9 を仮定した。§5 のとおり報告平均値との一致が非常に良く、同じ seed であった可能性が高い（確認はできない）。

test サブグループの件数（条件数）:

| seed | 0/1 seen（unseen single） | 0/2 seen | 1/2 seen | 2/2 seen |
|---|---|---|---|---|
| 0–9 | 26（全 seed） | 10, 10, 11, 5, 12, 10, 9, 4, 5, 6 | 44, 43, 53, 39, 52, 53, 51, 50, 40, 39 | 19, 20, 17, 22, 17, 17, 18, 19, 22, 22 |

- 命名: コードの `combo_seen0/1/2` は論文 Fig. 5a の 0/2, 1/2, 2/2 seen に対応する（GEARS と異なり名前と seen 数が一致）。
- **validation の使われ方**（`sclambda/model.py` `Model.train`）: 10 epoch ごとに val 摂動の PCC_delta 平均を計算し、最大の epoch のモデルを採用する（チェックポイント選択）。val の細胞は学習に入らない。ctrl は train。
- 原著定義の 2/2 seen と実際の train での観測状況の差: 第 2 段階の再分割で一部遺伝子が val 側へ移るため、2/2 seen のうち split ごとに 2–6 件は、train に単独摂動も当該遺伝子を含む組合せもない（scLAMBDA もそれらを学習時に観測していない）。

## 5. 原著再現

モデルは公式実装、評価は独自再実装（§8 の未確認事項を参照）。各 split で test 条件の平均を取り、10 splits で集計した。報告値には本文の平均値と図の目視読み取り中央値があり、前者は再現平均、後者は再現中央値と比べた（`results/12_scLAMBDA/repro.tsv`）。

| 図 | 尺度 | サブグループ | 手法 | 報告値 | 再現値（SD） | 相対差 |
|---|---|---|---|---|---|---|
| Fig. 5b | PCC_delta HVG | 全体 | scLAMBDA | 0.664（平均, 本文） | **0.666**（0.040） | +0.3% |
| Fig. 5b | W2 HVG | 全体 | scLAMBDA | 13.228（平均, 本文） | **13.182**（0.190） | −0.3% |
| Fig. 5b | PCC_delta HVG | 全体 | GenePert | 0.635（平均, 本文） | 0.632（0.039）独自再実装 | −0.5% |
| Fig. 5d | PCC_delta HVG | 0/2 seen | scLAMBDA | 0.593（平均, 本文） | **0.595**（0.152） | +0.3% |
| Fig. 5e | PCC_delta HVG | 1/2 seen | scLAMBDA | 0.718（平均, 本文） | **0.719**（0.044） | +0.2% |
| Fig. 5f | PCC_delta HVG | 2/2 seen | scLAMBDA | 0.850（平均, 本文） | **0.850**（0.037） | −0.1% |
| Fig. 5f | W2 HVG | 2/2 seen | scLAMBDA / GenePert | 13.2 / 16.8（中央値, 図） | 13.11 / 16.80 | −0.7% / 0.0% |
| Supp. Fig. 5e | PCC / W2 DEG | 2/2 seen | scLAMBDA | 0.91 / 2.75（中央値, 図） | 0.925 / 2.66 | +1.6% / −3.4% |
| Fig. 6a | GI RMSE magnitude / model fit / similarity | 2/2 seen | scLAMBDA | 0.22 / 0.09 / 0.08（中央値, 図） | 0.237 / 0.108 / 0.102 | +8% / +20% / +28% |

- Fig. 5 / Supp. Fig. 5 の scLAMBDA と GenePert の報告値 41 項目のうち 40 項目が相対差 5% 以内（例外は GenePert（独自再実装）の Supp. Fig. 5b PCC_DEG −12.8%。20% 以内では 41/41）。
- **原著の順位（Fig. 5b–f の HVG）は再現された**: 全体・全カテゴリで、scLAMBDA は再現 GenePert より PCC が高く、W2 が低い。GEARS・scGPT は未実行だが、報告値はすべての尺度で両者より劣る。DEG 版では 1/2 seen の PCC_DEG で GenePert の中央値が scLAMBDA と同程度以上（報告図 0.79 vs 0.76、再現 0.794 vs 0.767）であり、原著図でも「全カテゴリで最良」とは読み取りにくい。
- GI（Fig. 6a）: 再現した scLAMBDA の RMSE は報告より 8–28% 大きい（回帰法・遺伝子集合が未確認のため）。全 2/2 seen での GenePert（独自再実装）との比較では、model fit（0.109 vs 0.139）と similarity（0.108 vs 0.132）は scLAMBDA が低いが、**magnitude は平均で GenePert（0.252）が scLAMBDA（0.258）とほぼ同じかわずかに低い**（中央値では 0.237 vs 0.264 で scLAMBDA が低い）。原著図でも model fit と similarity の中央値は GenePert の方が低く見える。
- scLAMBDA の `predict()`（対照細胞を encoder に通す）と `generate()`（事前分布から生成）の差は、すべての尺度で 0.01 以内だった（Notebook §12）。
- 逸脱: 評価コード（独自再実装）、split seed（0–9 と仮定）、GenePert は独自再実装、GEARS・scGPT は未実行。

## 6. Baseline Audit

### 6.1 適用率（10 splits 合計、test 条件数）
| サブグループ | test 条件 | Additive-Single（train） | Additive-Regression（train） | 両モデル（train+val） |
|---|---|---|---|---|
| 0/1 seen（単独 unseen） | 260 | 0 | 0 | 0 |
| 0/2 seen | 82 | 0 | 0 | 0 |
| 1/2 seen | 464 | 0 | 0 | 0 |
| 2/2 seen | 193 | 157（81.3%） | 157（81.3%） | 193（100%） |

- 全 test 条件に対する適用率は 157/999 = 15.7%（train）。適用可能条件は split あたり 13–20 件（平均 15.7）。
- Additive-Regression のデザイン行列は全 split でフルランク（train: 71 パラメータ / ランク 71、train+val: 79 / 79）。適用可能集合は Additive-Single と一致した。λ は train 内部 CV で 0.01 または 0.1。
- GenePert（独自再実装）の α は val PCC で選び、0.1 または 1 だった。

### 6.2 原著尺度での比較（2/2 seen のうち Additive-Single が適用可能な条件、train 主解析、10 splits の平均）
| 手法 | PCC_delta HVG ↑ | W2 HVG ↓ | PCC_delta DEG ↑ | W2 DEG ↓ |
|---|---|---|---|---|
| scLAMBDA | 0.867 | **13.26** | 0.931 | **2.667** |
| GenePert（独自再実装） | 0.852 | 16.92 | 0.936 | 3.004 |
| **Additive-Single** | 0.897 | 16.89 | 0.961 | 2.795 |
| **Additive-Regression** | **0.907** | 16.84 | **0.968** | 2.747 |

- 図: `results/12_scLAMBDA/figures/fig5_reproduction_with_additive.png`（Fig. 5 の再現＋2/2 seen の部分集合での加法モデル）、`sfig5_fig6a_with_additive.png`（Supp. Fig. 5e と Fig. 6a）。
- 順位（点推定）: PCC は HVG・DEG とも Additive-Regression > Additive-Single > scLAMBDA（DEG では GenePert も scLAMBDA を上回る）。W2 は scLAMBDA が最良で、加法モデルは GenePert と同程度。
- GI（Fig. 6a、同じ部分集合）: RMSE magnitude は scLAMBDA 0.231 / GenePert 0.253 / Single 0.602 / Regression 0.486。model fit は 0.112 / 0.143 / 0.161 / 0.124。similarity は 0.105 / 0.135 / 0.127 / 0.103。Additive-Single は、自身が予測した単独効果に対して GI を計算すると c_a = c_b = 1（magnitude = √2）に固定されるため、magnitude の RMSE は構造的に大きくなる。
- 感度解析（train+val、適用 100%）でも、方向と判定は train 主解析と同じだった（`claims.tsv` の note = sensitivity）。

### 6.3 W2 の構造的性質（副解析、Notebook §12）
- scLAMBDA の生成細胞の遺伝子あたり分散（0.0028）は、対照細胞（0.026）の約 1/10 だった。
- 原著定義の W2（n=100、5,044 遺伝子）を真の細胞から作った参照値で較正した（split seed 0、2/2 seen）。真の平均に一点集中させると W2 ≈ 14.2、同じ条件の独立な実細胞 100 個では ≈ 17.6、対照細胞＋真の平均シフトでは ≈ 17.1 だった。scLAMBDA（≈13.3）は**実細胞どうしの値より小さい**。この W2 は分散を過小にした予測を有利にし、対照細胞＋シフトで分布を作る手法は、平均が完全でも ≈17 を下回れない。W2 での scLAMBDA の優位は、主にこの構造差を反映していると考えられる（主判定は原著条件のまま付け、解釈は Phase 4 の Metric Audit に回す）。

## 7. 暫定 Claim Audit（experiment_plan v0.3 §8。Phase 3 時点の暫定判定）

- A = scLAMBDA（generate）、D = 各加法モデル（別々に判定）、B* = 再現値のある原著比較手法の最良 = GenePert（独自再実装）。
- CI: 各 split で同一の適用可能条件集合上の平均差を取り、10 splits の t 区間（95%、df = 9）。
- 主解析は train。

| 主張 | 尺度（評価単位） | Additive-Single | Additive-Regression |
|---|---|---|---|
| C1/C2 Fig. 5b/5f（主要） | PCC_delta HVG（2/2 seen 適用部分集合） | **逆転**（Δ = −0.030 [−0.047, −0.014]） | **逆転**（Δ = −0.040 [−0.053, −0.027]） |
| | W2 HVG | 優位性縮小（Δ = 3.63 [3.51, 3.75]）※ | 優位性縮小（Δ = 3.58 [3.47, 3.70]）※ |
| | → 主張単位 | **評価尺度によって異なる** | **評価尺度によって異なる** |
| C3 Supp. Fig. 5（副次） | PCC_delta DEG | 逆転（Δ = −0.030 [−0.045, −0.015]） | 逆転（Δ = −0.037 [−0.051, −0.022]） |
| | W2 DEG | 優位性縮小（Δ = 0.128 [0.028, 0.228]） | 明確な差なし（Δ = 0.080 [−0.013, 0.172]） |
| C4 Fig. 6a（主要） | RMSE magnitude | 優位性維持（Δ = 0.371 [0.319, 0.423]） | 優位性維持（Δ = 0.255 [0.191, 0.318]） |
| | RMSE model fit | 優位性維持（Δ = 0.049 [0.039, 0.060]） | 明確な差なし（Δ = 0.012 [−0.006, 0.030]） |
| | RMSE singles-to-double similarity | 優位性縮小（Δ = 0.021 [0.015, 0.028]） | 明確な差なし（Δ = −0.002 [−0.019, 0.014]、順位逆転（非有意）） |
| | → 主張単位 | 評価尺度によって異なる | 評価尺度によって異なる |
| C2 Fig. 5c/5d/5e（0/1, 0/2, 1/2 seen） | 全尺度 | **判定不能（加法比較不能）**（適用 0 件） | 同左 |

Δ = M(A) − M(D)。「大きいほど良い」向きに揃えてあり、正なら scLAMBDA が良い。

※ W2 HVG の「縮小」は、B* = GenePert（再現値 16.92）を加法モデル（16.84–16.89）がわずかに上回ることによる。原著の比較手法の中で W2 が最良なのは報告図上 scGPT（≈13.9、未実行）であり、それを B* とすれば「優位性維持」になる（`claims.tsv` の `verdict_if_Bstar_reported(ref)`。参照値は全 2/2 seen の図の値で、同一部分集合ではない）。C4 similarity（Single）も報告 B* では「維持」になる。**維持と縮小の区別は、未実行の比較手法に依存する**。

まとめ（暫定）:
- 原著が主張の中心に置いた PCC_delta では、加法モデルを適用できる唯一の評価単位（2/2 seen の約 8 割）で、**両加法モデルが scLAMBDA を有意に上回った（逆転）**。原著比較手法の中では scLAMBDA が最良だったため、加法モデルを加えると順位は 1 位から 3 位（DEG では 4 位）に下がる。
- W2 では scLAMBDA が加法モデルより有意に良い。ただし §6.3 のとおり、この差は主に「対照細胞＋平均シフト」と「分散の小さい生成細胞」という分布の作り方の差を反映している。
- GI では、magnitude で scLAMBDA が両加法モデルより有意に良い。model fit・similarity では Additive-Regression と明確な差がない。
- 1/2, 0/2, 0/1 seen（原著の主張の中核である未知遺伝子への外挿）は、加法モデルと比較できない。全 test 条件に対する適用率は 15.7% で、結論は 2/2 seen に限られる。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項

問題と対応:
- 共有 scratchpad の作業ファイルが他論文のエージェントに上書きされた（Notebook 生成用スクリプト）。Notebook 本体はリポジトリにあったため影響はなく、以後は自分専用のサブディレクトリを使った。
- 他論文の CPU 負荷で学習時間が 1 split 7→12 分に延びた（結果には影響しない）。

未確認事項:
1. 論文の 10 splits の seed（0–9 を仮定。報告平均値とは ±0.3% で一致）。
2. 評価の細部（評価コード非公開）: W2 = √emd2（二乗ユークリッドコスト）、top-20 DEG = `uns['rank_genes_groups_cov']` の先頭 20 遺伝子、"全体" = 全 test 摂動の平均、GI の回帰 = Theil-Sen（GEARS 方式。OLS も併記）、GI で手法自身の単独予測を使うこと（論文 L270–283 の GenePert の導出と整合）。
3. 5,044 遺伝子（論文は 5,000）と正規化の target sum。
4. GEARS・scGPT・GenePert の原著設定（論文に記載なし）。

ユーザー判断が必要な事項:
- GEARS・scGPT を scLAMBDA のデータ・分割で実行するか（B* の確定に必要。どちらも設定が非公開で、独自の移植になる）。現状では W2 と GI similarity（Single）の「維持／縮小」が B* の選び方で変わる。

## 9. 次の作業
- （承認があれば）GEARS・scGPT の scLAMBDA 条件での実行による B* の確定。
- Phase 4（Metric Audit）: W2 の分散依存性（§6.3）、加法モデルに分散を持たせた分布を与えた場合の副解析、GI の回帰法の感度。
- Phase 5 の集計: 主張 C1/C2（HVG）は両加法モデルとも「評価尺度によって異なる」（PCC 逆転、W2 縮小／B* 次第で維持）、C4 は「評価尺度によって異なる」、0/1・0/2・1/2 seen は「判定不能（加法比較不能）」。

## 10. ユーザー判断の記録（2026-12-11）
- GEARS・scGPT を scLAMBDA の条件で再実行するか: **実施しない**（ユーザー判断、2026-12-11）。B* は現行の扱い（GenePert 再実装、報告 scGPT は参考）のまま。
