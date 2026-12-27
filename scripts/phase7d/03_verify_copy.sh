#!/bin/bash
# Phase 7d (3/5): コピーの全数検証。
#   A. rsync の --checksum 付き dry-run で差分ゼロを確認する（全ファイルの中身を比較する）
#   B. 件数・合計バイト数・シンボリックリンク・空ディレクトリを突き合わせる
#   C. phase7c マニフェスト（/data/rba の SHA-256）を新側で再計算して照合する
set -uo pipefail
RC=0
mountpoint -q /mnt/rba-new || { echo "中止: /mnt/rba-new 未マウント"; exit 1; }

echo "=== A. rsync --checksum dry-run（差分が出なければ全ファイルの中身が一致）==="
sudo rsync -aHAXn --numeric-ids --one-file-system --checksum --itemize-changes \
  /data/ /mnt/rba-new/ > /tmp/rsync_diff.txt 2>&1
DIFF=$(grep -vc '^$' /tmp/rsync_diff.txt || true)
echo "差分行数: $DIFF"
if [ "$DIFF" != "0" ]; then echo "--- 先頭 40 行 ---"; head -40 /tmp/rsync_diff.txt; RC=1; fi

echo
echo "=== B. 件数・バイト数・リンク・空ディレクトリ ==="
for side in /data /mnt/rba-new; do
  printf "%-14s files=%-8s dirs=%-7s symlinks=%-6s bytes=%s\n" "$side" \
    "$(sudo find $side -xdev -type f | wc -l)" \
    "$(sudo find $side -xdev -type d | wc -l)" \
    "$(sudo find $side -xdev -type l | wc -l)" \
    "$(sudo find $side -xdev -type f -printf '%s\n' | awk '{s+=$1} END{print s+0}')"
done

echo
echo "=== C. phase7c マニフェストによる /data/rba の SHA-256 照合（22,478 ファイル）==="
MAN=/mnt/rba-new/tmp/phase7c_backup/sha256_raw.txt
[ -f "$MAN" ] || MAN=/data/tmp/phase7c_backup/sha256_raw.txt
( cd /mnt/rba-new/rba && sudo sha256sum -c --quiet "$MAN" ) > /tmp/sha_check.txt 2>&1
BAD=$(grep -c ':' /tmp/sha_check.txt || true)
echo "不一致・読めなかったファイル: $BAD"
if [ "$BAD" != "0" ]; then head -20 /tmp/sha_check.txt; RC=1; fi

echo
[ "$RC" = "0" ] && echo "=== 全検証 PASS ===" || echo "=== 検証 FAIL: 切替を行わない ==="
exit $RC
