# 04 scGPT — Phase 2/3 監査報告（暫定）

作成: 2026-12-10 / 担当: 04 サブエージェント / Notebook: `notebooks/04_scGPT.ipynb`（kernel `rba-scgpt`）/ 結果: `results/04_scGPT/`

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 環境構築 | **実行済み**（`rba-scgpt`、flash-attn 1.0.1 ビルド成功） |
| データ・重み取得 | **実行済み**（GEARS 版 Norman、whole-human checkpoint を匿名取得） |
| 分割の再現 | **実行済み**（cell-gears 0.0.2、seed 1、期待値と一致） |
| 加法モデル（Single / Regression） | **実行済み**（原著評価関数で評価） |
| 小規模動作検証（GPU） | **実行中（GPU キュー待ち）** `smoke`（1 epoch, 200 batch） |
| 原著再現（scGPT 15 epoch × seed 0,1,2） | **未実行（キュー投入済み）** smoke 成功後に `chain_main.sh` が自動投入 |
| GEARS ベースライン（cell-gears 0.0.2 既定値, seed 0,1,2） | **未実行（キュー投入済み）** |
| LR ベースライン | **実行不能**（定義未確認。報告値のみ） |
| 暫定 Claim Audit | **保留**（scGPT の再現値が必要） |

state: `小規模テスト中`（`results/04_scGPT/status.json`）。完了していない処理を完了とは扱っていない。

## 2. 環境
- `envs/04_scGPT.yml` / `envs/04_scGPT.lock.yml`。原著ピン: Zenodo 10466117 の `pyproject.toml` と `poetry.lock`。
- 採用版: python 3.9（原著 notebook は 3.7.13、pyproject は <3.11 を許容）、torch 1.13.0+cu117、torchtext 0.14.0、
  torch-geometric 2.3.0、cell-gears 0.0.2、scanpy 1.9.1、anndata 0.8.0、pandas 1.3.5、numpy 1.21.6、scvi-tools 0.16.4、
  jax 0.3.13 / jaxlib 0.3.10（PyPI から削除済みのため Google の jax-releases から同版を取得）、flash-attn **1.0.1**（lock どおり）。
- 原著との差（逸脱として記録）:
  1. cell-gears: lock は 0.0.1。0.0.1 と 0.0.2 の差分は `gears/model.py`・`version.py` のみ（sdist の diff で確認）で、データ読み込み・分割・評価は同一。scGPT の結果には影響しない。GEARS ベースラインには影響しうる。
  2. flash-attn 1.0.1 を CUDA 11.7.1 nvcc（NVIDIA runfile を `--noexec` で展開し、ユーザー領域 `/data/rba/cache/04_scGPT/cuda-11.7` に配置。ドライバ・システム変更なし）でビルド。sm_80 cubin を L40S（sm_89）で実行。flash attention を無効化する逸脱は不要だった（GPU 上の動作は smoke で確認予定）。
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

## 5. 原著再現（§6.2 区分: 公式実装の最小限の修正による再現 — 実行待ち）

| 指標（Norman, test 全体 116 条件） | 手法 | 報告値（Supp Table 6） | 再現値 |
|---|---|---|---|
| Pearson_delta | scGPT | 0.583 | 未実行 |
| Pearson_delta | GEARS | 0.547 | 未実行 |
| Pearson_delta | LR | 0.532 | 実行不能（定義未確認） |
| Pearson_delta+de | scGPT | 0.742 | 未実行 |
| Pearson_delta+de | GEARS | 0.715 | 未実行 |
| Pearson_delta+de | LR | 0.697 | 実行不能 |

- 原著は pooled 値のみ報告（SD・反復数なし）。サブグループ別値は同じ予測から算出する（Notebook §8）。
- GEARS のハイパーパラメータ・版は原著に記載なし → cell-gears 0.0.2 既定値（20 epoch, lr 1e-3, batch 32）で再実行し、scGPT と同じ `compute_perturbation_metrics` で評価する。

## 6. Baseline Audit（加法モデル側は実行済み）

適用率（原著のサブグループ定義別）:

| サブグループ | 条件数 | Single 適用（train） | Regression 推定可能（train） | train+val |
|---|---|---|---|---|
| combo_seen0 | 9 | 0 | 0 | 0 / 0 |
| combo_seen1 | 52 | 0 | 0 | 0 / 0 |
| combo_seen2 | 18 | 14 (78%) | 14 (78%) | 18 / 18 |
| unseen_single | 37 | 0 | 0 | 0 / 0 |
| 全体 | 116 | 14 (12%) | 14 (12%) | 18 (16%) |

- combo_seen2 のうち 4 条件（CNN1+UBASH3A, CNN1+ETS2, ETS2+IKZF3, ETS2+MAPK1）は、GEARS の第 2 段階で CNN1・ETS2 の摂動が val に移り、train に観測がない（原著のサブグループ定義と実際の学習観測の不一致）。
- Additive-Regression: train 内部 5-fold CV で λ=0.1（train, train+val とも）。デザイン行列はフルランク（71/71, 79/79）。
- 原著評価関数（`scgpt.utils.compute_perturbation_metrics`）による値（combo_seen2 ∩ 適用可能, train, n=14）:
  Additive-Single: Pearson_delta 0.908 / Pearson_delta+de 0.967；Additive-Regression: 0.901 / 0.970。
  （train+val, n=18: Single 0.912 / 0.966、Regression 0.909 / 0.970。）
- **これらの値は combo_seen2 部分集合上の値であり、原著の pooled（116 条件）報告値とは比較しない。** scGPT・GEARS の同一部分集合上の値は run 完了後に Notebook §11 で再集計する。
- 図: `results/04_scGPT/figures/supp_table6_norman_with_additive.{png,svg}`（現時点では加法モデルのみ。run 完了後に再生成）。

## 7. 暫定 Claim Audit
- 主要比較（判定前に Notebook §2 に記入）: C1（Pearson_delta）, C2（Pearson_delta+de）× combo_seen2 適用可能部分集合（主: train）× Additive-Single / Additive-Regression（別々）。
- 不確かさ: split 1 つ → test 条件単位の対応付き bootstrap（10,000 回）を主、遺伝子クラスター bootstrap を感度解析。seed は条件ごとに平均。
- B* は再実行できた比較手法（GEARS）。LR は再実行不能のため B* に含められない（制約として記録）。
- **判定: 保留**（scGPT 再現値待ち）。原著の pooled の主張そのものは、加法モデルが 116 条件中 14（train）にしか適用できないため、pooled の単位では加法比較できない。

## 8. 問題と対応、未確認事項、ユーザー判断事項
- 問題と対応: nvidia conda channel の CUDA 11.7 が strict priority で解決不能 → runfile 展開の nvcc を使用。jaxlib 0.3.10 が PyPI から削除 → Google jax-releases。scib→rpy2 ビルド不可 → `--no-deps` + import の try/except。推移的依存の非互換 → 追加ピン。データ前処理スクリプト終了時に segfault（exit 139）したが、出力（`cell_graphs.pkl`, 分割 pkl）は書き込み完了後で、分割は独立計算と一致。
- 未確認: LR の定義、Supp Table 6 の run 数・seed、論文使用 GEARS の版と設定、公開 checkpoint と論文使用重みのバイト同一性、著者の対照細胞対応づけ。
- ユーザー判断事項: なし（現時点）。

## 9. 次の作業
1. GPU smoke の結果から 1 epoch 時間・VRAM・RAM を status.json に記入（smoke 成功時は本番 run が自動で連鎖投入される）。
2. scGPT seed 0–2、GEARS seed 0–2 の完了後、`python scripts/papers/04_scGPT/build_notebook.py`（rba-jupyter）→ Notebook を rba-scgpt kernel で再実行し、§5–7 を更新。
