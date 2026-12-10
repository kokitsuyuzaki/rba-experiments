# 14 GenePert — Phase 2/3 監査報告（追加コホート）

作成: 2026-12-10 / 担当: 論文別サブエージェント / Notebook: `notebooks/14_GenePert.ipynb`（実行済み）/ 結果: `results/14_GenePert/`
文献監査: `docs/literature/candidates/C04_GenePert.md`。判定基準: `docs/experiment_plan.md` v0.3。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 対象 | Table 3（2 重摂動, 5-fold CV over conditions, `random_state=2024`, RMSE と Pearson delta） |
| Norman 再現 | **実行済み**。区分: **非公開部分の独自再実装**（Norman/Table 3 の実行ドライバのみ再実装。モデル・評価・選択・集計は公式関数を無修正で呼んだ）。報告値と相対差 ≤ 1.6%、順位一致 |
| Wessels 再現 | **実行したが再現できなかった（数値）**。著者の処理済みデータは非公開。匿名取得可能な scPerturb 版（CaRPool-seq, THP-1）から独自再構成したが、RMSE が報告値の約 1.5 倍 |
| 比較手法 ESM2 / Geneformer / scGPT / GenePT+ESM2 | **実行不能**（埋め込み非公開。GitHub issue #1, #2 未回答）。報告値のみ |
| Additive-Single / Additive-Regression | **実行済み**（Norman 主解析、Wessels は参考） |
| 暫定 Claim Audit | **実行済み**（Norman）。Wessels は判定不能（再現不能） |
| GPU | 使用せず（CPU, ピーク RAM 4.8 GB, 1 データセット 40 秒程度） |
| 実行中ジョブ | なし |

## 2. 環境
- Conda 環境 `rba-genepert`（`envs/14_GenePert.yml`, lock: `envs/14_GenePert.lock.yml`）: Python 3.11, scikit-learn 1.5.2, scanpy 1.10.4, anndata 0.10.9, numpy 1.26.4, scipy 1.14.1, pandas 2.2.3, torch 2.4.1 (CPU)。
- 原著リポジトリに requirements は無い（C04 §16）。コミット日（2024-10）時点の版を選んだ。ridge/kNN は決定的なので版の影響は小さいと考えられるが未検証。
- 公式コード: github.com/zou-group/GenePert @ 31c0034 を `/data/rba/processed/14_GenePert/src/GenePert` に clone し**無修正**で import。

## 3. データ（`results/14_GenePert/provenance.tsv`）
| データ | 取得元・ハッシュ | 照合結果 |
|---|---|---|
| Norman | GEARS Dataverse 6154020（`norman.zip`）の `perturb_processed.h5ad`（md5 0b7f5cd2…、Phase 1 の共有 raw） | 91,205 細胞 × 5,045 遺伝子（本文の q=5,000 ではなく 5,045）、log 正規化値、284 条件（ctrl 1、単独ラベル 152、2 重 131）。GO フィルタなし（GenePert は h5ad を直接読む）。別版 `norman2019_gears.zip` だった可能性は未確認だが、再現値が報告値と一致したことはこの版を支持する |
| GenePT 埋め込み | Zenodo 10833191 `GenePT_emebdding_v2.zip`（md5 3f6ce431… 一致, CC-BY-4.0） | GPT-4 = `GenePT_gene_protein_embedding_model_3_text.pickle.`（133,736 遺伝子 × 3,072）、GPT-3.5 = `GenePT_gene_embedding_ada_text.pickle`（93,800 × 1,536）。全ベクトル単位ノルム（C04 §17 の未確認事項を解消）。`ctrl` は無い。Norman 遺伝子の欠損: GPT-4 は RHOXF2BB、GPT-3.5 は RHOXF2BB と KIAA1804。pickle はロード前に `pickletools` で GLOBAL/REDUCE 等が無い（純粋な dict/list/float）ことを確認。デモのファイル名との対応（同一物か）は未確認 |
| Wessels | scPerturb v1.4 Zenodo 13350497 `WesselsSatija2023.h5ad`（md5 6897bfdc…） | 30,707 細胞、THP-1、CaRPool-seq（Wessels et al. 2023 Nat Methods）。ctrl 424 細胞、単独 28、2 重 158。**原著本文は「HEK293 [Wessels et al., 2020]」と記載しており、細胞株・文献が一致しない**。GenePert §2.2 の記述（total 1e4 → log1p → HVG 5,000）で独自再構成（`scripts/papers/14_GenePert/prep_wessels.py`；HVG は scanpy 既定 flavor・全細胞で計算。これらは本文に記載なし） |

## 4. 分割
- 原著コード `run_kfold_experiments`（L500–510）: `KFold(n_splits=5, shuffle=True, random_state=2024)` を `adata.obs['condition'].unique()`（出現順）に適用。`utils.run_experiments_with_embeddings` 既定の k=5。
- Norman の fold ごとの 2 重条件数: 23 / 28 / 34 / 23 / 23（計 131）。単独ラベル 33/29/23/34/33。**`ctrl` は fold 0 の test**。
- Wessels（再構成）: 2 重 33/31/30/31/33（計 158）、`ctrl` は fold 0 の test。条件の出現順が著者のファイルと同じ保証は無いため、fold は原著と一致しない可能性が高い。
- validation: **無い**。λ（0.1/1/10）とモデル族（ridge/kNN/mean/median）は **test fold の指標**（fold 平均）で選ばれる（`utils.get_best_overall_mse_corr`）。RMSE と corr で別々に選び、Table 3 は corr で選んだモデルの値を 2 重サブセットで再集計する（`get_subset_by_perturbation_type`）。これは原著のベンチマーク設計上の問題として記録し、再現は原著どおりに行った。加法モデルには test を一切使っていない（§6）。
- 選ばれたモデル: Norman・Wessels とも GPT-4/GPT-3.5 は ridge λ=0.1（**候補の最小値＝格子の端**）、Train mean 行は mean。
- `A+ctrl` / `ctrl+A`: `clean_condition` で同じキーになる（原著どおり）。Norman の 47 遺伝子のうち 6 遺伝子は同一 fold（dict 上書きで後の方の平均だけ使われる）、41 遺伝子は別 fold（同じ特徴の単独条件が train と test の両方に入る）。単独摂動の評価（Table 1）に影響しうるが、Table 3（2 重）への直接の影響は無い。

## 5. 原著再現

### 5.1 Table 3（2 重摂動）— 原著手続き（名前ずれ込み）での再現値
| データ | 行 | 報告 RMSE×10⁻² | 再現 | 相対差 | 報告 r | 再現 | 相対差 | n |
|---|---|---|---|---|---|---|---|---|
| Norman | GenePert (GPT-4) | 3.50 ± 0.14 | 3.51 ± 0.14 | +0.2% | 0.85 ± 0.02 | 0.853 ± 0.016 | +0.4% | 129 |
| Norman | GenePert (GPT-3.5) | 4.22 ± 0.16 | 4.16 ± 0.16 | −1.5% | 0.80 ± 0.02 | 0.806 ± 0.018 | +0.8% | 129 |
| Norman | Train mean | 6.16 ± 0.23 | 6.16 ± 0.23 | −0.04% | 0.53 ± 0.02 | 0.532 ± 0.022 | +0.3% | 129 |
| Norman | ESM2 / Geneformer / scGPT / GenePT+ESM2 | 3.83 / 4.63 / 3.46 / 3.55 | 実行不能 | — | 0.77 / 0.71 / 0.79 / 0.85 | 実行不能 | — | — |
| Wessels* | GenePert (GPT-4) | 3.53 ± 0.10 | 5.44 ± 0.08 | +54% | 0.78 ± 0.01 | 0.805 ± 0.010 | +3.2% | 158 |
| Wessels* | GenePert (GPT-3.5) | 3.53 ± 0.11 | 5.50 ± 0.08 | +56% | 0.80 ± 0.02 | 0.803 ± 0.010 | +0.4% | 158 |
| Wessels* | Train mean | 4.76 ± 0.07 | 7.48 ± 0.11 | +57% | 0.65 ± 0.01 | 0.656 ± 0.013 | +1.0% | 158 |

± は `get_subset_by_perturbation_type` の定義（2 重条件間の SD/√n）。*Wessels は独自再構成データ（§3）。
出典: `results/14_GenePert/{norman,wessels}/table3_reproduction.tsv`。

- Norman: 5%・10%・20% のいずれの許容水準でも 3 行とも一致。原著順位（GPT-4 > GPT-3.5 > Train mean）も一致。原著の反復間変動（± SE）の ±2SE 範囲にすべて入る。
- 参考: Table 1（全摂動、± は fold 間 SD）も Norman GPT-4 3.56/0.794（報告 3.56/0.79）、GPT-3.5 4.00/0.759（4.05/0.75）、Train mean 5.78(median)/0.505(mean)（5.78/0.50）で一致（`table1_published_procedure.tsv`）。
- Wessels: corr はほぼ一致するが RMSE が約 1.5 倍。データ版（細胞株・実験）または前処理が異なると判断し、Wessels は**再現できなかった**と分類する。

### 5.2 原著コードの条件名ずれ（新たに判明した問題）
`populate_X_y`（L160–200）は埋め込みの無い条件（`ctrl`、RHOXF2BB を含む条件、GPT-3.5 では KIAA1804）に乱数ベクトルを与えるが、名前リスト `gene_name_X_map` に追加しない。`run_experiment_with_conditions` は `enumerate(test_gene_name_X_map)`（L283, L302, L319）で行番号と名前を対応させるため、**欠損条件より後ろの行はすべて 1 つ前（または 2 つ前）の条件の名前で記録される**。
- Norman（GPT-4）: test 278 行のうち 108 行の名前がずれた（fold 0: `ctrl` 以降、fold 3: RHOXF2BB+ZBTB25 以降、fold 4: RHOXF2BB 以降）。Wessels: 187 行中 37 行（fold 0 の `ctrl` 以降）。
- その結果、Table 3 の「2 重」集計には単独摂動や ctrl の行の値が 2 重の名前で混入し、2 重の行の一部が単独名で抜け落ちる（Norman で n=129 になるのはこのため）。
- 再現値が報告値と一致するのはこのずれを含めて集計した場合であり、**原著 Table 3 はこのずれを含む値と推定される**（著者のスクリプトが無いため確定はできない）。
- fold 平均（Table 1 の値）は名前に依存しないので影響を受けない。
- 本監査では fold ループを同じ乱数列で再実行し、正しい条件名で行ごとの値を保存した（`run_genepert.py`。fold 平均が公式実行と一致することを assert 済み）。**正しい名前での 2 重 131 件の値**: GPT-4 RMSE 3.83 / r 0.872、GPT-3.5 4.46 / 0.841、Train mean 6.81 / 0.557（`norman/doubles_all_models_correct_labels.tsv`）。順位は変わらない。

### 5.3 逸脱
| 項目 | 内容 | 影響 |
|---|---|---|
| ドライバ | Norman/Wessels/Table 3 用スクリプトが非公開のため、公式関数を呼ぶドライバを独自に再実装 | Norman は報告値と ≤1.6% 差 |
| 乱数ベクトル | 原著は seed なし。`np.random.seed(2024)` を設定 | 埋め込み欠損条件の予測のみ |
| 埋め込み | pickle を必要遺伝子だけの部分辞書（float64 配列）に変換（値は完全一致を確認） | なし（メモリ節約のため） |
| 比較手法 | ESM2 / Geneformer / scGPT / GenePT+ESM2 は未実行 | B* が GPT-3.5 と Train mean に限定される |
| Wessels | 独自再構成データ | 再現失敗 |

## 6. Baseline Audit

### 6.1 設定
- 学習情報範囲: 各 fold の train 条件のみ。GenePert に validation は無いので、感度解析（train+val）は定義できない。
- 主解析の学習平均: GenePert の `populate_dicts` と同じ辞書（`A+ctrl`/`ctrl+A` を同一キー、後勝ち上書き。原著どおり）。感度解析: 両ラベルの細胞をプールした平均（`rba_additive.pseudobulk`, set mode）。
- 対照: train fold の `ctrl` だけを使う。**`ctrl` が test に入る fold 0 では Additive-Single は適用不能**（`no_control_in_training`）。原著コードは全 ctrl 細胞の平均（`get_mean_control`, L105/L110–115、fold に依存しない）を**評価の中心化**に使うが、学習には使わない（その fold では ctrl は学習データに無く、GenePert 自体も ctrl を学習していない）。原著は ctrl を分割外の共通参照として学習に提供していないので、外部参照（`ctrl_reference`）は使わなかった。中心化は全手法で共通の評価処理として原著どおり適用した。
- Additive-Regression: λ は train 内部の 5-fold CV（2 重条件で fold を作る。損失は全遺伝子 MSE）。全 fold で λ=0.1（Norman）/ 1.0（Wessels）が選ばれた。デザイン行列はすべての fold で列フルランク（Norman: rank = パラメータ数 97–102）。ctrl の無い fold 0 でも、単独と 2 重から切片が識別される。
- 評価: 原著の `evaluate_performance_rowwise` に予測を差し込んだ（全 ctrl 平均で中心化した RMSE と Pearson、全 5,045 遺伝子）。
- 比較は正しい条件名の行ごとの値で行い、全手法を同じ条件集合で再集計した。

### 6.2 適用率（Norman, 2 重 131 件）
| fold | n | Single 適用 | 適用不能の理由 | Regression 推定可能 |
|---|---|---|---|---|
| 0 | 23 | 0 | ctrl が test（23） | 22 |
| 1 | 28 | 25 | 単独欠損 3 | 28 |
| 2 | 34 | 32 | 単独欠損 2 | 33 |
| 3 | 23 | 20 | 単独欠損 3 | 23 |
| 4 | 23 | 14 | 単独欠損 9 | 23 |
| 計 | 131 | **91（69%）** | ctrl 23, 単独欠損 17 | **129（98%）** |

Wessels（参考）: Single 71/158（45%; ctrl 33, 単独欠損 54）、Regression 157/158。

### 6.3 原著尺度での比較（Norman, 正しい条件名, `norman/baseline_audit_summary.tsv`）
| 集合 | 手法 | RMSE×10⁻² | r | 順位 RMSE（加法込み） | 順位 r（加法込み） |
|---|---|---|---|---|---|
| 全 2 重 (131) | GenePert (GPT-4) | 3.83 | 0.872 | — | — |
| | GenePert (GPT-3.5) | 4.46 | 0.841 | | |
| | Train mean | 6.81 | 0.557 | | |
| Single 適用可能 (91) | GenePert (GPT-4) | 3.73 | 0.871 | 2 | 3 |
| | GenePert (GPT-3.5) | 4.31 | 0.839 | 4 | 4 |
| | Train mean | 6.61 | 0.551 | 5 | 5 |
| | **Additive-Single** | 4.16 | 0.886 | 3 | 2 |
| | Additive-Regression | 3.50 | 0.893 | 1 | 1 |
| Regression 推定可能 (129) | GenePert (GPT-4) | 3.77 | 0.876 | 2 | 2 |
| | GenePert (GPT-3.5) | 4.41 | 0.844 | 3 | 3 |
| | Train mean | 6.79 | 0.557 | 4 | 4 |
| | **Additive-Regression** | 3.46 | 0.904 | 1 | 1 |

感度解析（ラベルをプールした学習平均）: Additive-Single 3.99 / 0.893、Additive-Regression 3.41 / 0.906（主解析と同じ方向）。
参考（主解析と区別）: 原著手続き（名前ずれ込み、n=129）の報告値 GPT-4 3.50 / 0.85、scGPT 埋め込み 3.46 / 0.79 は、条件集合が異なるため加法モデルの値と直接比較しない。

図: `results/14_GenePert/figures/table3_Norman_with_additive.{png,svg}`（Wessels も同じ形式）。

### 6.4 対応のある差（A = GenePert GPT-4, Δ>0 は GenePert が良い）
不確かさ: 5-fold CV 1 回（split 1, seed 反復なし, 各条件は 1 回だけ test）→ plan §7.2(3): 主 = test 条件単位の対応付き bootstrap（10,000 回）、感度 = 遺伝子クラスター bootstrap。

| データ | D | 尺度 | n | Δ | 95% CI（条件） | 95% CI（遺伝子クラスター） |
|---|---|---|---|---|---|---|
| Norman | Additive-Single | RMSE×10⁻² | 91 | +0.435 | [+0.049, +0.794] | [−0.334, +1.110] |
| Norman | Additive-Single | r | 91 | −0.015 | [−0.059, +0.012] | [−0.121, +0.021] |
| Norman | Additive-Regression | RMSE×10⁻² | 129 | −0.310 | [−0.579, −0.090] | [−0.989, +0.041] |
| Norman | Additive-Regression | r | 129 | −0.027 | [−0.066, −0.001] | [−0.127, +0.006] |
| Wessels* | Additive-Single | RMSE×10⁻² | 71 | +4.09 | [+3.85, +4.34] | [+3.50, +4.79] |
| Wessels* | Additive-Single | r | 71 | +0.153 | [+0.141, +0.166] | [+0.115, +0.186] |
| Wessels* | Additive-Regression | RMSE×10⁻² | 157 | +0.014 | [−0.012, +0.040] | [−0.038, +0.104] |
| Wessels* | Additive-Regression | r | 157 | +0.0004 | [−0.0006, +0.0016] | [−0.002, +0.004] |

多重性は考慮していない（主要比較は Norman と Wessels の Table 3 × 2 尺度 × 2 加法モデル）。

## 7. 暫定 Claim Audit（plan v0.3 §8, `results/14_GenePert/claims.tsv`）
C1/C2: 「GenePert は 2 重摂動で最良の RMSE と correlation を示す」（Table 3 caption, §1）。B* = 再現できた原著比較手法のうち最良（GPT-3.5）。

| データ | 加法モデル | 尺度 | 統計的比較（主） | 順位逆転（点推定） | 判定 |
|---|---|---|---|---|---|
| Norman | Additive-Single | RMSE | 原著手法が有意に良い。ただし M(D)=4.16 < M(B*)=4.31 | なし | 優位性縮小 |
| Norman | Additive-Single | r | 明確な差なし | **あり**（0.886 > 0.871） | 明確な差なし |
| Norman | **Additive-Single（総合）** | | | | **評価尺度によって異なる** |
| Norman | Additive-Regression | RMSE | 加法モデルが有意に良い | あり | 逆転 |
| Norman | Additive-Regression | r | 加法モデルが有意に良い（CI 上端 −0.0007） | あり | 逆転 |
| Norman | **Additive-Regression（総合）** | | | | **逆転** |
| Wessels | 両モデル | 両尺度 | （参考: Single は GenePert が有意に良い、Regression は明確な差なし） | — | **判定不能（再現不能）** |

注記（判定とは別欄）:
- Additive-Regression の「逆転」は条件単位 bootstrap に基づく。遺伝子クラスター bootstrap（感度解析）では両尺度とも CI が 0 を含む。r の CI 上端は 0 に近い。
- Additive-Single の適用率は 69%。適用不能の主因は ctrl が test fold に入る設計（fold 0 の全 23 件）。
- B* は ESM2/Geneformer/scGPT 行を含まない（実行不能）。報告値では scGPT 埋め込みが Norman の RMSE で GPT-4 より良い（3.46 vs 3.50）ため、原著の主張 C1 は加法モデルを加える前から RMSE について原著自身の数値と一致していない（C04 §4 注 1）。
- GenePert の λ とモデル族は test fold 上で選ばれており、加法モデル（train 内部 CV）より有利な条件である。それでも Additive-Regression が上回った。
- C3（「観測単独摂動を必要としない」）は定量主張ではないので判定しない。Additive-Single が適用できない 40 件（Norman）は GenePert が予測できるが加法モデルではできない条件で、この主張と関係する。

## 8. 問題と対応・未確認事項・ユーザー判断事項
問題と対応:
1. 条件名ずれ（§5.2）: 原著手続きの再現は原著どおり（ずれ込み）で行い、Baseline Audit は正しい名前の値を用いた。両者を区別して記録した。
2. test fold 上の λ／モデル選択: 原著どおり再現し、設計上の問題として記録した。加法モデルは train 内部 CV のみを使う。
3. ctrl が test fold に入る: Additive-Single は fold 0 で適用不能とした。評価の中心化（全 ctrl 平均）は原著の評価処理として全手法に共通に適用した。
4. `A+ctrl`/`ctrl+A` の統合: 原著どおり（同一キー、後勝ち上書き）。プールした場合を感度解析として報告した（結論は同じ）。

未確認事項:
- Norman のデータ版（norman.zip で一致したが、norman2019_gears.zip を否定はしていない）。
- Wessels の原データ（細胞株 HEK293 と THP-1 の不一致、accession、前処理、条件順序）。
- Zenodo の埋め込みと論文・デモで使われたファイルの同一性（Norman の再現値の一致は同一性を支持する）。
- 原著 Table 3 が名前ずれを含むこと（再現値の一致からの推定）。
- λ=0.1 が格子の端であり、より小さい λ での GenePert の性能（原著の設定に従い評価していない）。

ユーザー判断が必要な事項:
- Wessels: 現状は「再現できなかった」。著者への処理済みデータ提供依頼など、追加の取得手段を試すかどうか（本監査ではログインや申請が必要な取得元は使っていない）。
- 条件名ずれのバグを原著の問題として最終報告でどう扱うか（本報告では事実として記録した）。

## 9. 次の作業
- Phase 4（承認後）: Metric Audit（No-Change 参照、遺伝子クラスター依存を考慮した不確かさ、名前ずれを修正した Table 1）。λ 格子の拡張は Ablation として別途承認が必要。
- 統括エージェントによる確認と commit。

## 付録: ファイル
- コード: `scripts/papers/14_GenePert/{run_genepert.py, run_additive.py, analyze.py, prep_wessels.py}`（原著コードへのパッチは無い）
- 結果: `results/14_GenePert/{status.json, provenance.tsv, repro.tsv, claims.tsv, deviations.tsv, unconfirmed.tsv, environment.json}`、`results/14_GenePert/{norman,wessels}/*.tsv`、`results/14_GenePert/figures/`
- 大容量・中間: `/data/rba/runs/14_GenePert/{norman,wessels}/`（予測行列, `published.pkl`, ログ）、`/data/rba/processed/14_GenePert/`

## ユーザー判断（2026-12-10、統括エージェント記録）
- 条件名ずれ不具合: **原著コード準拠（ずれあり）の値を再現の主結果とし、名前を修正した値を併記する**。
- Wessels: **著者への問い合わせは行わない**。Wessels は「実行したが再現できなかった」（加工済みデータ非公開、scPerturb 由来 THP-1 で代替）として確定し、Claim Audit は判定不能（再現不能）のまま進める。
