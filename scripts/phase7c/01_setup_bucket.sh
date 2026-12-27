#!/bin/bash
# Phase 7c バックアップ (1/4): AWS CLI の導入とバックアップ用バケットの作成。
#
# 前提: このインスタンスに s3:CreateBucket / PutObject 等を許可した IAM ロールが
#       アタッチされていること（scripts/phase7c/iam_policy_rba_backup.json）。
#       長期アクセスキーは作らない。認証情報はインスタンスメタデータ経由のみ。
# 冪等: バケットが既にあれば作成をスキップする。既存オブジェクトは変更しない。
set -euo pipefail

REGION=ap-northeast-1
WORK=/data/tmp/phase7c_backup

# --- AWS CLI（root を汚さないよう /data 配下に入れる） ---
export PATH="/data/tmp/awscli/v2/current/bin:$PATH"
if ! command -v aws >/dev/null; then
  echo "[1/3] AWS CLI v2 を /data/tmp/awscli に導入する"
  mkdir -p /data/tmp/awscli_dl && cd /data/tmp/awscli_dl
  curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
  unzip -q -o awscliv2.zip
  ./aws/install --install-dir /data/tmp/awscli --bin-dir /data/tmp/awscli/bin --update
  export PATH="/data/tmp/awscli/bin:$PATH"
fi
aws --version

# --- 呼び出し元の確認（アカウント ID はバケット名に使う） ---
echo "[2/3] 呼び出し元の確認"
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
BUCKET="rba-backup-${ACCOUNT}-apne1"
echo "$BUCKET" > "$WORK/BUCKET"
echo "bucket: $BUCKET (region $REGION)"

# --- バケットの作成と保護設定 ---
echo "[3/3] バケットの作成と保護設定"
if aws s3api head-bucket --bucket "$BUCKET" 2>/dev/null; then
  echo "既に存在する。作成をスキップし、設定も変更しない。"
else
  aws s3api create-bucket --bucket "$BUCKET" --region "$REGION" \
    --create-bucket-configuration "LocationConstraint=$REGION"
  aws s3api put-public-access-block --bucket "$BUCKET" \
    --public-access-block-configuration \
    "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
  aws s3api put-bucket-encryption --bucket "$BUCKET" \
    --server-side-encryption-configuration \
    '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"},"BucketKeyEnabled":true}]}'
  aws s3api put-bucket-versioning --bucket "$BUCKET" \
    --versioning-configuration Status=Enabled
  echo "作成した。public access block / SSE-S3 / versioning を有効にした。"
fi

echo "--- 確認 ---"
aws s3api get-public-access-block --bucket "$BUCKET"
aws s3api get-bucket-encryption --bucket "$BUCKET"
aws s3api get-bucket-versioning --bucket "$BUCKET"
echo "OK: $BUCKET"
