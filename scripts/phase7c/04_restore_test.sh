#!/bin/bash
# Phase 7c バックアップ (4/4): 元の場所とは別の一時ディレクトリに実際に復元し、
# ハッシュ一致と、適切なライブラリで読み出せることを確認する。
#
# 復元先は /data/tmp/phase7c_restore_test（/data/rba の外。元データには一切触らない）。
set -euo pipefail
export PATH="/data/tmp/awscli/bin:$PATH"

WORK=/data/tmp/phase7c_backup
BUCKET=$(cat "$WORK/BUCKET")
PREFIX="rba-backup/2026-12-27"
DEST=/data/tmp/phase7c_restore_test
rm -rf "$DEST"; mkdir -p "$DEST"

# 代表: 予測行列 / チェックポイント / 分割 / 環境定義 / ログ
for p in \
  "data-rba/runs/01_CPA" \
  "data-rba/runs/12_scLAMBDA" \
  "data-rba/processed/02_GEARS/data/norman/splits" \
  "data-rba/logs/15_scGenePT" \
  "manifest/env_specs" ; do
  echo "--- restore $p"
  aws s3 sync "s3://$BUCKET/$PREFIX/$p" "$DEST/$p" --only-show-errors
done
aws s3 cp "s3://$BUCKET/$PREFIX/repo-untracked/results/phase4/metric_audit/preds/01_CPA.npz" \
  "$DEST/01_CPA.npz" --only-show-errors

# ハッシュ照合（マニフェストの該当行だけ）
echo "--- hash check"
( cd "$DEST/data-rba" 2>/dev/null && find . -type f -printf '%P\n' | while read -r f; do
    want=$(awk -v k="$f" '$2==k{print $1}' "$WORK/sha256_raw.txt" | head -1)
    [ -z "$want" ] && continue
    got=$(sha256sum "$f" | cut -d' ' -f1)
    [ "$want" = "$got" ] && echo "OK $f" || echo "MISMATCH $f"
  done ) | tee "$WORK/restore_hashes.txt" | awk '/^MISMATCH/{m++} /^OK/{o++} END{print "OK="o" MISMATCH="m+0}'

# ライブラリで読めるか
echo "--- readability"
/data/conda/envs/rba-additive/bin/python - <<'PY'
import numpy as np, glob, pathlib, pickle, sys
d=pathlib.Path('/data/tmp/phase7c_restore_test')
z=np.load(d/'01_CPA.npz', allow_pickle=True)
print('npz keys:', list(z.keys())[:6], 'ok')
for p in list(d.rglob('*.pkl'))[:3]:
    with open(p,'rb') as fh: pickle.load(fh); print('pickle ok:', p.name)
for p in list(d.rglob('*.npy'))[:3]:
    print('npy ok:', p.name, np.load(p, allow_pickle=True).shape)
PY
echo "復元テスト完了。$DEST は検証用なので、確認後に削除してよい。"
