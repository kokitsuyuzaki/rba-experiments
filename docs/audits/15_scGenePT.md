# 15 scGenePT — Phase 2/3 監査報告（Reproduction + Baseline Audit）

> 担当: 論文別サブエージェント / 作成: 2026-12-10 / 更新: 2026-12-21（再学習 15 本完了、確定）/ Notebook: `notebooks/15_scGenePT.ipynb`（kernel `rba-scgenept`、実行済み）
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
| 5 seed × 3 モデル（scGPT, GO-all, NCBI+UniProt）の再学習 15 本 | **完了**（15/15 が rc=0。2026-12-12〜2026-12-21、実測 延べ 33.3 GPU h。2026-12-10 に統括エージェントが約 33.5 GPU h を了承） |
| 残り 4 変種（NCBI, GO-F, GO-C, GO-P）× 5 seed の再学習 20 本 | **未実施**（統括判断、GPU 時間の優先順位、Phase 4 以降の候補。約 46 GPU h。GO-F/C/P は公開 seed-42 checkpoint の再評価のみ。NCBI は Norman の公開重みも無い） |
| 原著比較手法 GEARS / random perturbation / non-ctrl-mean | **未実行**（コード・設定が非公開。報告値参照のみ） |
| Claim Audit（主要比較） | **確定**（A = RBA 再学習 3 モデル × 5 seed、B* = RBA 再学習 scGPT 5 seed）。GEARS など未実行手法に関わる主張は判定不能のまま |

再現区分（`docs/experiment_plan.md` §6.2）: **公式実装・公式スクリプトによる再学習での再現**（scGPT / scGenePT_GO-all / scGenePT_NCBI+UniProt、原著と同じ 5 seed・同一分割）。公開 seed-42 checkpoint の再評価も別経路として併記する。GO-C / GO-F / GO-P は公開 checkpoint の再評価のみ（1 seed）。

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

再学習 15 本（3 モデル × 5 seed）の見積もりは**約 33.5 GPU 時間**（上限）。2026-12-10 に統括エージェントが了承し、**実測 33.3 GPU h で 15 本すべて完了**（2026-12-12〜2026-12-21、全 rc=0）。残り 4 変種（約 +46 h）は統括判断により未実施（§8.4）。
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
- **公開 scGPT checkpoint は報告値を大きく下回る**（seen 2/2 0.597 対 0.844、Δall 0.298 対 0.534）。この件は §8 に未確認事項として整理した。**「論文で使われた checkpoint とは別物である」とは断定しない。**
- 主張 C1 の順位（Pearson ΔTop20）: 公開重み同士では全サブグループで scGenePT > scGPT。ただし scGPT 側の値の由来が未確認であるため、C1 の再現判定は §5.2 の再学習（5 seed）で行う。

### 5.2 再学習（公式 train.py、3 モデル × 5 seed）
区分: **公式実装・公式スクリプトによる再学習での再現**。原著と同じ split（seed 1）・同じ学習 seed（42/23/89/30/12）・同じハイパーパラメータ。15 本すべて rc=0、実測 延べ 33.3 GPU h（1 本 2.0–2.4 h）。ログ `/data/rba/logs/15_scGenePT/full_*.log`、出力 `/data/rba/runs/15_scGenePT/outputs/norman/<model>/seed_<s>/`。

**評価経路の選択（主解析 = 最終 epoch）**: `train.py` L262 の test 評価は `best_model` ではなく最終 epoch の `model` を用いる。これは文献監査の段階（結果を見る前）に特定した事実であり、報告値が train.py で生成されたのであれば最終 epoch 経路が対応する。本報告は**最終 epoch を主解析**、best_model を副解析として両方を記載する。結果として報告値との平均相対差は最終 epoch 1.7%、best_model 2.5% で、最終 epoch の方が報告値に近い（この一致は選択の根拠ではなく、選択後の確認）。

#### Table 5/17（Pearson ΔTop20、report = 原著の 5 seed 平均 ± 表中の ±、repro = RBA 再学習 5 seed 平均 ± SD）

| モデル | サブグループ | 報告値 | 再現値（最終 epoch） | 相対差 | 再現値（best_model） |
|---|---|---|---|---|---|
| scGPT | single | 0.509 ± 0.03 | 0.505 ± 0.007 | −0.7% | 0.518 ± 0.021 |
| scGPT | seen 0/2 | 0.579 ± 0.08 | 0.592 ± 0.132 | +2.2% | 0.618 ± 0.060 |
| scGPT | seen 1/2 | 0.727 ± 0.04 | 0.722 ± 0.014 | −0.7% | 0.720 ± 0.021 |
| scGPT | seen 2/2 | 0.844 ± 0.03 | 0.837 ± 0.024 | −0.8% | 0.834 ± 0.018 |
| scGenePT_NCBI+UniProt | single | 0.507 ± 0.03 | 0.512 ± 0.031 | +1.0% | 0.525 ± 0.020 |
| scGenePT_NCBI+UniProt | seen 0/2 | 0.660 ± 0.03 | 0.639 ± 0.050 | −3.2% | 0.596 ± 0.090 |
| scGenePT_NCBI+UniProt | seen 1/2 | 0.745 ± 0.03 | 0.765 ± 0.012 | +2.7% | 0.742 ± 0.020 |
| scGenePT_NCBI+UniProt | seen 2/2 | 0.872 ± 0.03 | 0.895 ± 0.009 | +2.6% | 0.876 ± 0.011 |
| scGenePT_GO-all | single | 0.510 ± 0.04 | 0.513 ± 0.018 | +0.5% | 0.510 ± 0.027 |
| scGenePT_GO-all | seen 0/2 | 0.662 ± 0.04 | 0.609 ± 0.063 | −8.1% | 0.582 ± 0.069 |
| scGenePT_GO-all | seen 1/2 | 0.745 ± 0.00 | 0.754 ± 0.018 | +1.2% | 0.732 ± 0.025 |
| scGenePT_GO-all | seen 2/2 | 0.874 ± 0.03 | 0.886 ± 0.024 | +1.4% | 0.870 ± 0.032 |

- 最終 epoch: 12 セル中 11 セルが相対差 5% 以内、12 セルすべてが 10% 以内。**報告値が再現値の mean ± 2SD に入るのは 11/12**。入らないのは GO-all の seen 1/2 のみで、報告値側の ± が 0.00 と表示されている（丸めの可能性。差は 0.009 で相対 1.2%）。
- best_model: 12 セル中 9 セルが報告値の mean ± 2SD に入る（NCBI+UniProt と GO-all の seen 0/2、GO-all の seen 1/2 が外れる）。
- seen 0/2 は条件数 9 と少なく、seed 間 SD が 0.05–0.13 と大きい。報告値との差（GO-all −8.1%）はこの変動の範囲内である。

#### Table 3/16（test 全体 116 条件）

| モデル | 指標 | 報告値 | 再現値（最終 epoch） | 相対差 | 再現値（best_model） |
|---|---|---|---|---|---|
| scGPT | Pearson ΔTop20 | 0.665 ± 0.01 | 0.661 ± 0.010 | −0.6% | 0.665 ± 0.006 |
| scGPT | Pearson Δall | 0.534 ± 0.02 | 0.535 ± 0.017 | +0.2% | 0.532 ± 0.018 |
| scGPT | MSE_Top20 | 0.223 ± 0.01 | 0.228 ± 0.012 | +2.2% | 0.233 ± 0.012 |
| scGPT | MSE_all | 0.00421 | 0.00410 ± 0.0001 | −2.6% | 0.00416 ± 0.0001 |
| scGenePT_NCBI+UniProt | Pearson ΔTop20 | 0.696 ± 0.01 | 0.695 ± 0.013 | −0.2% | 0.682 ± 0.010 |
| scGenePT_NCBI+UniProt | Pearson Δall | 0.557 ± 0.02 | 0.558 ± 0.010 | +0.2% | 0.541 ± 0.022 |
| scGenePT_NCBI+UniProt | MSE_Top20 | 0.205 ± 0.02 | 0.198 ± 0.009 | −3.3% | 0.202 ± 0.011 |
| scGenePT_NCBI+UniProt | MSE_all | 0.00403 | 0.00389 ± 0.0001 | −3.5% | 0.00402 ± 0.0001 |
| scGenePT_GO-all | Pearson ΔTop20 | 0.698 ± 0.02 | 0.686 ± 0.012 | −1.7% | 0.671 ± 0.021 |
| scGenePT_GO-all | Pearson Δall | 0.554 ± 0.02 | 0.553 ± 0.010 | −0.1% | 0.539 ± 0.022 |
| scGenePT_GO-all | MSE_Top20 | 0.209 ± 0.02 | 0.209 ± 0.017 | +0.0% | 0.210 ± 0.019 |
| scGenePT_GO-all | MSE_all | 0.00400 | 0.00393 ± 0.0001 | −1.9% | 0.00396 ± 0.0002 |

- 最終 epoch・best_model とも 12 セルすべてが相対差 5% 以内。報告値に ± があるセル（9/12）はすべて mean ± 2SD に入る。
- **原著の主張 C1 の方向（scGenePT > scGPT）は再現された**（最終 epoch 5 seed 平均、Pearson ΔTop20）: single 0.505 → 0.512/0.513、seen 0/2 0.592 → 0.639/0.609、seen 1/2 0.722 → 0.765/0.754、seen 2/2 0.837 → 0.895/0.886。ただし single と seen 0/2 では seed 間 SD が差より大きく、この 5 seed だけでは差があるとは言えない（原著も seed 間 SD を併記している）。本監査は C1 の有意性を検定していない。
- 再現表の全セルは `results/15_scGenePT/repro.tsv`、モデル × 経路別の集計は `results/15_scGenePT/summary_by_source.tsv`。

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

### 6.3 報告値参照比較と同一条件集合での再集計
原著 Table 17 の seen 2/2（18 条件, 5 seed 平均）: scGenePT_GO-all 0.874、NCBI+UniProt 0.872、GEARS 0.869、scGPT 0.844、non-ctrl-mean 0.640、random 0.619。加法モデル（14 または 18 条件）は 0.966–0.970。**ただし条件集合が異なるため、この対比を順位逆転の根拠にはしない。**

同一条件集合での再集計（原著手法も加法モデルと同じ条件のみで集計し直した。Pearson ΔTop20、RBA 再学習 5 seed 平均 ± SD、最終 epoch 経路）:

| | train 範囲 14 条件 | train+val 範囲 18 条件 |
|---|---|---|
| scGPT（B*） | 0.826 ± 0.024 | 0.837 ± 0.024 |
| scGenePT_NCBI+UniProt | 0.891 ± 0.010 | 0.895 ± 0.009 |
| scGenePT_GO-all | 0.879 ± 0.028 | 0.886 ± 0.024 |
| Additive-Single | **0.967** | **0.966** |
| Additive-Regression | **0.970** | **0.970** |

- 参考（公開 seed-42 checkpoint、1 seed、同一条件集合）: GO-F 0.872 / GO-C 0.864 / GO-all 0.854 / GO-P 0.852 / NCBI+UniProt 0.850 / scGPT 0.631（14 条件）。
- **seed 間変動を考慮しても順位は変わらない**: 14 条件での各 seed の値は GO-all 0.846–0.910、NCBI+UniProt 0.878–0.904、scGPT 0.789–0.858 であり、**最良の 1 seed でも加法モデル（0.967 / 0.970）を下回る**。seed 別の集計は `results/15_scGenePT/seed_variation_applicable_subset.tsv`。
- train+val 範囲の 18 条件は原著の seen 2/2 と同じ条件集合だが、加法モデルは val の単独摂動を使うため学習情報量が原著手法と異なる（原著手法は val を best model 選択にのみ使用）。主解析は train 範囲の 14 条件、train+val は感度解析とする。

図: `results/15_scGenePT/figures/table5_with_additive.png`（左: 原著 Table 5 のレイアウト、右: 同一適用条件集合での再集計。エラーバーは学習 seed の SD であり、test 条件のサンプリング由来ではない）。

### 6.4 不確かさ（判定前に設定済み）
split は 1 つ。原著手法の条件ごとの値を 5 seed で平均し、適用可能条件単位の対応のある bootstrap（10,000 回）で Δ = M(A) − M(D) の 95% CI。感度解析として遺伝子クラスター bootstrap。seed 間変動は別記。適用可能条件は 14–18 件と少ない。

## 7. Claim Audit（主要比較は確定、未実行手法に関わる主張は判定不能）
主要比較（事前指定）: C1/C3 × Pearson ΔTop20 × seen 2/2 × train 範囲 14 条件。A = scGenePT_GO-all と scGenePT_NCBI+UniProt（**RBA 再学習 5 seed 平均、最終 epoch 経路**）、D = Additive-Single / Additive-Regression（別々に判定）、B* = scGPT（同じく RBA 再学習 5 seed 平均）。

| A | D | 範囲 | n | M(A) | M(D) | M(B*) | Δ = M(A)−M(D) | 95% CI（条件 bootstrap, 10,000） | 遺伝子クラスター CI | 判定 |
|---|---|---|---|---|---|---|---|---|---|---|
| GO-all | Additive-Single | train | 14 | 0.879 | 0.967 | 0.826 | −0.088 | [−0.120, −0.058] | [−0.144, −0.039] | **逆転** |
| GO-all | Additive-Regression | train | 14 | 0.879 | 0.970 | 0.826 | −0.091 | [−0.123, −0.061] | [−0.147, −0.041] | **逆転** |
| NCBI+UniProt | Additive-Single | train | 14 | 0.891 | 0.967 | 0.826 | −0.076 | [−0.104, −0.048] | [−0.126, −0.030] | **逆転** |
| NCBI+UniProt | Additive-Regression | train | 14 | 0.891 | 0.970 | 0.826 | −0.079 | [−0.111, −0.048] | [−0.137, −0.028] | **逆転** |
| GO-all | Single / Regression | train+val | 18 | 0.886 | 0.966 / 0.970 | 0.837 | −0.080 / −0.084 | [−0.107, −0.053] / [−0.110, −0.059] | [−0.131, −0.034] / [−0.134, −0.042] | 逆転（感度解析） |
| NCBI+UniProt | Single / Regression | train+val | 18 | 0.895 | 0.966 / 0.970 | 0.837 | −0.071 / −0.075 | [−0.096, −0.045] / [−0.101, −0.049] | [−0.115, −0.025] / [−0.123, −0.030] | 逆転（感度解析） |

いずれも M(D) > M(A) かつ CI が 0 を含まず、さらに M(D) > M(B*) であるため、`docs/experiment_plan.md` §8.3 の「逆転」に該当する。B* を公開 scGPT checkpoint（14 条件 0.631）に置き換えても M(D) > M(B*) は変わらず、判定は変わらない。

順位（点推定, train 14 条件, Pearson ΔTop20）:
- 原著手法のみ（RBA 再学習 5 seed 平均）: NCBI+UniProt 0.891 > GO-all 0.879 > scGPT 0.826。
- 加法モデルを追加: **Additive-Regression 0.970 > Additive-Single 0.967 > NCBI+UniProt 0.891 > GO-all 0.879 > scGPT 0.826**。

副次的比較（Table 3 の指標を同じ 14 条件で集計し直したもの。train 範囲、多重性は未調整。MSE は符号を反転して「大きいほど良い」に揃えて判定）:

| 指標 | Additive-Single | Additive-Regression |
|---|---|---|
| Pearson Δall | 逆転（Δ −0.176 / −0.161、CI は 0 を含まない） | 逆転（Δ −0.170 / −0.155） |
| MSE_Top20 | 逆転（Δ −0.062 / −0.051） | 逆転（Δ −0.091 / −0.081） |
| MSE_all | **明確な差なし**（GO-all: Δ −0.00064, CI [−0.00126, +0.00003]；NCBI+UniProt: Δ −0.00060, CI [−0.00118, +0.00001]） | 逆転（Δ −0.00118 / −0.00114） |

train+val 範囲（18 条件）では 4 指標すべてで Single・Regression とも逆転。

| 主張 | 尺度 × サブグループ | Additive-Single | Additive-Regression |
|---|---|---|---|
| C1/C3 scGenePT > scGPT（seen 2/2, 主要比較） | Pearson ΔTop20 | **逆転** | **逆転** |
| 同（副次） | Table 3 の 3 指標（14 条件） | 評価尺度によって異なる（MSE_all のみ明確な差なし、他 2 指標は逆転） | 逆転（3 指標とも） |
| C1 | single / seen 0/2 / seen 1/2 | 判定不能（加法モデル適用 0 件） | 判定不能（加法モデル適用 0 件） |
| C2 seen 0/2 で最大の改善 | seen 0/2 | 判定不能（加法モデル適用 0 件） | 判定不能（加法モデル適用 0 件） |
| C1 Table 3 全体 | 116 条件 | 全体値では比較不能（適用は 14/116 = 12%） | 同左 |
| C4 GEARS に匹敵 | 全 | 判定不能（GEARS 未実行、報告値参照のみ） | 同左 |

注記:
- 「逆転」は**原著の評価条件のうち加法モデルが適用できる seen 2/2 の 14（または 18）条件**に限った判定である。原著の主張の大部分（single 37 条件、seen 0/2 9 条件、seen 1/2 52 条件、全体 116 条件）は加法モデルで検証できず、判定していない。test 条件の 88% は比較の対象外である。
- seen 2/2 の 18 条件のうち 4 条件（ETS2・UBASH3A を含む）は、GEARS の「seen 2/2」定義にもかかわらず構成遺伝子の単独摂動が train に無い（§4）。主解析（train 範囲）ではこの 4 条件を適用不能として除外している。
- 条件数が 14–18 と少ないため、CI は条件のサンプリング由来の不確かさを表す。学習 seed 由来の変動は §6.3 に別記した（最良 seed でも結論は変わらない）。
- 同等性マージンは `docs/experiment_plan.md` v0.3 で未設定のため、「明確な差なし」を「同等」とは解釈しない。
- 本監査は「原著手法が劣る」ことを一般に示すものではない。scGenePT の LLM 埋め込みが scGPT を上回るという原著の方向（C1）自体は §5.2 で再現されている。

## 8. 問題と対応、未確認事項、ユーザー判断事項

### 8.1 公開 scGPT checkpoint が報告値と合わない件（未確認）
確認済みの事実のみを列挙する。

1. S3 `czi-scgenept-public` の Norman 用 scGPT checkpoint（`best_model_scgpt_...`, seed 42）を公式 `evaluate-perturbation.py` 相当の経路（batch 64）で評価すると、seen 2/2 の Pearson ΔTop20 は **0.597**、test 全体では ΔTop20 0.537 / Δall 0.298 / MSE_Top20 0.306 / MSE_all 0.0059（`results/15_scGenePT/summary_by_source.tsv`、source = `published ckpt seed42`）。原著 Table 17 / 16 の報告値は seen 2/2 **0.844**、全体 0.665 / 0.534 / 0.223 / 0.00421。
2. 同じ S3 の scGenePT 5 変種の checkpoint では、このような乖離は生じていない（§5.1。最大の差は GO-F の seen 0/2 で −10%）。つまり評価経路そのものの誤りでは説明しにくい。
3. この値は、RBA が公式 train.py で **1 epoch だけ**学習した scGPT の test 値（全体 ΔTop20 0.550 / Δall 0.301 / MSE_Top20 0.309 / MSE_all 0.0059。`timing_ep1`）とほぼ一致する。
4. 一方、RBA が公式 train.py で **20 epoch** 学習した scGPT（5 seed）は seen 2/2 0.837 ± 0.024、全体 0.661 ± 0.010 で、報告値と相対差 1% 以内である（§5.2）。

これらは「公開されている scGPT の重みが、学習初期の状態に相当する挙動を示す」ことを示すが、**論文の数値を生んだ checkpoint と別物であると断定する根拠にはならない**（アップロード経路、ファイル名と中身の対応、評価時の設定差など、確認できていない可能性が残る）。czi-ai/scGenePT のコードおよび S3 の内容からはこれ以上の特定ができない。

**この件は本報告の判定を変えない**: (a) 原著再現（§5.2）は公開 checkpoint ではなく公式 train.py による再学習で行っており、scGPT も scGenePT も報告値を再現している。(b) Claim Audit（§7）の B* は再学習 scGPT（0.826）でも公開 checkpoint（0.631）でも M(D) = 0.967–0.970 を下回るため、判定「逆転」は変わらない。

### 8.2 その他の問題と対応
- conda の nvidia チャンネル指定で依存解決不能 → conda-forge の CUDA 12.1 パッケージに変更。
- flash-attn 1.0.4 のビルドで `pkg_resources` 欠如・`g++` 未検出・CUDA ヘッダ未検出 → setuptools 69.5.1、conda gcc の symlink（`/data/rba/cache/15_scGenePT/bin`）、`CPATH` 指定で解決。sm_89 上で動作を確認。
- 同梱 pickle は numpy スカラーを含むため、`numpy.core.multiarray.scalar` と `numpy.dtype` のみ許可する制限 unpickler で読み込んだ。
- 公開 checkpoint の評価で scGPT が CUDA OOM → `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` で公式 batch 64 のまま成功（batch 縮小の逸脱なし）。最初の取り消しをキュー記録に `END rc=killed_by_15` として残したが、統括の指示により以後は CANCEL として記録する。

### 8.3 未確認事項
- 公開 scGPT 重みが報告値と合わない原因（§8.1）。
- 論文値を生んだ評価経路（最終 epoch か best_model か）。本報告は train.py L262 に基づき最終 epoch を主解析としたが、原著の明記はない。
- Table 3/16 の全体値の集計方法（条件の単純平均と仮定）、表中の「±」の定義（SD か SEM か）。
- GEARS / random perturbation / non-ctrl-mean の実装・設定（非公開。報告値参照のみ）。
- Table 2 の test two-gene「69」（79 の誤記の可能性）。
- 前処理の正規化方法（log1p(CP10k) か）、flash-attn の sm_89 上の数値再現性、`cell_graphs.pkl` の control 対応付けの RNG 状態。

### 8.4 統括判断により未実施
- **残り 4 変種（scGenePT_NCBI, GO-F, GO-C, GO-P）× 5 seed = 20 本の再学習（約 46 GPU h）**: 未実施。理由は GPU 時間の優先順位（2026-12-10 統括判断）。Phase 4 以降の候補。GO-F / GO-C / GO-P は公開 seed-42 checkpoint の再評価のみ（1 seed、§5.1）、NCBI は Norman の公開重みも無いため再現値が無い。これにより、原著 Table 5/17 の 7 変種のうち 5 seed 再現があるのは 3 行（scGPT, GO-all, NCBI+UniProt）であり、主張 C2（GO-C/F/P の比較）は本監査では検証していない。
- GEARS / random / non-ctrl-mean の独自再実装: 未実施（コード非公開）。実施するかは統括判断待ち。

## 9. 次の作業（提案）
1. 統括による commit・`scripts/update_progress.py` の実行。
2. Phase 4（横断集約）で、本論文の主要比較が「加法モデル適用可能な test 条件が 12%（14/116）」という強い制約の下での判定であることを明示する。
3. 任意: 残り 4 変種の再学習（約 46 GPU h）、GEARS の再実装。いずれも統括判断。
