# 16 SC-MAMBA2 — Phase 2/3 監査報告（原著再現・Baseline Audit・暫定 Claim Audit）

> 担当: 論文別サブエージェント / 日付: 2026-12-10 / 対象: Zhao et al., bioRxiv 10.1101/2024.09.30.615775 (v2), Fig. 4a
> 文献監査: `docs/literature/candidates/C05_SC-MAMBA2.md` / Notebook: `notebooks/16_SC-MAMBA2.ipynb` / 結果: `results/16_SC-MAMBA2/`
> 状態の一次記録は `results/16_SC-MAMBA2/status.json`。

> **現在の状態: 原著再現（GPU）は未実行で、GPU キュー待ち**（`gpu_run.sh 16_SC-MAMBA2 smoke_then_full`、tmux `16_smokefull`、ログ `/data/rba/logs/16_SC-MAMBA2/smoke_then_full.log`）。
> CPU 側の作業（環境・分割・加法モデル・報告値参照比較・修正パッチ・CPU での読み込み確認）は完了。モデルの数値が得られたら §5.2, §5.4, §6.3, §7 を更新する。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 公式コードの無修正実行 | **実行不能**（import 時に `ModuleNotFoundError: No module named 'scmamba'`。§5.1） |
| 公式実装の最小限の修正による実行 | **準備完了・GPU 実行待ち**。最小限の修正 13 件（パス 4 件・RBA 出力 2 件を含む。§5.2）を適用し、CPU ではデータ読み込み・分割・語彙対応・モデル構築・重み読み込み（strict）まで通ることを確認。GPU smoke test → 本番（`[PS]` 設定, epochs=1）を 1 つのキュー枠で投入済み |
| 分割の再生成（cell-gears 0.0.2, GO フィルタなし, seed 1） | **実行済み**。test: Seen0 9 / Seen1 52 / Seen2 18 / Single Unseen 37 |
| Additive-Single / Additive-Regression（原著評価コード） | **実行済み**。Seen2 のみ適用可能（train 14/18、train+val 18/18） |
| 報告値参照比較（Fig. 4a） | **実行済み**（報告値は PDF のベクター図形から機械的に読み取り。§5.3） |
| 暫定 Claim Audit | **一部のみ**。Seen0/Seen1/Single Unseen/Average は「判定不能（加法比較不能）」で確定。Seen2 は原著再現待ちで判定保留（報告値参照比較のみ実施） |

## 2. 環境

- Conda 環境 `rba-sc-mamba2`（`envs/16_SC-MAMBA2.yml`, ロック `envs/16_SC-MAMBA2.lock.yml`）。
- 原著 `requirements.txt` に従った主要版: torch 2.1.2（PyPI, CUDA 12.1 ランタイム）, triton 2.1.0, mamba-ssm 2.2.2, causal-conv1d 1.4.0, cell-gears 0.0.2, torch_geometric 2.5.3, torchtext 0.16.2, scgpt 0.2.1, scanpy 1.10.1, anndata 0.10.7, numpy 1.23.2, pandas 2.2.2, scipy 1.13.1。
- 原著との差（逸脱として記録）:
  1. Python 版は原著に記載なし → 3.10（scgpt 0.2.1 が <3.11 を要求、mamba-ssm の cp310 wheel が存在）。
  2. mamba-ssm 2.2.2 / causal-conv1d 1.4.0 はソースビルドせず、公式 GitHub release の prebuilt wheel（`cu122torch2.1cxx11abiFALSE-cp310`）を使用。これは `pip install mamba-ssm==2.2.2` が setup.py 内で torch 2.1 + CUDA 12 環境に対して取得する wheel と同一。**sm_89 向けのソースビルドは行っていない**。L40S（sm_89）での動作は GPU smoke test で確認（§5.2）。
  3. `transformers==4.45.0.dev0`（未リリースの開発版）→ 4.44.2。摂動予測で使われるのは tokenizer モジュールの import のみ。
  4. `flash_attn==1.0.4`, `faiss-gpu==1.7.2` は省略（摂動予測の実行経路で import されない。scgpt は flash_attn を try/except で import し警告のみ）。
  5. `requirements.txt` 自体が整合しない: `chex==0.1.86` は numpy>=1.24.1 を要求するが `numpy==1.23.2` が固定されている（1 回目の環境作成で pip が ResolutionImpossible。ログ `/data/rba/logs/conda/rba-sc-mamba2.attempt1.log`）。numpy 1.23.2 を維持し、jax/flax/chex/optax/orbax-checkpoint の固定を外して resolver に任せた（結果: jax 0.4.30, chex 0.1.7, flax 0.10.2。scgpt→orbax 経由の依存のみで、摂動予測コードは使わない）。
  6. conda-forge `gcc=12` を環境に追加（Triton JIT 用の C コンパイラ。ホストに無いため。原著の requirements には無いが計算結果には影響しない。§5.2.1）。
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
環境 `rba-sc-mamba2`、作業コピー `/data/rba/runs/16_SC-MAMBA2/asis/SC-MAMBA2`（7f169a1 無修正）で `reproduce/Fig4_PerturbPred.py` を実行:

| 実行 | 結果 |
|---|---|
| `python reproduce/Fig4_PerturbPred.py`（cwd = リポジトリ直下） | `ModuleNotFoundError: No module named 'scmamba'`（L25 `from scmamba.model import MambaGenerator`） |
| 同上 + `PYTHONPATH=<repo>` | 同じ（パッケージ名は `scmamba2`） |
| `import scmamba2`（パッケージ単体） | `ModuleNotFoundError: No module named 'scmamba'`（`scmamba2/preprocess.py` L10 `from scmamba import logger`） |

さらに L5 で `CUDA_VISIBLE_DEVICES='4'` を固定、L45 の重みパスは社内 NAS（`/mnt/nas/...exp20-SC-MAMBA-24-BI-Smart-Flip-Share-Wholebody-2023-epoch6`）で、公開されていない。→ **無修正では実行不能**（§6.2「実行不能」の理由: コードの不備）。

import を直した後に順に現れる（または現れることを確認した）不備:

| # | 箇所 | 不備 | 確認方法 |
|---|---|---|---|
| 1 | `generation_model.py` L13–18, L78 | `ClsDecoder` を import せずに `MambaGenerator.__init__` で使用 → `NameError` | CPU で構築して確認 |
| 2 | `[PS]` L199–205 | `MambaGenerator(ntokens, embsize, nhead, d_hid, nlayers, …)`: 第 3 引数は `mamba_layer` なので Mamba 層数 = nhead = 8。重みは 24 層のため、prefix 読み込み後の strict `load_state_dict` が `Unexpected key(s): transformer_encoder.layers.8…` で失敗（`[DDP]` も同じ） | CPU で確認（`scripts/papers/16_SC-MAMBA2/check_weight_load.py`） |
| 3 | `generation_model.py` L100 | `_encode` が未定義の `self.mamba_encoder` を呼ぶ（定義は `self.transformer_encoder` L69）→ 最初の forward で `AttributeError` | コード読解（定義が無いことは自明） |
| 4 | `generation_model.py` L225–235 | `pred_perturb` が `forward()` に無い `CLS/CCE/MVC/ECS` を渡す → val/test 評価で `TypeError` | コード読解 |
| 5 | `[PS]` L247, L341 ほか | `wandb` を import も init もせずに使用 → `NameError` | コード読解 |
| 6 | `[PS]` L363, L480 | 型注釈に未定義の `TransformerGenerator` → 関数定義時に `NameError` | コード読解 |

所見: 「未定義の `mamba_encoder`」は、エンコーダ本体（`mambaformer`）が `transformer_encoder` という名前で定義されているのに `_encode` が別名で参照しているもので、再実装は不要だった。重みのキー名（`transformer_encoder.layers.*`）と `load_param_prefixs` も `transformer_encoder` で一致しており、名前の修正だけで事前学習済み BiMamba 24 層が読み込まれる。一方、公開されている事前学習用クラス `MambaModel` は `self.mamba_encoder` を使い（`model.py` L157）、重みのキー名と一致しない。公開重みは公開コードの `MambaModel` で作られたものではない（別版のコード）とみられる（**未確認**）。

### 5.2 最小限の修正による実行
修正は作業コピー（`/data/rba/runs/16_SC-MAMBA2/work/SC-MAMBA2`）にのみ適用。適用スクリプト `scripts/papers/16_SC-MAMBA2/apply_minimal_fixes.py`、diff `scripts/papers/16_SC-MAMBA2/patches/{Fig4_PerturbPred,generation_model,preprocess}.diff`。

| 区分 | 内容 |
|---|---|
| [path] | `CUDA_VISIBLE_DEVICES='4'` を削除 / 重みパス → `/data/rba/models/16_SC-MAMBA2`（Zenodo 公開版）/ `save_dir` を環境変数で指定 / `PertData("./data")` → `/data/rba/processed/16_SC-MAMBA2/data`（分割ファイルの衝突回避） |
| [fix] | import 名 `scmamba`→`scmamba2`（スクリプトと `preprocess.py`）/ `ClsDecoder` の import 追加 / `self.mamba_encoder`→`self.transformer_encoder` / `pred_perturb` から未対応の 4 引数を削除 / `import wandb; wandb.init(mode="disabled")` / 型注釈 `TransformerGenerator`→`MambaGenerator` / **Mamba 層数を 24 に**（nhead が位置引数で渡されていた。24 は重みの層数と、原著の重みパス名 "SC-MAMBA-24-BI" に基づく） |
| [rba] | smoke test 用の学習バッチ数上限（環境変数、本番では未設定）/ test 予測・`deeper_res`・subgroup の保存、ピーク VRAM のログ（評価・学習には影響しない） |

- 実装の由来: **公式実装の最小限の修正**。ただし層数 24 の指定は「位置引数の取り違えの修正」と判断したもので、原著の Fig. 4a 実行時の層数を直接確認したものではない（公開重みが 24 層である以上、これ以外の値では公開重みを読み込めない）。
- 実行設定は `[PS]` のまま: epochs=1, batch 16, lr 1e-4, Adam, StepLR(γ=0.9), dropout 0, bf16 autocast, seed 0（`set_seed` は CUDA seed を設定しない）、val `pearson` による best model 選択、early stop 10、`ctrl` 条件を train/val から除外。`[DDP]`（30 epoch、val 選択なし、5 epoch ごとに test 評価、非公開の 36 層 1536 次元モデル）は再現対象にしない（重みが非公開で、test による選択のリスクがある設定。§8）。
- CPU での確認（GPU を隠して実行, `/data/rba/logs/16_SC-MAMBA2/cpu_dryrun.log`）: 分割の読み込み（9/52/18/37）、`ctrl` 除外、dataloader 作成、**語彙一致 4,547/5,045 遺伝子**（498 遺伝子は `<pad>` に写像）、モデル構築まで通過。重みの読み込みは CUDA 上で保存された重みのため CPU では停止（GPU 実行時は問題にならない）。24 層での strict 読み込みは別途 CPU で成功（201/210 キー; `decoder`, `mvc_decoder` は prefix 外で読み込まれない = 原著どおり）。
- GPU 実行: `scripts/papers/16_SC-MAMBA2/smoke_then_full.sh` を 1 つのキュー枠で投入。(1) smoke（学習 120 バッチ、val/test 評価は全件）で ms/batch を実測し、(2) 本番の推定が 6 GPU 時間未満なら `[PS]` 設定の本番を続けて実行（6 時間以上なら自動停止して統括エージェントに了承を求める）。机上見積もり: 学習 ~2,700 バッチ（ctrl 除外後の train 約 4.4 万細胞 / 16）、合計 1–2 GPU 時間程度（未実測）。
- mamba-ssm 2.2.2 の sm_89 での動作は **未確認**（smoke test で確認する）。prebuilt wheel は sm_80 系の SASS を含むとみられ、Ada（sm_89）は同じメジャー世代として実行可能な見込みだが、実測前に断定しない。

### 5.2.1 GPU 実行 1 回目の失敗と対応（2026-12-10）
- `smoke_then_full`（23:48–23:50Z, ログ `/data/rba/logs/16_SC-MAMBA2/smoke_then_full.attempt1_noCC.log`, `smoke_inner.attempt1_noCC.log`）は **rc=1**。L40S（`torch 2.1.2+cu121`, capability (8, 9)）上で、分割・dataloader・語彙対応（4,547/5,045）・24 層重みの読み込みまでは成功し、最初の学習 forward で失敗した。
- 原因: mamba-ssm 2.2.2 の Mamba2 は Triton カーネル（`ssd_combined.py` → `_chunk_cumsum_fwd_kernel`）を初回に JIT コンパイルする。Triton 2.1 はこの際、C ランチャー（stub）をホストの C コンパイラでビルドするが、ホストに `gcc`/`cc` が無く `RuntimeError: Failed to find C compiler. Please specify via CC environment variable.`（`triton/common/build.py` L73）となった。原著コードや設定の問題ではなく、実行環境の不足。
- 対応（**実験条件は変更しない**）: conda 環境 `rba-sc-mamba2` に conda-forge `gcc=12` を追加し（環境内のみ。システムへの変更なし。`envs/16_SC-MAMBA2.yml` と lock を更新、ログ `/data/rba/logs/conda/rba-sc-mamba2.gcc.log`）、`run_fig4.sh` で `CC=<env>/bin/gcc` を指定した。torch / numpy などの版は変わっていない（確認済み）。Triton と同じ形の stub（`cuda.h` + `Python.h`, `-lcuda`）が環境の gcc でビルドできることを CPU 上で確認した。
- 同じ `smoke_then_full` を `gpu_run.sh` で再投入（tmux `16_smokefull2`）。full の自動投入条件（推定 6 GPU 時間未満）は従来どおり。
- これにより、L40S（sm_89）上で CUDA 初期化と重み読み込みは確認できたが、Mamba2 カーネルの実行（sm_89 での動作）はまだ確認できていない。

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
**未実行（GPU キュー待ち）**。報告値（§5.3）と比較する再現値は、本番完了後に `claim_audit.py` で `results/16_SC-MAMBA2/reproduced_subgroup_means_full_ps_seed0.tsv` に出力し、本節と Notebook §8 を更新する。
注意: 公開スクリプト・公開重みが Fig. 4a を生成したものと同一かは確認できない（`[PS]` は epochs=1、`[DDP]` は 30 epoch で別の非公開重み）。再現値が報告値と異なっても、どちらの原因か（設定の違いか、報告値の誤りか）は切り分けられない。比較手法（GEARS, scGPT, scFoundation）の実行条件は記載が無く、本フェーズでは再実行しない（報告値のみ）。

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
原著手法の再現値が未取得のため、現時点では**報告値参照比較（副次, experiment_plan §6.4）**のみ。主判定には使わない。

| 手法 | 条件集合 | n | pearson_delta | pearson_delta_de | 出典 |
|---|---|---|---|---|---|
| GEARS | Seen2 全 18 | 18 | 0.577 | 0.676 | 報告値（図読み取り） |
| scFoundation | 同上 | 18 | 0.540 | 0.707 | 報告値（図読み取り）。データ版・分割は不明 |
| scGPT | 同上 | 18 | 0.745 | 0.890 | 報告値（図読み取り） |
| SC-MAMBA2 | 同上 | 18 | 0.800 | 0.906 | 報告値（図読み取り） |
| Additive-Single（train） | Seen2 のうち適用可能 14 | 14 | 0.908 [0.882, 0.932] | 0.967 [0.955, 0.978] | RBA |
| Additive-Regression（train, λ=0.1） | 同上 14 | 14 | 0.901 [0.874, 0.928] | 0.970 [0.954, 0.983] | RBA |
| Additive-Single（train+val, 感度） | Seen2 全 18 | 18 | 0.912 [0.890, 0.933] | 0.966 [0.955, 0.975] | RBA |
| Additive-Regression（train+val, 感度） | Seen2 全 18 | 18 | 0.909 [0.884, 0.932] | 0.970 [0.955, 0.982] | RBA |

（[ ] は加法モデル自身の条件単位 bootstrap 95% CI。報告値には不確かさの情報が無い。`results/16_SC-MAMBA2/fig4a_reported_vs_additive.tsv`）

- 主解析（train のみ）の加法モデルは Seen2 の 14 条件でしか定義されず、報告値（Seen2 全 18 条件の平均）と**同じ条件集合ではない**。experiment_plan §8.3 の規則により、この組み合わせから順位逆転を主張しない。
- 感度解析（train+val）は Seen2 の全 18 条件を覆い、報告値と同じ条件集合での比較になる（ただし再生成した分割が原著の分割と同一である確認は、件数の一致まで）。点推定では両加法モデルとも、報告された SC-MAMBA2（0.800 / 0.906）と全比較手法を両指標で上回る。ただし (a) 加法モデルは val の単独摂動（ETS2, UBASH3A）を使っており、`[PS]` の SC-MAMBA2 はそれらの発現を学習に使っていない（val は best model 選択のみ）、(b) 報告値は図からの逆算で反復・CI が無い、(c) 公開コードが報告値を生成した設定か不明、のため**判定には使わない**。
- 原著手法と加法モデルの対応比較（同一 14 / 18 条件、対応付き bootstrap と遺伝子クラスター bootstrap）は、再現値が得られたら `claim_audit.py` で実行する（スクリプト準備済み）。

### 6.4 図
- `results/16_SC-MAMBA2/figures/fig4a_reported_plus_additive.png`（.svg）: Fig. 4a の報告値（図から読み取り）に加法モデル 2 種（train / train+val）を追加。加法モデルの棒は適用可能条件上の平均、誤差棒は条件単位 bootstrap 95% CI（加法モデル自身の値の不確かさのみ）。n/a は適用不能。

![Fig4a + additive](../../results/16_SC-MAMBA2/figures/fig4a_reported_plus_additive.png)

- 順位（報告値 + 加法モデル、点推定、Seen2 のみ）: 加法モデル（train+val, 全 18 条件）> SC-MAMBA2 > scGPT > GEARS/scFoundation（両指標）。**同一条件・同一情報範囲での比較ではない**ため、順位の変化としては記録しない（再現値が得られた後に同一条件で再集計する）。

## 7. 暫定 Claim Audit
判定は experiment_plan v0.3 §8 に従い、2 つの加法モデルを別々に付ける（`results/16_SC-MAMBA2/claims.tsv`）。

| 主張 | サブグループ | 尺度 | Additive-Single | Additive-Regression |
|---|---|---|---|---|
| C1「SC-MAMBA2 は他手法を一貫して上回り、少なくとも 5% 高い Pearson」（Fig. 4a） | Average | 両指標 | 判定不能（加法比較不能） | 判定不能（加法比較不能） |
| C1 | Seen0 / Seen1 / Single Unseen | 両指標 | 判定不能（加法比較不能）（0/9, 0/52, 0/37） | 同左 |
| C1 | Seen2 | 両指標 | **判定保留**（原著再現が未実行。適用 14/18） | **判定保留**（同左） |
| C2「特に両遺伝子とも未学習の 2 遺伝子摂動で優れる」 | Seen0 | 両指標 | 判定不能（加法比較不能）（0/9） | 同左 |

- Seen2 以外は、モデルの再現結果にかかわらず加法モデルの適用可能条件が 0 件なので、上の判定は確定（暫定 Claim Audit の範囲で）。
- 加法モデルと無関係な、報告値どうしの記録（判定ではない）: 読み取り値では Seen1 の pearson_delta_de（GEARS 0.849 > SC-MAMBA2 0.755）と Single Unseen の両指標（scFoundation/scGPT/GEARS が上）で SC-MAMBA2 は最良ではない。Average の pearson_delta は scGPT 比 +0.020（相対 +3.4%）、pearson_delta_de は +0.027（+3.7%）で、本文の「at least 5%」とは一致しない（文献監査 §4 と同じ所見を、より精密な読み取りで確認）。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項
- **問題と対応**
  1. 公式コードは無修正では import できない（§5.1）。最小限の修正 7 件（[fix]）で実行可能にした。再実装は不要だった。
  2. `requirements.txt` の依存関係が自己矛盾（numpy 1.23.2 と chex 0.1.86）。jax 系の固定を外して解決（§2）。
  3. 重みの層数（24）・パラメータ数（72.1M）が `args.json`（12 層）・本文（625M）と一致しない。公開コードの `MambaModel` の属性名とも一致しない。
  4. GPU 実行 1 回目が C コンパイラ不在（Triton JIT）で失敗。環境に gcc 12 を追加して再投入（§5.2.1）。
  5. GPU キューが混雑しており（キュー待ち 30 件超、先行ジョブ 02_GEARS main_5seeds 約 3.3 h）、smoke test がまだ始まっていない。
- **未確認事項**: Fig. 4a を生成したスクリプト・重み・epoch・層数（公開版 `[PS]` epochs=1 か `[DDP]` 30 epoch か）/ 比較手法の実行条件 / Supplement の数値表 / v1 の n=138 が何を数えたか / L40S（sm_89）での mamba-ssm prebuilt wheel の動作（smoke で確認予定）/ 学習乱数による変動（`[PS]` は seed 0 の 1 回のみ。原著も反復の記載なし）。
- **ユーザー判断が必要な事項**: なし（現時点）。ただし本番の推定が 6 GPU 時間を超えた場合は自動停止し、統括エージェントの了承を求める。`[DDP]` 設定（30 epoch、test を 5 epoch ごとに評価）での追加実行は、重みが非公開で test 選択のリスクがあるため行わない方針（必要なら別途承認）。

## 9. 次の作業
1. GPU ジョブ `smoke_then_full` の完了を待つ（`/data/rba/logs/16_SC-MAMBA2/smoke_then_full.log` の `# end:`）。smoke の結果（sm_89 での動作、ms/batch、ピーク VRAM）を status.json の `gpu_estimate` に記録。
2. 本番完了後: `python scripts/papers/16_SC-MAMBA2/claim_audit.py /data/rba/runs/16_SC-MAMBA2/full_ps_seed0 results/16_SC-MAMBA2 full_ps_seed0`（再現値の集計、加法モデルとの対応比較と CI）→ `compare_reported.py results/16_SC-MAMBA2 results/16_SC-MAMBA2/reproduced_per_condition_full_ps_seed0.tsv`（図の更新）→ `build_notebook.py` と Notebook の再実行 → 本報告書 §5.4, §6.3, §7 を更新。
3. 再現値と報告値の差、順位、C1 の「5%」の成否を §6.1 の記録項目で整理し、Seen2 の Claim Audit を付ける。
