# Resource Plan

最終更新: 2026-12-10（Phase 1: 環境構築を反映）。Phase 0 時点の確認結果は §1、Phase 1 で実施した構築は §0。

## 0. Phase 1 で構築した環境（ユーザー承認済み・実施済み）

| 項目 | 状態 | 詳細 |
|---|---|---|
| 研究用 EBS | **/data にマウント済み** | vol-0d7e441eb9675f00d（`/dev/disk/by-id/nvme-Amazon_Elastic_Block_Store_vol0d7e441eb9675f00d`、現在 nvme1n1）、ext4、LABEL=rba-data、UUID=a7b3e4f4-42be-484d-aa6a-2c25db7cec5f、2.9T（空き 2.8T） |
| fstab | 登録済み | `UUID=a7b3e4f4-... /data ext4 defaults,nofail,x-systemd.device-timeout=10s 0 2`。元の fstab は `/etc/fstab.bak.20261210`。`findmnt --verify` でエラーなし |
| 未マウント時の保護 | 実施済み | マウント前に `/data` に `chattr +i`（未マウント時は root volume 上の `/data` に書き込めない） |
| ディレクトリ | 作成済み | `/data/{conda, rba/{raw,processed,models,runs,cache}, tmp}`（所有者 ubuntu） |
| instance store | 未使用 | nvme2n1 / nvme3n1 には触れていない（指示どおり） |
| NVIDIA ドライバ | **導入済み** | Ubuntu 公式 620-server open kernel module 620.70.06（`nvidia-headless-no-dkms-620-server-open`, `nvidia-utils-620-server`, `linux-modules-nvidia-620-server-open-aws`、ビルド済みモジュール・DKMS なし）。nouveau は GPU にバインドされていなかったため `modprobe nvidia` で**再起動なしに**有効化。次回起動時は nouveau がブラックリストされる（`/lib/modprobe.d/nvidia-graphics-drivers.conf`） |
| GPU 確認 | 済み | `nvidia-smi`: NVIDIA L40S, 46,068 MiB, driver 620.70.06, CUDA UMD 13.5, compute capability 8.9。PyTorch 2.7.1（CUDA runtime 12.6）から認識、4096² 行列積の誤差 4.4e-4（fp32 vs CPU fp64）。記録: `results/env_checks/gpu_check_20261210.txt` |
| CUDA Toolkit（システム） | 導入しない | 各 Conda 環境の CUDA runtime を使う |
| Miniforge | 導入済み | 26.9.4-2（sha256 検証済み）、`/data/conda/miniforge3`。envs_dirs=`/data/conda/envs`、pkgs_dirs=`/data/conda/pkgs`、channel conda-forge, strict priority、base 自動有効化なし。`~/.bashrc` に conda init |
| 共通環境 | 作成済み | `rba-jupyter`（JupyterLab 4.6.7, py3.12）、`rba-additive`（py3.11, numpy 1.26.4, scipy 1.17.1, pandas 2.2.3, sklearn 1.9.1, anndata 0.12.19, scanpy 1.11.5）、`rba-gears-split`（py3.10, cell-gears 0.1.2, torch 2.3.1+cpu, PyG 2.5.3; 分割確認専用）、`rba-gpucheck`（py3.12, torch 2.7.1 CUDA）。定義 `envs/*.yml`、固定版 `envs/*.lock.yml` |
| Notebook kernel | 登録済み | `rba-additive`（`~/.local/share/jupyter/kernels/rba-additive`）。手法別環境は Phase 2 で同様に登録 |
| Jupyter の公開 | しない | 起動は `/data/conda/envs/rba-jupyter/bin/jupyter lab --no-browser --ip=127.0.0.1 --port=8888`、手元から `ssh -L 8888:127.0.0.1:8888 ubuntu@<host>`。token 認証は既定で有効のまま |
| 使用容量（Phase 1 終了時） | 約 22 GB | `/data/conda` 19 GB（本体・4 環境・pkgs キャッシュ）、`/data/rba` 2.5 GB（GEARS Norman）。root 使用 3.6 GB |

### 手法別 Conda 環境の管理方法（Phase 2 以降）
1. `envs/<Method>.yml` に原著のピン留め（Python, PyTorch, CUDA runtime, PyG, 主要ライブラリ）を書く。原著に無い項目は推定せず「未指定」とコメントし、選んだ版と理由を Notebook §4 に記録。
2. `mamba env create -f envs/<Method>.yml`（`CONDA_PKGS_DIRS=/data/conda/pkgs TMPDIR=/data/tmp`）。
3. `conda env export -n <env> --no-builds > envs/<Method>.lock.yml` を commit。
4. `python -m ipykernel install --user --name <env>` で kernel 登録。
5. **注意**: L40S は compute capability 8.9（Ada）。CUDA 10.x / 11.0 系の PyTorch（例: 01 CPA の torch 1.10+cu102）は sm_89 用カーネルを含まず GPU 上で動かない可能性が高い。その場合は「原著環境の再現不能（ハードウェア制約）」として、CUDA 11.8 系への最小限の更新か CPU 実行かを逸脱として記録し、ユーザーに相談する。

## 0a. Phase 2/3 の運用（17 論文並列）

| 資源 | 規則 |
|---|---|
| GPU（L40S ×1、実測 46,068 MiB） | **`scripts/gpu_run.sh` 経由のみ**。`flock /data/rba/locks/gpu.lock` で全体 1 ジョブずつ。tmux セッション `<NN>_<label>` 内で起動（SSH 切断耐性）。キュー記録 `/data/rba/logs/gpu_queue.tsv`、ログ `/data/rba/logs/<NN>_<Method>/<label>.log` |
| Conda 環境作成 | `scripts/conda_create.sh`（`/data/rba/locks/conda.lock` で逐次。共有 pkgs キャッシュの破損防止）。ログ `/data/rba/logs/conda/` |
| CPU スレッド | CPU 処理は 1 プロセス `OMP/MKL/OPENBLAS/NUMEXPR_NUM_THREADS ≤ 4`、GPU ジョブは 8（gpu_run.sh が設定） |
| RAM | 1 論文あたり常用 ≤ 40 GB、例外時も ≤ 100 GB（`free -g` を確認して status.json に記録） |
| ストレージ | `/data` のみ。共有 raw は読み取り専用扱い、論文別に `processed/ runs/ models/ cache/ <NN>_<Method>/` |
| 進捗 | `results/<NN>_<Method>/status.json` → `scripts/update_progress.py` → `docs/progress_table.md` |

GPU を使う論文の実行順は GPU キューへの投入順で決まる。統括エージェントは、軽量な第 1 群（02, 03, 08, 12, 13, 14）が先に投入されるよう、
重い論文（05, 09, 10, 15）の本格学習は所要時間の見積もり後に投入させる。

## 1. 確認された計算環境

| 項目 | 確認結果 |
|---|---|
| インスタンス | **g6e.8xlarge**（ap-northeast-1c） |
| OS / kernel | Ubuntu 26.04.1 LTS / 7.0.0-1021-aws |
| CPU | AMD EPYC 7R13、**16 物理コア / 32 論理コア**（1 socket, 2 threads/core） |
| RAM | **248 GiB**（使用可能 ~244 GiB）、swap なし |
| GPU | **NVIDIA L40S ×1（48 GB VRAM）** を PCIe 上で検出（`lspci`: AD102GL [L40S]） |
| NVIDIA ドライバ | Phase 0 時点では未導入 → Phase 1 で導入（§0） |
| CUDA | 未導入（システム）。Conda 環境ごとに CUDA runtime を入れる方針なら、必要なのはドライバのみ |
| Python | システム Python 3.14.4。pip なし |
| Conda | Phase 0 時点では未導入 → Phase 1 で Miniforge 導入（§0） |
| Jupyter | Phase 0 時点では未導入 → Phase 1 で導入（§0） |
| Docker | 未導入 |
| GitHub | `gh` 認証済み（kokitsuyuzaki）、origin = github.com/kokitsuyuzaki/rba-experiments |

### 1.1 ストレージ

| デバイス | 種別 | 容量 | 状態 | 永続性 |
|---|---|---|---|---|
| nvme0n1p1 → `/` | EBS（root） | 96 GB（空き 94 GB） | ext4, マウント済み | 永続 |
| **nvme1n1** | **EBS** | **2.9 TB** | **ファイルシステムなし（`file -s` → data）、未マウント** | 永続（EBS） |
| nvme2n1 | EC2 Instance Store | 419 GB | ファイルシステムなし、未マウント | **一時**（stop/terminate で消去） |
| nvme3n1 | EC2 Instance Store | 419 GB | ファイルシステムなし、未マウント | **一時** |
| `/tmp` | tmpfs | 125 GB | RAM 上 | 一時 |
| `/dev/shm` | tmpfs | 125 GB | RAM 上 | 一時 |

- 永続ストレージとして実用的に使えるのは現状 root の 94 GB のみ。2.9 TB EBS は未フォーマットのため使えない。
- `/tmp` は RAM を消費する tmpfs なので、大容量ファイルの置き場にしない。

## 2. 必要容量の見積もり（ダウンロード前・概算）

各数値の出典は `docs/literature/NN_*.md` §15–16。「推定」はサブエージェントの計算または類推で、実測ではない。

| ID | データ | 重み・補助 | 中間生成物（推定） | 小計（概算） |
|---|---|---|---|---|
| 01 CPA | cpa_binaries.tar 16.3 GB（Norman h5ad 含むか未確認） | — | 展開 ~20 GB | ~40 GB |
| 02 GEARS | norman.zip 169 MB（+ 367 MB 版, 1.1 GB 版）, GO ~70 MB | ckpt 8.5 MB | cell graph 数 GB | ~5 GB |
| 03 AttentionPert | GEARS Norman 169 MB | SharePoint 補助ファイル（失効） | cell_graphs.pkl 数〜数十 GB（未検証） | ~30 GB |
| 04 scGPT | figshare 2.06 GB | whole-human ckpt（サイズ未確認, 数百 MB 級と推定） | 小 | ~5 GB |
| 05 scFoundation | Norman 614 MB（Adamson 424, Dixit 253 MB） | 重み ~1.43 GB | 学習グラフキャッシュ ~13 GB 以上（推定） | ~20 GB |
| 06 GeneCompass | Norman（再処理版非公開） | 重み（ScienceDB, サイズ未確認）、事前知識ファイル ~0.78 GB | 細胞埋め込み 45–50 GB（RAM 上、推定） | ~60 GB |
| 07 AIDO.Cell | scFoundation の Norman（推定）0.61 GB | 100M 重み 399 MB | 小 | ~3 GB |
| 08 Scouter | GEARS Norman | GenePT 埋め込み ~0.8 GB; Zenodo 4.15 GB | 小 | ~6 GB |
| 09 scLong | GEARS Norman + gears_data（サイズ未確認） | ~1B params ckpt（2–4 GB と推定） | 数 GB | ~10 GB |
| 10 PertAdapt | OneDrive（サイズ未確認） | scFoundation 1.43 GB / AIDO.Cell 0.4 GB | dense cell graph ~13 GB（推定） | ~20 GB |
| 11 TxPert | Zenodo ~2.7 GB（Norman は含まれない） | STRING 39 MB + GO 13 MB | 小 | ~5 GB |
| 共通 | — | — | — | — |
| Conda 環境 | 11 環境 × 5–10 GB（PyTorch+CUDA runtime） | | | ~60–110 GB |
| 結果・ログ | | | 学習チェックポイント（複数 seed/split） | ~100–300 GB |
| **合計** | | | | **約 0.4–0.7 TB** |

- 共有: GEARS 版 Norman（02/03/08/09/11 で共用）、scFoundation 版 Norman（05/07, 10 の一部）は 1 つだけ保持する。
- root（94 GB 空き）では**不足**する。2.9 TB EBS の利用が事実上必須。

## 3. ストレージ構成（Phase 1 で `/data` 部分を実施。instance store は未使用）

| 用途 | 置き場所（案） |
|---|---|
| リポジトリ・Notebook・小さな結果表 | `/home/ubuntu/rba-experiments`（root EBS、Git 管理） |
| 生データ（共有） | `/data/rba/raw/<dataset>/` |
| 論文別前処理済みデータ | `/data/rba/processed/<NN_Method>/` |
| 事前学習済み重み | `/data/rba/models/<model>/` |
| 学習チェックポイント・予測 | `/data/rba/runs/<NN_Method>/<split>/<seed>/` |
| Conda（Miniforge）本体・環境・pkgs キャッシュ | `/data/conda/` |
| 一時ファイル・pip/HF キャッシュ | instance store（`/scratch`）— 消えてよいものに限る |

- `/data` = nvme1n1（2.9 TB EBS）を ext4 でフォーマットし、UUID 指定・`nofail` 付きで `/etc/fstab` に登録する案。
- `/scratch` = nvme2n1（＋ nvme3n1）を ext4 または RAID0 にする案。停止で消えるため永続データは置かない。
- リポジトリ内 `data/ models/ results/` は `/data/rba/...` へのシンボリックリンクとし、`.gitignore` で除外済み。

## 4. 並列実行計画

### 4.1 前提
- **GPU は 1 枚のみ**。11 手法の GPU 学習を同時並列には実行できない。
- 並列化できるのは CPU/IO 主体の作業（文献監査、環境構築、データ取得、前処理、分割生成、加法モデル、評価集計）。
- 加法モデル（Additive-Single/Regression）は CPU のみで計算可能。

### 4.2 資源割り当て（案）

| 作業種別 | 同時実行数 | CPU | RAM | GPU |
|---|---|---|---|---|
| 環境構築（conda solve/download） | 最大 3 | 各 4 スレッド | 各 ~8 GB | — |
| データ取得・前処理・分割生成 | 最大 4 | 各 4 スレッド | 各 ≤40 GB | — |
| 加法モデル・評価 | 最大 4 | 各 2–4 スレッド | 各 ≤20 GB | — |
| GPU 学習・推論 | **1（逐次キュー）** | 8 スレッド | ≤64 GB | L40S 48 GB 占有 |
| 小規模 GPU ジョブの同居（例外） | 最大 2 | 各 4 | 各 ≤32 GB | 合計 VRAM ≤40 GB を事前測定で確認した場合のみ |

- 合計の上限: CPU 28 スレッド（4 スレッドはシステム用に残す）、RAM 200 GB（OOM 回避のため余裕を残す）。
- GPU キューは統括エージェントが管理し、`docs/progress.md` に順番と状態を記録する。

### 4.3 GPU 負荷と実行順（案）
| 区分 | 手法 | 根拠 |
|---|---|---|
| 軽量（〜数時間/run） | 08 Scouter（A40 で 7 分, 0.9 GB）、02 GEARS、03 AttentionPert、01 CPA（≤4 h/split） | 各 §16 |
| 中量 | 04 scGPT、07 AIDO.Cell(100M)、06 GeneCompass（埋め込み生成）、11 TxPert | 各 §16 |
| 重量（1–3 GPU-日/run） | 05 scFoundation（L40S 約 8 h/epoch の第三者報告） | 05 §16 |
| 単一 L40S で実行可否が未確認 | 09 scLong（原著 4 GPU）、10 PertAdapt（推定 4×80 GB） | 09, 10 §16 |

- 軽量手法から着手し、パイプライン（データ→分割→再現→加法）を早期に検証する。
- 09/10 は Phase 2 冒頭で小規模テスト（batch 縮小、勾配累積、bf16、勾配チェックポイント）により VRAM を実測し、
  原著条件を維持できない場合は「計算資源制約による逸脱」として記録・報告する。必要なら GPU 追加の要否をユーザーに相談する（独断で AWS リソースを作成しない）。
- 概算 GPU 時間（原著の seed/split 数を維持した場合、未確認値を含む粗い見積もり）: 軽量群 ~100 h、中量群 ~100–200 h、
  05 scFoundation 単独で 5 run なら ~5–15 日。全体で **単一 GPU 上で数週間規模**。

## 5. システム変更の状況
| 変更 | 状態 |
|---|---|
| NVIDIA ドライバ導入 | 承認・実施済み（2026-12-10） |
| 研究用 EBS のフォーマット・/data マウント | 承認・実施済み（2026-12-10） |
| instance store の利用 | 不要（指示により見送り） |
| Miniforge・Jupyter | 実施済み |
| GPU 追加（09 scLong / 10 PertAdapt が単一 L40S で原著条件を満たせない場合） | 未判断（Phase 2 の VRAM 実測後に相談） |
