# Resource Plan (Phase 0)

Date: 2026-12-10 / 確認方法: `lscpu`, `free -h`, `lspci`, `lsblk`, `df -hT`, `blkid`, `/etc/fstab`, EC2 instance metadata (IMDSv2)
本書はシステム状態の**確認のみ**に基づく。フォーマット・マウント・ドライバ導入等の変更は一切行っていない。

---

## 1. 確認された計算環境

| 項目 | 確認結果 |
|---|---|
| インスタンス | **g6e.8xlarge**（ap-northeast-1c） |
| OS / kernel | Ubuntu 26.04.1 LTS / 7.0.0-1021-aws |
| CPU | AMD EPYC 7R13、**16 物理コア / 32 論理コア**（1 socket, 2 threads/core） |
| RAM | **248 GiB**（使用可能 ~244 GiB）、swap なし |
| GPU | **NVIDIA L40S ×1（48 GB VRAM）** を PCIe 上で検出（`lspci`: AD102GL [L40S]） |
| NVIDIA ドライバ | **未導入**（`nvidia-smi` なし、nvidia カーネルモジュール未ロード、`/usr/local/cuda` なし） |
| CUDA | 未導入（システム）。Conda 環境ごとに CUDA runtime を入れる方針なら、必要なのはドライバのみ |
| Python | システム Python 3.14.4。pip なし |
| Conda | **未導入** |
| Jupyter | **未導入** |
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

## 3. ストレージ構成案（**ユーザー承認待ち。未実施**）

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

## 5. 承認が必要なシステム変更（未実施）

1. **NVIDIA ドライバの導入**（`ubuntu-drivers` 等、sudo・再起動の可能性あり）。GPU 利用の前提。
2. **nvme1n1（2.9 TB EBS）のフォーマットとマウント**（`/data`）。中身は `file -s` で "data"（ファイルシステムなし）を確認済みだが、
   既存データの有無はユーザーに確認すること。
3. **instance store（nvme2n1/nvme3n1）のフォーマットとマウント**（`/scratch`）。
4. **Miniforge（conda/mamba）の導入**と、Jupyter 用の軽量 base 環境。
5. 将来、09/10 が単一 L40S で原著条件を満たせない場合の **GPU 追加**（AWS リソース追加）の是非。
