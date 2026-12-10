# 16 SC-MAMBA2 — Phase 2/3 監査報告（原著再現・Baseline Audit・暫定 Claim Audit）

> 担当: 論文別サブエージェント / 日付: 2026-12-10 / 対象: Zhao et al., bioRxiv 10.1101/2024.09.30.615775 (v2), Fig. 4a
> 文献監査: `docs/literature/candidates/C05_SC-MAMBA2.md` / Notebook: `notebooks/16_SC-MAMBA2.ipynb` / 結果: `results/16_SC-MAMBA2/`
> 状態の一次記録は `results/16_SC-MAMBA2/status.json`。

<!--MODEL_STATUS-->

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 公式コードの無修正実行 | **実行不能**（import 時に `ModuleNotFoundError: No module named 'scmamba'`。§5.1） |
| 公式実装の最小限の修正による実行 | <!--S1--> |
| 分割の再生成（cell-gears 0.0.2, GO フィルタなし, seed 1） | **実行済み**。test: Seen0 9 / Seen1 52 / Seen2 18 / Single Unseen 37 |
| Additive-Single / Additive-Regression（原著評価コード） | **実行済み**。Seen2 のみ適用可能（train 14/18、train+val 18/18） |
| 報告値参照比較（Fig. 4a） | **実行済み**（報告値は PDF のベクター図形から機械的に読み取り。§5.3） |
| 暫定 Claim Audit | <!--S2--> |

## 2. 環境

- Conda 環境 `rba-sc-mamba2`（`envs/16_SC-MAMBA2.yml`, ロック `envs/16_SC-MAMBA2.lock.yml`）。
- 原著 `requirements.txt` に従った主要版: torch 2.1.2（PyPI, CUDA 12.1 ランタイム）, triton 2.1.0, mamba-ssm 2.2.2, causal-conv1d 1.4.0, cell-gears 0.0.2, torch_geometric 2.5.3, torchtext 0.16.2, scgpt 0.2.1, scanpy 1.10.1, anndata 0.10.7, numpy 1.23.2, pandas 2.2.2, scipy 1.13.1。
- 原著との差（逸脱として記録）:
  1. Python 版は原著に記載なし → 3.10（scgpt 0.2.1 が <3.11 を要求、mamba-ssm の cp310 wheel が存在）。
  2. mamba-ssm 2.2.2 / causal-conv1d 1.4.0 はソースビルドせず、公式 GitHub release の prebuilt wheel（`cu122torch2.1cxx11abiFALSE-cp310`）を使用。これは `pip install mamba-ssm==2.2.2` が setup.py 内で torch 2.1 + CUDA 12 環境に対して取得する wheel と同一。**sm_89 向けのソースビルドは行っていない**。L40S（sm_89）での動作は GPU smoke test で確認（§5.2）。
  3. `transformers==4.45.0.dev0`（未リリースの開発版）→ 4.44.2。摂動予測で使われるのは tokenizer モジュールの import のみ。
  4. `flash_attn==1.0.4`, `faiss-gpu==1.7.2` は省略（摂動予測の実行経路で import されない。scgpt は flash_attn を try/except で import し警告のみ）。
  5. `requirements.txt` 自体が整合しない: `chex==0.1.86` は numpy>=1.24.1 を要求するが `numpy==1.23.2` が固定されている（1 回目の環境作成で pip が ResolutionImpossible。ログ `/data/rba/logs/conda/rba-sc-mamba2.attempt1.log`）。numpy 1.23.2 を維持し、jax/flax/chex/optax/orbax-checkpoint の固定を外して resolver に任せた（結果: jax 0.4.30, chex 0.1.7, flax 0.10.2。scgpt→orbax 経由の依存のみで、摂動予測コードは使わない）。
- 単一 GPU 版スクリプト（`reproduce/Fig4_PerturbPred.py`）の `gears` は pip の cell-gears 0.0.2 を使う（リポジトリ同梱の `gears/pertdata.py` は `DistributedSampler` を常に使い、プロセスグループ未初期化の単一 GPU 実行では失敗するため。同梱版の `inference.py` は 0.0.2 と同一: 文献監査 §7）。

## 3. データ

| 項目 | 値 |
|---|---|
| Norman（GEARS Dataverse 6154020） | `/data/rba/raw/gears/norman/perturb_processed.h5ad`（md5 `0b7f5cd203a27ff6e54c242213885ccc`、共有 raw、読み取りのみ）。`/data/rba/processed/16_SC-MAMBA2/data/norman/` にシンボリックリンク |
| shape / dtype / スケール | 91,205 細胞 × 5,045 遺伝子、float32、最大 8.90（log 正規化値。GO フィルタなし = cell-gears 0.0.2 `load()` の挙動）、284 条件 |
| 事前学習重み（Zenodo 14404063） | `best_model.pt` 288,383,696 B, md5 `5a8ae998da2238930e77d414a3e1f33c`（Zenodo API の値と一致）、`args.json`, `vocab.json`（60,694 語 + 特殊トークン = 60,697） |
| 重みの中身 | fp32, 72,075,393 パラメータ。**Mamba 層は 24 層**（`transformer_encoder.layers.0–23`）。`args.json` の `nlayers=12` とは一致しない（args.json は Transformer 由来の設定を残したものとみられる。層数の決定には使われない）。論文 v2 の "over 625 million parameters" とも一致しない |
| 前処理 | 原著どおり処理済み h5ad をそのまま使用（`n_bins=0`、`include_zero_gene="all"`、`max_seq_len=6000 > 5,045` のため遺伝子サンプリングなし）。語彙一致数は smoke test のログで確認（§5.2） |

取得元・ハッシュは `results/16_SC-MAMBA2/provenance.tsv`。

## 4. 分割

- 生成: cell-gears 0.0.2 の `PertData.prepare_split(split="simulation", seed=1)`（既定 `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`）。`[PS]` L135–139 と同じ呼び出し。スクリプト `scripts/papers/16_SC-MAMBA2/make_split.py`、結果 `results/16_SC-MAMBA2/split/`。
  分割 pkl md5 `5827e2df2868e998da60567a51f932ee`（subgroup pkl `66b492317c3a05a89f4dc970c67920c3`）。その後 GPU 実行用に `PertData.load("norman")` を同じディレクトリで完走させ（`cell_graphs.pkl` 5.6 GB, CPU 5 分, 最大 RSS 15 GB）、既存分割が読み込まれることと件数が一致することを確認した。

| set | 条件数 | ctrl | 単独ラベル | 2 遺伝子組合せ | 細胞数 |
|---|---|---|---|---|---|
| train | 138 | 1 | 101 | 36 | 51,283 |
| val | 30 | 0 | 14 | 16 | 8,024 |
| test | 116 | 0 | 37 | 79 | 31,898 |

| test サブグループ（論文表記 / コード名） | 条件数 |
|---|---|
| Seen0 / combo_seen0 | 9 |
| Seen1 / combo_seen1 | 52 |
| Seen2 / combo_seen2 | 18 |
| Single Unseen / unseen_single | 37 |

- 照合: 論文に分割件数の記載は無い（文献監査 §7）。本分割の 9/52/18 は 03 AttentionPert Supp. Table 2 の Split 1、scGenePT 公開 subgroup pickle（9/52/18/37）と一致する（`docs/gears_split_check.md` §5 追記）。
- [v1] §2.3 の「subset (n = 138) of the perturbations」は、本分割の train 条件数 138（ctrl を含む）と一致する（cell-gears 0.1.2 版 seed 1 の train 99+39=138 とも一致するため、どちらを指すかは確定できない。**未確認**）。
- validation の使われ方: `[PS]` は毎 epoch 後に val の `pearson`（生発現の Pearson, `compute_perturbation_metrics`）で best model を選ぶ（L426–454、early stop 10）。ただし `epochs=1` なので選択は実質的に行われない。`[DDP]` は val を記録するだけで選択に使わず、5 epoch ごとに test を評価する（L500–579）。`[PS]` は train/val から `ctrl` 条件を除く（L140–145）。control 細胞は全分割の入力側で使われる（GEARS 0.0.2 `create_cell_graph_dataset` のランダムペアリング）。
- Seen2 の「原著定義」と「train での実際の観測」: Seen2 18 件のうち 4 件（`ETS2+CNN1`, `CNN1+UBASH3A`, `ETS2+MAPK1`, `ETS2+IKZF3`）は、構成遺伝子（ETS2, UBASH3A）の単独摂動も、その遺伝子を含む組合せも train に無い（第 2 段階で val に移った）。SC-MAMBA2 もこれらの遺伝子の摂動を学習時に観測していない。

## 5. 原著再現

### 5.1 公式コードの無修正実行（記録）
<!--S51-->

### 5.2 最小限の修正による実行
<!--S52-->

### 5.3 報告値（Fig. 4a）の読み取り方法
- 数値表は本文に無く、Supplement は未入手（文献監査 §4）。v2 PDF（md5 `8089afb0…`）の p.6 を `pdftocairo -svg` で SVG に変換し、Fig. 4a の棒（塗りつぶし矩形、手法ごとの固有色）の上端座標を機械的に取得した（`scripts/papers/16_SC-MAMBA2/read_fig4a.py`）。図はラスター画像ではなくベクター図形である（p.6 の埋め込み画像はロゴのみ）。
- y 軸の較正: 5 パネルの軸領域（白背景の矩形）はすべて同じ y 範囲（下端 371.67 pt = 0.2、上端 327.35 pt = 1.0、`sharey`）。目盛りラベル 0.2/0.4/0.6/0.8 の位置（11.08 pt 間隔 = 55.405 pt/単位）と一致。
- 精度: 座標は PDF 内の数値そのものなので、読み取り誤差は描画の丸め程度（≪0.001）。ただし**著者の数値そのものではなく図形から逆算した値**である。Average パネルは 4 サブグループ値の単純平均と 0.001 以内で一致した（例: GEARS pearson_delta (0.538+0.563+0.577+0.360)/4 = 0.5095 vs 0.510）。
- 結果（`results/16_SC-MAMBA2/fig4a_reported_values.tsv`）:

| パネル | 指標 | GEARS | scFoundation | scGPT | SC-MAMBA2 |
|---|---|---|---|---|---|
| Average | pearson_delta | 0.510 | 0.486 | 0.593 | 0.613 |
| Average | pearson_delta_de | 0.716 | 0.510 | 0.722 | 0.749 |
| Seen0 | pearson_delta | 0.538 | 0.538 | 0.571 | 0.591 |
| Seen0 | pearson_delta_de | 0.775 | 0.428 | 0.672 | 0.843 |
| Seen1 | pearson_delta | 0.563 | 0.445 | 0.638 | 0.653 |
| Seen1 | pearson_delta_de | 0.849 | 0.481 | 0.770 | 0.755 |
| Seen2 | pearson_delta | 0.577 | 0.540 | 0.745 | 0.800 |
| Seen2 | pearson_delta_de | 0.676 | 0.707 | 0.890 | 0.906 |
| Single Unseen | pearson_delta | 0.360 | 0.423 | 0.417 | 0.407 |
| Single Unseen | pearson_delta_de | 0.564 | 0.423 | 0.557 | 0.492 |

文献監査（目視 ±0.01–0.02）の値と全セルで 0.01 以内で一致した。

### 5.4 報告値 vs 再現値
<!--S54-->

## 6. Baseline Audit

### 6.1 方法
- 加法モデルは `scripts/rba_additive.py`（無変更）を `scripts/papers/16_SC-MAMBA2/eval_additive.py` から呼ぶ。`mode="set"`（SC-MAMBA2 の入力は遺伝子位置ごとの摂動フラグで、guide の順序・位置を区別しない。`A+ctrl` と `ctrl+A` は学習では同一の単独摂動として平均し、評価は原著の条件ラベルどおり別条件として行う）。
- 学習情報範囲: 主解析 = 原著 train（ctrl を含む 138 条件 → 正準化後 107 条件）、感度解析 = train+val（131 条件）。test 発現は一切使わない（`assert_disjoint` で確認）。
- 評価: 原著の評価関数 `gears.inference.deeper_analysis`（cell-gears 0.0.2 = SC-MAMBA2 同梱版と同一）に、test 細胞ごとに加法予測（条件で一定）を並べた配列を渡し、`pearson_delta`（全 5,045 遺伝子）と `pearson_delta_de`（`rank_genes_groups_cov_all` 上位 20）を得て、サブグループ内で `np.mean`（`[PS]` L621–641 と同じ）。評価関数の既知入力テスト: 予測 = 実測で 1.0、予測 = 実測の符号反転 delta で −1.0（`results/16_SC-MAMBA2/check_eval_fn.txt`）。
- Additive-Regression の λ: train 内部 5-fold CV（組合せ条件で fold）で λ=0.1（train, train+val とも）。デザイン行列はフルランク（train 71/71, train+val 79/79）。

### 6.2 適用率（`results/16_SC-MAMBA2/additive/applicability_summary.tsv`）

| サブグループ | test 条件数 | Single 適用（train） | Regression 推定可能（train） | Single / Regression（train+val） |
|---|---|---|---|---|
| Seen0 | 9 | 0 | 0 | 0 / 0 |
| Seen1 | 52 | 0 | 0 | 0 / 0 |
| Seen2 | 18 | 14 (78%) | 14 (78%) | 18 / 18 (100%) |
| Single Unseen | 37 | 0 | 0 | 0 / 0 |
| 計 | 116 | 14 (12%) | 14 (12%) | 18 (16%) |

Seen0 / Seen1 / Single Unseen は構成遺伝子の少なくとも 1 つが学習情報範囲に一度も現れないため、両加法モデルとも適用不能（0 件）→「判定不能（加法比較不能）」。**Fig. 4a の Average パネル（Single Unseen を含む 4 サブグループの等重み平均）は加法モデルでは計算できない**（Seen2 以外の 3 サブグループが 0 件のため）。

### 6.3 原著尺度での比較（Seen2）
<!--S63-->

### 6.4 図
- `results/16_SC-MAMBA2/figures/fig4a_reported_plus_additive.png`（.svg）: Fig. 4a の報告値（図から読み取り）に加法モデル 2 種（train / train+val）を追加。加法モデルの棒は適用可能条件上の平均、誤差棒は条件単位 bootstrap 95% CI（加法モデル自身の値の不確かさのみ）。n/a は適用不能。
<!--S64-->

## 7. 暫定 Claim Audit
<!--S7-->

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項
<!--S8-->

## 9. 次の作業
<!--S9-->
