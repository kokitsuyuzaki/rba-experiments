#!/bin/bash
# Phase 7c バックアップ (2/4): /data/rba と付随メタデータを S3 へ転送する。
#
# 方針
#  - `aws s3 sync` を使い、**--delete は絶対に付けない**（保存先の既存データを消さない）。
#  - `--no-follow-symlinks`: シンボリックリンクの実体を二重にアップロードせず、
#    リンク情報は manifest/symlinks.tsv から復元する（参照先はすべて /data/rba 内か、
#    cache 配下の再取得可能な CUDA 展開物）。
#  - 1 ファイル = 1 オブジェクト。中断しても同じコマンドで再開できる。
#  - `--only-show-errors` で出力を抑える。進捗は別途 ls で数える。
set -euo pipefail
export PATH="/data/tmp/awscli/bin:$PATH"

WORK=/data/tmp/phase7c_backup
BUCKET=$(cat "$WORK/BUCKET")
PREFIX="rba-backup/2026-12-27"
S3="s3://$BUCKET/$PREFIX"

echo "転送先: $S3"
echo "開始 $(date -u +%FT%TZ)"

# 1. 研究データ本体（約 244 GB / 22,478 ファイル）
aws s3 sync /data/rba "$S3/data-rba/" \
  --no-follow-symlinks \
  --storage-class STANDARD \
  --only-show-errors

# 2. マニフェストと環境仕様（小さい）
aws s3 sync "$WORK" "$S3/manifest/" \
  --exclude "awscli*" --exclude "*.err" \
  --storage-class STANDARD \
  --only-show-errors

# 3. リポジトリの git 管理外ファイル（preds/*.npz, 541 MB）
aws s3 sync /home/ubuntu/rba-experiments/results/phase4/metric_audit/preds \
  "$S3/repo-untracked/results/phase4/metric_audit/preds/" \
  --storage-class STANDARD --only-show-errors

# 4. リポジトリ自体のミラー（バンドル 1 本。GitHub が消えても復元できる）
git -C /home/ubuntu/rba-experiments bundle create "$WORK/rba-experiments.bundle" --all
aws s3 cp "$WORK/rba-experiments.bundle" "$S3/repo-untracked/rba-experiments.bundle" \
  --storage-class STANDARD --only-show-errors

echo "完了 $(date -u +%FT%TZ)"
