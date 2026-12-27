# Phase 7d — 研究用 EBS の移行（3000 GiB → 1000 GiB）

- 作業日: 2026-12-27
- 対象コミット: `b9c7d83`（Phase 7c）
- **状態: 移行前の確認とスクリプト整備まで完了。データコピーは未実施。**
  理由は §3（新 EBS が空ではなく、初期化がユーザーの明示承認待ちであるため）。
- **旧 EBS は無傷。アンマウント・初期化・削除・切り離しのいずれも行っていない。
  root ボリューム・EC2 インスタンス・GPU・OS・Conda 環境・Git リポジトリも変更していない。**

## 1. 移行前の実測状態（2026-12-27、nvme 番号ではなくボリューム ID で確認）

### 1.1 インスタンス

| 項目 | 値 | 取得元 |
|---|---|---|
| インスタンス ID | `i-0b49cbdd1596cc582` | IMDSv2 |
| インスタンスタイプ | `g6e.8xlarge` | IMDSv2 |
| AZ / リージョン | **`ap-northeast-1c`** / `ap-northeast-1` | IMDSv2 |
| OS / kernel | Ubuntu 26.04.1 LTS / 7.0.0-1021-aws | `/etc/os-release`, `uname -a` |
| GPU / ドライバ | NVIDIA L40S 46,068 MiB / 620.70.06 | `nvidia-smi` |

### 1.2 ブロックデバイス

**nvme 番号は再起動で入れ替わるため、以後はすべてボリューム ID（NVMe シリアル）で指す。**
対応は `/dev/disk/by-id/nvme-Amazon_Elastic_Block_Store_<vol-id>` と
`lsblk -dno SERIAL` の 2 系統で突き合わせた。

| ボリューム ID | 現 dev | 容量 | MODEL | FS / UUID | マウント | 役割 |
|---|---|---|---|---|---|---|
| **`vol0d7e441eb9675f00d`** | `nvme1n1` | 2.9 TiB (3000 GiB) | `Amazon Elastic Block Store` | ext4 / `a7b3e4f4-42be-484d-aa6a-2c25db7cec5f` | **`/data`** | **旧・研究用（移行元、唯一の原本）** |
| `vol0d97d9f85ff5bfd9e` | `nvme0n1` | 100 GiB | `Amazon Elastic Block Store` | ext4（p1/p13/p15） | `/`, `/boot`, `/boot/efi` | root（**現状維持**） |
| `AWS24544BEF7E439B64E` | `nvme2n1` | 419.1 GiB | **`Amazon EC2 NVMe Instance Storage`** | なし | 未マウント | instance store（未使用） |
| `AWS283610BAC6BB76F1F` | `nvme3n1` | 419.1 GiB | **`Amazon EC2 NVMe Instance Storage`** | なし | 未マウント | instance store（未使用） |
| **`vol05510f0c23797ccf6`** | `nvme4n1` | 1000 GiB | `Amazon Elastic Block Store` | **なし** | 未マウント | **新・研究用（移行先）** |

- 新 EBS はユーザーが作成し、本インスタンスにアタッチ済み（2026-12-27 06:31 に
  `/dev/disk/by-id` へ出現）。**AZ は旧 EBS と同じ `ap-northeast-1c`。**
- `/data` 配下に入れ子のマウントは無い（`findmnt -R /data` が 1 行）。
- instance store 2 本には研究データを一切置いていない（Phase 7c で確認済み）。

### 1.3 使用量

| 指標 | 値 |
|---|---|
| `df` の使用量 | **363 GiB / 2.9 TiB（13%）** |
| `du --apparent-size` の合計 | 359.5 GiB |
| 内訳 | `/data/rba` 243 GiB、`/data/conda` 120 GiB、`/data/tmp` 1,004 MiB、`/data/lost+found` 16 KiB |
| 新 EBS 1000 GiB への収容 | **可能**（使用率は約 37% になる） |

### 1.4 静止状態

| 確認 | 結果 |
|---|---|
| GPU プロセス | 0（`nvidia-smi --query-compute-apps` が空） |
| tmux セッション | 無し |
| `/data` を開いているプロセス | **0**（`lsof +D /data` が空、`fuser -vm /data` は kernel mount のみ） |
| cwd が `/data` 配下のシェル | 無し |
| GPU キュー最終行 | 2026-12-21T08:40:07Z `END rc=0` |
| `/data/rba` の最新更新 | 2026-12-27T01:35:35Z（Phase 7c マニフェスト生成 06:02:48Z より前） |
| マニフェストより後に変更されたファイル | **0 件**（`find -newermt`）→ **phase7c マニフェストは現在の状態と一致している** |

**ユーザーのジョブを停止していない。止める必要のあるジョブは存在しなかった。**

### 1.5 fstab（退避済み）

```
LABEL=cloudimg-rootfs	/	 ext4	discard,commit=30,errors=remount-ro	0 1
LABEL=BOOT	/boot	ext4	defaults	0 2
LABEL=UEFI	/boot/efi	vfat	umask=0077	0 1
UUID=a7b3e4f4-42be-484d-aa6a-2c25db7cec5f /data ext4 defaults,nofail,x-systemd.device-timeout=10s 0 2
```

- SHA-256 `f6e3bc2062f22b97cdc520894c716349aee5a01b568f031c110075e71b913198`
- 退避先: **`/home/ubuntu/fstab.before-migration`（root ボリューム上。`/data` が入れ替わっても残る）**
  と `/data/tmp/phase7c_backup/fstab.before-migration`（移行対象に含まれる控え）。
- root・`/boot`・`/boot/efi` の 3 行は **LABEL 指定であり、今回変更しない**。
  書き換えるのは `/data` の 1 行の UUID だけ。
- `/data` マウントポイントの `chattr +i`（未マウント時に root へ書けないようにする措置）は維持する。

## 2. 用意したスクリプト（`scripts/phase7d/`）

| スクリプト | 役割 | 不可逆か |
|---|---|---|
| `01_format_new_ebs.sh` | 新 EBS を ext4 で初期化（label `rba-data`） | **不可逆** |
| `02_copy.sh` | `rsync -aHAX --numeric-ids --one-file-system` で全量コピー | 可逆（転送先に書くだけ） |
| `03_verify_copy.sh` | 全数検証（A: `--checksum` dry-run / B: 件数・バイト数・リンク / C: phase7c マニフェストによる SHA-256 照合） | 読み取りのみ |
| `04_switch.sh` | fstab の `/data` 行を新 UUID へ差し替えてマウント | 可逆（`05` で戻る） |
| `05_rollback.sh` | 退避した fstab を戻し、旧 EBS を `/data` に再マウント | — |

`01` の安全装置: 対象をボリューム ID で指定し、(i) NVMe シリアルの一致、(ii) 旧 `/data` と root の
ボリューム ID でないこと、(iii) MODEL が `Amazon Elastic Block Store`（instance store でない）こと、
(iv) どこにもマウントされておらずホルダーも無いこと、(v) 実行時点で `/data` の実体が
`vol0d7e441eb9675f00d` のままであること、の 5 点を独立に確認し、さらに
`RBA_CONFIRM_FORMAT=vol05510f0c23797ccf6` が与えられていなければ中止する。

`02` は `--delete` を使わず、`-aHAX --numeric-ids` で所有権・パーミッション・タイムスタンプ・
ハードリンク・シンボリックリンク（辿らない）・ACL・拡張属性を維持し、`--one-file-system` で
別マウントへ越境しない。コピー対象は `/data/` 全体で、`/data/rba`・`/data/conda`（envs / pkgs /
miniforge3）・`/data/tmp`（phase7c マニフェストを含む）・`lost+found`・隠しファイルをすべて含む。

## 3. 作業を止めている理由 — 新 EBS が空ではない

`vol05510f0c23797ccf6` を初期化する前に中身を確認したところ、**空ではなかった。**

| 確認 | 結果 |
|---|---|
| パーティションテーブル | 無し（`sfdisk -l` がパーティションを 1 つも列挙しない） |
| ファイルシステム署名 | 無し（`wipefs -n` が無出力、`blkid` が終了コード 2） |
| LUKS ヘッダー | 無し（オフセット 0 の 4 KiB は全ゼロ） |
| 先頭 4 KiB / 末尾 4 KiB | **全ゼロ** |
| その間の約 1000 GiB | **圧縮できないデータで全域が埋まっている** |
| サンプルしたオフセット | 0 / 1 / 100 / 1,000 / 10,000 / 100,000 / 500,000 / 900,000 / 999,000 MiB の 9 箇所。オフセット 0 MiB を除くすべてで 131,072/131,072 の 8 バイト語が非ゼロ |
| 圧縮性 | 16 MiB を zstd で圧縮して 16,777,613 バイト（入力 16,777,216 バイト）＝**非圧縮** |
| バイト値の分布 | 4 MiB 中、256 種すべてが出現し、出現数は 16,027〜16,720（期待値 16,384）＝**一様** |
| 読み出しの再現性 | 同一オフセットを 2 回（うち 1 回は `iflag=direct`）読んで SHA-256 が一致 → **実際に記録されているデータであり、読み出しの化けではない** |

**新規作成した gp3 は全域がゼロとして読めるのが EBS の仕様である。** したがってこのボリュームは
白紙から作られたものではない。先頭だけゼロで残りが一様乱数という形は、
LUKS ヘッダーを消した暗号化ボリュームや、乱数で上書きされたボリュームに特徴的である。
ただし**どちらであるかはゲスト側からは判定できない**ため、ここでは「未確認」とする。

ext4 で初期化すればこの内容は復元できない。ユーザー提供の作業指示も
「フォーマット直前にボリューム ID と命令を提示し、ユーザーの明示承認後に
その新 EBS だけを ext4 で初期化する」と定めている。したがって**初期化は実行していない。**

→ 確認用の質問文を `docs/phase7/ebs_new_volume_question.md` に用意した。

## 4. 旧 EBS とバックアップの状態

| 項目 | 状態 |
|---|---|
| 旧 EBS `vol0d7e441eb9675f00d` | **`/data` にマウントされたまま。無傷。** 唯一の原本である |
| S3 への独立バックアップ | **未完了。** IAM インスタンスプロファイルが無く、AWS CLI も boto3 も無い（`docs/phase7/backup_report.md` §4） |
| EBS スナップショット | **未確認。** 照会する手段が無い。作成もしていない（費用が発生するため承認が必要） |
| phase7c マニフェスト | `/data/tmp/phase7c_backup/`（22,478 ファイル・260.0 GB の SHA-256。現在の状態と一致） |
| バックアップ用スクリプト | `scripts/phase7c/` に保持。後日 IAM ロール付与後に再開できる |

**S3 を後回しにすることと、データを未検証のまま消してよいことは別である。**
旧 EBS の削除は、移行の全数検証が通り、その結果をユーザーが確認して
**改めて明示承認を得た後でなければ行わない。**

### 4.1 スナップショットについて（提案のみ、作成はしていない）

独立バックアップが無い状態で旧 EBS を削除するのはリスクが高い。保険として、旧 EBS の
EBS スナップショットを 1 本取る方法がある。スナップショットは変更ブロックのみを課金する
増分バックアップで、料金は保存容量に対する従量課金である（**東京リージョンの単価は未確認**）。
363 GiB 相当であれば月額は EBS gp3 本体より安い。
**作成は費用が発生するためユーザーの判断に委ねる。本フェーズでは作成していない。**

## 5. 未達項目

1. **新 EBS の初期化**（§3 の確認待ち）。
2. データコピー、全数検証、`/data` の切替、Conda 環境の動作確認 — いずれも 1 の後。
3. 旧 EBS の切り離しと削除 — 検証結果の提示と**別途の明示承認**が前提。
   切り離しただけでは容量料金は減らない（削除して初めて減る）。これは別の判断である。
4. S3 への独立バックアップ（IAM ロール待ち）。
5. EBS スナップショットの有無の確認、および保険としてのスナップショット作成の可否。
6. 新 EBS の IOPS・スループット設定が旧 EBS と同等かの確認（gp3 の既定は 3,000 IOPS /
   125 MiB/s。旧 EBS の設定値は AWS API を呼べないため**未確認**）。

## 6. ロールバック

旧 EBS が接続されている限り、どの段階からでも戻せる。

```bash
bash scripts/phase7d/05_rollback.sh
```

これは `/home/ubuntu/fstab.before-migration`（root ボリューム上の退避版）を `/etc/fstab` に戻し、
`/data` を旧 EBS `vol0d7e441eb9675f00d` に再マウントする。`04_switch.sh` は実行前に
`/etc/fstab.bak.<UTC タイムスタンプ>` も作る。
