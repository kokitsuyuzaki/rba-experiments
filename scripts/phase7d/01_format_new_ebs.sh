#!/bin/bash
# Phase 7d (1/5): 新しい 1000 GiB EBS を ext4 で初期化する。**不可逆。**
#
# 安全装置
#   - 対象はボリューム ID で指定する（nvme 番号は再起動で変わるので信用しない）。
#   - root / 旧 /data / instance store のいずれでもないことを、シリアル・MODEL・
#     マウント状態・ホルダーの 4 系統から独立に確認する。
#   - マウント中なら中止する。
#   - 環境変数 RBA_CONFIRM_FORMAT に対象ボリューム ID と同じ文字列が入っていなければ中止する。
set -euo pipefail

NEW_VOL="vol05510f0c23797ccf6"
OLD_VOL="vol0d7e441eb9675f00d"   # 現 /data。絶対に触らない
ROOT_VOL="vol0d97d9f85ff5bfd9e"  # root。絶対に触らない
LABEL="rba-data"

DEV=$(readlink -f "/dev/disk/by-id/nvme-Amazon_Elastic_Block_Store_${NEW_VOL}")
echo "対象: $NEW_VOL -> $DEV"

# --- 1. シリアルが一致するか ---
SERIAL=$(lsblk -dno SERIAL "$DEV")
[ "$SERIAL" = "$NEW_VOL" ] || { echo "中止: シリアル不一致 ($SERIAL)"; exit 1; }

# --- 2. root でも旧 /data でもないか ---
for bad in "$OLD_VOL" "$ROOT_VOL"; do
  [ "$SERIAL" = "$bad" ] && { echo "中止: 保護対象のボリューム"; exit 1; }
done

# --- 3. EBS であって instance store ではないか ---
MODEL=$(lsblk -dno MODEL "$DEV")
[ "$MODEL" = "Amazon Elastic Block Store" ] || { echo "中止: MODEL が EBS でない ($MODEL)"; exit 1; }

# --- 4. どこにもマウントされていないか、ホルダーが無いか ---
findmnt -S "$DEV" >/dev/null && { echo "中止: マウント中"; exit 1; }
grep -q "$(basename "$DEV")" /proc/mounts && { echo "中止: /proc/mounts に出ている"; exit 1; }
[ -z "$(ls -A "/sys/block/$(basename "$DEV")/holders/" 2>/dev/null)" ] || { echo "中止: ホルダーがある"; exit 1; }

# --- 5. 旧 /data が今もマウントされていることを確認（取り違え検知） ---
CUR=$(findmnt -no SOURCE /data)
[ "$(lsblk -dno SERIAL "$CUR")" = "$OLD_VOL" ] || { echo "中止: /data の実体が想定と違う"; exit 1; }

# --- 6. 明示確認 ---
echo
echo "*** この操作は不可逆である ***"
echo "  初期化するもの : $NEW_VOL ($DEV, $(lsblk -dno SIZE "$DEV"))"
echo "  保持するもの   : $OLD_VOL (現 /data), $ROOT_VOL (root), instance store 2 本"
echo "  現在の中身     : パーティション・FS 署名なし。先頭/末尾 4 KiB はゼロ、"
echo "                   間の約 1000 GiB は圧縮不能なランダムデータ（復元不可になる）"
echo
[ "${RBA_CONFIRM_FORMAT:-}" = "$NEW_VOL" ] || {
  echo "中止: 確認が無い。実行するなら RBA_CONFIRM_FORMAT=$NEW_VOL を付けて再実行する。"
  exit 1
}

echo "--- mkfs.ext4 を実行する ---"
sudo mkfs.ext4 -L "$LABEL" -m 0 -E lazy_itable_init=0,lazy_journal_init=0 "$DEV"
sudo blkid "$DEV"
echo "完了。UUID を控えること。"
