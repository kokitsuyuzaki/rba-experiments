#!/bin/bash
# Phase 7c バックアップ (3/4): 保存先を読み戻して SHA-256 を再計算し、マニフェストと照合する。
#
# なぜ読み戻すのか: マルチパートアップロードの ETag は MD5 でも SHA-256 でもない
# （パートごとのダイジェストの複合値）。S3 が保持する ChecksumSHA256 も、マルチパートでは
# パート複合値であって全体の SHA-256 ではない。したがってサイズや ETag の比較では
# 完全な検証にならない。同一リージョンの EC2 への GET には転送料がかからないので、
# 全オブジェクトを読み戻して再ハッシュするのが最も確実で、かつ安い。
#
# 使い方: 03_verify.sh [sample|full]   既定は sample
set -uo pipefail
export PATH="/data/tmp/awscli/bin:$PATH"

WORK=/data/tmp/phase7c_backup
BUCKET=$(cat "$WORK/BUCKET")
PREFIX="rba-backup/2026-12-27"
MODE="${1:-sample}"
PY=/data/conda/envs/rba-additive/bin/python

echo "[1/3] マニフェスト自体の整合性"
"$PY" "$(dirname "$0")/verify_lib.py" || { echo "マニフェストが不完全。検証を中止する。"; exit 1; }

echo "[2/3] 保存先の件数とバイト数"
aws s3 ls "s3://$BUCKET/$PREFIX/data-rba/" --recursive --summarize \
  | tail -3 | tee "$WORK/s3_summary.txt"

echo "[3/3] 読み戻して再ハッシュ (mode=$MODE)"
# 空白を含むパスがあるため、awk のフィールド分割は使わず Python で読む。
"$PY" - "$MODE" "$BUCKET" "$PREFIX" "$WORK" <<'PYEOF'
import hashlib, subprocess, sys, concurrent.futures as cf
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts/phase7c")
from verify_lib import load_sha256

mode, bucket, prefix, work = sys.argv[1:5]
sha = load_sha256()
items = sorted(sha.items())
if mode != "full":
    # 代表: 予測行列・チェックポイント・分割・ログ・前処理を、全体から等間隔で抜く
    key = ('.npz', '.npy', '.pt', '.ckpt', '.pkl', '.h5ad', '.log')
    items = [kv for kv in items if kv[0].endswith(key) or 'split' in kv[0]][::97]
print(f"検証対象 {len(items)} オブジェクト", flush=True)

def check(kv):
    rel, want = kv
    p = subprocess.run(["aws", "s3", "cp", f"s3://{bucket}/{prefix}/data-rba/{rel}", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if p.returncode != 0:
        return ("ERROR", rel, want, "")
    got = hashlib.sha256(p.stdout).hexdigest()
    return ("OK" if got == want else "MISMATCH", rel, want, got)

ok = bad = err = 0
with open(f"{work}/verify_{mode}.tsv", "w") as out, \
     cf.ThreadPoolExecutor(max_workers=6) as ex:
    for status, rel, want, got in ex.map(check, items):
        out.write(f"{status}\t{rel}\t{want}\t{got}\n")
        if status == "OK": ok += 1
        elif status == "MISMATCH": bad += 1
        else: err += 1
print(f"OK={ok}  MISMATCH={bad}  ERROR={err}")
sys.exit(0 if (bad == 0 and err == 0) else 1)
PYEOF
