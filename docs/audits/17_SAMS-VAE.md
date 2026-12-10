# 17 SAMS-VAE — Phase 2/3 監査報告（再現 + Baseline Audit + 暫定 Claim Audit）

> 担当: Claude Code サブエージェント / 作成: 2026-12-10 / 計画: `docs/experiment_plan.md` v0.3 / 文献監査: `docs/literature/candidates/C07_SAMS-VAE.md`
> Notebook: `notebooks/17_SAMS-VAE.ipynb`（実行済み）/ 結果: `results/17_SAMS-VAE/` / 補助コード: `scripts/papers/17_SAMS-VAE/`
> 対象: Bereket & Karaletsos (NeurIPS 2023) **Fig. 4 左（norman-ood）**

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 環境 | **実行済み**。公式 explicit lock から `rba-sams-vae` を作成 |
| データ | **実行済み**。figshare 34027562 と著者 S3 の `norman.h5ad` がバイト単位で同一であることを確認 |
| 分割 | **実行済み**。公式分割関数で 5 split × 5 f を再生成（CPU） |
| 報告値 | **取得済み**。著者の per-run 指標 CSV に `figures.ipynb` と同じ集計を適用し、Notebook 保存出力と一致 |
| 加法モデル 2 種（Baseline Audit） | **実行済み**（CPU、公式評価関数で評価） |
| 原著モデルの再学習（100 run） | **実行中（投入済み・heavy 待機）**。案 C を統括エージェントが承認（2026-12-10）: 全 100 run、1 ジョブ内 2 プロセス並列（§5.3） |
| 著者公開 checkpoint（f=0.75, 25 個）の再評価 | **実行中（GPU キュー待ち）**。§5.2 |
| 暫定 Claim Audit | 現時点では **報告値参照比較（§6.4）のみ**。再学習完了後に主解析（再現値）で確定する |

GPU 使用ジョブ（すべて `scripts/gpu_run.sh` 経由、全体キューで待機中）:

| tmux | ラベル / ログ | 内容 | 完了条件 |
|---|---|---|---|
| `17_smoke` | `smoke`（**完了** 17:07–17:11, rc=0） | 著者 checkpoint 1 個の公式評価 + 1,000 step 学習と評価（時間・VRAM 実測） | `/data/rba/runs/17_SAMS-VAE/smoke_timing.json` |
| `17_authors_eval` | `authors_eval`（17:20 開始、実行中） | 著者 checkpoint 25 個の公式評価 | 25 個の `*_test_metrics.csv` |
| `17_train_planC` | `train_planC` / `/data/rba/logs/17_SAMS-VAE/train_planC.log`（worker ログ `train_worker0.log`, `train_worker1.log`）、`scripts/gpu_run_heavy.sh` 経由 | 100 run（SAMS-VAE 25 → CPA-VAE → CVAE → SVAE+ の順、2 プロセスに交互に配分）の学習 30,000 step + 公式評価 | `train_planC.log` 末尾 `rc=0`、100 個の `results/<name>/test_metrics.csv`、`run_log.jsonl` 100 行 |

学習 4 ジョブは一度キューに入れたが、時間実測（smoke）の前だったため取り消した（`gpu_queue.tsv` に `CANCELLED_BY_17`）。smoke 実測後に縮小案を提示し、**統括エージェントが案 C を承認（2026-12-10）**したため、`scripts/papers/17_SAMS-VAE/run_parallel.sh` を `scripts/gpu_run_heavy.sh` で投入した（完了済み run は自動でスキップ）。
CPU での動作確認（各モデル 130 step、ATE 50 粒子、`/data/rba/logs/17_SAMS-VAE/cpu_smoke.log`）で、4 モデル（SAMS-VAE, CPA-VAE, CVAE, SVAE+）すべてで学習 → best checkpoint → 公式評価が最後まで通ることを確認した。**小規模テストの成功は再現成功ではない。**

完了後の再開手順: `collect_runs.py /data/rba/runs/17_SAMS-VAE results/17_SAMS-VAE/reproduced_per_split.tsv` → `build_notebook.py` → Notebook を `rba-sams-vae` kernel で再実行（§8.3・§14 が再現値で自動的に埋まる）→ 本報告の §5・§7 を更新。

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

### 5.2 著者公開 checkpoint の再評価（区分: 原著の公開済み予測値（重み）による再評価）
f = 0.75 の 25 checkpoint（5 モデル × 5 split）を公式評価コードで再評価するジョブを投入済み（**未実行、GPU キュー待ち**）。split の同一性（公式分割関数の再生成結果が著者の split と同じか）と評価パイプラインの確認を兼ねる。結果は Notebook §8.2 に自動で入る。

### 5.3 再学習（区分: 公式実装による再現、予定）
Fig. 4 左に必要な 100 run（4 モデル × 5 f × 5 split、各 30,000 step）の config と実行スクリプトは準備済み（**未投入**）。設定は公式 sweep yaml から生成（`make_configs.py`）。run あたりの時間は smoke ジョブ（2026-12-10 17:07–17:11, rc=0）で実測した: SAMS-VAE correlated f=0.75 s0 の 1,000 step 学習 97 s（データ読込・最終 val IWELBO 込み）、約 40 it/s、148 step/epoch、epoch ≈ 4.3 s（validation 込み）、peak VRAM 6.5 GB、peak RSS 19.8 GB、公式評価 78 s、著者 checkpoint 1 個の評価 85 s。
→ 30,000 step ≈ 14.5 分 + 読込・保存 ≈ 1 分 + 評価 ≈ 1.3 分 ≈ **17 分/run**、**100 run ≈ 25–28 GPU h**。統括エージェントの規則（>20 GPU h は投入しない）により**未投入**とし、縮小案を提示した:
  - 案 A（推奨）: SAMS-VAE correlated の 25 run（5 f × 5 split）のみ ≈ 7 GPU h。主判定の A（原著手法）を再現値にする。B*（CPA-VAE / CVAE / SVAE+）は報告値と、f=0.75 の著者 checkpoint 再評価で補う。
  - 案 B: 案 A + CPA-VAE の 25 run ≈ 14 GPU h（C2 の合成機構モデル同士の比較も再現値で確認）。
  - **案 C（承認・採用, 2026-12-10, 2 プロセス並列）**: 100 run を 1 ジョブ内で 2–3 プロセス並列に実行（GPU 使用率は低く VRAM 6.5 GB/プロセス）。壁時計 ≈ 10–14 h。RAM は 1 プロセス 20 GB のため 2 並列で 40 GB（上限内）、3 並列は 60 GB（status.json に記録の上で 100 GB 上限内）。計算内容は同一だが、GPU 共有による非決定性の増加は記録する。

**採用した実行方法（案 C）**: 100 run を SAMS-VAE（25）→ CPA-VAE → CVAE → SVAE+ の順に並べ、2 つの worker プロセスに交互に配分して 1 つの GPU ジョブ内で並列実行する（`run_parallel.sh`、各プロセス 4 CPU スレッド、2 本目は読込のピークをずらすため 90 s 遅らせて開始）。**並列化は壁時計時間だけを変え、学習手順（config・seed・step 数・評価設定・コード）は逐次実行と同一**である。GPU を 2 プロセスで共有するため、GPU 演算の非決定性による数値の揺らぎは逐次実行と同程度に生じうる（逸脱ではないが記録する）。壁時計見積もり ≈ 13–15 h。SAMS-VAE が先に終わるため、途中で失敗しても SAMS-VAE の再現値は先に使える。

**現時点の再現区分: 未完了（実行中）。** 再現値・順位・結論の再現可否は未確定。

逸脱（予定を含む）: GPU 種別（L40S）、wandb/redun を使わない逐次実行、図に使われない grid 点（n_layers 2/4、mean-field、encode_unique=True の SAMS/CPA/CVAE）を学習しないこと。いずれも図の値の定義には影響しない。GPU 非決定性のため数値の完全一致は期待しない。

## 6. Baseline Audit（加法モデルは実行済み）

### 6.1 方法
- 学習情報範囲: 主解析 = train split の細胞、感度解析 = train + val。評価対象（test 組合せ）の細胞は使わない（ラベル単位で assert）。
- 空間: 原著の評価空間（HVG カウントで CP10k → log2(x+1)）の細胞平均。条件 = 有効な guide 遺伝子の集合（`mode="set"`。SAMS-VAE の入力 D は one-hot の和なので順序・guide 違いを区別しない）。
- Additive-Single: 予測 ATE = Σ_g (ȳ_g − ȳ_ctrl)。Additive-Regression: 予測 ATE = ŷ(P) − ŷ(ctrl) = Σ β̂_g（モデル自身の対照予測を引く。結果を見る前に決定）。λ は train 内 5-fold CV（fold は多重摂動条件）。f = 0 は CV 不能で λ = 0 → Additive-Single と一致（数値でも一致）。f > 0 では λ = 0.1（一部 0.01）が選ばれた。デザイン行列は全条件で rank 106 = パラメータ数 106。
- 評価: 公式 `estimate_data_average_treatment_effects`（全細胞, perturbseq）を評価対象とし、公式 `eval.get_ate_metrics`（test 摂動 × 5,000 遺伝子の平坦化 Pearson）に加法予測を差し込んだ。split 0 の Additive-Single の値（0.8721）は、共通関数を使わない独立実装でも一致した。
- 適用率: 全 split・全 f・両学習情報範囲で **Additive-Single 33/33、Additive-Regression 33/33（100%）**。部分集合への再集計は不要。

### 6.2 結果（ATE-Pearson, test, 5 split の mean ± SD）
| 手法 | f=0 | 0.25 | 0.5 | 0.75 | 1.0（参考） |
|---|---|---|---|---|---|
| SAMS-VAE（報告値） | 0.682±0.011 | 0.720±0.030 | 0.736±0.021 | 0.733±0.016 | 0.775±0.012 |
| 原著比較手法の最良 B*（報告値） | 0.689（CVAE） | 0.707（CVAE） | 0.719（CPA-VAE） | 0.723（CPA-VAE） | 0.779（CPA-VAE） |
| **Additive-Single**（train） | 0.885±0.014 | 0.885±0.014 | 0.885±0.014 | 0.885±0.014 | 0.885±0.014 |
| **Additive-Regression**（train） | 0.885±0.014 | 0.834±0.055 | 0.861±0.025 | 0.871±0.018 | 0.939±0.005 |
| Additive-Single（train+val, 感度） | 0.888±0.013 | 同左 | 同左 | 同左 | 同左 |
| Additive-Regression（train+val, 感度） | 0.888±0.013 | 0.845±0.055 | 0.866±0.024 | 0.875±0.017 | 0.941±0.004 |

- 図: `results/17_SAMS-VAE/figures/fig4_left_reported_plus_additive.{png,svg}`（原著手法は報告値。再学習完了後に再現値版 `fig4_left_reproduced_plus_additive` を追加）。
- 順位（点推定, 報告値の原著手法 + 加法モデル）: f ∈ {0.25, 0.5, 0.75} では原著手法の中で 1 位の SAMS-VAE が、どちらの加法モデルを加えても 2 位以下になる（両加法モデルが上位）。f = 0 では SAMS-VAE は原著手法内 2 位（CVAE が上）→ 加法モデル追加で 3 位以下。
- Additive-Single は単独・対照のみを使うため f によらず同じ値（Additive-Single の学習データは f に依存しない）。Additive-Regression は組合せを加えると f = 0.25 で値が下がり、split 間の SD も大きい（0.751–0.900）。f = 1.0 では test 組合せ自身が学習に入るため上がる（未学習組合せの評価ではない）。
- 原著の図に無い副次尺度（参考）: ATE-Pearson top20 は Additive-Single 0.949±0.007、報告値の SAMS-VAE は f = 0.75 で 0.907±0.010。ATE-R² は Additive-Single 0.710±0.022（SAMS-VAE の R² は報告 CSV にあるが原著の図には無い）。判定には使わない。
- 不確かさ: 5 split の対応のある差 Δ_s の t 区間（df = 4）。各 split 1 seed のため、学習乱数の変動と test 組合せの標本変動は分離できない。

## 7. 暫定 Claim Audit

主要比較（Notebook §2 で事前指定）: C1/C2 × ATE-Pearson × f ∈ {0, 0.25, 0.5, 0.75} × D（別々）。IWELBO は全 f・両 D で **判定不能（評価尺度が加法モデルに定義不能）**（他尺度で置き換えない）。

**現時点の判定は「報告値参照比較」（原著手法 = 著者 CSV の split ごとの報告値、加法モデル = RBA）であり、主解析（再現値）ではない。** 報告値の split と RBA の split が同一であることは §5.2 の再評価で確認する予定（未確認）。

| 主張 | 尺度 | f | D | Δ = M(SAMS) − M(D) [95% CI] | 判定（報告値参照） |
|---|---|---|---|---|---|
| C1/C2 | ATE-Pearson | 0 | Single | −0.203 [−0.209, −0.197] | 逆転 |
| C1/C2 | ATE-Pearson | 0 | Regression | −0.203 [−0.209, −0.197] | 逆転 |
| C1/C2 | ATE-Pearson | 0.25 | Single | −0.165 [−0.189, −0.141] | 逆転 |
| C1/C2 | ATE-Pearson | 0.25 | Regression | −0.114 [−0.149, −0.080] | 逆転 |
| C1/C2 | ATE-Pearson | 0.5 | Single | −0.148 [−0.168, −0.129] | 逆転 |
| C1/C2 | ATE-Pearson | 0.5 | Regression | −0.125 [−0.144, −0.105] | 逆転 |
| C1/C2 | ATE-Pearson | 0.75 | Single | −0.151 [−0.164, −0.138] | 逆転 |
| C1/C2 | ATE-Pearson | 0.75 | Regression | −0.137 [−0.155, −0.120] | 逆転 |
| C3（参考） | ATE-Pearson | 1.0 | Single / Regression | −0.109 / −0.163 | 逆転（未学習組合せではない） |
| C1/C2 | Relative IWELBO | 全 f | Single / Regression | — | 判定不能（評価尺度が加法モデルに定義不能） |

- train+val（感度解析）でも全セルで同じ方向・同じ判定（Notebook §14）。Holm 補正（主要 8 比較）後もすべて p < 0.01。
- 解釈（判定とは別欄）: 原著の「合成機構の有用性」（C2: 合成機構を持つモデルが SVAE+ に勝つ）自体は加法モデルの結果と矛盾しない（加法モデルも合成機構の一種）。一方、未学習組合せの ATE 予測では、発現空間での単純な加算が、潜在空間加算 + 非線形デコーダ（SAMS-VAE / CPA-VAE）および CVAE を報告値で大きく上回る。IWELBO（原著のもう一つの主要尺度）では比較できないため、C1 の「優位性」全体が否定されたとは判定しない。
- **確定は再学習（主解析）完了後**。再現値で SAMS-VAE の ATE-Pearson が報告値と大きく異なる場合は判定が変わりうる。

## 8. 問題と対応、未確認事項、ユーザー判断事項
- 問題と対応:
  - ピン留め yml が解けない → 公式 explicit lock で作成（逸脱ではなく、より原著に忠実）。
  - 指示では S3 はログインが必要とされていたが、実際は匿名 HTTPS で取得できた（認証情報は使っていない）。主入力は指示どおり figshare 版とし、S3 版は同一性確認に使った。著者の per-run 指標 CSV と checkpoint も同様に匿名で取得した。**統括エージェントの確認（2026-12-10）: 認証情報なしの匿名 HTTPS 取得はユーザー方針（禁止されているのはログイン）に合致する。** よってこれらを報告値・再評価に使う。
  - GPU キューが混雑していた。smoke は完了、著者 checkpoint 再評価は実行中、再学習は案 C の承認後に heavy ジョブとして投入済み。
- 未確認事項: 公式分割の再生成が著者の split と同一か（§5.2 待ち）/ Fig. 9 の naive linear model の定義（コードに無い）/ 原著 GPU 種別。
- ユーザー判断が必要な事項: (1) 100 run 学習の実行方法は案 C で承認済み（解決）。(2) IWELBO を補う確率的加法モデルの追加解析は事前登録外のため実施していない（必要なら承認が必要。文献監査 §17.3）。

## 9. 次の作業
1. GPU ジョブ完了後: `collect_runs.py` → `build_notebook.py` → Notebook 再実行 → 本報告 §5・§7 の更新（再現区分の確定、再現値ベースの Claim Audit、図の再現値版）。
2. 著者 checkpoint 再評価で split 同一性を確認し、§7 の報告値参照比較の前提を確定する。
3. 学習ジョブ（`17_train_planC`）の完了を待つ。
