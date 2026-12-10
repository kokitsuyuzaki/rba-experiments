# 01 CPA — Phase 2/3 監査報告（初期コホート）

作成: 2026-12-10 / 担当: 論文別サブエージェント / Notebook: `notebooks/01_CPA.ipynb`（実行済み）/ 結果: `results/01_CPA/`
文献監査: `docs/literature/01_CPA.md`。判定基準: `docs/experiment_plan.md` v0.3。主要比較の事前指定: `results/01_CPA/primary_comparison_preregistered.json`。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 対象 | Fig. 5D（Norman 2019 K562 CRISPRa、split2–14 の 13 モデル、各 split で約 10 の二重摂動を OOD とし計 131 組合せ。R² of mean expression：全 5,000 HVG と DEG） |
| データ・分割 | **取得済み・照合済み**。著者公開 tarball（`cpa_binaries.tar`）から図に使われた `Norman2019_prep_new.h5ad` を部分取得。split2–14 の OOD 組合せは前処理ノートブックの印字と 13/13 完全一致 |
| 原著比較手法 linear / random | **実行済み**（公式コードの処理をそのまま再実行）。図から読み取った箱ひげの統計量と 0.002–0.004 以内で一致 |
| CPA 本体 | @@CPA_STATE@@ |
| Additive-Single / Additive-Regression | **実行済み**（適用率 131/131 = 100%、train のみ・train+test とも） |
| 暫定 Claim Audit | @@CLAIM_STATE@@ |
| 実行中ジョブ | @@JOBS@@ |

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
@@SEC5@@

## 6. Baseline Audit
@@SEC6@@

## 7. 暫定 Claim Audit
@@SEC7@@

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項
@@SEC8@@

## 9. 次の作業
@@SEC9@@
