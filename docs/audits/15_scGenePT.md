# 15 scGenePT — Phase 2/3 監査報告（Reproduction + Baseline Audit, 暫定）

> 担当: 論文別サブエージェント / 作成: 2026-12-10 / Notebook: `notebooks/15_scGenePT.ipynb`（kernel `rba-scgenept`、実行済み）
> 文献監査: `docs/literature/candidates/C06_scGenePT.md` / 結果: `results/15_scGenePT/` / 補助コード: `scripts/papers/15_scGenePT/`
> 状態: `results/15_scGenePT/status.json`。**完了していない処理を完了と書かない。**

## 1. 概要と状態

| 処理 | 状態 |
|---|---|
| 環境構築（`rba-scgenept`、flash-attn 1.0.4 ソースビルド） | **実行済み** |
| データ取得（S3 匿名、Dataverse 共有 raw） | **実行済み** |
| 分割の再生成（cell-gears 0.0.2, seed 1）と同梱 pickle との照合 | **実行済み**（バイト単位で一致） |
| Additive-Single / Additive-Regression（train, train+val）と原著評価関数での評価 | **実行済み** |
| 公開 seed-42 checkpoint 6 本の再評価（`evaluate-perturbation.py` 経路） | **実行済み**（scGenePT 5 本: `published_eval_bs16` 2026-12-11; scGPT: `published_eval_scgpt` 2026-12-12T12:15–12:31Z、batch 64 + expandable_segments、batch 縮小なし） |
| 1 epoch の計測（scGPT / scGenePT_GO-all, seed 42） | **実行済み**（2026-12-10 22:00–22:45。flash-attn 1.0.4 が L40S で動作） |
| 5 seed × 3 モデル（scGPT, GO-all, NCBI+UniProt）の再学習 15 本 | **実行中**（1/15 完了: scGPT seed 42, 2026-12-12 10:08–12:15Z, 2.1 h, 20 epoch で early stop なし・best = 最終 epoch）。（2026-12-10 統括エージェントが約 33.5 GPU h を了承。tmux `15_queue` が `published_eval_bs16` 終了後に `run_queue.sh` を開始） |
| 残り 4 変種（NCBI, GO-F, GO-C, GO-P）× 5 seed の再学習 20 本 | **未実施**（統括判断、GPU 時間の優先順位、Phase 4 以降の候補。約 46 GPU h。GO-F/C/P は公開 seed-42 checkpoint の再評価のみ。NCBI は Norman の公開重みも無い） |
| 原著比較手法 GEARS / random perturbation / non-ctrl-mean | **未実行**（コード・設定が非公開。報告値参照のみ） |
| 暫定 Claim Audit | **暫定判定あり**（A = 公開 seed-42 checkpoint、1 seed）。5 seed 再学習と scGPT（B*）の取得後に更新する |

再現区分（§6.2）: 公式実装による再現（公開 seed-42 checkpoint の再評価、scGenePT 5 本）。公式 train.py による再学習は実行待ち。

## 2. 環境
- `envs/15_scGenePT.yml`（lock: `envs/15_scGenePT.lock.yml`）。公式 `requirements_conda.txt`（pip freeze）をそのままピン: Python 3.10.22, torch 2.1.2+cu121, torch_geometric 2.5.3, torchtext 0.16.2, torchdata 0.7.1, cell-gears 0.0.2, scgpt 0.2.1, numpy 1.26.4, scanpy 1.10.3, anndata 0.10.9 ほか。
- flash-attn 1.0.4（sdist のみ）: L40S（sm_89）向けに**ビルド成功**。ビルド用に conda-forge の CUDA 12.1 nvcc/ヘッダ、gcc/g++ 11、`setuptools==69.5.1`（setuptools 84 は `pkg_resources` を欠き torch 2.1.2 の cpp_extension が失敗）を追加。生成コードは sm_75/sm_80/sm_90（sm_80 コードを sm_89 で実行）。`FlashMHA` の import を確認。GPU 上での数値動作は計測ジョブで確認予定（未確認）。
- 原著との差: GPU（H100 → L40S 48GB）、上記ビルド用ツール。学習のハイパーパラメータ・batch size は変更していない。
- 公開 checkpoint の評価（flash-attn 無効の標準 attention、系列長 5,045）: 初回 `published_eval` は scGPT で OOM（24.3 GiB の確保失敗）し、RBA が取り消した。batch 16 に下げる意図で `published_eval_bs16` を再投入したが、**cell-gears 0.0.2 の `get_dataloader` は test loader に第 1 引数 `batch_size` を使うため、実際には公式どおり batch 64 で実行された**（ラベル名は実態と異なる）。その結果、scGenePT 5 本は公式条件のまま完了し、scGPT は再び OOM した（PyTorch の確保量 4.2 GiB に対し予約済み・未使用 23.7 GiB で、メモリ断片化と考えられる）。scGPT は `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` を付けて batch 64 で再実行し、成功した（`published_eval_scgpt`。batch 縮小の逸脱は発生していない）。

### 計測結果（`timing_ep1`、seed 42、1 epoch）
| | scGPT | scGenePT_GO-all |
|---|---|---|
| 1 epoch（train 801 batch + val） | 329 s | 370 s |
| test 評価 1 回（31,898 細胞, 系列長 5,045, flash-attn） | 449 s | 464 s |
| peak GPU（torch allocated / nvidia-smi 最大） | 19.2 GB / — | 22.9 GB / 30.2 GB（全体） |
| peak RSS | 23.0 GB | 24.5 GB |
| checkpoint | 0.21 GB | 0.95 GB |
| 20 epoch 1 run の見積もり（early stop なし） | 約 2.1 h | 約 2.3 h |

再学習 15 本（3 モデル × 5 seed）の見積もりは**約 33.5 GPU 時間**（上限）。2026-12-10 に統括エージェントが了承し、投入済み（`published_eval_bs16` の後に開始）。残り 4 変種（約 +46 h）は統括判断により未実施。
参考: 1 epoch 時点の scGPT（最終 epoch = best）の test Pearson ΔTop20 は single 0.493 / seen0 0.681 / seen1 0.549 / seen2 0.605（学習途中の値で再現値ではない）。

## 3. データ
- Norman（GEARS 処理版）: cell-gears 0.0.2 `PertData.load('norman')` が使う Dataverse 6154020。共有 raw `/data/rba/raw/gears/norman/perturb_processed.h5ad`（md5 `0b7f5cd203a27ff6e54c242213885ccc`）を `/data/rba/processed/15_scGenePT/data/norman/` にシンボリックリンクして使用（`splits/`, `data_pyg/` は論文専用ディレクトリに生成）。
- 91,205 細胞 × 5,045 遺伝子、float32、最大 8.90、284 条件（ctrl 含む）、ctrl 7,353 細胞。**GO フィルタなし**（0.0.2 の `load` にはフィルタが無い）。scGPT vocab との一致 4,547/5,045（tutorial 出力と一致）。
- S3 ミラー `training_data/norman_pert_data_adata.h5ad.gz`（md5 は異なる）と、X（最大差 0.0）・obs_names・var_names・condition・uns キーが一致することを確認。
- S3 バケット `czi-scgenept-public` は匿名 HTTPS で取得可能。取得物（7.8 GB、`/data/rba/models/15_scGenePT/s3/`）と md5 は `results/15_scGenePT/provenance.tsv`。Norman の fine-tuned 重みは seed 42 の 6 本（scGPT, NCBI+UniProt, GO-all, GO-C, GO-F, GO-P）。scGenePT_NCBI の Norman 重みは S3 に無い。
- 正規化の詳細（log1p(CP10k) か）は未確認（expm1 の行和は 2,248–8,991 で一定でない）。

## 4. 分割
- `scripts/papers/15_scGenePT/prep_split.py` で `train.py` と同じ手順（`set_seed(42)` → `PertData("data/").load("norman")` → `prepare_split("simulation", seed=1)`、既定 `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`）で生成。
- **生成した `norman_simulation_1_0.75_subgroup.pkl` は同梱 `tutorials/norman_pert_data_subgroups.pkl` とバイト単位で同一**（md5 `66b492317c3a05a89f4dc970c67920c3`）。test/val の各サブグループは集合・順序とも一致。
- 構成: train 138 条件（ctrl 含む, 51,283 細胞; two-gene 36、単独 70 遺伝子）、val 30 条件（8,024 細胞; two-gene 16、単独 8 遺伝子 / 14 ラベル）、test 116 条件（31,898 細胞）= single 37 ラベル（27 遺伝子）/ seen 0/2: 9 / seen 1/2: 52 / seen 2/2: 18。
- 原著 Table 2 の test two-gene「69」は 79（9+52+18）の誤記の可能性が高い（未確認として記録）。他の数（train 36/70, val 16/8, test single 27 遺伝子）は一致。
- 他論文との照合（ハッシュのみ、ファイル共有なし）: `04_scGPT/precheck_split/subgroup.pkl`、`09_scLong`・`16_SC-MAMBA2` の seed1 subgroup pkl が同一 md5。cell-gears 0.1.2 + GO フィルタの seed 1（`8cda8419…`、9/43/19/36）とは異なる。03 AttentionPert の Split 1（9/52/18）と件数が一致する点は gears_split_check §5 の仮説（GO フィルタの有無）を支持。
- **validation の使われ方**: 各 epoch 後に val MSE（ランダム 1,536 遺伝子, `do_sample=True`）を計算し、最小の epoch を `best_model` として保持（patience 10, 20 epochs; `models/scGenePT.py` `train_model`）。学習データには統合しない。**ただし `train.py` L262 の test 評価は最終 epoch の `model`**。公開 checkpoint（`best_model_*`）は best_model 経路（`evaluate-perturbation.py`）に対応する。RBA の再学習ラッパー（`train_eval.py`）は train.py の評価（最終 epoch）に加えて best_model も同じ関数で評価し、どちらが報告値に近いかを比較する。
- **原著定義 vs 実際の学習データ**: seen 2/2 の 18 条件のうち 4 条件（`ETS2+CNN1`, `ETS2+IKZF3`, `ETS2+MAPK1`, `CNN1+UBASH3A`）は、ETS2・UBASH3A の単独摂動が val 側にあり、train には単独摂動もそれらを含む組合せも存在しない（GEARS の「seen」定義と一致しない）。

## 5. 原著再現
### 5.1 公開 seed-42 checkpoint の再評価（公式実装、`evaluate-perturbation.py` 経路、batch 64）
区分: 公式実装による再現（公開済みモデルの再評価。1 seed）。報告値は 5 seed 平均。
Table 5/17（Pearson ΔTop20）:

| モデル | single 報告 / 再現 | seen 0/2 | seen 1/2 | seen 2/2 |
|---|---|---|---|---|
| scGenePT_GO-all | 0.510 / 0.503 | 0.662 / 0.635 | 0.745 / 0.744 | 0.874 / 0.865 |
| scGenePT_NCBI+UniProt | 0.507 / 0.499 | 0.660 / 0.637 | 0.745 / 0.742 | 0.872 / 0.857 |
| scGenePT_GO-C | 0.529 / 0.547 | 0.615 / 0.634 | 0.746 / 0.754 | 0.860 / 0.875 |
| scGenePT_GO-F | 0.521 / 0.505 | 0.633 / 0.571 | 0.731 / 0.736 | 0.857 / 0.879 |
| scGenePT_GO-P | 0.507 / 0.489 | 0.629 / 0.637 | 0.736 / 0.740 | 0.857 / 0.865 |
| scGPT（公開 ckpt） | 0.509 / 0.469 | 0.579 / 0.625 | 0.727 / **0.549** | 0.844 / **0.597** |
| scGPT（RBA 再学習 seed 42, best = 最終 epoch） | 0.509 / 0.508 | 0.579 / 0.671 | 0.727 / 0.715 | 0.844 / 0.861 |

Table 3/16（test 全体 116 条件の単純平均）:

| モデル | Pearson ΔTop20 | Pearson Δall | MSE_Top20 | MSE_all |
|---|---|---|---|---|
| scGenePT_GO-all | 0.698 / 0.678 | 0.554 / 0.518 | 0.209 / 0.214 | 0.00400 / 0.0042 |
| scGenePT_NCBI+UniProt | 0.696 / 0.674 | 0.557 / 0.516 | 0.205 / 0.215 | 0.00403 / 0.0042 |
| scGenePT_GO-C | 0.687 / 0.697 | 0.550 / 0.529 | 0.219 / 0.208 | 0.00405 / 0.0041 |
| scGenePT_GO-F | 0.686 / 0.672 | 0.554 / 0.515 | 0.216 / 0.222 | 0.00405 / 0.0043 |
| scGenePT_GO-P | 0.682 / 0.671 | 0.543 / 0.505 | 0.220 / 0.222 | 0.00412 / 0.0043 |
| scGPT（公開 ckpt） | 0.665 / **0.537** | 0.534 / **0.298** | 0.223 / **0.306** | 0.00421 / 0.0059 |
| scGPT（RBA 再学習 seed 42） | 0.665 / 0.668 | 0.534 / 0.556 | 0.223 / 0.228 | 0.00421 / 0.0040 |

（報告値 / 再現値。再現値は seed 42 のみ）
- サブグループ別の値は、ほとんどのセルで報告値との差が 0.03 以内（相対差 5% 以内）。例外は GO-F の seen 0/2（0.571 対 0.633、−10%）。報告の ±（0.03–0.1）と同程度で、1 seed と 5 seed 平均の差として説明できる範囲。
- test 全体の Pearson Δall は、全モデルで報告値より 0.02–0.04 低い。全体値の集計方法が未確認であることと整合する（文献監査 §10）。
- **公開 scGPT checkpoint は報告値を大きく下回る**（seen 2/2 0.597 vs 0.844、Δall 0.298 vs 0.534）。この値は RBA が 1 epoch だけ学習した scGPT（timing、test 全体 Pearson ΔTop20 0.550 / Δall 0.301 / MSE_Top20 0.309 / MSE_all 0.0059）とほぼ一致する。一方、RBA が公式 train.py で 20 epoch 再学習した scGPT（seed 42）は報告値に近い（seen 2/2 0.861、全体 Pearson ΔTop20 0.668）。したがって、S3 の公開 scGPT 重みは学習初期のモデルである可能性があり、論文の scGPT の数値を生んだ重みではないと考えられる（原因は未確認）。公開重みだけで比べると scGenePT > scGPT の差は報告より大きく見えるため、主張 C1 の再現判定は再学習の結果で行う。
- 主張 C1 の順位（Pearson ΔTop20）: 公開重み同士では全サブグループで scGenePT > scGPT。ただし上記の理由で scGPT 側を比較に使うのは不適切。RBA 再学習 scGPT（1 seed）は seen 2/2 0.861 で、公開 scGenePT（0.857–0.879）と同程度。5 seed の比較は再学習完了後に行う。

### 5.2 再学習（公式 train.py、5 seed）
実行待ち（§1）。最終 epoch のモデル（train.py どおり）と best_model の両方で評価する。報告値に近いのがどちらかは未確認。

### 5.3 逸脱
- flash-attn のビルド環境、GPU、`cell_graphs.pkl`（control 対応付け）を作成した RNG 状態（原著の状態は不明）。
- 公開 scGPT checkpoint の評価で allocator 設定を変える（数値には影響しない）。

## 6. Baseline Audit
### 6.1 適用率（Table 5/17, 3/16; split seed 1）
| サブグループ | 条件数 | Single / Regression 適用（train） | Single / Regression 適用（train+val） |
|---|---|---|---|
| single | 37 | 0 / 0 | 0 / 0 |
| seen 0/2 | 9 | 0 / 0 | 0 / 0 |
| seen 1/2 | 52 | 0 / 0 | 0 / 0 |
| seen 2/2 | 18 | **14 / 14（78%）** | **18 / 18（100%）** |
| test 全体 | 116 | 14（12%） | 18（16%） |

- 加法モデルは `mode="set"`（scGPT/scGenePT の入力は perturbation flag の集合で順序を区別しない）。Additive-Regression は train-CV で λ=0.1（train: 107 正準条件、rank 71/71; train+val: 131 条件、rank 79/79。フルランク）。適用集合は Single と同一。
- 評価は scGenePT の `compute_test_metrics` と同じ GEARS 0.0.2 関数（`compute_metrics`, `deeper_analysis`）に、条件平均予測を各 test 細胞に複製して渡した（`rba15.gears_eval`）。

### 6.2 加法モデルの値（seen 2/2 の適用可能条件）
| モデル | 範囲 | n | Pearson ΔTop20 | Pearson Δall | MSE_Top20 | MSE_all |
|---|---|---|---|---|---|---|
| Additive-Single | train | 14 | 0.967 | 0.908 | 0.0553 | 0.00150 |
| Additive-Regression | train | 14 | 0.970 | 0.901 | 0.0256 | 0.00100 |
| Additive-Single | train+val | 18 | 0.966 | 0.912 | 0.0673 | 0.00150 |
| Additive-Regression | train+val | 18 | 0.970 | 0.909 | 0.0412 | 0.00110 |

### 6.3 報告値参照比較（§6.4。**条件集合が異なるため順位逆転の根拠にしない**）
原著 Table 17 の seen 2/2（18 条件, 5 seed 平均）: scGenePT_GO-all 0.874、NCBI+UniProt 0.872、GEARS 0.869、scGPT 0.844、non-ctrl-mean 0.640、random 0.619。加法モデル（14 または 18 条件）は 0.966–0.970。train+val 範囲の 18 条件は原著の seen 2/2 と同じ条件集合だが、加法モデルは val の単独摂動を使うため学習情報量が原著手法と異なる（原著手法は val を best model 選択にのみ使用）。同じ条件集合での比較（公開 seed-42 checkpoint、Pearson ΔTop20）:

| | train 範囲 14 条件 | train+val 範囲 18 条件 |
|---|---|---|
| scGenePT_GO-all | 0.854 | 0.865 |
| scGenePT_NCBI+UniProt | 0.850 | 0.857 |
| scGenePT_GO-C / GO-F / GO-P | 0.864 / 0.872 / 0.852 | 0.875 / 0.879 / 0.865 |
| Additive-Single | **0.967** | **0.966** |
| Additive-Regression | **0.970** | **0.970** |

順位（点推定）: 加法モデル 2 種が scGenePT の全 5 変種と scGPT（公開 0.631 / 0.597、再学習 seed 42 0.858 / 0.861）を上回り、首位になる。

図: `results/15_scGenePT/figures/table5_with_additive.png`（公開 checkpoint の値で作成。再学習後に更新する）。

### 6.4 不確かさ（判定前に設定済み）
split は 1 つ。原著手法の条件ごとの値を seed 平均し、適用可能条件単位の対応のある bootstrap（10,000 回）で Δ = M(A) − M(D) の 95% CI。感度解析として遺伝子クラスター bootstrap。seed 間変動は別記。適用可能条件は 14–18 件と少ない。

## 7. 暫定 Claim Audit
主要比較（事前指定）: C1/C3 × Pearson ΔTop20 × seen 2/2（train 範囲 14 条件）。A = scGenePT_GO-all と scGenePT_NCBI+UniProt、D = Additive-Single / Additive-Regression（別々に判定）。
**現時点の A は公開 seed-42 checkpoint の値（1 seed）**で、5 seed 再学習の結果で置き換える予定。
B* = scGPT。値は 2 通りある。
- 公開 checkpoint: 14 条件で 0.631、18 条件で 0.597。学習初期の重みの疑いがある（§5.1）。
- RBA 再学習 seed 42: 14 条件で 0.858、18 条件で 0.861。

どちらを使っても M(D)（0.966–0.970）> M(B*) になる。今回の判定は「逆転」なので、B* の選び方で判定は変わらない。

| A | D | 範囲 | n | M(A) | M(D) | M(B*) 公開 / 再学習 | Δ = M(A)−M(D) | 95% CI（条件 bootstrap） | 遺伝子クラスター CI | 判定 |
|---|---|---|---|---|---|---|---|---|---|---|
| GO-all | Single | train | 14 | 0.854 | 0.967 | 0.631 / 0.858 | −0.113 | [−0.163, −0.071] | [−0.208, −0.049] | **逆転** |
| GO-all | Regression | train | 14 | 0.854 | 0.970 | 0.631 / 0.858 | −0.116 | [−0.166, −0.073] | [−0.210, −0.046] | **逆転** |
| NCBI+UniProt | Single | train | 14 | 0.850 | 0.967 | 0.631 / 0.858 | −0.117 | [−0.172, −0.073] | [−0.225, −0.051] | **逆転** |
| NCBI+UniProt | Regression | train | 14 | 0.850 | 0.970 | 0.631 / 0.858 | −0.120 | [−0.180, −0.071] | [−0.238, −0.043] | **逆転** |
| GO-all | Single / Regression | train+val | 18 | 0.865 | 0.966 / 0.970 | 0.597 / 0.861 | −0.100 / −0.105 | いずれも 0 を含まない | 同左 | 逆転（感度解析） |
| NCBI+UniProt | Single / Regression | train+val | 18 | 0.857 | 0.966 / 0.970 | 0.597 / 0.861 | −0.109 / −0.113 | いずれも 0 を含まない | 同左 | 逆転（感度解析） |

順位（点推定, train 14 条件, Pearson ΔTop20）:
- 原著手法のみ（公開重み）: GO-F 0.872 > GO-C 0.864 > GO-all 0.854 > GO-P 0.852 > NCBI+UniProt 0.850 > scGPT 0.631。
- 加法モデルを追加: Additive-Regression 0.970 > Additive-Single 0.967 > 上記の原著手法。

副次的比較（Table 3 の指標を seen 2/2 の適用可能 14 条件で集計し直したもの。train 範囲。多重性は未調整）:
- Pearson Δall: Single・Regression とも逆転。
- MSE_Top20: Single・Regression とも逆転。
- MSE_all: Single は「明確な差なし」（CI の上限 +0.0001 / 0.0000）、Regression は逆転。
- train+val 範囲では 4 指標すべてで逆転。

| 主張 | 尺度 × サブグループ | Additive-Single | Additive-Regression |
|---|---|---|---|
| C1/C3 scGenePT > scGPT（seen 2/2, 主要比較） | Pearson ΔTop20 | **逆転**（暫定、A は 1 seed） | **逆転**（暫定、A は 1 seed） |
| 同（副次） | Table 3 の 3 指標（14 条件） | 評価尺度によって異なる（MSE_all のみ明確な差なし） | 逆転（全指標） |
| C1 | single / seen 0/2 / seen 1/2 | 判定不能（加法比較不能、0 件） | 判定不能（加法比較不能、0 件） |
| C2 seen 0/2 で最大の改善 | seen 0/2 | 判定不能（加法比較不能） | 判定不能（加法比較不能） |
| C1 Table 3 全体 | 116 条件 | 全体値では比較不能（適用は 14/116） | 同左 |
| C4 GEARS に匹敵 | 全 | GEARS は未実行。報告値参照のみ | 同左 |

- 注記: 判定は A の seed 間変動を含まない（1 seed）。条件数は 14–18 と少ない。seen 2/2 のうち 4 条件（ETS2・UBASH3A を含む）は train に構成遺伝子が無い。加法モデルが原著手法を上回ったのは seen 2/2 だけで、他のサブグループの主張は検証していない。単一指標の結果をもって原著の全主張を否定するものではない。
- 図: `results/15_scGenePT/figures/table5_with_additive.png`（Notebook の SOURCES の先頭 = RBA 再学習の値で描画。現在は scGPT のみ）

## 8. 問題と対応、未確認事項、ユーザー判断事項
- 問題と対応: conda の nvidia チャンネル指定で解決不能 → conda-forge の CUDA 12.1 パッケージに変更。flash-attn ビルドで `pkg_resources` 欠如・`g++` 未検出・CUDA ヘッダ未検出 → setuptools 69.5.1、conda gcc の symlink（`/data/rba/cache/15_scGenePT/bin`）、`CPATH` 指定で解決。同梱 pickle は numpy スカラーを含むため、`numpy.core.multiarray.scalar` と `numpy.dtype` のみ許可する制限 unpickler で読み込んだ。
- 未確認: 公開 scGPT 重みが報告値と合わない原因（学習初期の重みの可能性）。論文値を生んだ評価経路（最終 epoch か best_model か）、Table 3 全体値の集計方法、表中 ± の定義、GEARS/random/non-ctrl-mean の実装、Table 2 の「69」、正規化方法、flash-attn の sm_89 上の数値動作、control 対応付けの RNG 状態。
- 判断済み: 再学習 15 本は了承・投入済み。残り 4 変種は未実施（統括判断）。
- ユーザー（統括）判断が必要: (3) GEARS / random / non-ctrl-mean を独自再実装するか（現状は報告値参照のみ）。

## 9. 次の作業
1. `published_eval_scgpt` と再学習の完了後、`/data/conda/envs/rba-jupyter/bin/python scripts/papers/15_scGenePT/build_notebook.py` → nbconvert で Notebook を再実行（kernel `rba-scgenept`）し、§5・§6・§7 を更新。
2. 再学習 15 本は投入済み（tmux `15_queue`、ログ `/data/rba/logs/15_scGenePT/run_queue.log` と `full_<model>_s<seed>.log`）。完了条件: `QUEUE_DONE`。
3. 再学習完了後に主要比較の Claim Audit を確定。
