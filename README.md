# Booking API

預約服務的 RESTful API，使用 Django REST Framework、PostgreSQL、Redis，以 Docker 開發，部署於 GCP Cloud Run。

> 練習專案，所有資料皆為 Faker 產生的假資料。

## 技術
Python 3.12 · Django 5.2 · DRF 3.16 · SimpleJWT · PostgreSQL 16 · Redis 7 · Docker Compose · drf-spectacular（OpenAPI）

## 本機啟動

```bash
cp .env.example .env          # 填入 SECRET_KEY 與資料庫密碼
docker compose up --build -d  # 啟動 web / db / redis
docker compose exec web python manage.py seed             # 產生假資料
docker compose exec web python manage.py createsuperuser  # 建立後台帳號
```

| 網址 | 說明 |
|---|---|
| http://localhost:8001/api/docs/ | Swagger UI（API 文件，可直接試打） |
| http://localhost:8001/api/ | DRF browsable API |
| http://localhost:8001/admin/ | Django 後台 |

## 認證（JWT）

| 方法 | 路徑 | 說明 |
|---|---|---|
| POST | `/api/auth/token/` | 帳號密碼登入，取得 `access`（15 分鐘）與 `refresh`（7 天） |
| POST | `/api/auth/token/refresh/` | 以 refresh 換發新 token，舊 refresh 立即作廢（rotation） |
| POST | `/api/auth/logout/` | 將 refresh 加入黑名單 |

呼叫 API 時帶上 header：`Authorization: Bearer <access>`。Swagger 可用右上角 **Authorize** 填入。

## API

| 方法 | 路徑 | 權限 | 說明 |
|---|---|---|---|
| GET | `/api/services/` | 所有人 | 服務項目列表（分頁） |
| POST | `/api/services/` | 登入 | 新增服務 |
| GET | `/api/bookings/` | 登入 | 自己的預約列表 |
| POST | `/api/bookings/` | 登入 | 建立預約（時間須在未來、服務須上架） |
| GET/PATCH/DELETE | `/api/bookings/{id}/` | 登入且為本人 | 查詢／修改／取消 |

## 設計決定
- **JWT 認證**：access 短效（15 分鐘）降低被盜風險；refresh 輪替＋黑名單實現登出。JWT 排在認證清單第一位，未登入回 401（附 `WWW-Authenticate: Bearer`）
- **設定與機密走環境變數**（12-Factor），`.env` 不進版控
- **只能存取自己的預約**：在 `get_queryset` 層過濾，別人的預約回 404，不洩漏是否存在
- **預約人由伺服器決定**：`customer`、`status` 為唯讀，前端無法冒用他人或自行改狀態
- **避免 N+1**：`select_related("service", "customer")`
- **金額使用 DecimalField**，服務以 `is_active` 下架而非刪除（`on_delete=PROTECT`）
- **Docker 映像**：先裝套件再複製程式碼以利快取；以非 root 使用者執行；正式環境使用 gunicorn
