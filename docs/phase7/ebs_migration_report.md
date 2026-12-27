# Phase 7d — 研究用 EBS の移行（3000 GiB → 1000 GiB）

- 作業日: 2026-12-27
- 対象コミット: `b9c7d83`（Phase 7c）
- **状態: 移行完了。新 EBS `vol05510f0c23797ccf6` を `/data` として稼働中。全数検証 PASS。**
  経過は §3（初期化を一度止めた理由と、ユーザー承認による再開）→ §7（コピー）→ §8（検証）→ §9（切替）→ §10（切替後の動作確認）。
- **旧 EBS `vol0d7e441eb9675f00d` はデータを保持したまま無傷でアタッチされている。
  初期化・削除・切り離しのいずれも行っていない**（アンマウントのみ。再マウントで即座に戻せる）。
- **root ボリューム・EC2 インスタンス・GPU・OS・Conda 環境・Git リポジトリは変更していない。**
  `/data` という絶対パスも維持した。Conda 環境の再構築・大規模計算・再起動も行っていない。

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

## 3. 初期化を一度止めた理由 — 新 EBS が空ではなかった（2026-12-27、承認後に解消）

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

### 3.1 解消 — AWS 公式仕様による説明とユーザーの承認

ユーザーより、AWS 公式ドキュメント *Data protection in Amazon EBS* に
**「新規 EBS ボリュームはゼロまたは暗号学的疑似乱数で初期化される」** と記載があるとの指摘を受けた。
上記の観測（先頭・末尾がゼロ、その間が一様・非圧縮・再現性のあるデータ）はこの仕様と整合する。
したがって**第三者のデータが残っているのではなく、AWS による初期化の結果である。**

この説明のうえで、ユーザーが `vol05510f0c23797ccf6` の ext4 フォーマットを明示承認した
（「今回新規作成した 1000 GiB の EBS vol-05510f0c23797ccf6 の ext4 フォーマットを承認します。
データ移行と整合性確認を進めてください。旧 EBS はまだ削除しないでください。」）。
→ §7 以降を実行した。

**上の表の観測そのものは訂正しない。** 読み出しは実際にそうであり、
誤っていたのは「新規 gp3 は全域ゼロとして読める」という当方の前提のほうである。
なお、最初に行った判定（`dd | tr -d '\000' | wc -c`）は手法として不適切だったため、
`cmp -n <size> /dev/nvme4n1 /dev/zero` と `od` による走査でやり直している（結論は変わらない）。

## 4. 旧 EBS とバックアップの状態

| 項目 | 状態 |
|---|---|
| 旧 EBS `vol0d7e441eb9675f00d` | **アタッチされたまま、データを保持して無傷**（§9 の切替でアンマウントのみ。初期化・削除・切り離しはしていない）。現時点でも唯一の独立したコピー元である |
| S3 への独立バックアップ | **未完了。** IAM インスタンスプロファイルが無く、AWS CLI も boto3 も無い（`docs/phase7/backup_report.md` §4） |
| EBS スナップショット | **未確認。** 照会する手段が無い。作成もしていない（費用が発生するため承認が必要） |
| phase7c マニフェスト | `/data/tmp/phase7c_backup/`（22,478 ファイル・260.0 GB の SHA-256。現在の状態と一致） |
| バックアップ用スクリプト | `scripts/phase7c/` に保持。後日 IAM ロール付与後に再開できる |

**S3 を後回しにすることと、データを未検証のまま消してよいことは別である。**
旧 EBS の削除は、移行の全数検証が通り（§8 で PASS）、その結果をユーザーが確認して
**改めて明示承認を得た後でなければ行わない。本フェーズでは行っていない。**

### 4.1 スナップショットについて（提案のみ、作成はしていない）

独立バックアップが無い状態で旧 EBS を削除するのはリスクが高い。保険として、旧 EBS の
EBS スナップショットを 1 本取る方法がある。スナップショットは変更ブロックのみを課金する
増分バックアップで、料金は保存容量に対する従量課金である（**東京リージョンの単価は未確認**）。
363 GiB 相当であれば月額は EBS gp3 本体より安い。
**作成は費用が発生するためユーザーの判断に委ねる。本フェーズでは作成していない。**

## 5. 未達項目

1. **S3 への独立バックアップ** — IAM インスタンスプロファイルが無いため未実施（`docs/phase7/backup_report.md` §4.1 のコンソール操作待ち）。
2. **EBS スナップショットの有無の確認**、および保険としてのスナップショット作成の可否 — AWS API を呼べないため**未確認**。作成は費用が発生するため未実施。
3. **旧 EBS `vol0d7e441eb9675f00d` の切り離しと削除** — 本報告書の検証結果をユーザーが確認し、**別途の明示承認**を得た後でなければ行わない。
   切り離しただけでは容量料金は減らない（削除して初めて減る）。これは別の判断である。
4. 新 EBS の IOPS・スループット設定が旧 EBS と同等かの確認（gp3 の既定は 3,000 IOPS / 125 MiB/s。
   どちらの設定値も AWS API を呼べないため**未確認**。コピー時の実測は 124〜130 MB/s で、gp3 既定の 125 MiB/s と整合する）。
5. `/mnt/rba-new` は空ディレクトリとして root 上に残っている（アンマウント済み）。削除は今回の承認範囲外のため行っていない。

## 6. ロールバック

旧 EBS が接続されている限り、どの段階からでも戻せる。

```bash
bash scripts/phase7d/05_rollback.sh
```

これは `/home/ubuntu/fstab.before-migration`（root ボリューム上の退避版）を `/etc/fstab` に戻し、
`/data` を旧 EBS `vol0d7e441eb9675f00d` に再マウントする。`04_switch.sh` は実行前に
`/etc/fstab.bak.<UTC タイムスタンプ>` も作る（今回は `/etc/fstab.bak.20261227T104710Z`）。

**切替後も有効である。** 旧 EBS は無傷でアタッチされたままであり、
`05_rollback.sh` を実行すれば `/data` は旧 EBS に戻る。

## 7. 初期化とコピー（実行済み）

### 7.1 初期化

```
RBA_CONFIRM_FORMAT=vol05510f0c23797ccf6 bash scripts/phase7d/01_format_new_ebs.sh
```

§2 の安全装置 5 点をすべて通過したうえで実行。終了コード 0。

| 項目 | 値 |
|---|---|
| ツール | `mke2fs 1.47.2` |
| デバイス | `/dev/nvme4n1`（シリアル `vol05510f0c23797ccf6` で同定） |
| FS / LABEL | ext4 / `rba-data` |
| **UUID** | **`c98c150f-36ef-43c4-b26a-dec3603d9d5d`** |
| ブロック数 / inode 数 | 262,144,000（4 KiB）/ 65,536,000 |
| 予約ブロック | 0（`-m 0`） |
| その他 | `-E lazy_itable_init=0,lazy_journal_init=0`（初回書き込みの遅延を避ける） |

初期化したのは**この 1 本だけ**である。旧 EBS・root・instance store には一切触れていない。

### 7.2 コピー

```
bash scripts/phase7d/02_copy.sh      # /mnt/rba-new にマウントしてから rsync
```

| 項目 | 値 |
|---|---|
| コマンド | `sudo rsync -aHAX --numeric-ids --one-file-system --info=progress2 /data/ /mnt/rba-new/` |
| 開始 / 終了 | 2026-12-27T06:59Z 頃 / **2026-12-27T07:51:24Z**（約 52 分） |
| 転送量 | **386,129,585,026 B** |
| 残ファイル | **`to-chk=0/1961894`**（走査対象を全件処理） |
| 転送ファイル数 | `xfr#1106297` |
| 実測速度 | 124〜130 MB/s |
| エラー行 | **0**（`rsync:` / `rsync error` / `failed` / `cannot` / `Permission denied` / `No such` のいずれも 0 件） |

- マウント先が `/data` とは**別デバイス**であることを実行前に確認している（`02_copy.sh` の事前条件）。
- `--delete` は使用していない。シンボリックリンクは辿らずリンクのままコピーしている。
- **コピー中の作業ログの扱い**: `copy.log` を `/data/tmp/phase7c_backup/` に書いたため、
  このファイル自身がコピー元の中で成長し続けていた。研究データではないが差分判定を汚すので、
  コピー完了後に `/data` の外（セッション用スクラッチ）へ gz 退避し、両側から削除した。
  そのうえで `/data/tmp/` を再同期し、差分 0 を確認してから §8 の検証に入っている。

## 8. 全数検証（実行済み、3 パスすべて PASS）

```
bash scripts/phase7d/03_verify_copy.sh
```

終了コード **0**。所要 約 1 時間 20 分（363 GiB を複数回読み直すため）。

### A. 内容の全数比較（`rsync --checksum` dry-run）

```
sudo rsync -aHAXn --numeric-ids --one-file-system --checksum --itemize-changes /data/ /mnt/rba-new/
```

**差分行数: 0。** 両側の全ファイルについて、サイズ・時刻だけでなく**中身のチェックサムが一致**した。

### B. 件数・バイト数・リンク

| 側 | files | dirs | symlinks | bytes |
|---|---|---|---|---|
| `/data`（旧） | 1,721,022 | 194,986 | 45,885 | 423,140,693,013 |
| `/mnt/rba-new`（新） | **1,721,022** | **194,986** | **45,885** | **423,140,693,013** |

4 指標すべて完全一致。
（この件数は `/data` 全体＝`conda` を含む。Phase 7c マニフェストの 22,478 ファイルは `/data/rba` のみを対象とした別の数である。）

### C. Phase 7c マニフェストによる SHA-256 照合

コピー**元**のマニフェスト `/data/tmp/phase7c_backup/sha256_raw.txt` を使い、
新ボリューム側でハッシュを再計算して突き合わせた（コピー先の控えを使うと、
控えごと壊れていた場合に自己矛盾なく「一致」と出てしまうため）。

| 項目 | 値 |
|---|---|
| 照合したファイル | **22,478** |
| 不一致・欠落 | **0** |

→ `=== 全検証 PASS ===`

## 9. `/data` の切替（実行済み）

```
bash scripts/phase7d/04_switch.sh
```

終了コード 0。手順と結果:

| 手順 | 結果 |
|---|---|
| 使用中プロセスの確認 | `fuser -vm /data` ・ `lsof +D /data` ともに該当なし |
| アンマウント | `/mnt/rba-new` → `/data` の順に成功 |
| 未マウント `/data` の状態 | 空、かつ **`----i---------e-------`＝`chattr +i` が維持されている** |
| fstab 退避 | `/etc/fstab.bak.20261227T104710Z` |
| fstab 書き換え | **`/data` の 1 行の UUID のみ**。root・`/boot`・`/boot/efi` の LABEL 指定 3 行は無変更 |
| `findmnt --verify` | 0 parse errors, 0 errors（警告は daemon-reload 前のもので、直後に実行済み） |
| 再マウント | `/data` ← `/dev/nvme4n1` ext4 `rw,relatime` |
| ボリューム ID の確認 | `lsblk -dno SERIAL` ＝ **`vol05510f0c23797ccf6`**（期待どおり） |

切替後の fstab:

```
LABEL=cloudimg-rootfs	/	 ext4	discard,commit=30,errors=remount-ro	0 1
LABEL=BOOT	/boot	ext4	defaults	0 2
LABEL=UEFI	/boot/efi	vfat	umask=0077	0 1
UUID=c98c150f-36ef-43c4-b26a-dec3603d9d5d /data ext4 defaults,nofail,x-systemd.device-timeout=10s 0 2
```

**再起動は行っていない。**

## 10. 切替後の動作確認（すべて通過）

| 確認項目 | 結果 |
|---|---|
| `findmnt /data` | `/dev/nvme4n1` ext4（シリアル `vol05510f0c23797ccf6`） |
| `df -h /data` | **984G 中 363G 使用（37%）、621G 空き** |
| `df -h /` | 96G 中 5.0G 使用（6%）— root は移行前と同じ |
| 容量内訳 | `/data/rba` 243G、`/data/conda` 120G、`/data/tmp` 1,004M — **移行前と一致** |
| 壊れたシンボリックリンク | **2 件**（`cache/04_scGPT/cuda_runfile/extract/.../include/include` と `.../lib/lib64`）— Phase 7c で確認した 2 件と同一。移行で増えていない |
| Conda 環境数 | **22**（移行前と同じ） |
| `rba-additive` | numpy 1.26.4 / scipy 1.17.1 / pandas 2.2.3 / anndata 0.12.19 / scikit-learn 1.9.1 / openpyxl / pypdf すべて import 成功 |
| `rba-jupyter` | jupyterlab 4.6.7 起動可能（import 成功） |
| `rba-doc` | pandoc 3.15 / typst 0.15.1 |
| `rba-aido-cell`（PyTorch 環境） | `torch.load` で `models/04_scGPT/scGPT_human/best_model.pt`（205 MB）を読み込み成功、163 キー |
| 予測行列 `.npz` | 3 件（`runs/**/test_means.npz`）読み込み成功 |
| 前処理済み `.h5ad` | `Norman2019_prep_new.h5ad` (108497, 5000)、`perturb_processed.h5ad` (91205, 5045) ×2 読み込み成功 |
| `.pkl` | `essential_all_data_pert_genes.pkl`（ndarray）、`gene2go_all.pkl`（dict）読み込み成功 |
| GPU ロック・キュー | `/data/rba/locks/{conda,gpu}.lock` 健在、`gpu_queue.tsv` 最終行 2026-12-21T08:40:07Z `END rc=0` |
| **テストスイート** | **`pytest -q tests/` → 141 passed**（`OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1`、CPU のみ） |

GPU 計算は行っていない（CLAUDE.md の `scripts/gpu_run.sh` 経由の原則に該当する処理を発生させていない）。
