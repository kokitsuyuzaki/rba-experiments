#!/bin/bash
# Phase 7d (2/5): /data の全内容を新 EBS へコピーする。
#
#   -a            : 再帰・属性・所有権・タイムスタンプ・シンボリックリンクを維持（リンクは辿らない）
#   -H            : ハードリンクを維持
#   -A -X         : ACL と拡張属性を維持
#   --numeric-ids : UID/GID を数値のまま持ち越す
#   --one-file-system : /data 配下に別マウントが現れても越境しない
#   --info=progress2  : 進捗
#   --delete は使わない。既存の転送先データを消さない。
set -euo pipefail
SRC=/data/
DST=/mnt/rba-new/

mountpoint -q /mnt/rba-new || { echo "中止: /mnt/rba-new がマウントされていない"; exit 1; }
[ "$(findmnt -no SOURCE /mnt/rba-new)" = "$(findmnt -no SOURCE /data)" ] && {
  echo "中止: /mnt/rba-new と /data が同じデバイスを指している"; exit 1; }

echo "開始 $(date -u +%FT%TZ)"
echo "コピー元: $SRC ($(findmnt -no SOURCE /data))"
echo "コピー先: $DST ($(findmnt -no SOURCE /mnt/rba-new))"

sudo rsync -aHAX --numeric-ids --one-file-system --info=progress2 \
  "$SRC" "$DST"

echo "完了 $(date -u +%FT%TZ)"
sudo df -h /data /mnt/rba-new
