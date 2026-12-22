# 01 CPA — Phase 2/3 監査報告（初期コホート）

作成: 2026-12-10（CPA 本番学習の完了を受けて 2026-12-19 更新）/ 担当: 論文別サブエージェント / Notebook: `notebooks/01_CPA.ipynb`（実行済み）/ 結果: `results/01_CPA/`
文献監査: `docs/literature/01_CPA.md`。判定基準: `docs/experiment_plan.md` v0.3。主要比較の事前指定: `results/01_CPA/primary_comparison_preregistered.json`。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 対象 | Fig. 5D（Norman 2019 K562 CRISPRa、split2–14 の 13 モデル、各 split で約 10 の二重摂動を OOD とし計 131 組合せ。R² of mean expression：全 5,000 HVG と DEG） |
| データ・分割 | **取得済み・照合済み**。著者公開 tarball（`cpa_binaries.tar`）から図に使われた `Norman2019_prep_new.h5ad` を部分取得。split2–14 の OOD 組合せは前処理ノートブックの印字と 13/13 完全一致 |
| 原著比較手法 linear / random | **実行済み**（公式コードの処理をそのまま再実行）。図から読み取った箱ひげの統計量と 0.002–0.004 以内で一致 |
| CPA 本体 | **実行済み**。区分: **公式実装の最小限の修正による再現**（修正は依存関係の更新と seml ラッパーの除去のみ、§2）。本番 13 split は 6 GPU 時間超のため了承を求め、**統括エージェントが 2026-12-10 に了承**（P=2 同時実行、`max_minutes=240` を原著どおり維持）。2026-12-18T04:36 に rc=0 で完了（所要 25.6 時間）。**13 split すべて 2000 epoch に到達**（211–217 分 / split、240 分の上限に達した split は無し） |
| Additive-Single / Additive-Regression | **実行済み**（適用率 131/131 = 100%、train のみ・train+test とも） |
| 暫定 Claim Audit | **実行済み**（§7）。主解析（原著図と同じ中央値集計）では、両加法モデルが CPA を全遺伝子・DEG の両方で有意に上回った（判定: **逆転**）。副解析（平均集計）では DEG で明確な差なし |
| 実行中ジョブ | **なし**。完了: `01_main`（`scripts/gpu_run.sh 01_CPA main -- scripts/papers/01_CPA/run_all.sh 2`、ログ `/data/rba/logs/01_CPA/main.log` と `/data/rba/logs/01_CPA/main/train_split{n}.log`、2026-12-18T04:36 rc=0、`ALL_DONE` 出力、`/data/rba/runs/01_CPA/eval/cpa_eval.tsv` 生成済み）。評価パイプラインの smoke `01_evalsmoke` も完了済みだが、本番評価があるため結果は使用しない |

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
- CPA: **公式実装の最小限の修正による再現**（`seml/norman_splits.py` の API 呼び出し・ハイパーパラメータをそのまま使い、seml/sacred/SLURM ラッパーとクラスタのパスのみ除去。CPA 本体 facebookresearch/CPA@50e283a は無修正。diff に相当する `scripts/papers/01_CPA/train_split.py` を保存）。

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
| R² mean (DEG) | **CPA** | Q1 / median / Q3 | 0.841 / 0.914 / 0.955 | **0.832 / 0.915 / 0.957** | −0.010 / +0.001 / +0.002 |
| R² mean (DEG) | **CPA** | ひげ下 / 上 | 0.674 / 1.00 | **0.659 / 1.000** | −0.015 / 0.000 |
| R² mean (全遺伝子) | **CPA** | median | ≈0.99（目視） | **0.989** | −0.001 |

*全遺伝子の箱は図上で数画素しかなく、読み取り精度は ±0.005 程度（中央値は目視）。DEG の値は ±0.002–0.004。
- **CPA の DEG R²** は 5 統計量すべてで相対差 ≤2.3%（5% 水準でも一致。中央値は 0.915 vs 0.914、差 +0.001）。全遺伝子の中央値も 0.989 vs ≈0.99。原著は各 split を 1 回しか学習しておらず（seed 反復なし）、RBA も同じく 1 回なので、この一致は乱数の変動を含んだうえでのものである。**原著の結論（CPA・linear・baseline が同程度、CPA が優位ではない）も再現された**: 再現値の中央値は linear 0.938 > CPA 0.915 > random 0.782（DEG）で、原著の図の順序（linear 0.938 > CPA 0.914 > random 0.782）と一致する。
- linear と random の DEG R² は、5 統計量すべてで差 ≤0.0024（相対差 5% 以内）。これは、(1) 公開 h5ad が図の作成に使われたものであること、(2) split2–14 の列が図のものと同一であること、(3) DEG が 20 遺伝子であること（キャプションの 100 ではなく）、(4) `single_perturb_ids` が遺伝子名であったこと、を強く支持する。
- 原著の反復間変動: 報告なし（各 split 1 回学習、Fig 5D は 131 条件の分布）。

### 5.3 CPA の学習（実測）
- 小規模テスト（split2, 21 epoch）: データ準備 48 秒、2.55 秒/epoch、20 epoch ごとの評価（`run_eval=True`、原著どおり）が約 80 秒、ピーク VRAM 2.7 GB、ピーク RSS 15 GB。
- 本番（`scripts/papers/01_CPA/run_all.sh 2`、統括エージェント了承のもと 2 split 同時実行、`max_minutes=240` は原著どおり維持）: 2026-12-18T04:36 に rc=0 で完了、GPU キュー占有 25.6 時間、13 split の学習時間合計 46.7 GPU 時間相当（同時実行のため実時間はこれより短い）。
- **到達 epoch: 13 split すべて 2000 epoch（上限）**。所要 211.3–217.3 分で、`max_minutes=240` による打ち切りは **1 件も発生しなかった**（`results/01_CPA/cpa_training_summary.tsv`）。したがって P=2 の同時実行による遅延で原著と異なる学習量になった split は無く、**この点に関する逸脱は無い**（P=1 での再実行は不要）。
- ピーク VRAM 2.66–2.70 GB / split、ピーク RSS 14.9–15.0 GB / split、チェックポイント 0.93 GB / split（原著コードが `args` に AnnData 全体を pickle するため）。
- 評価は `scripts/papers/01_CPA/eval_cpa.py`（Fig4d.ipynb cell 14 と同じ `cpa_api.evaluate_r2(datasets['ood'], test split の対照細胞, random 1,000 細胞)`）。出力 `/data/rba/runs/01_CPA/eval/cpa_eval.tsv`。
- 整合性確認: `evaluate_r2` が同時に返す random baseline の値と、本 RBA が別実装で計算した random baseline の値は最大差 2.4e−5（同一処理であることの確認）。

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
| **CPA** | **0.9886 [0.9826, 0.9918]** | **0.915 [0.832, 0.957]** |
| linear（原著コード） | 0.9939 [0.9881, 0.9957] | 0.938 [0.820, 0.970] |
| baseline (random) | 0.9810 [0.9675, 0.9871] | 0.782 [0.471, 0.875] |
| **Additive-Single**（train） | 0.9940 [0.9895, 0.9960] | 0.974 [0.936, 0.989] |
| **Additive-Regression**（train） | 0.9958 [0.9930, 0.9973] | 0.983 [0.952, 0.994] |
| 参考: linear（論文文言版） | 0.9912 [0.9862, 0.9959] | 0.924 [0.832, 0.961] |
| 参考: Additive-Single（train+test） | 0.9942 | 0.974 |
| 参考: Additive-Regression（train+test） | 0.9959 | 0.984 |

DEG R² の平均は外れ値（最小 −77 〜 −1,135）に支配されるため、原著の箱ひげ図に合わせ中央値を主な要約とした（事前指定、§2）。

### 6.4 対比較（split 単位の中央値集計、13 split の対応ありの差に対する t 区間。主解析）
各 OOD 組合せはちょうど 1 つの split にのみ現れるため、split を独立な反復単位とした（experiment_plan v0.3 §7.2-2）。全手法が同じ 131 条件で評価されており（適用率 100%）、部分集合による再集計は不要。

| 尺度 | 比較 | Δ = M(CPA) − M(D) | 95% CI | CPA が上回った split | 条件単位で CPA が上回った割合 |
|---|---|---|---|---|---|
| 全遺伝子 | CPA − Additive-Single | **−0.0058** | [−0.0074, −0.0041] | 0/13 | 20/131 (15.3%) |
| 全遺伝子 | CPA − Additive-Regression | **−0.0078** | [−0.0095, −0.0061] | 0/13 | 6/131 (4.6%) |
| 全遺伝子 | CPA − linear（原著比較手法） | −0.0047 | [−0.0063, −0.0030] | 1/13 | 15/131 (11.5%) |
| 全遺伝子 | CPA − random（原著比較手法） | +0.0086 | [+0.0052, +0.0120] | 13/13 | 114/131 (87.0%) |
| DEG | CPA − Additive-Single | **−0.0592** | [−0.0813, −0.0370] | 1/13 | 20/131 (15.3%) |
| DEG | CPA − Additive-Regression | **−0.0690** | [−0.0852, −0.0527] | 0/13 | 12/131 (9.2%) |
| DEG | CPA − linear（原著比較手法） | −0.0095 | [−0.0316, +0.0127] | 4/13 | 39/131 (29.8%) |
| DEG | CPA − random（原著比較手法） | +0.2014 | [+0.1244, +0.2784] | 13/13 | 121/131 (92.4%) |

- 原著比較手法のうち再現値で最良（B*）は **linear**（全遺伝子 0.9926、DEG 0.9216。split 単位中央値の平均）。
- 両加法モデルは、原著の最良比較手法 linear をさらに上回る（§6.3 の中央値: DEG で linear 0.938 < Additive-Single 0.974 < Additive-Regression 0.983）。
- 副解析（平均集計）: 全遺伝子では同じ向きで有意（Δ = −0.0062 [−0.0083, −0.0040] / −0.0090 [−0.0107, −0.0074]）。DEG では条件ごとの極端な負の外れ値（最小 −56 〜 −1,135）に支配され、CI が非常に広く 0 を含む（Δ = +0.42 [−0.98, +1.82] / +0.52 [−1.20, +2.24]）。原著の図は箱ひげ（中央値・IQR）なので中央値集計を主解析とした（事前指定、§2）。
- 感度解析（学習情報範囲を train+test に拡張）: 結論は変わらない（Additive-Single DEG 中央値 0.974、Additive-Regression 0.984）。

## 7. 暫定 Claim Audit

判定基準: `docs/experiment_plan.md` v0.3 §8.3。A = CPA、B* = 原著比較手法のうち再現値で最良（= linear）、D = 各加法モデル（別々に判定）。
不確かさの階層: split 13（各 OOD 組合せは 1 split にのみ出現、split 間で test 条件の重複なし）/ seed は原著・RBA とも 1 回のみ（学習乱数の変動は未評価）/ split あたり test 条件 10–11 / 遺伝子共有による依存は未補正。CI は split 単位の対応ありの差に対する t 区間。適用率 100% のため、全手法を同一の 131 条件で集計している。

| Claim | 尺度 | 加法モデル | Δ = M(CPA) − M(D) [95% CI] | 点推定の順位（原著手法のみ → 加法追加後） | 判定 |
|---|---|---|---|---|---|
| C1/C2 | R² mean 全遺伝子 | Additive-Single | −0.0058 [−0.0074, −0.0041] | CPA 2位/3 → **3位/4** | **逆転** |
| C1/C2 | R² mean 全遺伝子 | Additive-Regression | −0.0078 [−0.0095, −0.0061] | CPA 2位/3 → **3位/4** | **逆転** |
| C1/C2 | R² mean DEG | Additive-Single | −0.0592 [−0.0813, −0.0370] | CPA 2位/3 → **3位/4** | **逆転** |
| C1/C2 | R² mean DEG | Additive-Regression | −0.0690 [−0.0852, −0.0527] | CPA 2位/3 → **3位/4** | **逆転** |

副解析（平均集計、`results/01_CPA/claims.tsv` の `analysis=secondary/sensitivity`）:

| 尺度 | 加法モデル | Δ [95% CI] | 判定 |
|---|---|---|---|
| R² mean 全遺伝子（平均集計） | Additive-Single / Regression | −0.0062 [−0.0083, −0.0040] / −0.0090 [−0.0107, −0.0074] | 逆転 |
| R² mean DEG（平均集計） | Additive-Single / Regression | +0.42 [−0.98, +1.82] / +0.52 [−1.20, +2.24] | **明確な差なし**（同等ではない） |
| 感度解析（train+test 範囲、中央値集計） | Additive-Single / Regression | −0.0592 [−0.0816, −0.0368] / −0.0691 [−0.0850, −0.0531]（DEG） | 逆転 |

**解釈（判定とは別）**
- **原著は Norman で CPA の優位性を主張しておらず**（"The baseline approach achieved accurate predictions on par with both CPA and linear models"）、その記述自体は再現された: 再現値でも CPA は原著比較手法 linear を上回らない（DEG の Δ の CI は 0 を含む、全遺伝子では linear が有意に上）。したがって「優位性の主張が加法モデルで覆る」という構図ではなく、**原著の "on par" という評価が、より適切な加法ベースライン（効果の和）を置くと「CPA はそれらより劣る」に変わる**のが本監査の結果である。
- 判定が「逆転」なのは experiment_plan §8.3 の機械的な定義（D が A より有意に優れる）による。C1 は優位性主張ではないため、「原著の主張が否定された」とは読まない。
- 原著の "linear"（2 つの単独摂動の pseudobulk の**平均**）は、効果の和（Additive-Single）より一貫して弱い（DEG 中央値 0.938 vs 0.974）。原著が加法ベースラインとして平均を選んだことが、"on par" という評価につながった可能性がある。
- 全遺伝子の R² は発現の絶対値に対するもので、random baseline でも中央値 0.98 に達し、手法間の差が出にくい（Metric Audit は Phase 4）。
- 同等性は主張しない（マージン未設定、v0.3 §8.3）。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項
**問題と対応**
1. Fig 5D の split は seed なしのシャッフルで作られ再生成できない → 著者 tarball（16.3 GB）を全部は落とさず、HTTP Range で tar ヘッダーだけ読んで一覧を作り、必要な h5ad とモデルのみ取得（3.7 GB）。split 列はノートブックの印字と完全一致。
2. torch 1.10 cu102 が L40S で動かない → cu113 版に最小更新。さらにホストの glibc が実行可能スタックを拒否 → `libtorch_cpu.so` のフラグを外した（`clear_execstack.py`）。
3. 学習は CPU 律速で 1 split 約 215 分（原著上限 240 分に近い）。統括エージェントの了承のもと 2 split 同時実行としたが、**13 split すべて 2000 epoch に到達し打ち切りは発生しなかった**ので、この件での逸脱は無い。
4. チェックポイントに AnnData 全体が保存される（0.93 GB/ファイル、13 split で約 12 GB, `/data` に保存）。原著コードの仕様でありそのまま。

**未確認事項**
- 出版版 Fig 5D の画像（PMC・Europe PMC・出版社から取得できず）。報告値はノートブック出力画像の読み取り。
- Fig 5D キャプションの "top 100 DEGs" と公開 h5ad の 20 遺伝子の不一致（linear/random の一致から図は 20 遺伝子で作られたと推定）。
- 原著の split モデル（`model_split{n}.pt`）の学習 epoch 数（非公開。fig4_model は 2000 epoch）。
- cpa-reproducibility の学習に使われた CPA の版（`cpa_2` 環境）と facebookresearch/CPA@50e283a の同一性。
- `single_perturb_ids` の正確な内容（遺伝子名と仮定。図との一致で支持される）。

**判断事項と決定**
- CPA 本番学習: 統括エージェントが 2026-12-10 に了承。方式は 1 ジョブ内で 2 split 同時実行（P=2）、`max_minutes=240` は原著どおり維持。2026-12-18 に完了。
- 打ち切りの確認結果: **該当 split なし**（全 13 split が 2000 epoch、211.3–217.3 分）。P=1 での再実行は不要。
- 現時点でユーザー判断が必要な事項は無い。

## 9. 次の作業
Phase 2/3 は完了。残る作業は統括エージェントの取りまとめ（commit、`docs/audit_registry.tsv`、`scripts/update_progress.py`）。本サブエージェントは実行しない。

Phase 4 以降の候補（承認後、今回は実施しない）:
1. Metric Audit: delta 空間（対照との差）の R²、参照モデル No-Change / Train Mean、DEG 数を 100 にした場合の感度。
2. Ablation Audit: linear decoder 版 CPA（`seml/norman_splits_linear.py` が存在するが原著に結果の報告なし）。
3. Fig 5F（学習に含める組合せ数と精度、split15–20/23）への加法モデルの追加。split 列と学習済み重みは取得済み。

## 10. 追補（2026-12-22, Phase 4A 指摘への対応）: DEG 真値が全ゼロの退化条件

統括エージェント（Phase 4A Metric Audit, `docs/phase4a_metric_audit.md` §10）の指摘により確認した。追加学習なし、保存済み予測の再集計のみ。
スクリプト `scripts/papers/01_CPA/degenerate_de_check.py`。新規ファイル: `results/01_CPA/degenerate_de_check.tsv`（131 条件の判定）、`degenerate_excluded_box_stats.tsv`、`degenerate_excluded_claims.tsv`、`degenerate_excluded_repro.tsv`。既存ファイルは変更していない。

### 10.1 該当条件
h5ad から独立に判定した（OOD 細胞の 20 DEG 上の値がすべて 0 = 疎行列の非ゼロ要素 0 個）。**11 条件**で、統括の一覧（13 行、うち 2 行は重複）と一致:
C3orf72+FOXL2, CBL+UBASH3A, FOSB+CEBPB, FOXL2+HOXB9, JUN+CEBPA, JUN+CEBPB, KIF18B+KIF2C, PLK4+STIL, SAMD1+TGFBR2, ZBTB10+DLX2, ZBTB10+SNAI1（細胞数 54–100、対照での DEG 平均 0.014–0.036）。

**これらの条件での R² の挙動**: 真値が定数（0）なので sklearn `r2_score` は「予測が完全一致なら 1.0、それ以外は 0.0」を返す。CPA は 4 条件（FOSB+CEBPB, FOXL2+HOXB9, PLK4+STIL, ZBTB10+SNAI1）で **1.0**、残り 7 条件で 0.0。linear・random・両加法モデルは 11 条件すべて 0.0。CPA の 1.0 は、ReLU デコーダの出力がこれらの遺伝子で厳密に 0 になるためと考えられる（推測。デコーダ出力の確認はしていない）。つまり**この退化は CPA に有利に働いていた**（加法モデルは平均の差をとるため厳密な 0 を出さない）。

### 10.2 Fig 5D 相当（DEG R²、131 条件 → 除外後 120 条件、全手法を同一部分集合で再集計）
| 手法 | median 131 → 120 | Q1 131 → 120 | Q3 131 → 120 | 平均 131 → 120 |
|---|---|---|---|---|
| CPA | 0.915 → 0.916 | 0.832 → 0.848 | 0.957 → 0.956 | 0.398 → 0.402 |
| linear（原著コード） | 0.938 → 0.947 | 0.820 → 0.876 | 0.970 → 0.971 | −0.79 → −0.86 |
| random | 0.782 → 0.796 | 0.471 → 0.578 | 0.875 → 0.884 | −9.50 → −10.37 |
| Additive-Single | 0.974 → 0.978 | 0.936 → 0.952 | 0.989 → 0.990 | −0.02 → −0.02 |
| Additive-Regression | 0.983 → 0.986 | 0.952 → 0.963 | 0.994 → 0.995 | −0.11 → −0.12 |

全遺伝子 R² の中央値は CPA 0.9886 → 0.9888 などほぼ不変（DEG の退化は全遺伝子 R² に影響しない）。

### 10.3 Claim Audit（split 単位の対応ありの差、13 split の t 区間）
| 尺度・集計 | D | Δ = M(CPA) − M(D) 131 条件 | 除外後 120 条件 | 判定 131 → 120 |
|---|---|---|---|---|
| DEG・中央値（主） | Additive-Single | −0.0592 [−0.0813, −0.0370] | −0.0614 [−0.0796, −0.0432] | 逆転 → **逆転** |
| DEG・中央値（主） | Additive-Regression | −0.0690 [−0.0852, −0.0527] | −0.0707 [−0.0877, −0.0538] | 逆転 → **逆転** |
| 全遺伝子・中央値（主） | Additive-Single | −0.0058 [−0.0074, −0.0041] | −0.0057 [−0.0078, −0.0036] | 逆転 → **逆転** |
| 全遺伝子・中央値（主） | Additive-Regression | −0.0078 [−0.0095, −0.0061] | −0.0076 [−0.0098, −0.0054] | 逆転 → **逆転** |
| DEG・平均（副） | Additive-Single | +0.42 [−0.98, +1.82] | +0.43 [−1.10, +1.97] | 明確な差なし → **明確な差なし** |
| DEG・平均（副） | Additive-Regression | +0.52 [−1.20, +2.24] | +0.54 [−1.36, +2.44] | 明確な差なし → **明確な差なし** |
| 全遺伝子・平均（副） | Single / Regression | −0.0062 / −0.0090（CI は 0 を含まない） | −0.0059 / −0.0090（同） | 逆転 → **逆転** |

**判定はすべて変わらない**（train+test の感度解析も同様、`degenerate_excluded_claims.tsv`）。B* は除外後も linear。
参考（判定対象外）: CPA − linear の DEG 中央値集計の差は −0.0095 [−0.0316, +0.0127]（131）→ −0.0189 [−0.0341, −0.0037]（120）で、除外後は linear が CPA を有意に上回る。

### 10.4 報告値との一致
報告値は 131 条件すべてを含む原著図から読んだので、**一致判定の正式な比較は 131 条件の値**（§5.2、変更なし）。参考として 120 条件の値を並べると、CPA の DEG median 0.916 vs 0.914（+0.2%）、Q1 0.848 vs 0.841（+0.9%）、Q3 0.956 vs 0.955（+0.1%）、ひげ上 0.996 vs 1.00、ひげ下 **0.714 vs 0.674（+6.0%、5% 水準では不一致、10% 水準では一致）**。131 条件ではひげ下も 0.659（−2.3%）で一致しており、原著図にも退化条件が含まれていたことと整合する。

### 10.5 結論
- 退化条件の除外で、主解析・副解析とも Claim Audit の判定は変わらない。基準の変更は行っていない。
- 退化条件では R² が 0/1 の二値になり、CPA が 4 条件で 1.0 を得ていた。除外は CPA にやや不利、比較手法にやや有利に働くが、順位と判定には影響しない。
- 原著の評価設計の問題として記録する: 全データで選んだ上位 20 DEG に「対照で低発現 → その条件で完全に 0」の遺伝子が入り、R² が定義上退化する条件が 131 件中 11 件（8.4%）ある。

