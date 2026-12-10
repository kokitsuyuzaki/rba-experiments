# 01 CPA — Phase 2/3 監査報告（初期コホート）

作成: 2026-12-10 / 担当: 論文別サブエージェント / Notebook: `notebooks/01_CPA.ipynb`（実行済み）/ 結果: `results/01_CPA/`
文献監査: `docs/literature/01_CPA.md`。判定基準: `docs/experiment_plan.md` v0.3。主要比較の事前指定: `results/01_CPA/primary_comparison_preregistered.json`。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 対象 | Fig. 5D（Norman 2019 K562 CRISPRa、split2–14 の 13 モデル、各 split で約 10 の二重摂動を OOD とし計 131 組合せ。R² of mean expression：全 5,000 HVG と DEG） |
| データ・分割 | **取得済み・照合済み**。著者公開 tarball（`cpa_binaries.tar`）から図に使われた `Norman2019_prep_new.h5ad` を部分取得。split2–14 の OOD 組合せは前処理ノートブックの印字と 13/13 完全一致 |
| 原著比較手法 linear / random | **実行済み**（公式コードの処理をそのまま再実行）。図から読み取った箱ひげの統計量と 0.002–0.004 以内で一致 |
| CPA 本体 | **実行中（キュー投入済み）**。小規模テスト（split2, 21 epoch, GPU）は成功。本番 13 split は 6 GPU 時間超のため了承を求め、**統括エージェントが 2026-12-10 に了承**（P=2 同時実行、`max_minutes=240` を原著どおり維持、split ごとの到達 epoch を記録）。2026-12-10T14:50 に投入 |
| Additive-Single / Additive-Regression | **実行済み**（適用率 131/131 = 100%、train のみ・train+test とも） |
| 暫定 Claim Audit | **判定不能（CPA 未実行）**。原著比較手法（linear, random）と加法モデルの比較のみ実施（§6） |
| 実行中ジョブ | `01_main`: `scripts/gpu_run.sh 01_CPA main -- scripts/papers/01_CPA/run_all.sh 2`（ログ `/data/rba/logs/01_CPA/main.log`, 各 split `/data/rba/logs/01_CPA/main/train_split{n}.log`。完了条件: main.log に `ALL_DONE` と `/data/rba/runs/01_CPA/eval/cpa_eval.tsv` 生成。見積もり 7 ラウンド × 約 4 時間）。ほかに（評価パイプラインの smoke `01_evalsmoke`（split2 の 21 epoch モデルの評価, 数分）はキュー待ちの可能性あり。ログ `/data/rba/logs/01_CPA/evalsmoke_split2_21ep.log`。完了条件: `/data/rba/runs/01_CPA/timing/cpa_eval_smoke.tsv` の生成） |

## 2. 環境
- Conda 環境 `rba-cpa`（`envs/01_CPA.yml`, lock: `envs/01_CPA.lock.yml`）: Python 3.7.12, **torch 1.10.1+cu113**, scanpy 1.8.2, anndata 0.7.8, numpy 1.21.5, scipy 1.7.3, pandas 1.3.5, scikit-learn 1.0.2。
- 原著: Python 3.7, torch 1.10.0+cu102, scanpy 1.8.2, anndata 0.7.8, numpy 1.21.5, scipy 1.7.2–1.7.3, pandas 1.3.4–1.3.5, sklearn 1.0.2（SuppFig_11.ipynb cell 1–2, Fig4d.ipynb cell 1）。
- 逸脱（最小限、`results/01_CPA/deviations.tsv`）:
  1. torch 1.10.0+cu102 → 1.10.1+cu113。cu102 版には sm_80 以降のカーネルが無く L40S（sm_89）で動かないため。cu113 版は sm_86 のバイナリを含み、8.9 で動く。
  2. ホストの glibc（Linux 7.0）が実行可能スタックを要求する共有ライブラリの読み込みを拒否するため、`libtorch_cpu.so` の PT_GNU_STACK の実行フラグを外した（`scripts/papers/01_CPA/clear_execstack.py`、`execstack -c` と同等）。計算内容には影響しない。
  3. seml/sacred/MongoDB/SLURM のラッパーを外し、同じ API 呼び出しとハイパーパラメータを `scripts/papers/01_CPA/train_split.py` で実行（`seml/norman_splits.py` からの変更はラッパー・パスのみ）。
  4. `PYTHONHASHSEED=0`（集合の反復順のみに影響。その後 OneHotEncoder がソートするので結果には影響しない見込み）。
- CPA 実装: facebookresearch/CPA @ 50e283a を clone して `PYTHONPATH` で使用（無修正）。cpa-reproducibility の学習時に使われた `cpa_2` 環境の CPA の版は公開されておらず、50e283a と同一かは**未確認**。
- 加法モデル: `scripts/rba_additive.py`（無修正）。Python 3.7 環境で `tests/` 13 件が通ることを確認。

## 3. データ（`results/01_CPA/provenance.tsv`）
| データ | 取得元・ハッシュ | 照合結果 |
|---|---|---|
| `Norman2019_prep_new.h5ad` | `https://dl.fbaipublicfiles.com/dlp/cpa_binaries.tar`（16.3 GB、匿名 HTTP、last-modified 2021-04-13、S3 メタデータの md5 cb16d4d7…）。tar 全体は落とさず、tar ヘッダーを HTTP Range で読んで中身の一覧を作り（`results/01_CPA/cpa_binaries_tar_listing.tsv`、101 エントリ）、Norman 関連 40 ファイル（3.7 GB）だけを Range で取得。各ファイルのサイズは tar ヘッダーと一致。sha256 は provenance.tsv | 108,497 細胞 × 5,000 遺伝子（float32, CSR）。obs に split, split1–25。`uns['rank_genes_groups_cov']` は 283 条件 × **20 遺伝子** |
| 前処理の照合 | Norman19.ipynb cell 25（normalize_total 既定 → log1p → HVG 5,000）と整合: 最大値 8.87、expm1 の行和は約 3,200（HVG 抽出後なので一定値にならない）。対照 8,907 細胞、284 条件（ctrl 1、単独ラベル 152、二重 131） | 一致 |
| 学習済みモデル（参考） | 同 tarball の `pretrained_models/Norman2019_prep_new_deg_collect/relu/sweep_*_split{1..23}_model_seed=16_*.pt` | これは 2021 年の FB 内部ハイパーパラメータ探索（seed=16, patience 20, max_minutes 300, 40–100 epoch）のモデルで、Fig 5D の `model_split{n}.pt`（cpa-reproducibility の固定ハイパーパラメータ、最大 2000 epoch）とは別物。history に記録された OOD R²（>30 細胞の条件の平均）を `results/01_CPA/tarball_sweep_models_history_ood.tsv` に参考として保存した。比較には使わない |

- DEG 数: コード（Norman19.ipynb cell 37: `n_genes=20`）とこの h5ad は 20、Fig 5D キャプションは "top 100 DEGs"。**図はこの h5ad（20 遺伝子）で作られたと考えられる**（Fig4d.ipynb はこの h5ad の uns を読む）。キャプションの誤記の可能性が高いが、出版版の図を生成したファイルそのものは確認できないので「未確認」として残す。
- 文献監査の未確認事項 3（131 組合せの構成遺伝子に単独条件があるか）: **全 73 遺伝子に単独条件がある**（単独条件は 105 遺伝子、うち 47 遺伝子は `A+ctrl` と `ctrl+A` の両向き）。

## 4. 分割
- split2–14 は h5ad の obs 列をそのまま使用（組合せのシャッフルは seed なしで、再生成不能。Norman19.ipynb cell 49）。各 split で OOD 組合せを除いた細胞を `train_test_split(test_size=0.2, random_state=42)` で train 80% / test 20%。
- 照合: 13 split すべてで、OOD 組合せの集合が Norman19.ipynb cell 50 の印字（`results/01_CPA/repro_nb_split2_14_printed.txt`）と完全一致。OOD 組合せ数は 10（split14 のみ 11）、計 131。各組合せはちょうど 1 つの split にのみ出現。
- 細胞数（`results/01_CPA/split_summary.tsv`）: train 83,358–84,799 / test 20,840–21,200 / ood 2,498–4,299。train に出現する条件は 274（ctrl、単独 152 ラベル、二重 121）。
- **validation（`test`）の使われ方**: CPA は 20 epoch ごとに `test`（分布内の保持細胞）で R² を計算し、学習率スケジューラの step と早期停止判定に使う（`cpa/api.py` `train`、`cpa/model.py` `early_stopping` L403–417）。ただし `patience=500` はチェックポイント単位（20 epoch ごと）で数えるので、max_epochs 2000（100 チェックポイント）では早期停止は起きない。停止は 2000 epoch または `max_minutes=240` で、保存されるのは**最終 epoch のモデル**（best の選択はしない）。また OOD 予測の入力は `test` の対照細胞（Fig4d.ipynb cell 14）。
- 加法モデルの学習情報範囲: 主解析 = `train` 細胞のみ（対照平均も train の対照細胞）。感度解析 = `train`+`test` 細胞。

## 5. 原著再現
### 5.1 区分
- linear / random: **公式実装による再現**（Fig4d.ipynb cell 3/10/14 と `cpa/api.py` `evaluate_r2` の処理を `scripts/papers/01_CPA/eval_baselines.py` に移植。計算式・データ・分割・乱数は同一。`single_perturb_ids` のみ未定義のため 105 個の単独摂動遺伝子名と仮定）。
- CPA: **未実行**（小規模テストのみ）。区分は本番実行後に「公式実装の最小限の修正による再現」（依存関係の更新のみ）となる予定。

### 5.2 報告値（図からの読み取り）vs 再現値（Fig 5D, 131 組合せ）
報告値は数値として公開されていないので、cpa-reproducibility の `Fig4d.ipynb` に保存された出力画像（cell 22 = `figures/baseline_norman.png` として保存された図、cell 13 = linear のみの高解像度版）から、グリッド線で較正した画素位置で箱ひげの統計量を読み取った（`scripts/papers/01_CPA/read_boxplot_pixels.py`、`results/01_CPA/reported_values_fig5d_read.tsv`）。**出版版 Fig 5D の画像は取得できず（PMC はキャプチャ、Europe PMC/出版社は 403）、ノートブック出力と同一かは未確認**。ひげは seaborn 既定（1.5 IQR）で、キャプションの "min/max" とは異なる。

| 尺度 | 手法 | 統計量 | 報告（読み取り） | 再現 | 差 |
|---|---|---|---|---|---|
| R² mean (DEG) | linear | Q1 / median / Q3 | 0.821 / 0.938 / 0.969 | 0.820 / 0.938 / 0.970 | −0.001 / 0.000 / +0.001 |
| R² mean (DEG) | linear | ひげ下 / 上 | 0.616 / 0.996 | 0.617 / 0.996 | +0.001 / 0.000 |
| R² mean (DEG) | random | Q1 / median / Q3 | 0.472 / 0.782 / 0.873 | 0.471 / 0.782 / 0.875 | −0.001 / 0.000 / +0.002 |
| R² mean (DEG) | random | ひげ下 / 上 | −0.087 / 0.977 | −0.085 / 0.975 | +0.002 / −0.002 |
| R² mean (全遺伝子) | linear | Q1 / median / Q3 | 0.988 / 0.991* / 0.993 | 0.988 / 0.994 / 0.996 | 0.000 / +0.003 / +0.003 |
| R² mean (全遺伝子) | random | Q1 / median / Q3 | 0.969 / 0.976 / 0.978 | 0.968 / 0.981 / 0.987 | −0.002 / +0.005 / +0.009 |
| R² mean (DEG) | CPA | Q1 / median / Q3 | 0.841 / 0.914 / 0.955 | 未実行 | — |
| R² mean (DEG) | CPA | ひげ下 / 上 | 0.674 / 1.00 | 未実行 | — |
| R² mean (全遺伝子) | CPA | median | ≈0.99（目視） | 未実行 | — |

*全遺伝子の箱は図上で数画素しかなく、読み取り精度は ±0.005 程度（中央値は目視）。DEG の値は ±0.002–0.004。
- linear と random の DEG R² は、5 統計量すべてで差 ≤0.0024（相対差 5% 以内）。これは、(1) 公開 h5ad が図の作成に使われたものであること、(2) split2–14 の列が図のものと同一であること、(3) DEG が 20 遺伝子であること（キャプションの 100 ではなく）、(4) `single_perturb_ids` が遺伝子名であったこと、を強く支持する。
- 原著の反復間変動: 報告なし（各 split 1 回学習、Fig 5D は 131 条件の分布）。

### 5.3 CPA の小規模テストと本番の見積もり
- split2、21 epoch（`train_split.py 2 … 21 240`、GPU）: データ準備 48 秒、学習 2.55 秒/epoch、20 epoch ごとの評価（`run_eval=True`, 原著どおり）が 1 回約 80 秒、ピーク VRAM 2.7 GB、ピーク RSS 15 GB、チェックポイント 0.93 GB（`args` に AnnData 全体が pickle されるため）。21 epoch 時点の OOD R²（>30 細胞の条件平均）: 全遺伝子 0.974, DEG 0.872。**小規模テストの成功は再現成功ではない**。
- 2000 epoch の見積もり: 2000×2.55 s + 101×80 s ≈ 220 分/split。原著の `max_minutes=240` に近く、遅くなると 2000 epoch 前に打ち切られる（打ち切られた epoch 数は記録する）。原著の全組合せモデル（fig4_model、train 97,647 細胞）は 2000 epoch・166 分で完了している（SuppFig_11.ipynb cell 8 と loss 曲線）。
- 13 split 逐次で約 48 GPU 時間（GPU 使用率は約 26%。1 細胞ずつ取り出す DataLoader と評価が CPU 律速）。1 つの gpu_run ジョブ内で 3 split を同時実行すれば約 5 ラウンド × 約 4 時間 ≈ 20 時間（RAM 約 45 GB）。ただし同時実行で 1 split あたりが遅くなれば 240 分で打ち切られる危険が増す。CPU のみの実行は 2 epoch に 10 分以上かかり、現実的でない。
- 実行スクリプトは用意済み: `scripts/papers/01_CPA/run_all.sh P`（学習 → `eval_cpa.py` で Fig4d.ipynb cell 14 と同じ評価 → `/data/rba/runs/01_CPA/eval/cpa_eval.tsv`）。Notebook はこのファイルがあれば CPA を含めて再集計する。

## 6. Baseline Audit
### 6.1 方法
- 発現空間: 原著と同じ log 正規化発現（5,000 HVG）。評価: 原著と同じ `r2_score`（全遺伝子、DEG 20 遺伝子。DEG は全データで計算された原著のリストをそのまま評価対象の選択に使用し、予測には使わない）。
- `mode="set"`: CPA の摂動符号化は multi-hot の和（`cpa/data.py` L200–225）で向きを区別しないため、`A+ctrl` と `ctrl+A` の細胞を同じ単独摂動として扱った。
- 主解析: 各 split の `train` 細胞のみ（対照平均も train の対照細胞）。感度解析: `train`+`test` 細胞。OOD 細胞は一切使わない（`assert_disjoint` で確認）。
- Additive-Regression: 条件数 227（split14 は 226）、パラメータ 106（切片 + 105 遺伝子）、ランク 106（フルランク）。λ は train 内部 5-fold CV で全 split とも 0.1（候補 {0, 1e-3, 1e-2, 0.1, 1, 10} の内側）。
- 原著の "linear" は (mean_A + mean_B)/2（効果の和ではなく平均。さらに `str.contains` のため A を含む train 中の二重摂動の細胞と、PTPN1⊂PTPN12・ZBTB1⊂ZBTB10 の部分文字列一致の細胞も含む。`results/01_CPA/baselines_meta.json`）。Additive-Single（ctrl + δA + δB）とは別物であり、両方を並べて報告する。論文の文言どおりの版（単独のみの平均）も参考として計算した。

### 6.2 適用率
| 評価単位 | 情報範囲 | 全テスト条件 | Additive-Single 適用 | Additive-Regression 推定可能 |
|---|---|---|---|---|
| Fig 5D（13 split 計） | train | 131 | 131 (100%) | 131 (100%) |
| Fig 5D（13 split 計） | train+test | 131 | 131 (100%) | 131 (100%) |

### 6.3 原著尺度での比較（131 条件の分布、`results/01_CPA/fig5d_box_stats.tsv`、図 `results/01_CPA/figures/fig5d_repro_with_additive.png`）
| 手法 | 全遺伝子 R² median [Q1, Q3] | DEG R² median [Q1, Q3] |
|---|---|---|
| CPA | 未実行 | 未実行 |
| linear（原著コード） | 0.9939 [0.9881, 0.9957] | 0.938 [0.820, 0.970] |
| baseline (random) | 0.9810 [0.9675, 0.9871] | 0.782 [0.471, 0.875] |
| **Additive-Single**（train） | 0.9940 [0.9895, 0.9960] | 0.974 [0.936, 0.989] |
| **Additive-Regression**（train） | 0.9958 [0.9930, 0.9973] | 0.983 [0.952, 0.994] |
| 参考: linear（論文文言版） | 0.9912 [0.9862, 0.9959] | 0.924 [0.832, 0.961] |
| 参考: Additive-Single（train+test） | 0.9942 | 0.974 |
| 参考: Additive-Regression（train+test） | 0.9959 | 0.984 |

DEG R² の平均は外れ値（最小 −77 〜 −1,135）に支配されるため、原著の箱ひげ図に合わせ中央値を主な要約とした（事前指定、§2）。

### 6.4 原著比較手法と加法モデルの対比較（split 単位, 中央値集計, 13 split の t 区間。CPA を含まない参考比較）
| 尺度 | D | 比較相手 | Δ = M(D) − M(相手) | 95% CI | D が上回った split |
|---|---|---|---|---|---|
| 全遺伝子 | Additive-Single | linear | +0.0011 | [−0.0005, +0.0027] | 9/13 |
| 全遺伝子 | Additive-Regression | linear | +0.0031 | [+0.0012, +0.0051] | 12/13 |
| DEG | Additive-Single | linear | +0.050 | [+0.032, +0.068] | 12/13 |
| DEG | Additive-Regression | linear | +0.060 | [+0.040, +0.080] | 13/13 |
| DEG | Additive-Single / Regression | random | +0.26 / +0.27 | [+0.19, +0.33] / [+0.19, +0.35] | 13/13 |

- 加法モデル 2 種は、原著の最良比較手法（linear）を DEG R² で上回る（点推定・CI とも）。したがって CPA の比較対象として、原著の linear より強い基準になる可能性が高い（CPA の結果待ち）。
- 不確かさ: 各 OOD 組合せは 1 つの split にのみ現れ、split 間で test 条件は重複しない。遺伝子共有（同じ遺伝子を含む組合せが別 split に現れる）による依存は CI に反映していない。

## 7. 暫定 Claim Audit
| 主張 | 尺度 | 加法モデル | 判定 |
|---|---|---|---|
| C1 "baseline は CPA・linear と同程度"（優位性主張ではない） | R² mean 全遺伝子 / DEG | Additive-Single | **判定不能（再現不能：CPA 未実行）** |
| 同上 | 同上 | Additive-Regression | **判定不能（再現不能：CPA 未実行）** |
| C2 CPA は未観測組合せを高精度に予測（Fig 5D） | 同上 | 両方 | **判定不能（CPA 未実行）** |

注（解釈、判定ではない）:
- 原著は Norman で CPA の優位性を主張していない。RBA の観点では「原著の linear（平均）を Additive-Single（和）や Additive-Regression に置き換えると、比較手法側の性能がどれだけ上がるか」が要点で、§6.4 のとおり DEG R² の中央値で linear 0.938 → Additive-Single 0.974 / Additive-Regression 0.983 に上がる。図から読んだ CPA の DEG 中央値は 0.914（報告値）で、これは両加法モデルの再現値より低いが、**報告値と再現値を直接比べて順位逆転を主張しない**（§8.3）。判定は CPA の再現値が得られてから行う。
- 原著尺度は発現の絶対値の R² なので、全遺伝子では random でも中央値 0.98 となり、差が出にくい（Metric Audit は Phase 4）。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項
**問題と対応**
1. Fig 5D の split は seed なしのシャッフルで作られ再生成できない → 著者 tarball（16.3 GB）を全部は落とさず、HTTP Range で tar ヘッダーだけ読んで一覧を作り、必要な h5ad とモデルのみ取得（3.7 GB）。split 列はノートブックの印字と完全一致。
2. torch 1.10 cu102 が L40S で動かない → cu113 版に最小更新。さらにホストの glibc が実行可能スタックを拒否 → `libtorch_cpu.so` のフラグを外した（`clear_execstack.py`）。
3. 学習は CPU 律速で 1 split 約 220 分の見積もり（原著上限 240 分に近い）。
4. チェックポイントに AnnData 全体が保存される（0.93 GB/ファイル、13 split で約 12 GB, `/data` に保存）。原著コードの仕様でありそのまま。

**未確認事項**
- 出版版 Fig 5D の画像（PMC・Europe PMC・出版社から取得できず）。報告値はノートブック出力画像の読み取り。
- Fig 5D キャプションの "top 100 DEGs" と公開 h5ad の 20 遺伝子の不一致（linear/random の一致から図は 20 遺伝子で作られたと推定）。
- 原著の split モデル（`model_split{n}.pt`）の学習 epoch 数（非公開。fig4_model は 2000 epoch）。
- cpa-reproducibility の学習に使われた CPA の版（`cpa_2` 環境）と facebookresearch/CPA@50e283a の同一性。
- `single_perturb_ids` の正確な内容（遺伝子名と仮定。図との一致で支持される）。

**判断事項と決定**
- CPA 本番学習: 統括エージェントが 2026-12-10 に了承。方式は 1 ジョブ内で 2 split 同時実行（P=2）、`max_minutes=240` は原著どおり維持。
- P=2 による遅延で原著の典型的な epoch 数（全組合せモデルは 2000 epoch）に届く前に 240 分で止まった split があれば、逸脱として本報告に明記し、P=1 での再実行要否を統括エージェントが判断する（完了後に確認）。

## 9. 次の作業
1. 投入済み（P=2, tmux `01_main`）。完了を待つ（ログ `/data/rba/logs/01_CPA/main.log` と `/data/rba/logs/01_CPA/main/train_split{n}.log`、完了条件: main.log に `ALL_DONE`、`/data/rba/runs/01_CPA/eval/cpa_eval.tsv` 生成）。
2. 完了後 `scripts/papers/01_CPA/build_notebook.py` → Notebook 再実行で、CPA の再現値（§5.2）、Fig 5D 再現図への CPA 追加、§14 Claim Audit（split 単位 Δ と t 区間、事前指定どおり）を自動で埋め、本報告 §5–§7 を更新する。
3. Phase 4 候補（今回は実施しない）: delta 空間の R²、linear decoder 版 CPA（ablation、スクリプトのみ存在）。
