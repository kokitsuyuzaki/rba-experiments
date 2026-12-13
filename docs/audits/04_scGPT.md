# 04 scGPT — Phase 2/3 監査報告（暫定）

作成: 2026-12-10 / 担当: 04 サブエージェント / Notebook: `notebooks/04_scGPT.ipynb`（kernel `rba-scgpt`）/ 結果: `results/04_scGPT/`

## 1. 概要と状態

更新: 2026-12-13（GPU run 完了後に Notebook を再実行）

| 項目 | 状態 |
|---|---|
| 環境構築 | **実行済み**（`rba-scgpt`、flash-attn 1.0.1 ビルド成功・GPU 上で動作） |
| データ・重み取得 | **実行済み**（GEARS 版 Norman、whole-human checkpoint を匿名取得） |
| 分割の再現 | **実行済み**（cell-gears 0.0.2、seed 1、期待値と一致） |
| 小規模動作検証（GPU） | **実行済み**（smoke: 1 epoch・200 batch、rc=0） |
| 原著再現（scGPT 15 epoch × 学習 seed 0,1,2） | **実行済み**（3 run とも rc=0） |
| GEARS ベースライン（cell-gears 0.0.2 既定値, seed 0,1,2） | **実行済み** |
| LR ベースライン | **実行不能**（定義未確認。報告値のみ） |
| 加法モデル（Single / Regression） | **実行済み**（原著の評価関数で評価） |
| 暫定 Claim Audit | **実行済み**（§7） |

state: `Baseline Audit完了`（`results/04_scGPT/status.json`）。

## 2. 環境
- `envs/04_scGPT.yml` / `envs/04_scGPT.lock.yml`。原著ピン: Zenodo 10466117 の `pyproject.toml` と `poetry.lock`。
- 採用版: python 3.9（原著 notebook は 3.7.13、pyproject は <3.11 を許容）、torch 1.13.0+cu117、torchtext 0.14.0、
  torch-geometric 2.3.0、cell-gears 0.0.2、scanpy 1.9.1、anndata 0.8.0、pandas 1.3.5、numpy 1.21.6、scvi-tools 0.16.4、
  jax 0.3.13 / jaxlib 0.3.10（PyPI から削除済みのため Google の jax-releases から同版を取得）、flash-attn **1.0.1**（lock どおり）。
- 原著との差（逸脱として記録）:
  1. cell-gears: lock は 0.0.1。0.0.1 と 0.0.2 の差分は `gears/model.py`・`version.py` のみ（sdist の diff で確認）で、データ読み込み・分割・評価は同一。scGPT の結果には影響しない。GEARS ベースラインには影響しうる。
  2. flash-attn 1.0.1 を CUDA 11.7.1 nvcc（NVIDIA runfile を `--noexec` で展開し、ユーザー領域 `/data/rba/cache/04_scGPT/cuda-11.7` に配置。ドライバ・システム変更なし）でビルド。sm_80 cubin を L40S（sm_89）で実行。flash attention を無効化する逸脱は不要だった（smoke と本番 run で GPU 上の動作を確認）。
  3. scib 1.0.3 は依存 rpy2 がビルドできないため `--no-deps` で導入し、`scgpt/utils/util.py` の `import scib` を try/except にした（scib は統合タスクの `eval_scib_metrics` のみで使用、摂動タスクでは未使用）。
  4. 2022 年当時のピンと新しい推移的依存の非互換（aiosignal/typing-extensions、pyarrow/datasets、sentry-sdk/wandb、einops 欠落）を当時相当の版の追加ピンで解消（yml に記録）。pip は 24.0（pytorch-lightning 1.5.10 の旧メタデータのため）。
  5. wandb は `WANDB_MODE=disabled`。
- 原著コードへのパッチ: `scripts/papers/04_scGPT/Fig3_AB_PerturbPred.rba.patch`（パス、seed/epoch の環境変数化、smoke 用 batch 上限、VRAM ログ、条件平均予測の保存。モデル・学習・評価ロジックは無変更）。

## 3. データ
- GEARS 処理済み Norman（Dataverse datafile 6154020、`perturb_processed.h5ad` md5 `0b7f5cd203a27ff6e54c242213885ccc`）。cell-gears 0.0.2 の `load('norman')` と同じ URL。共有 raw を `/data/rba/processed/04_scGPT/norman/` にシンボリックリンクし、分割・`data_pyg` は論文専用ディレクトリに生成。
- 91,205 細胞 × 5,045 遺伝子、284 条件（ctrl 1、単独ラベル 152、組合せ 131）、対照 7,353 細胞。値は log1p 正規化値（最大 8.90、expm1 行和は一定でない＝正規化後に遺伝子を絞った値）。cell-gears 0.0.2 は GO フィルタなし。
- 事前学習重み: README の whole-human フォルダを gdown で匿名取得。`args.json` の `save_dir` が `cellxgene_census_human-May23-08-36-2023` で、再現スクリプト L55 の `load_model` と同名（バイト同一性は未確認）。
- 全取得物のハッシュ: `results/04_scGPT/provenance.tsv`。

## 4. 分割
- 公式コード（`PertData.prepare_split(split="simulation", seed=1)`、既定 0.75/0.75）を cell-gears 0.0.2 で実行。
  test 116 条件 = combo_seen0 **9** / combo_seen1 **52** / combo_seen2 **18** / unseen_single **37**（scGenePT 公開 pickle・AttentionPert Split 1 と一致。cell-gears 0.1.2 + GO フィルタの Phase 1 値 9/43/19/36 とは異なる）。train 138 / val 30 条件。
  独立に `DataSplitter` を直接呼んだ事前確認と set 単位で一致。分割ファイル md5: `5827e2df…`（split）、`66b49231…`（subgroup）。
- validation の使われ方: scGPT は val の**生発現 Pearson** で best epoch を選択（`Fig3_AB_PerturbPred.py` L507）、patience 10。学習には使わない。train/val から `ctrl` 条件を除く（L148–153）が、対照細胞は入力（ランダム対応づけ）と評価の対照平均に使われる。
- 対照細胞のランダム対応づけ（`data_pyg/cell_graphs.pkl`）は seed 0 の `set_seed` 後に CPU で事前生成し、全 run で共有（原著では run ごとに生成されうる。著者の対応づけは非公開）。

## 5. 原著再現（§6.2 区分: 公式実装の最小限の修正による再現）

3 学習 seed（0, 1, 2）の平均 ± SD。split は 1 つ（seed 1）。評価は scGPT の `compute_perturbation_metrics`（GEARS にも同じ関数を適用）。

| 指標（Norman, test 全体 116 条件） | 手法 | 報告値（Supp Table 6） | 再現値（平均 ± SD） | seed 別 | 相対差 |
|---|---|---|---|---|---|
| Pearson_delta | scGPT | 0.583 | 0.575 ± 0.011 | 0.587 / 0.573 / 0.565 | −1.4% |
| Pearson_delta | GEARS | 0.547 | 0.538 ± 0.014 | 0.553 / 0.534 / 0.526 | −1.7% |
| Pearson_delta | LR | 0.532 | 実行不能 | – | – |
| Pearson_delta+de | scGPT | 0.742 | 0.738 ± 0.011 | 0.746 / 0.742 / 0.725 | −0.5% |
| Pearson_delta+de | GEARS | 0.715 | 0.714 ± 0.004 | 0.719 / 0.711 / 0.712 | −0.1% |
| Pearson_delta+de | LR | 0.697 | 実行不能 | – | – |

- 数値: 再現できた 4 値はすべて相対差 5% 以内（5/10/20% のどの閾値でも判定は変わらない）。原著は SD・反復数を報告していないため、報告値が反復の幅に入るかは評価できない。
- 順位・結論: 「scGPT > GEARS」は両指標・全 seed で再現された。LR との比較は再現できない（LR は再実行不能）。
- サブグループ別（同じ予測から算出。原著の報告値なし。seed 平均）:

| サブグループ | n | scGPT Pearson_delta | GEARS Pearson_delta | scGPT +de | GEARS +de |
|---|---|---|---|---|---|
| combo_seen0 | 9 | 0.537 | 0.585 | 0.519 | 0.886 |
| combo_seen1 | 52 | 0.626 | 0.596 | 0.814 | 0.813 |
| combo_seen2 | 18 | 0.728 | 0.624 | 0.882 | 0.818 |
| unseen_single | 37 | 0.438 | 0.402 | 0.613 | 0.489 |

  combo_seen0（n=9）では GEARS が scGPT を上回る（特に +de で 0.886 vs 0.519）。pooled の優位は他のサブグループの寄与による。この点は副次的比較で、多重性は補正していない。
- 学習: 1 epoch ≈ 6.0 分、peak VRAM 16.8 GB（reserved 22.5 GB）、1 run ≈ 1.67 h。best epoch（val 生発現 Pearson で選択）は seed 0: 15、seed 1: 7、seed 2: 15。GEARS は 1 run ≈ 40 分、VRAM 1.0 GB。
- 逸脱: §2 のとおり。加えて、対照細胞の対応づけは seed 0 で生成したものを全 seed で共有した。GEARS のハイパーパラメータは cell-gears 0.0.2 の既定値（原著は設定未記載）。

## 6. Baseline Audit

適用率（原著のサブグループ定義別）:

| サブグループ | 条件数 | Single 適用（train） | Regression 推定可能（train） | train+val（Single / Regression） |
|---|---|---|---|---|
| combo_seen0 | 9 | 0 | 0 | 0 / 0 |
| combo_seen1 | 52 | 0 | 0 | 0 / 0 |
| combo_seen2 | 18 | 14 (78%) | 14 (78%) | 18 / 18 |
| unseen_single | 37 | 0 | 0 | 0 / 0 |
| 全体 | 116 | 14 (12%) | 14 (12%) | 18 (16%) |

- combo_seen2 のうち 4 条件（CNN1+UBASH3A, CNN1+ETS2, ETS2+IKZF3, ETS2+MAPK1）は、GEARS の第 2 段階の分割で CNN1・ETS2 の摂動が val に移っており、train に観測がない。原著のサブグループ定義と、実際の学習での観測状況が一致しない例である。
- Additive-Regression: λ=0.1（train 内部 5-fold CV、train・train+val とも）。デザイン行列はフルランク（71/71, 79/79）。
- 同じ部分集合で全手法を再集計した比較（scGPT・GEARS は seed 平均）:

| 部分集合 | 指標 | scGPT | GEARS | Additive-Single | Additive-Regression |
|---|---|---|---|---|---|
| combo_seen2 ∩ 適用可能（train, n=14）【主】 | Pearson_delta | 0.722 | 0.607 | **0.908** | 0.901 |
| 同上 | Pearson_delta+de | 0.876 | 0.796 | 0.967 | **0.970** |
| combo_seen2 全 18（train+val で推定）【感度】 | Pearson_delta | 0.728 | 0.624 | **0.912** | 0.909 |
| 同上 | Pearson_delta+de | 0.882 | 0.818 | 0.966 | **0.970** |

- 順位（主解析、点推定）: 原著の手法だけなら scGPT 1 位・GEARS 2 位。加法モデルを加えると、両指標とも 2 つの加法モデルが 1–2 位、scGPT 3 位、GEARS 4 位。
- 不確かさ: split が 1 つなので、test 条件単位の対応付き bootstrap（10,000 回）と遺伝子クラスター bootstrap で CI を出した（§7）。どちらも test 条件の標本変動だけを反映し、split 間の変動は反映しない。
- 図: `results/04_scGPT/figures/supp_table6_norman_with_additive.{png,svg}`。左 2 枚は pooled の報告値と再現値、右 1 枚は combo_seen2 適用可能部分集合（n=14）で加法モデルを加えたもの。
- **原著の pooled 報告値と部分集合上の加法値は直接比較していない。**

## 7. 暫定 Claim Audit（experiment_plan v0.3 §8.3 を機械的に適用）

A = scGPT、B* = GEARS（再実行できた比較手法のうち最良。LR は再実行不能のため B* に含められない）、Δ = M(scGPT) − M(D)。

| 主張 | 尺度 | 部分集合 | D | n | Δ | 95% CI（対応付き bootstrap） | 遺伝子クラスター CI | 点推定での順位逆転 | 判定 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | Pearson_delta | combo_seen2 ∩ 適用可能（train） | Additive-Single | 14 | −0.185 | [−0.219, −0.153] | [−0.236, −0.130] | あり | **逆転** |
| C1 | Pearson_delta | 同上 | Additive-Regression | 14 | −0.179 | [−0.210, −0.147] | [−0.227, −0.122] | あり | **逆転** |
| C2 | Pearson_delta+de | 同上 | Additive-Single | 14 | −0.090 | [−0.125, −0.058] | [−0.152, −0.038] | あり | **逆転** |
| C2 | Pearson_delta+de | 同上 | Additive-Regression | 14 | −0.093 | [−0.129, −0.060] | [−0.159, −0.039] | あり | **逆転** |

- 感度解析（train+val、n=18）: 4 件とも「逆転」。Δ は Single で −0.184 / −0.083、Regression で −0.181 / −0.088。CI はすべて 0 未満。
- 2 つの尺度で判定が一致するため、「評価尺度によって異なる」には当たらない。
- 解釈上の注記（判定とは別欄）:
  1. この判定は combo_seen2 の適用可能部分集合（116 条件中 14 条件、12%）についてのもの。原著の pooled 116 条件の主張（C1・C2）は、加法モデルを適用できない条件が 88% あるため、**pooled の単位では加法比較ができない**。
  2. pooled の単位では「scGPT > GEARS」が再現された（§5）。原著の比較手法間の結論自体は再現されている。
  3. 学習 seed 間の SD（scGPT の combo_seen2 で約 0.02）は Δ（−0.09 〜 −0.19）より十分小さい。
  4. 同等性マージンは設定していない（v0.3）。
  5. 暫定判定であり、Phase 4 のレビュー後に確定する。

## 8. 問題と対応、未確認事項、ユーザー判断事項
- 問題と対応:
  - nvidia conda channel の CUDA 11.7 が strict priority で解決できなかった → runfile を展開した nvcc を使用。
  - jaxlib 0.3.10 が PyPI から削除済み → Google jax-releases から同版を取得。
  - scib が依存する rpy2 をビルドできない → `--no-deps` で導入し、import を try/except にした。
  - 推移的依存の非互換 → 当時相当の版を追加でピン留め。
  - データ前処理スクリプトが終了時に segfault（exit 139）した。出力は書き込み完了後で、分割は独立に計算したものと一致した。
- 未確認事項:
  - LR の定義
  - Supp Table 6 の run 数と seed
  - 論文で使われた GEARS の版と設定
  - 公開 checkpoint と論文使用重みのバイト同一性
  - 著者が使った対照細胞の対応づけ
  - 学習時の peak RAM（未計測）
- ユーザー判断事項: なし。

## 9. 次の作業
- Phase 4（Metric Audit・Ablation Audit）は承認後に行う。候補は次のとおり（将来の作業として記録するのみ）:
  - モデル選択の基準（val の生発現 Pearson と Pearson_delta）の影響
  - combo_seen0 で GEARS が優位になる点の検討
- 再実行手順:
  1. `rba-jupyter` で `python scripts/papers/04_scGPT/build_notebook.py` を実行する。
  2. `notebooks/04_scGPT.ipynb` を `rba-scgpt` kernel で実行する。学習済み run（`/data/rba/runs/04_scGPT/`）を読み込むだけで、GPU は使わない。
