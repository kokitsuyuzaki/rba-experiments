#!/bin/bash
# Phase 7d (4/5): /data を新 EBS へ切り替える。
# fstab は UUID で書く。root や他ボリュームの行は触らない。
# /data が未マウントのとき root へ書けないようにする chattr +i はそのまま維持する。
set -euo pipefail
NEW_VOL="vol05510f0c23797ccf6"
DEV=$(readlink -f "/dev/disk/by-id/nvme-Amazon_Elastic_Block_Store_${NEW_VOL}")
NEW_UUID=$(sudo blkid -s UUID -o value "$DEV")
OLD_UUID=$(grep ' /data ' /etc/fstab | sed -n 's/^UUID=\([^ ]*\).*/\1/p')
[ -n "$NEW_UUID" ] || { echo "中止: 新 UUID を取得できない"; exit 1; }
echo "旧 UUID: $OLD_UUID"
echo "新 UUID: $NEW_UUID"

echo "--- 使用中のプロセスが無いことを確認 ---"
# fuser -vm は先頭に "USER PID ACCESS COMMAND" という見出し行を必ず出す。これを数えると
# 使用中のプロセスが無くても中止になるので、見出し行と kernel mount の行を除いて判定する。
if sudo fuser -vm /data 2>&1 | grep -v 'kernel mount' | grep -vE '^ *USER +PID +ACCESS +COMMAND *$' | grep -q '[^[:space:]]'; then
  echo "中止: /data を使っているプロセスがある"; sudo fuser -vm /data 2>&1; exit 1
fi
if sudo lsof +D /data 2>/dev/null | grep -q .; then
  echo "中止: /data 配下に開かれたファイルがある"; sudo lsof +D /data 2>/dev/null | head; exit 1
fi

echo "--- アンマウント ---"
sudo umount /mnt/rba-new
sudo umount /data
echo "--- /data が空で immutable のままか確認 ---"
lsattr -d /data | head -1
[ -z "$(ls -A /data)" ] || { echo "警告: 未マウントの /data に中身がある"; ls -A /data | head; }

echo "--- fstab を書き換える（/data の行だけ）---"
sudo cp -a /etc/fstab "/etc/fstab.bak.$(date -u +%Y%m%dT%H%M%SZ)"
sudo sed -i "s|^UUID=${OLD_UUID} /data |UUID=${NEW_UUID} /data |" /etc/fstab
grep ' /data ' /etc/fstab
sudo findmnt --verify --verbose | tail -5

echo "--- マウント ---"
sudo systemctl daemon-reload
sudo mount /data
findmnt /data
df -h /data
[ "$(lsblk -dno SERIAL "$(findmnt -no SOURCE /data)")" = "$NEW_VOL" ] \
  && echo "OK: /data は新 EBS ($NEW_VOL)" || { echo "異常: 期待したボリュームでない"; exit 1; }
