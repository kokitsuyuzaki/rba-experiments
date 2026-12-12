# 16 SC-MAMBA2 — Phase 2/3 監査報告（原著再現・Baseline Audit・暫定 Claim Audit）

> 担当: 論文別サブエージェント / 日付: 2026-12-10 / 対象: Zhao et al., bioRxiv 10.1101/2024.09.30.615775 (v2), Fig. 4a
> 文献監査: `docs/literature/candidates/C05_SC-MAMBA2.md` / Notebook: `notebooks/16_SC-MAMBA2.ipynb` / 結果: `results/16_SC-MAMBA2/`
> 状態の一次記録は `results/16_SC-MAMBA2/status.json`。

> **現在の状態（2026-12-12 更新）: 原著再現は実行済み。公式実装の最小限の修正を使い、`[PS]` 設定（epochs=1）で学習 seed 0/1/2 の 3 回を実行した（seed 1, 2 は統括了承の追加）。3 seed 平均は報告値を下回り、Seen0/Seen1/Seen2/Average では報告値が 3 seed の範囲（最小〜最大）の外にある。学習乱数だけでは報告値との差を説明できない（実行したが再現できなかった）。**
> 暫定 Claim Audit は全評価単位で確定（Seen2 = 判定不能（再現不能）、それ以外 = 判定不能（加法比較不能））。参考として、同一条件で比べると、両加法モデルは再現 SC-MAMBA2（3 seed 平均、各 seed とも）より有意に良い（§6.3）。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 公式コードの無修正実行 | **実行不能**（import 時に `ModuleNotFoundError: No module named 'scmamba'`。§5.1） |
| 公式実装の最小限の修正による実行 | **実行済み・再現できず**。最小限の修正 13 件（パス 4 件・RBA 出力 2 件を含む。§5.2）、seed 指定 1 件（[rba]）、環境に gcc を追加（§5.2.1）。`[PS]` 設定（epochs=1）で学習 seed 0/1/2 を L40S で完走（各約 70 分）。3 seed 平均は 10 セル中 8 セルで報告値の 18–68%（相対）下。Seen0/1/2 と Average では報告値が 3 seed の範囲外（§5.4） |
| 分割の再生成（cell-gears 0.0.2, GO フィルタなし, seed 1） | **実行済み**。test: Seen0 9 / Seen1 52 / Seen2 18 / Single Unseen 37 |
| Additive-Single / Additive-Regression（原著評価コード） | **実行済み**。Seen2 のみ適用可能（train 14/18、train+val 18/18） |
| 報告値参照比較（Fig. 4a） | **実行済み**（報告値は PDF のベクター図形から機械的に読み取り。§5.3） |
| 暫定 Claim Audit | **確定（暫定）**。Seen2: 判定不能（再現不能）。参考の対応比較（3 seed 平均）では加法モデル 2 種が有意に上回る。Average/Seen0/Seen1/Single Unseen: 判定不能（加法比較不能） |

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

### 5.2.2 GPU 実行 2 回目（smoke → 本番、2026-12-12、rc=0）
- ジョブ `smoke_then_full`（08:35:44–10:08:44Z）。ログ `/data/rba/logs/16_SC-MAMBA2/{smoke_then_full,smoke_inner,full_inner}.log`。出力 `/data/rba/runs/16_SC-MAMBA2/{smoke,full_ps_seed0}/`。
- L40S（sm_89）上で mamba-ssm 2.2.2 の Triton カーネルと causal-conv1d の CUDA カーネルが動作した（gcc 追加後）。
- smoke（学習 120 バッチ + val/test 全件評価）: 1,347 s、最初の 100 バッチは 2,064 ms/batch（Triton autotune を含む）。本番の推定は 1.98 GPU 時間で、6 時間未満なので本番を自動で続けた。
- 本番（`[PS]` 設定そのまま: epochs=1、2,745 バッチ、batch 16、lr 1e-4、bf16 autocast、seed 0）: 学習 1 epoch 3,300 s（定常 1,131 ms/batch）、全体 4,233 s（約 1.2 GPU 時間）。ピーク VRAM 40.7 GB（48 GB に収まり、batch 変更などの逸脱なし）。チェックポイント 278 MB。val `pearson` 0.9898 の epoch 1 モデルを best model として test を評価した（epochs=1 なので選択は実質的に行われない）。
- 学習乱数の反復は当初 1 回（`[PS]` の seed 0）。CUDA の seed は `set_seed` が設定しないため、厳密には再実行で値が変わりうる。
- **追加 seed（統括了承 2026-12-12）**: `full_ps_seed1`（〜14:32:27Z）と `full_ps_seed2`（〜18:43:57Z）。どちらも rc=0 で、`gpu_run.sh` で順に実行した。`[PS]` 設定は変えず、seed だけを `RBA_SEED` で指定した。学習 1 epoch は 3,306 s / 3,300 s、ピーク VRAM は 40.7 GB、val `pearson` は 0.9894 / 0.9905。分割（seed 1）と control 細胞のペアリング（`cell_graphs.pkl` で固定）は 3 seed で共通なので、seed 間の差は学習乱数（初期化しない層・バッチ順序など）による。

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

### 5.4 報告値 vs 再現値（3 学習 seed）
再現値は seed ごとに `deeper_analysis` の出力をサブグループ内で平均したもの（`[PS]` L621–641 と同じ）。Average は 4 サブグループ平均の等重み平均（`[DDP]` `overall_average_` と同じ定義）。表は 3 seed（0, 1, 2）の平均、範囲、SD。ファイルは `results/16_SC-MAMBA2/repro_vs_reported_3seeds.tsv`, `reproduced_subgroup_means_by_seed.tsv`, `reproduced_per_condition_full_ps_seed{0,1,2}.tsv`。

| パネル | 指標 | 報告値（図読み取り） | 再現 3 seed 平均 | 範囲 [最小, 最大] | SD | 差（平均） | 相対差 | 報告値は範囲内か | 順位（平均 / 報告値、4 手法中） |
|---|---|---|---|---|---|---|---|---|---|
| Average | pearson_delta | 0.613 | 0.499 | [0.427, 0.572] | 0.073 | −0.114 | −19% | いいえ | 3 / 1 |
| Average | pearson_delta_de | 0.749 | 0.523 | [0.480, 0.588] | 0.057 | −0.226 | −30% | いいえ | 3 / 1 |
| Seen0 | pearson_delta | 0.591 | 0.446 | [0.327, 0.539] | 0.108 | −0.145 | −25% | いいえ | 4 / 1 |
| Seen0 | pearson_delta_de | 0.843 | 0.267 | [0.163, 0.406] | 0.125 | −0.576 | −68% | いいえ | 4 / 1 |
| Seen1 | pearson_delta | 0.653 | 0.515 | [0.426, 0.588] | 0.082 | −0.138 | −21% | いいえ | 3 / 1 |
| Seen1 | pearson_delta_de | 0.755 | 0.583 | [0.550, 0.642] | 0.052 | −0.173 | −23% | いいえ | 3 / 3 |
| Seen2 | pearson_delta | 0.800 | 0.616 | [0.529, 0.703] | 0.087 | −0.185 | −23% | いいえ | 2 / 1 |
| Seen2 | pearson_delta_de | 0.906 | 0.739 | [0.603, 0.836] | 0.122 | −0.167 | −18% | いいえ | 2 / 1 |
| Single Unseen | pearson_delta | 0.407 | 0.421 | [0.340, 0.462] | 0.070 | +0.013 | +3% | はい | 2 / 3 |
| Single Unseen | pearson_delta_de | 0.492 | 0.503 | [0.444, 0.598] | 0.083 | +0.010 | +2% | はい | 3 / 3 |

- seed 別の値（pearson_delta / pearson_delta_de）は次のとおり。
  - seed 0: Seen0 0.327/0.231, Seen1 0.426/0.550, Seen2 0.616/0.780, Single Unseen 0.340/0.444
  - seed 1: 0.470/0.163, 0.532/0.555, 0.529/0.603, 0.462/0.598
  - seed 2: 0.539/0.406, 0.588/0.642, 0.703/0.836, 0.460/0.467
- 学習乱数による変動は大きい（サブグループ平均の seed 間 SD は 0.05–0.13）。それでも Seen0/Seen1/Seen2/Average の 8 セルでは、報告値が 3 seed の最大値より大きい。報告値に最も近い seed 2 でも、Seen2 は 0.703/0.836（報告 0.800/0.906）、Seen0 の pearson_delta_de は 0.406（報告 0.843）。報告値が 3 seed の範囲に入るのは Single Unseen の 2 セルだけ。→ **報告値との差は、このような学習乱数の変動だけでは説明できない**。ただし seed は 3 本なので、報告値が 1 回の運の良い実行だった可能性を否定はできない（**未確認**）。
- 許容誤差の感度分析（§6.2、3 seed 平均）: 相対差 5% 以内 2/10、10% 以内 2/10、20% 以内 4/10（Single Unseen の 2 セル、Average pearson_delta、Seen2 pearson_delta_de）。報告値には SD・反復の記載が無いので、「報告平均 ± 2SD」の判定はできない。
- 順位: 報告値では SC-MAMBA2 が 10 セル中 8 セルで 1 位。再現値の 3 seed 平均を報告値の比較手法（GEARS/scFoundation/scGPT。いずれも再実行していない）と並べると、1 位のセルは無い。seed ごとの最大値で並べても、1 位になるのは Single Unseen の 2 セルだけ（元々 3 位）。原著の数値・順位・結論（C1「一貫して上回る」、C2「Seen0 で特に優れる」）は再現されなかった（§6.2「実行したが再現できなかった」: 数値・順位・結論）。C2 の根拠である Seen0 pearson_delta_de は報告 0.843 に対し、3 seed 平均 0.267（最大 0.406）。
- 差の原因の候補（いずれも**未確認**）: (a) Fig. 4a は `[DDP]` 設定（30 epoch、非公開の 36 層・1536 次元重み、5 epoch ごとの test 評価）で作られた可能性、(b) 層数の指定（24 層）、(c) 報告値の誤り。(d) 学習乱数は上記のとおり主因とは考えにくい。30 epoch 設定の実行は統括判断で行わない（§8）。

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

### 6.3 原著尺度での比較（Seen2, 同一条件集合, 3 学習 seed）
原著手法の再現値（3 seed）と加法モデルを、同じ test 条件集合・同じ評価コードで比べた。ファイルは `results/16_SC-MAMBA2/paired_comparison_3seeds.tsv`（seed 0 単独の比較は `paired_comparison_full_ps_seed0.tsv` に残す）。
- 不確かさの推定は事前登録（experiment_plan §7.2）どおり: 同一 split 内で SC-MAMBA2 の条件別の値を 3 seed で平均し、その後に条件単位の対応付き bootstrap（10,000 回）。感度解析として遺伝子クラスター bootstrap。
- Δ = M(SC-MAMBA2, 3 seed 平均) − M(加法)。

| 情報範囲 | 加法モデル | 条件 | 指標 | SC-MAMBA2（3 seed 平均） | 加法 | Δ | 95% CI | 遺伝子クラスター 95% CI | seed 別 Δ（0 / 1 / 2） |
|---|---|---|---|---|---|---|---|---|---|
| train（主） | Additive-Single | 14 | pearson_delta | 0.604 | 0.908 | −0.304 | [−0.357, −0.255] | [−0.397, −0.214] | −0.321 / −0.356 / −0.234 |
| train（主） | Additive-Single | 14 | pearson_delta_de | 0.740 | 0.967 | −0.227 | [−0.310, −0.161] | [−0.387, −0.130] | −0.220 / −0.307 / −0.155 |
| train（主） | Additive-Regression | 14 | pearson_delta | 0.604 | 0.901 | −0.297 | [−0.352, −0.247] | [−0.404, −0.212] | −0.314 / −0.350 / −0.228 |
| train（主） | Additive-Regression | 14 | pearson_delta_de | 0.740 | 0.970 | −0.230 | [−0.312, −0.163] | [−0.395, −0.130] | −0.223 / −0.310 / −0.158 |
| train+val（感度） | Additive-Single | 18 | pearson_delta | 0.616 | 0.912 | −0.296 | [−0.341, −0.255] | [−0.375, −0.226] | −0.296 / −0.383 / −0.209 |
| train+val（感度） | Additive-Single | 18 | pearson_delta_de | 0.739 | 0.966 | −0.226 | [−0.294, −0.167] | [−0.366, −0.138] | −0.186 / −0.363 / −0.130 |
| train+val（感度） | Additive-Regression | 18 | pearson_delta | 0.616 | 0.909 | −0.293 | [−0.339, −0.250] | [−0.378, −0.224] | −0.293 / −0.380 / −0.206 |
| train+val（感度） | Additive-Regression | 18 | pearson_delta_de | 0.739 | 0.970 | −0.230 | [−0.300, −0.167] | [−0.368, −0.138] | −0.190 / −0.367 / −0.134 |

- 結果: 両加法モデル・両指標・両情報範囲・両 CI 法で、CI は全体として 0 より小さい（加法モデルが有意に良い）。3 seed すべてで Δ < 0 で、seed ごとに見ても順位は同じ。最も良い seed 2 でも Δ は −0.13 〜 −0.23。
- 不確かさの制約:
  - split は 1 つ、学習 seed は 3 回。
  - CI は seed 平均後の test 条件の標本変動を表す。seed 間の変動は「seed 別 Δ」の幅で示したが、seed が 3 本なので区間推定はしていない。
  - 主要比較以外は多重性を補正していない。
- 比較手法（GEARS/scGPT/scFoundation）は再実行していないので、B* は決められない。
- 報告値参照比較（副次, §6.4、判定には使わない）: Seen2 全 18 条件では、加法モデル（train+val）の 0.912/0.966（Single）と 0.909/0.970（Regression）は、報告値の SC-MAMBA2 0.800/0.906 と全比較手法を点推定で上回る（`fig4a_reported_vs_additive.tsv`）。train のみの加法モデル（14 条件）は報告値（18 条件）と条件集合が違うので、報告値とは並べない。

### 6.4 図
- `results/16_SC-MAMBA2/figures/fig4a_reported_plus_additive.png`（.svg）: Fig. 4a の報告値（図から読み取り）に加法モデル 2 種（train / train+val）を追加。加法モデルの棒は適用可能条件上の平均、誤差棒は条件単位 bootstrap 95% CI（加法モデル自身の値の不確かさのみ）。n/a は適用不能。

![Fig4a + additive](../../results/16_SC-MAMBA2/figures/fig4a_reported_plus_additive.png)

- `fig4a_reported_vs_additive.tsv` には、報告値に加えて RBA の再現値（`SC-MAMBA2 (RBA mean of 3 seeds)`、条件別 3 seed 平均のサブグループ平均）を含めた。
- 順位（同一条件、点推定、Seen2）: 主解析（train, 14 条件）、感度解析（train+val, 18 条件）とも、Additive-Single ≈ Additive-Regression > SC-MAMBA2（再現。3 seed 平均と各 seed のいずれでも）。比較手法は再実行していないので、原著手法群だけの順位（再現値）は付けられない。

## 7. 暫定 Claim Audit
判定は experiment_plan v0.3 §8 に従い、2 つの加法モデルを別々に付ける（`results/16_SC-MAMBA2/claims.tsv`）。

| 主張 | サブグループ | 尺度 | Additive-Single | Additive-Regression |
|---|---|---|---|---|
| C1「SC-MAMBA2 は他手法を一貫して上回り、少なくとも 5% 高い Pearson」（Fig. 4a） | Average | 両指標 | 判定不能（加法比較不能） | 判定不能（加法比較不能） |
| C1 | Seen0 / Seen1 / Single Unseen | 両指標 | 判定不能（加法比較不能）（0/9, 0/52, 0/37） | 同左 |
| C1 | Seen2 | 両指標 | **判定不能（再現不能）**（参考: 同一 14 条件・3 seed 平均で加法モデルが有意に上回る。Δ = −0.304 / −0.227） | **判定不能（再現不能）**（参考: Δ = −0.297 / −0.230、有意） |
| C2「特に両遺伝子とも未学習の 2 遺伝子摂動で優れる」 | Seen0 | 両指標 | 判定不能（加法比較不能）（0/9） | 同左 |

- Seen2 の判定の根拠: experiment_plan §8.3 では「§6.2 で実行不能、または結論が再現されない」場合を判定不能（再現不能）とする。3 seed で見ても、再現値は報告値・順位を再現しなかった（Seen2 では報告値が 3 seed の範囲外。§5.4）。このため機械的に判定不能（再現不能）とした（判定基準は事前登録どおりで、変更していない）。そのうえで、同一条件での対応比較の結果（§6.3、3 seed 平均・各 seed）は、再現した原著手法に対しては「逆転」の条件（加法モデルが有意に優れる）を満たす。この結果は `claims.tsv` の delta/CI/sig_direction/rank_reversal 欄に記録した。点推定の順位逆転は「あり（再現値の 3 seed 平均・各 seed に対して）」。
- Seen2 以外は、加法モデルの適用可能条件が 0 件なので判定不能（加法比較不能）。加えて、これらのサブグループでも原著再現は成り立っていない。
- 「at least 5%」（C1）: 報告値でも Average の scGPT 比は +3.4%/+3.7% にとどまる。再現値ではすべてのサブグループで報告値の比較手法を上回らない。
- 加法モデルと無関係な、報告値どうしの記録（判定ではない）: 読み取り値では Seen1 の pearson_delta_de（GEARS 0.849 > SC-MAMBA2 0.755）と Single Unseen の両指標（scFoundation/scGPT/GEARS が上）で SC-MAMBA2 は最良ではない。Average の pearson_delta は scGPT 比 +0.020（相対 +3.4%）、pearson_delta_de は +0.027（+3.7%）で、本文の「at least 5%」とは一致しない（文献監査 §4 と同じ所見を、より精密な読み取りで確認）。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項
- **問題と対応**
  1. 公式コードは無修正では import できない（§5.1）。最小限の修正 7 件（[fix]）で実行可能にした。再実装は不要だった。
  2. `requirements.txt` の依存関係が自己矛盾（numpy 1.23.2 と chex 0.1.86）。jax 系の固定を外して解決（§2）。
  3. 重みの層数（24）・パラメータ数（72.1M）が `args.json`（12 層）・本文（625M）と一致しない。公開コードの `MambaModel` の属性名とも一致しない。
  4. GPU 実行 1 回目が C コンパイラ不在（Triton JIT）で失敗。環境に gcc 12 を追加して再投入（§5.2.1）。
  5. GPU キューの待ちが長かった（投入から開始まで約 33 時間）。2 回目の実行（2026-12-12）は rc=0 で完了した。
  6. 再現値が報告値を大きく下回った（§5.4）。統括了承で学習 seed を 2 本追加した結果、学習乱数による変動は大きい（SD 0.05–0.13）が、報告値の大半は 3 seed の範囲外で、乱数だけでは説明できなかった。残りの原因は公開物だけでは切り分けられない。
- **未確認事項**: Fig. 4a を生成したスクリプト・重み・epoch・層数（公開版 `[PS]` epochs=1 か `[DDP]` 30 epoch か）/ 比較手法の実行条件 / Supplement の数値表 / v1 の n=138 が何を数えたか / 原著の反復数（記載なし。報告値が 1 回の実行の値かどうか）。
- **統括判断（2026-12-12）**: (a) 学習 seed の追加 2 本（seed 1, 2、各約 1.2 GPU h）を了承。目的は、再現できなかった原因が学習乱数かどうかの確認。`[PS]` 設定は変えず、seed だけを環境変数 `RBA_SEED` で指定する（`apply_minimal_fixes.py` の [rba] 項目、既定は原著どおり 0）。分割 seed（1）と control 細胞のランダムペアリング（`cell_graphs.pkl` 作成時に固定）は 3 seed で共通。(b) `[DDP]` 側の 30 epoch 設定を単一 GPU で行う実行（約 30 GPU h）は**実施しない**（統括判断: GPU 時間の優先順位。Phase 4 以降の候補）。
- **ユーザー判断が必要な事項**: なし。

## 9. 次の作業
1. 本論文の Phase 2/3 作業は完了（3 seed での再現表と暫定 Claim Audit を確定）。統括エージェントの取りまとめを待つ。
2. Phase 4（Metric / Ablation Audit）と 30 epoch 設定の実行（統括判断で今回は実施しない）は、指示があれば行う。
