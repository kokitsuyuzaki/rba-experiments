#!/bin/bash
# Phase 7d (5/5): 旧 EBS へ即座に戻す。旧ボリュームが接続されている限り有効。
set -euo pipefail
OLD_VOL="vol0d7e441eb9675f00d"
DEV=$(readlink -f "/dev/disk/by-id/nvme-Amazon_Elastic_Block_Store_${OLD_VOL}")
OLD_UUID=$(sudo blkid -s UUID -o value "$DEV")
echo "旧 EBS: $OLD_VOL -> $DEV (UUID $OLD_UUID)"
sudo fuser -km /data 2>/dev/null || true
sudo umount /data || true
sudo cp -a /home/ubuntu/fstab.before-migration /etc/fstab
grep ' /data ' /etc/fstab
sudo systemctl daemon-reload
sudo mount /data
findmnt /data; df -h /data
echo "ロールバック完了。/data は旧 EBS に戻った。"
