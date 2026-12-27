# 研究成果物の保存状況（Phase 7 最終確認、2026-12-27）

Phase 7 追加指示 §6「AWS 上の大容量データ・予測・チェックポイント・環境情報など、GitHub に含めない
研究成果物の保存場所、サイズ、チェックサム、復元方法、保存先の永続性を確認する」への回答。
**本フェーズでデータの削除・移動・AWS リソースの変更は一切行っていない（読み取りのみ）。**

## 1. ブロックデバイスの区別

`lsblk` の出力（2026-12-27 取得）:

| デバイス | 容量 | 種別 | マウント | 内容 |
|---|---|---|---|---|
| `nvme0n1` | 100 GB | **EBS（ルート）** | `/`, `/boot`, `/boot/efi` | OS、ホームディレクトリ、Git 作業ツリー |
| `nvme1n1` | 2.9 TB | **EBS（研究用）** | `/data` | 生データ・前処理・モデル・実行結果・conda 環境 |
| `nvme2n1` | 419.1 GB | **instance store（確認済み）** | 未マウント | 未使用。研究データは置いていない |
| `nvme3n1` | 419.1 GB | **instance store（確認済み）** | 未マウント | 未使用。研究データは置いていない |
| `nvme4n1` | 1000 GiB | **EBS（新・研究用）** | 未マウント | **【Phase 7d 追加】`vol05510f0c23797ccf6`。3000 GiB → 1000 GiB 移行の移行先としてユーザーが作成・アタッチ。ファイルシステム未作成。初期化は保留中（下記 §3.2）** |

- `findmnt /data` → `/dev/nvme1n1 ext4 rw,relatime`。**マウント済みであることを確認した。**
- **【Phase 7c 更新】`nvme2n1` / `nvme3n1` の種別は確定した。** `lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT,MODEL`
  の MODEL 列が `Amazon EC2 NVMe Instance Storage` であり（EBS の 2 本は
  `Amazon Elastic Block Store`）、**instance store（エフェメラル）である**。前回「未確認」としていた
  判断は正しかった。いずれにせよ**研究成果物はここに一切置かれていない**ので、
  インスタンス停止による消失リスクはない。
- **【Phase 7c 追加】インスタンス情報**: `i-0b49cbdd1596cc582` / `g6e.8xlarge` /
  リージョン `ap-northeast-1`（EC2 インスタンスメタデータ IMDSv2 から取得。AWS 認証情報は使っていない）。
- **【Phase 7c 追加】このインスタンスには IAM インスタンスプロファイルが付いていない。**
  `http://169.254.169.254/latest/meta-data/iam/security-credentials/` が 404 を返す。
  AWS CLI も boto3 も未インストールで、`~/.aws` も `AWS_*` 環境変数も存在しない。
  **現状このインスタンスから AWS API を呼ぶ手段は一切ない**ため、S3 への退避も EBS スナップショットの
  照会も実行できない（`docs/phase7/backup_report.md`）。

## 2. 容量の内訳（`du -sh`、2026-12-27）

| パス | サイズ | 内容 | Git に入れるか |
|---|---|---|---|
| `/data/rba/processed/` | 91 GB | 論文別前処理データ | 入れない |
| `/data/rba/runs/` | 49 GB | 学習・推論の出力、予測行列、チェックポイント | 入れない |
| `/data/rba/cache/` | 39 GB | 分割・中間キャッシュ | 入れない |
| `/data/rba/models/` | 33 GB | 事前学習済み重み（外部配布物） | 入れない |
| `/data/rba/raw/` | 31 GB | 生データ（外部配布物） | 入れない |
| `/data/rba/logs/` | 1.5 GB | 実行ログ | 入れない |
| `/data/conda/` | 120 GB | conda 環境・パッケージキャッシュ | 入れない（`envs/*.yml` と `*.lock.yml` のみ Git） |
| `/data` 合計 | 363 GB 使用 / 2.9 TB | | |
| リポジトリ `results/` | 589 MB | 集計表・図 | **入れる**（10 MB 超は `.gitignore`） |
| リポジトリ `.git/` | 131 MB | | |
| ルートボリューム `/` | 5.0 GB 使用 / 96 GB | | |

## 3. バックアップの有無

| 対象 | バックアップ | 整合性 |
|---|---|---|
| `results/phase4` ほか（Phase 7 前回の notebook 再実行時） | `/data/tmp/phase7_backup/`（581 MB） | 前回フェーズで取得。内容は当時の作業用コピー |
| `results/phase5`（本フェーズの notebook 24 再実行時） | `/data/tmp/phase7b_backup/`（1.5 MB） | 再実行後にバイト単位で一致を確認済み（`docs/phase7/notebook_rerun_2.md`） |
| `/data/rba/` 全体（生データ・モデル・予測・チェックポイント） | **存在しない** | — |
| `/data/conda/` | **存在しない** | — |
| EBS スナップショット | **未確認** | AWS API を呼ぶ手段がこのインスタンスに無い（下記） |
| S3 への退避 | **未実施（Phase 7c で準備完了、実行は IAM ロール待ち）** | `docs/phase7/backup_report.md` |

**したがって、`/data`（2.9 TB EBS, `nvme1n1`）が依然として唯一のコピーである。**

### 3.1 【Phase 7c】独立バックアップの準備状況（2026-12-27）

ユーザーの承認（2026-12-27）: **保存先は本人の AWS アカウント内の非公開 S3 バケット（新規作成可）、
リージョン `ap-northeast-1`、対象は `/data/rba` 全体（260.0 GB / 22,478 ファイル）。**

| 作業 | 状態 |
|---|---|
| 保存対象の棚卸し・除外根拠・機密情報の確認 | **完了**（`docs/phase7/backup_report.md` §2） |
| マニフェスト（相対パス・サイズ・mtime・SHA-256・symlink・空ディレクトリ） | **完了**（`/data/tmp/phase7c_backup/`） |
| 全 22 conda 環境の explicit 仕様・pip freeze・版情報 | **完了**（`manifest/env_specs/`） |
| バケット作成・転送・全数検証・復元テストのスクリプト | **完了**（`scripts/phase7c/01`〜`04`） |
| 費用見積もり | **完了**（月 約 $6.0–6.5。ただし東京リージョンの単価は未確認） |
| **S3 への転送** | **未実行。** このインスタンスには IAM インスタンスプロファイルが無く（メタデータ 404）、AWS CLI も boto3 も `~/.aws` も `AWS_*` も存在しないため、AWS API を呼べない |

**ユーザーに実施してもらうこと**: `scripts/phase7c/iam_policy_rba_backup.json` の内容で IAM ポリシーと
ロールを作り、インスタンス `i-0b49cbdd1596cc582` にアタッチする（再起動不要、長期アクセスキーは作らない）。
手順は `docs/phase7/backup_report.md` §4.1。

### 3.2 【Phase 7d】研究用 EBS の移行（3000 GiB → 1000 GiB）— 保留中

ユーザー指示（2026-12-27）により、S3 バックアップより先にディスク容量と維持費の削減に着手した。
同一 AZ（`ap-northeast-1c`）に 1000 GiB gp3（`vol05510f0c23797ccf6`）を作成・アタッチ済み。

**移行は開始していない。** 初期化の直前に新 EBS の中身を確認したところ、
**先頭・末尾 4 KiB を除く約 1000 GiB 全域が圧縮できない一様乱数で埋まっており、空ではなかった**
（新規作成の gp3 は全域ゼロで読めるのが EBS の仕様）。素性が確認できるまで初期化もコピーも行わない。
詳細と確認方法は `docs/phase7/ebs_migration_report.md` §3、
ChatGPT への質問文は `docs/phase7/ebs_new_volume_question.md`。

| 項目 | 状態 |
|---|---|
| 旧 EBS `vol0d7e441eb9675f00d`（3000 GiB） | **`/data` にマウントされたまま無傷。唯一の原本** |
| 新 EBS `vol05510f0c23797ccf6`（1000 GiB） | アタッチ済み・未初期化・未マウント |
| fstab 退避 | `/home/ubuntu/fstab.before-migration`（root ボリューム上）と `/data/tmp/phase7c_backup/fstab.before-migration` |
| 移行スクリプト | `scripts/phase7d/01`〜`05`（初期化は `RBA_CONFIRM_FORMAT` が無いと中止する） |
| 旧 EBS の切り離し・削除 | **行っていない。** 全数検証の結果をユーザーに示し、別途明示承認を得た後にのみ判断する | この EBS ボリュームを削除すると、
生データ（外部から再取得可能）、前処理データ・学習済み重み・予測行列（再計算に GPU 259.9 時間相当）は
失われる。GitHub 上には集計表・図・コード・環境定義のみが存在する。

## 4. 復元可能性

| 成果物 | 復元方法 | 必要資源 |
|---|---|---|
| 生データ | 公開リポジトリから再取得（GEO GSE133344 ほか。取得元は `docs/resource_plan.md` と `results/phase4/learning_curve/dataset_inventory.tsv` に記録） | ネットワークのみ |
| conda 環境 | `envs/<name>.yml` / `<name>.lock.yml` から `mamba env create -f` | CPU・ネットワーク |
| 前処理データ | 各 Notebook の前処理セルを再実行 | CPU（一部 GPU 不要） |
| 学習済みモデル・予測行列 | 各論文の Notebook を再実行 | **GPU 約 260 時間**（`scripts/gpu_run.sh` 経由） |
| 集計表・図・原稿 | Git から clone するだけ | なし |

**チェックサム**: `/data/rba/` 配下の大容量ファイル全体のチェックサム一覧は作成していない（未実施）。
本フェーズで差分検証に用いたのは `results/phase5` の md5 比較のみである。全体のマニフェスト作成は
S3 退避を実行する段階で行うのが適切であり、その時点でユーザーの承認を得る。

## 5. GPU インスタンス停止に向けて残っている作業

1. **投稿先の確定と原稿の最終化** — 現時点では投稿していない。追加の GPU 計算が必要になる可能性は、
   M-8 の「02/03/04/08/13/15/16 の `combo_seen2` における自己単独基準」（24〜26 GPU 時間）だけである。
   これを実施しない場合、GPU は不要になる。
2. **S3 退避の対象選定** — `/data/rba/runs/`（49 GB）と `/data/rba/processed/`（91 GB）のうち、
   再計算に GPU を要するもの（`runs/`）が優先。`raw/` と `models/` は外部から再取得できるため退避不要。
   `cache/` は再生成可能。
3. **ユーザーの承認** — EBS の縮小・S3 への退避・インスタンスの終了は、`memory/rba-aws-cost-exit-plan.md`
   のとおり各段階で改めて明示的な承認を得る。**本フェーズでは一切実行していない。**
