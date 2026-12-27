#!/bin/bash
# Phase 7d (3/5): コピーの全数検証。
#   A. rsync の --checksum 付き dry-run で差分ゼロを確認する（全ファイルの中身を比較する）
#   B. 件数・合計バイト数・シンボリックリンク・空ディレクトリを突き合わせる
#   C. phase7c マニフェスト（/data/rba の SHA-256）を新側で再計算して照合する
set -uo pipefail
RC=0
OUT="${RBA_VERIFY_OUT:-/tmp/claude-1000/s/183012991968/scratchpad/phase7d}"
mkdir -p "$OUT"
mountpoint -q /mnt/rba-new || { echo "中止: /mnt/rba-new 未マウント"; exit 1; }

echo "=== A. rsync --checksum dry-run（差分が出なければ全ファイルの中身が一致）==="
# copy.log（本スクリプト群が転送中に書く作業ログ）は転送のあいだ成長し続けるので、
# 差分判定からは除く。研究データではない。
sudo rsync -aHAXn --numeric-ids --one-file-system --checksum --itemize-changes \
  --exclude 'tmp/phase7c_backup/copy.log' \
  /data/ /mnt/rba-new/ > "$OUT"/rsync_diff.txt 2>&1
DIFF=$(grep -vc '^$' "$OUT"/rsync_diff.txt || true)
echo "差分行数: $DIFF"
if [ "$DIFF" != "0" ]; then echo "--- 先頭 40 行 ---"; head -40 "$OUT"/rsync_diff.txt; RC=1; fi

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
# マニフェストは**コピー元**のものを使う。コピー先の控えを使うと、控えごと壊れていた場合に
# 自己矛盾なく「一致」と出てしまう。
MAN=/data/tmp/phase7c_backup/sha256_raw.txt
[ -f "$MAN" ] || { echo "中止: マニフェストが無い"; exit 1; }
( cd /mnt/rba-new/rba && sudo sha256sum -c --quiet "$MAN" ) > "$OUT"/sha_check.txt 2>&1
BAD=$(grep -c 'FAILED\|No such file\|cannot' "$OUT"/sha_check.txt || true)
CHECKED=$(wc -l < "$MAN")
echo "照合したファイル: $CHECKED / 不一致・欠落: $BAD"
if [ "$BAD" != "0" ]; then head -20 "$OUT"/sha_check.txt; RC=1; fi

echo
[ "$RC" = "0" ] && echo "=== 全検証 PASS ===" || echo "=== 検証 FAIL: 切替を行わない ==="
exit $RC
