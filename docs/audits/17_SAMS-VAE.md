# 17 SAMS-VAE — Phase 2/3 監査報告（再現 + Baseline Audit + 暫定 Claim Audit）

> 担当: Claude Code サブエージェント / 作成: 2026-12-10、更新: 2026-12-20（再学習完了、主解析確定） / 計画: `docs/experiment_plan.md` v0.3 / 文献監査: `docs/literature/candidates/C07_SAMS-VAE.md`
> Notebook: `notebooks/17_SAMS-VAE.ipynb`（実行済み）/ 結果: `results/17_SAMS-VAE/` / 補助コード: `scripts/papers/17_SAMS-VAE/`
> 対象: Bereket & Karaletsos (NeurIPS 2023) **Fig. 4 左（norman-ood）**

## 1. 概要と状態

Phase 2（再現）と Phase 3（Baseline Audit・暫定 Claim Audit）は**すべて実行済み**。実行中の処理は無い。

| 項目 | 状態 |
|---|---|
| 環境 | **実行済み**。公式 explicit lock から `rba-sams-vae` を作成 |
| データ | **実行済み**。figshare 34027562 と著者 S3 の `norman.h5ad` がバイト単位で同一 |
| 分割 | **実行済み**。公式分割関数で 5 split × 5 f を再生成。著者の分割と一致することを §5.2 で確認 |
| 報告値 | **取得済み**。著者の per-run 指標 CSV に `figures.ipynb` と同じ集計を適用し、Notebook 保存出力と一致 |
| 著者公開 checkpoint（f=0.75, 25 個）の再評価 | **完了**（2026-12-10 17:20–17:51, rc=0）。§5.2 |
| 原著モデルの再学習（100 run） | **完了**（2026-12-10 17:22 投入 → 2026-12-20 08:00 rc=0、2 プロセス並列で壁時計 16.1 h、延べ 32.1 GPU h）。§5.3 |
| 再現区分（§6.2） | **公式実装による再現**。数値は全 20 セルで報告値 ±2SD 以内。IWELBO の順位・結論は完全に再現。ATE-Pearson は上位 3 手法の点推定順位が入れ替わる（原著自身が「1 SD 以内」と記述している部分）。§5.4 |
| 加法モデル 2 種（Baseline Audit） | **実行済み**（CPU、公式分割関数・公式評価関数で評価）。適用率 100%。§6 |
| 暫定 Claim Audit | **確定（再現値による主解析）**。§7 |

実行した GPU ジョブ（すべてキュー経由、ログは `/data/rba/logs/17_SAMS-VAE/`）:

| ラベル | 投入方法 | 内容 | 結果 |
|---|---|---|---|
| `smoke` | `gpu_run.sh` | 著者 checkpoint 1 個の公式評価 + 1,000 step 学習と評価（時間・VRAM 実測） | 完了 rc=0。`smoke_timing.json` |
| `authors_eval` | `gpu_run.sh` | 著者 checkpoint 25 個の公式評価 | 完了 rc=0。25 個の `*_test_metrics.csv` |
| `train_planC` | `gpu_run_heavy.sh`（案 C、統括エージェント承認 2026-12-10） | 100 run（SAMS-VAE 25 → CPA-VAE → CVAE → SVAE+ の順に 2 worker へ交互配分）の学習 30,000 step + 公式評価 | 完了 rc=0（worker0/worker1 とも rc=0）。`run_log.jsonl` 100 行、100 個の `test_metrics.csv` |

- 実測（`results/17_SAMS-VAE/timing.tsv`, n=100）: 学習 1,065 s/run（883–1,214）、評価 89 s/run、peak VRAM 6.5 GB/プロセス、best checkpoint 55 MB/run。延べ 32.1 GPU h を 2 プロセス並列で壁時計 16.1 h。
- **並列化は壁時計時間だけを変え、学習手順（config・seed・step 数・評価設定・コード）は逐次実行と同一**である（§5.3）。
- CPU での事前動作確認（各モデル 130 step、ATE 50 粒子）で 4 モデルとも学習 → best checkpoint → 公式評価が通ることを確認していた。**小規模テストの成功は再現成功として扱っていない。**

## 2. 環境
- 原著: `env/conda-linux-64.lock`（Python 3.9.16, PyTorch 2.0.1 + CUDA 11.7 / cuDNN 8.5, pytorch-lightning 2.0.2, pyro-ppl 1.8.4, anndata 0.9.1, numpy 1.24.3, pandas 2.0.1, scikit-learn 1.2.2）。
- RBA: **同じ explicit lock** から作成（`scripts/papers/17_SAMS-VAE/create_env.sh`、全体 conda ロック下）。追加は ipykernel のみ。`envs/17_SAMS-VAE.lock.yml` に export。
  - バージョンをピン留めした yml（`envs/17_SAMS-VAE.yml`）は、現在の nvidia チャネルの cuda 11.7 サブパッケージとの依存で mamba が解けなかったため使わなかった（記録として残置）。
  - lock 内の numba 0.53.1 は numpy 1.24.3 と非互換で、scanpy が import できない。`sams_vae` / `train.py` / `eval.py` は scanpy を使わない（`grep` で確認）ので影響はない。原著環境でも同じ状態だったと考えられる（未確認）。
- GPU: NVIDIA L40S（cc 8.9）。原著 GPU は未記載。PyTorch 2.0.1+cu117 で学習・評価が動作することを smoke ジョブで確認した。
- 実行方法の差: 原著は wandb sweep + redun。RBA は同じハイパーパラメータの単独 config（`make_configs.py` が公式 sweep yaml から生成）を `train.train()` → `eval.evaluate_local_experiment()` で逐次実行（`run_batch.py`）。学習・評価のコードは無修正。評価設定は著者の sweep 評価と同じ（perturbseq、ATE 2,500 粒子、batch 128、IWELBO 100 粒子）。ATE 行列の保存のため `eval.align_adatas` を素通しのラッパーで包んだ（値は変えない）。

## 3. データ
| 項目 | 値 |
|---|---|
| 取得元 | figshare 34027562（sc-pert "Norman processed"）。著者 S3 `insitro-research-2023-sams-vae/data/norman.h5ad` も**匿名 HTTPS（AWS 認証情報なし）**で取得できた |
| ハッシュ | 両者とも md5 `e05c04a7eb410ea542f55ce4a5fa1ab3`, sha256 `b679c157…cd434`, 1,703,064,678 bytes（**バイト単位で同一**） |
| 保存先 | `/data/rba/raw/scpert_figshare/Norman_2019.h5ad`（S3 版は重複のため削除し symlink に置換）。`/data/rba/processed/17_SAMS-VAE/datasets/norman.h5ad` → symlink |
| 照合 | 111,255 細胞 × 19,018 遺伝子、HVG 5,000（`var.highly_variable`）、`layers['counts']`、guide one-hot 105 列（NegCtrl 列なし）。本文の 111,255 細胞・105 guide・5,000 遺伝子と一致 |

- 指示どおり figshare 版を主入力としたが、S3 版と同一であるため「リポジトリの前処理の再現」は不要で、**原著と同一の入力**になっている。
- 組合せ数: 2-guide の `guide_identity` は 132、遺伝子集合としては 131。差は `TGFBR2_IGDCC3__TGFBR2_IGDCC3_1/_2`（同じ遺伝子対の別 guide）。本文の 131 とコード docstring の 132 の不一致はこれで説明できる。
- 対照: one-hot 和が 0 の 11,835 細胞（NegCtrl guide のみ）を "non-targeting" とする。単独 57,735 細胞、組合せ 41,685 細胞。
- 評価空間の詳細: HVG に絞った**後**にカウントを CP10k 正規化するため、正規化の分母は 5,000 HVG のカウント和（全遺伝子のライブラリサイズではない）。加法モデルも同じ空間で推定した。
- 取得記録: `results/17_SAMS-VAE/provenance.tsv`、`checkpoints_md5.tsv`。

## 4. 分割
- 公式 `NormanOODCombinationDataModule._get_split_labels`（`data_module.py` L268–336）を split_seed 0–4、f ∈ {0, 0.25, 0.5, 0.75, 1}、`frac_combinations_test=0.25` で再生成（`additive_eval.py`、表は `/data/rba/runs/17_SAMS-VAE/additive/split_summary.tsv` と Notebook §7）。
- 各 split の test = 33 組合せラベル（test 細胞 1,902–2,390）。train 組合せラベル数 = 0 / 33 / 66 / 99 / 132（f 順）。
- f ≤ 0.75 で test ラベルと train/val ラベルの重複は 0（assert 済み）。f = 1.0 では 33/33 が重複（原著の設計どおり。未学習組合せの評価ではない）。
- split 4 の f = 0.5 / 0.75 では、test の `TGFBR2_IGDCC3_1` と同じ遺伝子対の `_2` が train にある。SAMS-VAE 等には同一の入力 D として見えている。原著の分割の性質として記録し、変更しない。
- **全 131 組合せの構成遺伝子の単独細胞が、全 split の train に存在する**（単独・対照は seed のみで 80/20 分割）。GEARS 系のような seen0/1/2 のサブグループは無い。
- 5 split の test に現れる組合せは延べ 165、ユニーク 100、2 split 以上に現れるもの 54、最大重複 4。
- validation の使われ方: best checkpoint の選択（`val/loss` 最小、`train.py` L211–219）と、著者による n_layers の選択（f = 1.0 の val IWELBO で比較し、最も単純な 1 層を採用、`figures.ipynb` cell 4–5）。val に test 組合せは入らない。

## 5. 原著再現

### 5.1 報告値
論文本文に数値は無い。著者 S3 の全 run 指標 CSV（`norman_ood_results.csv`, 1,125 run）に `figures.ipynb` cell 7–12 と同じフィルタ（n_layers = 1、mean_field_encoder ≠ True、encode_unique = False（SVAE+ のみ True））と集計を適用した（`reported_values.py` → `results/17_SAMS-VAE/reported_fig4_left.tsv`, split ごとの値 `reported_per_split.tsv`）。Notebook の保存出力（文献監査 §4 の表）と全セルで一致した。

| ATE-Pearson (test) | f=0 | 0.25 | 0.5 | 0.75 | 1.0（in-dist.） |
|---|---|---|---|---|---|
| SAMS-VAE | 0.682±0.011 | 0.720±0.030 | 0.736±0.021 | 0.733±0.016 | 0.775±0.012 |
| CPA-VAE | 0.643±0.049 | 0.703±0.047 | 0.719±0.044 | 0.723±0.047 | 0.779±0.031 |
| Conditional VAE | 0.689±0.021 | 0.707±0.024 | 0.717±0.018 | 0.722±0.015 | 0.769±0.009 |
| SVAE+ | −0.034±0.077 | −0.025±0.061 | −0.076±0.070 | 0.006±0.031 | 0.764±0.014 |

（Relative IWELBO の報告値は文献監査 §4 と `reported_fig4_left.tsv`。）

### 5.2 著者公開 checkpoint の再評価（区分: 原著の公開済み重みによる再評価）
f = 0.75 の 25 checkpoint（5 モデル × 5 split）を本環境・本データ・公式評価コード（`eval.evaluate_local_checkpoint`, perturbseq, 2,500 粒子, batch 128）で再評価した（`eval_authors.py`、Notebook §8.2）。

| 指標 | 報告値との差 |
|---|---|
| test IWELBO | **最大 0.12**（絶対値 ≈ 1,800 に対し相対 7e-5）。25 個すべて |
| ATE-Pearson | SAMS-VAE / CPA-VAE / SAMS-VAE mean-field で最大 0.021、Conditional VAE は差 0.0000、SVAE+ は最大 0.098 |

- **IWELBO は test 細胞集合に強く依存する**ため、この一致は「公式分割関数で再生成した分割が著者の分割と細胞単位で一致している」こと、およびデータ・前処理・評価パイプラインが原著と同一であることの直接的な証拠である（RBA の再現の前提が満たされた）。
- ATE-Pearson のずれは 2,500 粒子のモンテカルロ推定の揺らぎである。Conditional VAE が厳密に 0.0000 なのは、同モデルが確率的な摂動変数（E, mask）を持たず、固定 seed の下で推定が決定的になるため。SVAE+ は未学習組合せに対する真の値が 0 付近なので、相対的な揺らぎが大きく見える。
- **同一の重みでも ATE-Pearson は ±0.02 程度揺らぐ**。再学習の差（§5.3）を解釈する際の基準になる。

### 5.3 再学習 100 run（区分: 公式実装による再現）
Fig. 4 左に必要な 100 run（4 モデル × 5 f × 5 split、各 30,000 step、seed 0）を、公式 sweep yaml から生成した単独 config（`make_configs.py`）で `train.train()` → `eval.evaluate_local_experiment()` により実行した（`run_batch.py`、原著コードは無修正）。

**採用した実行方法（案 C、統括エージェント承認 2026-12-10）**: 100 run を SAMS-VAE（25）→ CPA-VAE → CVAE → SVAE+ の順に並べ、2 つの worker プロセスに交互に配分して 1 つの GPU ジョブ内で並列実行した（`run_parallel.sh`、各プロセス 4 CPU スレッド、2 本目は読込のピークをずらすため 90 s 遅らせて開始、RAM 合計 ≈ 40 GB）。**並列化は壁時計時間だけを変え、学習手順（config・seed・step 数・評価設定・コード）は逐次実行と同一**である。GPU を 2 プロセスで共有するため、GPU 演算の非決定性による数値の揺らぎは生じうる（逸脱ではないが記録する）。SAMS-VAE を先頭にしたのは、途中で失敗しても主判定に使う再現値を先に確保するためである。

**報告値 → 再現値（ATE-Pearson, test, 5 split の mean）**

| 手法 | f=0 | 0.25 | 0.5 | 0.75 | 1.0 |
|---|---|---|---|---|---|
| SAMS-VAE | 0.682 → **0.670** | 0.720 → **0.698** | 0.736 → **0.714** | 0.733 → **0.714** | 0.775 → **0.751** |
| CPA-VAE | 0.643 → **0.628** | 0.703 → **0.670** | 0.719 → **0.700** | 0.723 → **0.712** | 0.779 → **0.772** |
| Conditional VAE | 0.689 → **0.689** | 0.707 → **0.702** | 0.717 → **0.715** | 0.722 → **0.720** | 0.769 → **0.768** |
| SVAE+ | −0.034 → **0.032** | −0.025 → **0.069** | −0.076 → **0.036** | 0.006 → **0.025** | 0.764 → **0.775** |

**報告値 → 再現値（Relative test IWELBO, 5 split の mean）**

| 手法 | f=0 | 0.25 | 0.5 | 0.75 | 1.0 |
|---|---|---|---|---|---|
| SAMS-VAE | 0（基準） | 4.41 → **4.35** | 6.38 → **6.35** | 7.59 → **7.69** | 11.19 → **11.27** |
| CPA-VAE | 0.40 → **0.59** | 3.91 → **3.78** | 5.70 → **5.73** | 7.24 → **7.28** | 10.84 → **10.96** |
| Conditional VAE | −2.43 → **−2.47** | 0.96 → **1.01** | 3.41 → **3.54** | 4.91 → **5.07** | 9.29 → **9.48** |
| SVAE+ | −3.55 → **−3.42** | −1.36 → **−1.41** | 0.07 → **0.06** | 1.21 → **1.43** | 8.35 → **8.50** |

（全セルの絶対差・相対差・許容水準は `results/17_SAMS-VAE/repro.tsv`、split ごとの値は `reproduced_per_split.tsv`。）

### 5.4 再現状況の判定（§6.2）
**区分: 公式実装による再現。** 数値・結論はおおむね再現された。

- **数値**: ATE-Pearson は 20 セル中 20 セルが報告値 ±2SD 以内、16/20 が相対差 5% 以内（外れる 4 セルはすべて SVAE+。報告値が 0 近傍のため相対差が定義しにくい）。Relative IWELBO は 20/20 が報告値 ±2SD 以内で、最大絶対差 0.22。
- **IWELBO の順位・結論: 完全に再現**。5 つの f すべてで 4 手法の順位が報告値と一致した（f ≥ 0.25 で SAMS-VAE > CPA-VAE > CVAE > SVAE+、f = 0 で CPA-VAE > SAMS-VAE。f = 0 の逆転は報告値にも存在する）。原著の主要な根拠である「潜在加算の合成機構を持つモデルが SVAE+ を上回る」「IWELBO で SAMS-VAE / CPA-VAE が上位」は再現された。
- **ATE-Pearson の順位: 一部再現されない**。再現値では Conditional VAE が f < 1 のすべてで 1 位になり、報告値で SAMS-VAE が 1 位だった f = 0.25 / 0.5 / 0.75 で順位が入れ替わった（差は 0.004・0.001・0.006 と小さく、いずれも報告値の SD 内）。原著本文自身が「SAMS-VAE と CPA-VAE はしばしば互いに 1 SD 以内」「Conditional VAE も ATE 予測では同程度に強い」と記述しており、**ATE-Pearson による上位 3 手法の順位付けは再現可能な差ではない**ことが確認された。f = 1.0 では SVAE+ が 1 位（0.775）になったが、これは test 組合せも学習に含む in-distribution 条件である。
- SVAE+ の未学習組合せに対する ATE-Pearson は、報告値では負、再現値ではわずかに正（0.03–0.07）だが、いずれも「予測できていない」という原著の結論（§4.2 "unable to predict the effect of a new combination"）と整合する。
- 逸脱: GPU 種別（L40S）、wandb/redun を使わない実行、2 プロセス並列、図に使われない grid 点を学習しないこと。いずれも図の値の定義には影響しない。

## 6. Baseline Audit

### 6.1 方法
- 学習情報範囲: 主解析 = train split の細胞、感度解析 = train + val。評価対象（test 組合せ）の細胞は使わない（ラベル単位で assert）。
- 空間: 原著の評価空間（HVG カウントで CP10k → log2(x+1)）の細胞平均。条件 = 有効な guide 遺伝子の集合（`mode="set"`。SAMS-VAE の入力 D は one-hot の和なので順序・guide 違いを区別しない）。
- Additive-Single: 予測 ATE = Σ_g (ȳ_g − ȳ_ctrl)。Additive-Regression: 予測 ATE = ŷ(P) − ŷ(ctrl) = Σ β̂_g（モデル自身の対照予測を引く。結果を見る前に決定）。λ は train 内 5-fold CV（fold は多重摂動条件）。f = 0 は CV 不能で λ = 0 → Additive-Single と一致（数値でも一致）。f > 0 では λ = 0.1（一部 0.01）が選ばれた。デザイン行列は全条件で rank 106 = パラメータ数 106。
- 評価: 公式 `estimate_data_average_treatment_effects`（全細胞, perturbseq）を評価対象とし、公式 `eval.get_ate_metrics`（test 摂動 × 5,000 遺伝子の平坦化 Pearson）に加法予測を差し込んだ。原著手法とまったく同じ評価対象・同じ関数である。split 0 の Additive-Single の値（0.8721）は、共通関数を使わない独立実装でも一致した。
- **適用率: 全 split・全 f・両学習情報範囲で Additive-Single 33/33、Additive-Regression 33/33（100%）**。適用可能条件が全 test 条件と一致するため、原著手法を部分集合で再集計する必要はなく、原著手法・加法モデルは完全に同一の 33 条件・5,000 遺伝子・同一の評価コードで比較している。

### 6.2 結果（ATE-Pearson, test, 5 split の mean ± SD。**原著手法は再現値**）
| 手法 | f=0 | 0.25 | 0.5 | 0.75 | 1.0（参考: in-dist.） |
|---|---|---|---|---|---|
| SAMS-VAE（再現値） | 0.670±0.030 | 0.698±0.030 | 0.714±0.025 | 0.714±0.017 | 0.751±0.020 |
| CPA-VAE（再現値） | 0.628±0.050 | 0.670±0.043 | 0.700±0.065 | 0.712±0.064 | 0.772±0.030 |
| Conditional VAE（再現値） | 0.689±0.021 | 0.702±0.026 | 0.715±0.023 | 0.720±0.018 | 0.768±0.011 |
| SVAE+（再現値） | 0.032±0.040 | 0.069±0.035 | 0.036±0.054 | 0.025±0.039 | 0.775±0.019 |
| **Additive-Single**（train） | **0.885±0.014** | **0.885±0.014** | **0.885±0.014** | **0.885±0.014** | 0.885±0.014 |
| **Additive-Regression**（train） | **0.885±0.014** | **0.834±0.055** | **0.861±0.025** | **0.871±0.018** | 0.939±0.005 |
| Additive-Single（train+val, 感度） | 0.888±0.013 | 同左 | 同左 | 同左 | 0.888±0.013 |
| Additive-Regression（train+val, 感度） | 0.888±0.013 | 0.845±0.055 | 0.866±0.024 | 0.875±0.017 | 0.941±0.004 |

- 図: `results/17_SAMS-VAE/figures/fig4_left_reproduced_plus_additive.{png,svg}`（主）と `fig4_left_reported_plus_additive.{png,svg}`（報告値版）。左が Relative IWELBO（加法モデルは定義不能のため棒を描かない）、右が ATE-Pearson。
- **順位（点推定、再現値 + 加法モデル、ATE-Pearson）**: f ∈ {0, 0.25, 0.5, 0.75} のすべてで Additive-Single が 1 位、Additive-Regression が 2 位（f = 0 では同値）、以下 Conditional VAE、SAMS-VAE、CPA-VAE、SVAE+ の順。原著手法のみの順位では SAMS-VAE は 2 位（1 位は Conditional VAE）、加法モデルを加えると 4 位になる。
- Additive-Single は単独・対照のみを使うため f に依存しない（学習データが f に依らない）。Additive-Regression は組合せ条件を加えると f = 0.25 でいったん下がり（split 間 0.751–0.900）、f が増えると回復する。f = 1.0 では test 組合せ自身が学習に入るため 0.939 まで上がるが、これは未学習組合せの評価ではない。
- 原著の図に無い副次尺度（参考、判定には使わない）: ATE-Pearson top20 は Additive-Single 0.949±0.007 に対し再現値の SAMS-VAE は f = 0.75 で 0.900±0.011。ATE-R² は Additive-Single 0.710±0.022。
- 不確かさ: 5 split の対応のある差 Δ_s の t 区間（df = 4）。各 split 1 seed のため、学習乱数の変動と test 組合せの標本変動は分離できない。5 split の test に現れる組合せは延べ 165・ユニーク 100 で、54 個が 2 つ以上の split に重複して現れる（最大 4 回）。

## 7. 暫定 Claim Audit（主解析 = 再現値）

主要比較（Notebook §2 で**判定前に**事前指定）: C1/C2 × ATE-Pearson（test, 全 5,000 HVG, 平坦化）× f ∈ {0, 0.25, 0.5, 0.75} × D（Additive-Single / Additive-Regression を別々に判定）。A = SAMS-VAE（correlated, 再現値）、B* = 原著比較手法のうち再現値で最良。不確かさは split 単位の対応のある差 Δ_s の t 区間（df = 4）。同等性マージンは設定していない（v0.3）。

**主解析（原著手法 = 再現値、加法モデル = train 範囲）**

| 主張 | 尺度 | f | D | M(A) | M(D) | B*（再現値） | Δ = M(A)−M(D) [95% CI] | Holm p | 判定 |
|---|---|---|---|---|---|---|---|---|---|
| C1/C2 | ATE-Pearson | 0 | Single | 0.670 | 0.885 | CVAE 0.689 | −0.215 [−0.239, −0.191] | 0.0001 | **逆転** |
| C1/C2 | ATE-Pearson | 0 | Regression | 0.670 | 0.885 | CVAE 0.689 | −0.215 [−0.239, −0.191] | 0.0001 | **逆転** |
| C1/C2 | ATE-Pearson | 0.25 | Single | 0.698 | 0.885 | CVAE 0.702 | −0.186 [−0.218, −0.155] | 0.0002 | **逆転** |
| C1/C2 | ATE-Pearson | 0.25 | Regression | 0.698 | 0.834 | CVAE 0.702 | −0.136 [−0.179, −0.094] | 0.0009 | **逆転** |
| C1/C2 | ATE-Pearson | 0.5 | Single | 0.714 | 0.885 | CVAE 0.715 | −0.171 [−0.197, −0.144] | 0.0002 | **逆転** |
| C1/C2 | ATE-Pearson | 0.5 | Regression | 0.714 | 0.861 | CVAE 0.715 | −0.147 [−0.178, −0.116] | 0.0004 | **逆転** |
| C1/C2 | ATE-Pearson | 0.75 | Single | 0.714 | 0.885 | CVAE 0.720 | −0.171 [−0.187, −0.155] | 0.0001 | **逆転** |
| C1/C2 | ATE-Pearson | 0.75 | Regression | 0.714 | 0.871 | CVAE 0.720 | −0.157 [−0.172, −0.142] | 0.0001 | **逆転** |
| C3（参考） | ATE-Pearson | 1.0 | Single | 0.751 | 0.885 | SVAE+ 0.775 | −0.133 [−0.159, −0.108] | — | 逆転（未学習組合せの評価ではない） |
| C3（参考） | ATE-Pearson | 1.0 | Regression | 0.751 | 0.939 | SVAE+ 0.775 | −0.187 [−0.216, −0.159] | — | 逆転（同上） |
| C1/C2 | Relative IWELBO | 全 f | Single / Regression | — | — | — | — | — | **判定不能（評価尺度が加法モデルに定義不能）** |

- IWELBO の判定不能理由: 決定論的な加法予測には尤度 p(x\|d) が定義できず、原著自身も "a marginal likelihood cannot be computed for models that are not fully specified as probabilistic models"（§3.1）と述べている。さらに IWELBO は test 細胞の発現をエンコーダに入れて z^b を推論しており、加法モデルに対応する操作が無い。**理由なく別の尺度に置き換えていない。**
- 感度解析（加法モデルを train+val で推定）でも全セルで同じ方向・同じ判定（Δ は 0.003 程度さらに加法モデル有利）。報告値参照比較（§6.4）でも全セル「逆転」で、主解析と結論は変わらない（Notebook §14 に 4 通りすべてを出力）。
- **順位逆転（点推定）**: 両加法モデルとも、f < 1 の全サブグループで SAMS-VAE・CPA-VAE・Conditional VAE・SVAE+ のすべてを上回り、B* も上回る（`D_above_Bstar = True`）。
- 解釈（判定とは別欄）:
  - 原著の主張のうち「**合成機構（潜在加算）の有用性**」（C2 の中心、SVAE+ が未学習組合せを予測できないことが根拠）は、加法モデルの結果と矛盾しない。加法モデルは「合成機構を持つモデル」の最も単純な形であり、SVAE+ との対比という原著の論点を支持する側に立つ。
  - 一方で、**ATE-Pearson で測る限り、潜在空間での加算 + 非線形デコーダ（SAMS-VAE / CPA-VAE）や CVAE は、発現空間での単純な加算に対して付加価値を示していない**（Δ ≈ −0.14 〜 −0.22、CI は 0 を大きく下回る）。原著の比較対象に「合成機構を持たないモデル」（SVAE+）しか無かったため、この比較は原著の Fig. 4 からは行えなかった。
  - IWELBO（原著のもう一方の主要尺度、こちらは再現値でも順位が完全に再現された）では加法モデルと比較できないため、**C1 の優位性の主張全体が否定されたとは判定しない**。尺度ごとに「ATE-Pearson: 逆転」「IWELBO: 判定不能」と併記する。
  - 再現の過程で、ATE-Pearson による上位 3 手法（SAMS-VAE / CPA-VAE / CVAE）の順位は再現可能な差ではないことも分かった（§5.4）。これは原著の ATE-Pearson に基づく細かい優劣の主張の根拠が弱いことを示す（RQ5 の材料）。
- Phase 3 時点の判定であり**暫定**である（Phase 4 の副解析・レビュー後に確定）。

## 8. 問題と対応、未確認事項、ユーザー判断事項
- 問題と対応:
  - ピン留め yml（`envs/17_SAMS-VAE.yml`）が現在の nvidia チャネルで解けない → 公式 explicit lock から作成（`create_env.sh`）。逸脱ではなく、より原著に忠実な環境になった。
  - lock の numba 0.53.1 と numpy 1.24.3 が非互換で scanpy が import できない → `sams_vae` / `train.py` / `eval.py` は scanpy を使わないため影響なし（`grep` で確認）。
  - 指示では著者 S3 はログインが必要とされていたが、実際は匿名 HTTPS で取得できた（認証情報は使っていない）。主入力は指示どおり figshare 版とし、S3 版は同一性確認に使った。per-run 指標 CSV と checkpoint も匿名で取得した。**統括エージェントの確認（2026-12-10）: 認証情報なしの匿名 HTTPS 取得はユーザー方針（禁止されているのはログイン）に合致する。**
  - 100 run の見積もりが 25–28 GPU h（>20 h）→ 縮小案を提示し、統括エージェントが案 C（全 100 run、2 プロセス並列）を承認。延べ 32.1 GPU h を壁時計 16.1 h で完了した。
  - 時間実測前に投入した学習 4 ジョブは自ら取り消した（`gpu_queue.tsv` に `CANCELLED_BY_17`）。
- 未確認事項:
  - Fig. 9 の "naive linear model" の定義（単独効果を data/model のどちらから取ったか、split/seed、空間）と計算コード。公開コードに該当箇所が無い。Phase 4 の候補。
  - 原著の GPU 種別・学習時間（論文・README に記載なし）。本 RBA の実測は `results/17_SAMS-VAE/timing.tsv`。
  - 学習 seed の反復が無い（各 split 1 run、seed 0 固定）ため、学習乱数の変動の大きさは原著・RBA とも未確認。
  - **解決済み**: 分割の同一性（§5.2 で IWELBO 一致により確認）、組合せ数 131/132、全組合せの単独の存在、S3 と figshare の同一性、公開 checkpoint の範囲（f=0.75 のみ）。
- ユーザー判断が必要な事項:
  - IWELBO を補う確率的加法モデル（平均を加法予測、分散を train から推定）の追加解析は、原著に無いモデル仕様を新設することになり事前登録の範囲外のため**実施していない**。必要なら承認が必要（文献監査 §17.3）。
  - 上記以外に未解決の判断事項は無い（S3 取得・計算資源はいずれも承認済み）。

## 9. 次の作業
1. 統括エージェントによるレビューと commit（本サブエージェントは commit しない）。
2. Phase 4（承認後）の候補: (a) 摂動ごとの Pearson と平坦化 Pearson の違い（平坦化は効果の大きい摂動・遺伝子に支配される）、(b) 参照モデル No-Change / Train Mean による床・天井の把握、(c) Fig. 9 の 4 組合せ（GEARS で非線形とされた選択的な例）での加法モデルと SAMS-VAE の比較、(d) 非加法残差の予測精度。
3. Phase 5 の集計に向けて: 本論文は「ATE-Pearson で逆転 / IWELBO で判定不能（尺度が加法モデルに定義不能）」という、尺度単位で判定が分かれる事例として分母に残す。
