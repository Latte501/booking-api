#!/usr/bin/env bash
# Day 6：讓 GitHub Actions 用 Workload Identity Federation（WIF）部署到 Cloud Run
# 只需要跑一次。全部免費（服務帳號、WIF、IAM 都不計費）。
# 執行：bash scripts/setup-wif.sh
set -euo pipefail

PROJECT_ID=booking-api-demo-1216
PROJECT_NUMBER=1093292144210                 # Cloud Run 網址裡那串數字
REGION=asia-east1
GITHUB_REPO=Latte501/booking-api             # 只信任這個 repo
DEPLOYER=github-deployer@${PROJECT_ID}.iam.gserviceaccount.com
RUNTIME_SA=booking-api-run@${PROJECT_ID}.iam.gserviceaccount.com   # Day 5 建的，Cloud Run 執行時的身分

gcloud config set project "$PROJECT_ID"

# 0. WIF 換 token 需要的兩個 API（啟用免費）
gcloud services enable iamcredentials.googleapis.com sts.googleapis.com

# 1. CD 專用服務帳號（不是 Cloud Run 執行用的那個）
gcloud iam service-accounts create github-deployer \
  --display-name="GitHub Actions deployer (CD only)"

# 2. 最小權限：三件事，各自綁在最小的範圍
#   (a) push image：只綁在 booking-api 這個倉庫，不是整個專案
gcloud artifacts repositories add-iam-policy-binding booking-api \
  --location="$REGION" \
  --member="serviceAccount:${DEPLOYER}" \
  --role=roles/artifactregistry.writer
#   (b) 部署 Cloud Run 新版本
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${DEPLOYER}" \
  --role=roles/run.developer \
  --condition=None
#   (c) actAs：只能讓新版本「以 booking-api-run 的身分」執行，不能挑別的帳號（防權限提升）
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_SA" \
  --member="serviceAccount:${DEPLOYER}" \
  --role=roles/iam.serviceAccountUser

# 3. Workload Identity Pool（「信任外部身分」的容器）＋ GitHub OIDC provider
gcloud iam workload-identity-pools create github \
  --location=global \
  --display-name="GitHub Actions"

#   attribute-condition：櫃檯檢查身分證 → 只接受這個 repo 的 main 分支
#   （別人的 repo、fork、其他分支拿 GitHub token 來也換不到）
gcloud iam workload-identity-pools providers create-oidc github-oidc \
  --location=global \
  --workload-identity-pool=github \
  --issuer-uri="https://token.actions.githubusercontent.com" \
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
  --attribute-condition="assertion.repository=='${GITHUB_REPO}' && assertion.ref=='refs/heads/main'"

# 4. 允許「通過檢查的 GitHub 身分」扮演 github-deployer
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER" \
  --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/github/attribute.repository/${GITHUB_REPO}"

echo
echo "完成。workflow 要用的兩個值（不是機密，可以寫進 workflow）："
echo "  workload_identity_provider: projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/github/providers/github-oidc"
echo "  service_account:            ${DEPLOYER}"
