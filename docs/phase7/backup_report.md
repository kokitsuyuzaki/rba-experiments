# Phase 7c — 解析成果物の独立バックアップ

- 作業日: 2026-12-27
- 対象コミット: `9f883b8`（Phase 7b）→ 本フェーズのコミットで更新
- **状態: 未完了。** 棚卸し・マニフェスト・転送/検証スクリプト・費用見積もりは完了したが、
  **S3 への転送そのものは実行していない。** 理由は §4（このインスタンスから AWS API を呼ぶ手段が無い）。
- **元データは一切変更・削除していない。AWS インスタンスの停止・終了、EBS の削除・縮小・再フォーマットも
  行っていない。**

## 1. 現状（実測、2026-12-27）

### 1.1 ブロックデバイス

| デバイス | 容量 | 種別（`lsblk` の MODEL 列で確認） | マウント |
|---|---|---|---|
| `nvme0n1` | 100 GB | `Amazon Elastic Block Store` | `/`（96 GB, 5.0 GB 使用）, `/boot`, `/boot/efi` |
| `nvme1n1` | 2.9 TB | `Amazon Elastic Block Store` | **`/data`（363 GB 使用 / 2.4 TB 空き）** |
| `nvme2n1` | 419.1 GB | **`Amazon EC2 NVMe Instance Storage`** | 未マウント・未使用 |
| `nvme3n1` | 419.1 GB | **`Amazon EC2 NVMe Instance Storage`** | 未マウント・未使用 |

前回「未確認」としていた instance store の判別は `lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT,MODEL` で**確定した**。
研究成果物は instance store には一切置かれていない。

### 1.2 インスタンス

| 項目 | 値 | 取得元 |
|---|---|---|
| インスタンス ID | `i-0b49cbdd1596cc582` | IMDSv2 `meta-data/instance-id` |
| インスタンスタイプ | `g6e.8xlarge` | IMDSv2 |
| リージョン / AZ | `ap-northeast-1` / `ap-northeast-1c` | IMDSv2 |
| AMI | `ami-062d16d55f2bb9d97` | IMDSv2 |
| OS / kernel | Ubuntu 26.04.1 LTS / 7.0.0-1021-aws | `/etc/os-release`, `uname -a` |
| GPU / ドライバ | NVIDIA L40S 46,068 MiB / `620.70.06` | `nvidia-smi` |
| conda / mamba | 26.9.4 / 2.9.0 | `conda --version` |

IMDSv2 のメタデータ照会のみで、**AWS 認証情報は使っていない**（そもそも存在しない。§4）。

### 1.3 実行中のジョブ

**無い。** `nvidia-smi --query-compute-apps` が空、tmux サーバー無し、学習・推論プロセス無し、
`/data/rba/logs/gpu_queue.tsv` の最終行は 2026-12-21T08:40:07Z の `END rc=0`。
**停止中の実験を再開させてもいないし、動いているジョブを中断してもいない。**

## 2. 保存対象の棚卸し（マニフェストの実測値）

### 2.1 `/data/rba`（研究成果物本体）

`find /data/rba -xdev -type f` の実測。

| ディレクトリ | サイズ | ファイル数 | 内容 |
|---|---:|---:|---|
| `processed/` | 90.51 GiB | 277 | 論文別の前処理済みデータ、PyG グラフ、分割 |
| `runs/` | 48.67 GiB | 3,557 | 学習・推論の出力、予測行列、チェックポイント、実行設定、取得したコード |
| `cache/` | 38.21 GiB | 16,309 | ビルド・パッケージキャッシュ、CUDA 展開物、中間ファイル |
| `models/` | 32.90 GiB | 136 | 事前学習済み重み（外部配布物） |
| `raw/` | 30.37 GiB | 2,000 | 生データ・公開リポジトリの取得物（外部配布物） |
| `logs/` | 1.49 GiB | 197 | 実行ログ |
| `locks/` | 0 | 2 | flock 用の空ファイル |
| **合計** | **242.1 GiB = 260.0 GB** | **22,478** | |

- **シンボリックリンク 203 本**（`manifest/symlinks.tsv`）。参照先の内訳は、
  (i) `/data/rba` 内の生データ（論文別ディレクトリから共有生データを指すもの。CLAUDE.md §4 の
  「同一データセットは共有ディレクトリに 1 つだけ置く」方針による）、
  (ii) `cache/04_scGPT/cuda_runfile/extract` 配下の CUDA 配布物内部の相対リンク（151 本）、
  (iii) `/data/conda/envs/rba-scgenept/bin/` のコンパイラへのリンク 2 本。
  転送は `--no-follow-symlinks` で行い、**実体の二重アップロードを避け、リンクは `symlinks.tsv` から復元する**。
- **壊れたリンク 2 本**（`cache/04_scGPT/cuda_runfile/extract/builds/libcufile/.../lib64`, `.../include`）。
  CUDA runfile の展開物に元々含まれる自己参照リンクで、研究結果には使われていない。
- **1 GiB 超のファイルは 38 本。** 最大は `processed/05_scFoundation/.../cell_graphs.pkl`（12.25 GiB）。
  同名・同サイズのものが 07_AIDO.Cell と 10_PertAdapt にもあるが、
  **論文ごとに分割・キャッシュを別ディレクトリに置くという CLAUDE.md §4 の規則に従って
  重複排除はしない**（版間でファイル名が衝突するため）。

### 2.2 リポジトリ側で Git に入っていないもの

| 対象 | サイズ | 扱い |
|---|---:|---|
| `results/phase4/metric_audit/preds/*.npz`（18 本） | 541 MB | **S3 に保存する。** GitHub には存在しない（`.gitignore`）。全 18 pack の予測行列であり、Phase 4A 以降の全集計の入力 |
| `__pycache__/`, `.pytest_cache/`, `manuscript/.build/` | 小 | 除外。再生成物 |
| Git 追跡済みのコード・集計表・図・原稿・環境定義 | 589 MB（`results/`）+ 142 MB（`.git`） | GitHub（`kokitsuyuzaki/rba-experiments`）にある。加えて `git bundle --all` を S3 にも置き、GitHub が失われても復元できるようにする |

リポジトリは**ルート EBS（`/dev/root`）上**にあり、`/data` ではない。したがって
「`/data` を退避すれば済む」ではなく、リポジトリ側の非追跡ファイルも保存対象に含めた。

### 2.3 conda 環境

`/data/conda` は 120 GB（envs 107 GB + pkgs 13 GB + miniforge3 0.7 GB）。**丸ごとは複製しない**
（パッケージキャッシュ 13 GB は再取得可能で、envs は下記の仕様から再構築できる）。
代わりに**完全復元に必要な仕様を全 22 環境について書き出した**（`manifest/env_specs/`、数 MB）。

| 書き出したもの | ファイル | 全 22 環境で取得できたか |
|---|---|---|
| conda explicit 仕様（URL 付き、ビルド番号まで固定） | `conda-explicit.txt` | **22/22**（30–414 行） |
| conda パッケージ一覧（JSON） | `conda-list.json` | 22/22 |
| pip freeze | `pip-freeze.txt` | **21/22**（`rba-doc` は pandoc/typst のみで Python を含まないため該当なし） |
| Python / platform / torch / CUDA / 主要ライブラリの版 | `versions.txt` | 21/22 |
| システム・ドライバ・インスタンス情報 | `SYSTEM.txt` | 1/1 |

既存の `envs/<name>.yml` と `<name>.lock.yml`（リポジトリ、40 ファイル）はこれとは別に GitHub にある。

**環境ディレクトリそのもの（107 GB）はアーカイブしない。** 理由と、それでも復元できる根拠:
- `conda-explicit.txt` は各パッケージを**ビルドハッシュ付きの URL** で固定しているため、
  conda-forge / nvidia チャンネルに当該ビルドが残っている限り同一の環境を再構成できる。
- pip 由来の依存は `pip-freeze.txt` が版を固定しており、**その wheel の実体は
  `/data/rba/cache/pip`（26 GB）に残っていて、これは S3 に保存される**。
  すなわち PyPI から消えた wheel も、このキャッシュから `pip install --no-index --find-links` で復元できる。
- 論文側の非公開・改変コードは `/data/rba/runs/<NN>/code|src|work` 配下にあり、これも保存対象に含まれる。
- **残るリスク**: conda チャンネルから特定ビルドが削除された場合、同一ビルドの再現はできなくなる。
  この場合は版を上げた再構築になる。**環境ディレクトリ 107 GB を追加保存すればこのリスクは消えるが、
  月額が約 $2.5–2.7 増える。** ユーザーが希望すれば追加する（本フェーズでは対象外）。

### 2.4 除外するもの（根拠と再取得手順）

| 除外 | サイズ | 再取得・再生成の手順 |
|---|---:|---|
| `/data/conda/envs`（環境ディレクトリ本体） | 107 GB | `mamba create -p <path> --file manifest/env_specs/<env>/conda-explicit.txt` → `pip install -r pip-freeze.txt`（必要なら `--no-index --find-links /data/rba/cache/pip`） |
| `/data/conda/pkgs`（パッケージキャッシュ） | 13 GB | 上記の環境再構築時にチャンネルから自動で再取得される |
| `/data/tmp`（作業領域） | 996 MB | 中間作業物。本フェーズのマニフェストのみ `manifest/` として保存する |
| `__pycache__`, `.pytest_cache`, `manuscript/.build` | 小 | 実行・ビルドで再生成される |
| ルートボリュームの OS 部分 | 5.0 GB | AMI `ami-062d16d55f2bb9d97` + `conda-explicit.txt` から再構成する。研究データは含まれない |

**`/data/rba` 配下は一切除外していない。** 再取得可能なキャッシュ（`cache/pip` 26 GB、
`cache/04_scGPT/cuda_runfile`+`cuda-11.7` 12 GB）も、(i) 月額差が約 $0.9 と小さいこと、
(ii) `cache/pip` は上記のとおり環境復元の保険として実際に価値があること、
(iii) CUDA 11.7 の runfile は配布が終了する可能性があること、から**保存する**。

### 2.5 機密情報の確認

- `/data/rba` 配下に `*.pem` / `*credential*` / `*.key` / `id_rsa*` / `.netrc` / `.env` を検索した。
  該当したのは `certifi` の CA バンドル（`cacert.pem`）と、名前に "token" を含む
  **トークナイザのソースコード・辞書**だけで、**資格情報は 1 件も無い**。
- このインスタンスには `~/.aws` も `AWS_*` 環境変数も無い（§4）。
- 研究データは公開データセットと公開モデル重みから作られており、個人を特定しうる情報は含まない
  （取得元と利用条件は `docs/literature/` および `docs/resource_plan.md`）。
- **本報告書・マニフェスト・スクリプトに、認証情報・署名付き URL・アカウント ID は記載しない。**
  バケット名はアカウント ID を含むため、**実際の名前はリポジトリに記録せず**
  `/data/tmp/phase7c_backup/BUCKET` と S3 側のマニフェストにのみ置く（命名規則は §3.1 に記す）。

## 3. 保存先と費用

### 3.1 構成（ユーザー承認済み: 2026-12-27）

| 項目 | 値 |
|---|---|
| サービス | Amazon S3、ユーザー自身の AWS アカウント内の**非公開**バケット（新規作成） |
| リージョン | `ap-northeast-1`（EC2 と同一。同一リージョン内の転送には転送料がかからない） |
| バケット名 | `rba-backup-<アカウント ID>-apne1`（`scripts/phase7c/01_setup_bucket.sh` が `sts get-caller-identity` から生成。実名はリポジトリに記録しない） |
| prefix | `rba-backup/2026-12-27/` 配下に `data-rba/`, `manifest/`, `repo-untracked/` |
| ストレージクラス | **S3 Standard**（復元検証が終わるまで即時読み出し可能なクラスを使う） |
| 保護設定 | パブリックアクセス 4 項目すべてブロック / SSE-S3（AES256, Bucket Key 有効）/ バージョニング有効 |
| 既存データ | **`--delete` を使わない。** 既存オブジェクトを上書きしない一意な prefix を使う。既存バケットの権限・保持設定・ライフサイクルは変更しない |
| ライフサイクル・低頻度クラス | **設定しない。** 別途ユーザーの承認を得てから |

### 3.2 費用の見積もり

**重要: 東京リージョンの 2026 年時点の S3 Standard 単価は未確認である。** AWS の価格ページ
（`aws.amazon.com/s3/pricing/`、`aws.amazon.com/jp/s3/pricing/`）は価格表を JavaScript で描画するため、
取得した HTML には数値が含まれていなかった（`desktop table (1/1)` 等のプレースホルダのみ）。
以下は **$0.023–0.025/GB-月**という一般的な S3 Standard 単価に基づく**概算**であり、
**断定された金額ではない**。正確な値は AWS Pricing Calculator（`calculator.aws`）を
`ap-northeast-1` に設定して確認する必要がある。

| 項目 | 数量 | 概算 |
|---|---:|---:|
| ストレージ（S3 Standard） | 260.0 GB + 0.54 GB（preds）+ 約 0.2 GB（bundle・マニフェスト） | **月 $6.0–6.5** |
| 転送 IN（EC2 → S3、同一リージョン） | 261 GB | **$0**（S3 への転送 IN は無料） |
| PUT リクエスト | 22,478 + 約 300 オブジェクト + マルチパート分割分（38 本の大容量ファイル） | **$0.2 未満** |
| 全数検証のための GET（読み戻し再ハッシュ） | 22,478 オブジェクト・261 GB | **$0.1 未満**（同一リージョンの EC2 への GET は転送料なし。リクエスト料のみ） |
| 復元テストの GET | 数 GB | **$0.01 未満** |
| **初月合計** | | **約 $6–7** |
| **以後の月額** | | **約 $6.0–6.5** |

参考: 環境ディレクトリ 107 GB を追加すると **+ 約 $2.5–2.7/月**（合計 約 $8.5–9.2/月）。
検証完了後に S3 Standard-IA へ移せば約 6 割、Glacier Flexible Retrieval なら約 8 割の削減になるが、
**復元の待ち時間と取り出し料が発生する**ため、別途承認を得てから判断する。

## 4. 未完了の理由と、ユーザーに実施してもらうこと

**このインスタンスから AWS API を呼ぶ手段が一つも無い。**

| 確認 | 結果 |
|---|---|
| IAM インスタンスプロファイル | **付いていない。** `http://169.254.169.254/latest/meta-data/iam/security-credentials/` が **404** |
| AWS CLI | **未インストール**（`command -v aws` が空、`/usr/local/aws-cli` も無い） |
| boto3 | **未インストール**（`rba-additive` 環境で `import boto3` が ImportError） |
| `~/.aws` | **存在しない** |
| `AWS_*` 環境変数 | **存在しない** |
| `s5cmd` / `rclone` / `s3cmd` | **未インストール** |

したがって、S3 バケットの作成も、転送も、EBS スナップショットの有無の照会もできない。
**EBS スナップショットの有無は引き続き「未確認」である。**

### 4.1 ユーザーにお願いする手順（AWS マネジメントコンソール）

1. IAM → ポリシー → 作成 → JSON に `scripts/phase7c/iam_policy_rba_backup.json` を貼り付け、
   名前を `RBABackupS3Write` 等にして作成する。
   このポリシーは `arn:aws:s3:::rba-backup-*` に限定されており、
   **`s3:DeleteObject` と `s3:DeleteBucket` を含めていない**ので、このインスタンスからは
   S3 上のデータを削除できない。
2. IAM → ロール → 作成 → 信頼されたエンティティ「AWS のサービス」→「EC2」→ 上記ポリシーを付与 →
   ロール名を `RBABackupRole` 等にして作成する。
3. EC2 → インスタンス `i-0b49cbdd1596cc582` を選択 → アクション → セキュリティ →
   「IAM ロールを変更」→ 上記ロールを選択して適用する（**インスタンスの再起動は不要**）。
4. 完了したら Claude Code に伝える。**新規の長期アクセスキーは作らないでください。**

### 4.2 ロール付与後に実行すること（スクリプトは用意済み）

```
bash scripts/phase7c/01_setup_bucket.sh     # AWS CLI 導入 + バケット作成 + 保護設定
bash scripts/phase7c/02_upload.sh           # /data/rba + マニフェスト + 非追跡ファイル + git bundle
bash scripts/phase7c/03_verify.sh full      # 全オブジェクトを読み戻して SHA-256 再計算
bash scripts/phase7c/04_restore_test.sh     # 別ディレクトリへ実際に復元し、ハッシュ一致と読み出しを確認
```

所要時間の見込み: 転送 1–3 時間、全数検証 30 分–1 時間（いずれもネットワーク帯域次第）。

## 5. マニフェスト

`/data/tmp/phase7c_backup/` に生成した（**`/data/rba` の外なので、バックアップ対象に
自分自身を再帰的に取り込むことはない**）。

| ファイル | 内容 | 行数 |
|---|---|---:|
| `files_meta.tsv` | 相対パス / バイト数 / mtime（UTC, ISO 8601） | 22,478 |
| `sha256_raw.txt` | SHA-256 / 相対パス | 22,478 |
| `symlinks.tsv` | リンクのパス / 参照先 | 203 |
| `empty_dirs.txt` | 空ディレクトリ（S3 でも tar でも保存されないため別途記録） | 97 |
| `env_specs/<env>/` | conda explicit / conda list JSON / pip freeze / 版情報（22 環境） | — |
| `env_specs/SYSTEM.txt` | インスタンス・OS・ドライバ・conda の版、対象 commit | — |

**GitHub にはこれらの実体を置かない**（22,478 行のハッシュ表は大きく、研究成果でもない）。
S3 側の `rba-backup/2026-12-27/manifest/` に保存し、本報告書には §2 の集計表と、
下記のマニフェスト自身のハッシュだけを記録する。

### 5.1 マニフェストの完全性（確認済み）

- `files_meta.tsv` と `sha256_raw.txt` は**どちらも 22,478 行で、パスの集合が完全に一致する**
  （`scripts/phase7c/verify_lib.py` で突き合わせ。差分 0 件、終了コード 0）。
  ハッシュ計算のエラーは 0 件（`sha256.err` が空）。
- 合計 **260,001,076,704 バイト = 260.0 GB = 242.1 GiB**。
- パスに空白を含むファイルが 9 件あるため、検証スクリプトはフィールド分割ではなく
  sha256sum 出力の先頭 66 文字で切って読む（`verify_lib.py`）。

| マニフェストファイル | SHA-256 |
|---|---|
| `files_meta.tsv` | `f2519fa56591b2b900dcb1ae045b60c03e848034f15970cc4c6d29876790b1f6` |
| `sha256_raw.txt` | `abef9ffa55f1a7c8632fd864c16a05e5389d380b7081f3f62e526e5f14b2029a` |
| `symlinks.tsv` | `0361d4127eb5c080a0960065c92fed56a40a180188f3b95fa07d96964523cd8b` |

この 3 行があれば、後日 S3 から取り戻したマニフェストが改変されていないことを確認できる。

## 6. 復元手順（S3 への転送完了後に有効になる）

```bash
# 0. 前提: S3 への読み取り権限を持つ IAM ロール、ap-northeast-1 の EC2 または任意の環境
BUCKET=<S3 側 manifest/BUCKET に記録>
PREFIX=rba-backup/2026-12-27

# 1. マニフェストを取得する
aws s3 sync s3://$BUCKET/$PREFIX/manifest/ ./manifest/

# 2. 研究データを復元する（2.9 TB 以上の空きがある ext4 ボリュームへ）
sudo mkdir -p /data/rba && sudo chown ubuntu:ubuntu /data/rba
aws s3 sync s3://$BUCKET/$PREFIX/data-rba/ /data/rba/

# 3. シンボリックリンクを復元する（転送時に実体化していないため）
while IFS=$'\t' read -r link target; do
  mkdir -p "/data/rba/$(dirname "$link")"
  ln -sfn "$target" "/data/rba/$link"
done < manifest/symlinks.tsv

# 4. 空ディレクトリを復元する
while read -r d; do mkdir -p "/data/rba/$d"; done < manifest/empty_dirs.txt

# 5. 整合性を確認する
cd /data/rba && sha256sum -c <(awk '{print $1"  "$2}' ../manifest/sha256_raw.txt)

# 6. リポジトリを復元する
git clone https://github.com/kokitsuyuzaki/rba-experiments   # または
aws s3 cp s3://$BUCKET/$PREFIX/repo-untracked/rba-experiments.bundle . && git clone rba-experiments.bundle
aws s3 sync s3://$BUCKET/$PREFIX/repo-untracked/results/ rba-experiments/results/

# 7. conda 環境を復元する（例: 02_GEARS）
mamba create -p /data/conda/envs/rba-gears --file manifest/env_specs/rba-gears/conda-explicit.txt
/data/conda/envs/rba-gears/bin/python -m pip install -r manifest/env_specs/rba-gears/pip-freeze.txt \
  --no-index --find-links /data/rba/cache/pip      # PyPI から消えた wheel はキャッシュから入る
```

## 7. 残作業

1. **IAM ロールの付与（ユーザー）→ `01`〜`04` の実行（Claude Code）。** §4。
2. **EBS スナップショットの有無の確認。** ロール付与後も `ec2:DescribeSnapshots` は上記ポリシーに
   含めていないため、ユーザーがコンソールで確認するか、権限を追加する必要がある。現状**未確認**。
3. **東京リージョンの S3 単価の一次確認。** §3.2。
4. **環境ディレクトリ 107 GB を追加保存するかの判断。** §2.3。
5. **検証完了後のストレージクラス・ライフサイクルの判断。** §3.1。
6. **AWS 費用の後始末（EBS 縮小 → インスタンス終了）は本フェーズの範囲外。**
   バックアップ完了報告をユーザーと ChatGPT が確認した後、改めて承認を得てから。
   `memory/rba-aws-cost-exit-plan.md` の手順はまだ 1 段階も実行していない。

**バックアップが完了するまで、研究データを保持する EBS はそのまま保持する。**

**【Phase 7d 追記（2026-12-27）】** 本報告書 §1 のブロックデバイス表は Phase 7c 時点のものである。
その後ユーザー指示により研究用 EBS を 3000 GiB → 1000 GiB へ移行した。現在の `/data` は
新 EBS `vol05510f0c23797ccf6`（`nvme4n1`、984 GB 中 363 GB 使用）であり、
旧 EBS `vol0d7e441eb9675f00d`（`nvme1n1`、2.9 TB）はデータを保持したままアタッチされている（未マウント・未削除）。
**本報告書の S3 バックアップの状況（未完了、IAM ロール待ち）は変わっていない。**
復元手順 §6 の「2.9 TB 以上の空き」という前提も、必要なのは実データ 363 GiB 分であり、
現行の 1000 GiB ボリュームで足りる。詳細は `docs/phase7/ebs_migration_report.md`。
