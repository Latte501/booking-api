# GCP 資源清單（booking-api 部署練習）

> 目的：記錄每一個在 GCP 上建立的資源，練習結束後照著清單清理，避免忘記刪而持續計費。
> 最快的清理方式：**刪除整個專案**（專案裡所有資源會一起刪除，30 天內可復原）。
>
> ```bash
> gcloud projects delete booking-api-demo-1216
> ```

## 基本資訊

| 項目 | 值 |
|---|---|
| 帳單 | 免費試用帳戶（$300 抵免額，90 天，到期不自動扣款） |
| 專案 ID | `booking-api-demo-1216` |
| 預設區域 | `asia-east1`（台灣） |

## 資源

| 建立日期 | 類型 | 名稱 | 區域 | 是否計費 | 清理指令 |
|---|---|---|---|---|---|
| 2026-12-16 | 專案 | `booking-api-demo-1216` | global | 否（本身免費） | `gcloud projects delete booking-api-demo-1216` |
| 2026-12-16 | Artifact Registry（Docker 倉庫） | `booking-api` | asia-east1 | 幾乎 $0（前 0.5 GB 免費，超過約 $0.1/GB/月） | `gcloud artifacts repositories delete booking-api --location=asia-east1` |
| 2026-12-16 | **Cloud SQL（PostgreSQL 16）** | `booking-db`（db-f1-micro、Enterprise、10 GB HDD、無 HA、無自動備份） | asia-east1 | **是，約 $10/月**（按小時計；停機時只收硬碟） | `gcloud sql instances delete booking-db`（省錢暫停：`gcloud sql instances patch booking-db --activation-policy=NEVER`） |
| 2026-12-16 | Cloud SQL 資料庫 | `booking`（在 booking-db 裡） | — | 含在 instance | 隨 instance 刪除 |
| 2026-12-16 | Cloud SQL 使用者 | `booking`（隨機密碼，只存在 Secret Manager） | — | 否 | 隨 instance 刪除 |
| 2026-12-16 | Secret Manager | `DATABASE_URL`（Unix socket 連線字串） | global | 幾乎 $0（前 6 個版本免費） | `gcloud secrets delete DATABASE_URL` |
| 2026-12-16 | Secret Manager | `SECRET_KEY`（Django） | global | 幾乎 $0 | `gcloud secrets delete SECRET_KEY` |
| 2026-12-16 | 服務帳號 | `booking-api-run@booking-api-demo-1216.iam.gserviceaccount.com`（專案：cloudsql.client；secret：secretAccessor 只綁 DATABASE_URL、SECRET_KEY） | global | 否 | `gcloud iam service-accounts delete booking-api-run@booking-api-demo-1216.iam.gserviceaccount.com` |
| 2026-12-17 | Cloud Run Job | `seed-services`（`manage.py seed --services-only`，只建 5 個服務、不建任何帳號） | asia-east1 | 只在執行時計費 | `gcloud run jobs delete seed-services --region=asia-east1` |
| 2026-12-17 | Cloud Run Job | `migrate`（同一個 image，跑 `manage.py migrate`） | asia-east1 | 只在執行時計費（一次 < $0.01） | `gcloud run jobs delete migrate --region=asia-east1` |
| 2026-12-16 | Docker image | `asia-east1-docker.pkg.dev/booking-api-demo-1216/booking-api/web:v1`、`web:v2`（linux/amd64） | asia-east1 | 含在 Artifact Registry | 隨倉庫一起刪除 |
| 2026-12-17 | 服務帳號（CD 專用） | `github-deployer@booking-api-demo-1216.iam.gserviceaccount.com`（倉庫 `booking-api`：artifactregistry.writer；專案：run.developer；`booking-api-run`：serviceAccountUser） | global | 否 | `gcloud iam service-accounts delete github-deployer@booking-api-demo-1216.iam.gserviceaccount.com` |
| 2026-12-17 | Workload Identity Pool + OIDC provider | pool `github` / provider `github-oidc`（只接受 `Latte501/booking-api` 的 `refs/heads/main`） | global | 否 | `gcloud iam workload-identity-pools delete github --location=global` |
| 2026-12-17 | Docker image（CD 自動產生） | `web:<commit SHA>`，例如 `web:09e6f32…`，每次 push main 一個 | asia-east1 | 含在 Artifact Registry（每個約 100 MB，可設清理政策只留最近 N 個） | 隨倉庫一起刪除 |
| 2026-12-17 | **Cloud Run 服務（公開）** | `booking-api` → https://booking-api-1093292144210.asia-east1.run.app（min 0 / max 1 instance，`--allow-unauthenticated`） | asia-east1 | 免費額度內幾乎 $0（縮到 0 時不計費） | `gcloud run services delete booking-api --region=asia-east1` |
| 2026-12-17 | Docker image（FastAPI 範例） | `fastapi:d80a91a`（第一次手動 build/push）；之後 `fastapi:<commit SHA>` 由 GitHub Actions 的 `deploy-fastapi` job 自動產生 | asia-east1 | 含在 Artifact Registry | 隨倉庫一起刪除 |
| 2026-12-17 | **Cloud Run 服務（公開，FastAPI 範例）** | `booking-fastapi` → https://booking-fastapi-1093292144210.asia-east1.run.app（唯讀 `/services`、`/docs`；min 0 / max 1；2026-12-18 起改用專屬服務帳號 `booking-fastapi-run`、secret `FASTAPI_DATABASE_URL`（唯讀 DB 使用者 `fastapi_ro`）和 Cloud SQL） | asia-east1 | 免費額度內幾乎 $0（縮到 0 時不計費） | `gcloud run services delete booking-fastapi --region=asia-east1` |
| 2026-12-17 | Log-based metric（counter） | `booking_5xx_count`（filter：cloud_run_revision ＋ service `booking-api` ＋ `jsonPayload.logger="booking.request"` ＋ `severity>=ERROR`） | global | 幾乎 $0（在 Monitoring 免費額度內） | `gcloud logging metrics delete booking_5xx_count` |
| 2026-12-17 | Uptime check | `booking-api-health-RUZ1LlLAULY`（HTTPS `/health`，每 5 分鐘，asia-pacific / usa-oregon / europe，timeout 10s） | global | $0（每月約 2.6 萬次，免費額度 100 萬次） | `gcloud monitoring uptime delete booking-api-health-RUZ1LlLAULY` |
| 2026-12-17 | 通知管道（email） | `Booking API on-call`（`notificationChannels/15287622060527987788`） | global | 否 | `gcloud beta monitoring channels delete projects/booking-api-demo-1216/notificationChannels/15287622060527987788` |
| 2026-12-17 | Alert policy | `booking-api /health down (2+ regions, 5 min)`（定義在 `monitoring/uptime-alert.json`） | global | 很小（每個條件約 $0.10/月，以 GCP 價目表為準） | `gcloud monitoring policies list` 找 ID → `gcloud monitoring policies delete <ID>` |
| 2026-12-17 | Alert policy | `booking-api 5xx > 10 in 5 min`（定義在 `monitoring/error-rate-alert.json`） | global | 同上 | 同上 |
| 2026-12-18 | **Cloud Run 服務（私有，admin 後台）** | `booking-admin` → https://booking-admin-1093292144210.asia-east1.run.app（同一個 `web:<SHA>` image；`ADMIN_ENABLED=True`；`--no-allow-unauthenticated --iap`；min 0 / max 1；`booking-api-run` 服務帳號、`DATABASE_URL`／`SECRET_KEY` secret、Cloud SQL） | asia-east1 | 免費額度內幾乎 $0（縮到 0 時不計費） | `gcloud run services delete booking-admin --region=asia-east1` |
| 2026-12-18 | IAP（Cloud Run 直接整合） | `booking-admin` 上的 IAP；IAP 服務代理 `service-1093292144210@gcp-sa-iap` 有 `run.invoker`；`user:lattelee20260114@gmail.com` 有 `iap.httpsResourceAccessor` | asia-east1 | IAP 本身不收費 | 隨 `booking-admin` 刪除 |
| 2026-12-18 | 服務帳號（FastAPI 專用） | `booking-fastapi-run@booking-api-demo-1216.iam.gserviceaccount.com`（專案：cloudsql.client；secret：secretAccessor 只綁 `FASTAPI_DATABASE_URL`；讀不到 `SECRET_KEY`、`DATABASE_URL`；`github-deployer` 對它有 serviceAccountUser） | global | 否 | `gcloud iam service-accounts delete booking-fastapi-run@booking-api-demo-1216.iam.gserviceaccount.com` |
| 2026-12-18 | Secret Manager | `FASTAPI_DATABASE_URL`（`fastapi_ro` 的 Unix socket 連線字串，密碼隨機 48 字元 hex） | global | 幾乎 $0 | `gcloud secrets delete FASTAPI_DATABASE_URL` |
| 2026-12-18 | Cloud SQL 使用者（SQL `CREATE ROLE` 建立，**不是** `gcloud sql users create`，避免自動加入 cloudsqlsuperuser） | `fastapi_ro`：只有 `CONNECT booking`、`USAGE public`、`SELECT bookings_serviceitem` | — | 否 | 在 DB 執行 `DROP ROLE fastapi_ro;`（或隨 instance 刪除） |

## 部署設定摘要（Cloud Run 服務 `booking-api`）

| 項目 | 值 | 理由 |
|---|---|---|
| image | `web:<commit SHA>`（Day 6 起由 GitHub Actions 自動部署；之前手動 `web:v3`） | v2 新增 `/health`（Cloud Run 前端會攔下 `/healthz`）；v3 新增 seed `--services-only` |
| 服務帳號 | `booking-api-run` | 最小權限，不用預設的 Editor 帳號 |
| Cloud SQL | `--add-cloudsql-instances` → `/cloudsql/...` Unix socket | 不開放 DB 公開連線，走 IAM 驗證的通道 |
| Secret | `DATABASE_URL`、`SECRET_KEY`（`:latest`） | 密碼不出現在主控台、shell 歷史、CI log |
| 環境變數 | `ALLOWED_HOSTS`、`CSRF_TRUSTED_ORIGINS`（正式網址）；`DEBUG` 不設（預設 False）；`REDIS_URL` 不設 | 沒有 Redis → LocMemCache |
| 擴展 | min 0 / max 1；gunicorn 1 worker × 8 threads | 沒 Redis 時快取、限流只能在單一 process 內正確 |

## 清理順序（不刪整個專案時）

1. `gcloud run services delete booking-api --region=asia-east1` / `gcloud run services delete booking-fastapi --region=asia-east1` / `gcloud run services delete booking-admin --region=asia-east1`
2. `gcloud run jobs delete migrate --region=asia-east1` / `gcloud run jobs delete seed-services --region=asia-east1`
3. `gcloud sql instances delete booking-db`　← **唯一會持續計費的資源，最重要**
4. `gcloud secrets delete DATABASE_URL` / `gcloud secrets delete SECRET_KEY` / `gcloud secrets delete FASTAPI_DATABASE_URL`
5. `gcloud artifacts repositories delete booking-api --location=asia-east1`
6. `gcloud iam workload-identity-pools delete github --location=global` / `gcloud iam service-accounts delete github-deployer@booking-api-demo-1216.iam.gserviceaccount.com`
7. `gcloud iam service-accounts delete booking-api-run@booking-api-demo-1216.iam.gserviceaccount.com` / `gcloud iam service-accounts delete booking-fastapi-run@booking-api-demo-1216.iam.gserviceaccount.com`
8. 監控：先刪兩個 alert policy（`gcloud monitoring policies list` / `delete <ID>`）→ `gcloud monitoring uptime delete booking-api-health-RUZ1LlLAULY` → 刪通知管道 → `gcloud logging metrics delete booking_5xx_count`
9. （或一次全部）`gcloud projects delete booking-api-demo-1216`

## 已啟用的 API

（啟用 API 本身不收費）

- [x] run.googleapis.com（2026-12-16 啟用）
- [x] artifactregistry.googleapis.com（2026-12-16 啟用）
- [x] sqladmin.googleapis.com（2026-12-16 啟用）
- [x] secretmanager.googleapis.com（2026-12-16 啟用）
- [x] iamcredentials.googleapis.com、sts.googleapis.com（2026-12-17 啟用，WIF 用）
- [x] logging.googleapis.com、monitoring.googleapis.com（專案預設啟用，Day 6 用來建 metric、uptime、alert）
- [x] iap.googleapis.com、cloudresourcemanager.googleapis.com（2026-12-18 啟用，`booking-admin` 的 IAP 用）
