# Day 1 觀念筆記：專案骨架、Docker Compose、DRF 基本結構

## 1. 為什麼要用 Docker？

**問題**：「在我電腦可以跑，在你電腦不行」。每個人的 Python 版本、PostgreSQL 版本、系統套件都不一樣。

**Docker 的解法**：把「程式 + 執行環境」打包成一個 **image（映像檔）**，在任何地方跑出來的 **container（容器）** 都一模一樣。

| 名詞 | 比喻 | 在本專案 |
|---|---|---|
| Dockerfile | 食譜 | 描述怎麼從 `python:3.12-slim` 裝好套件、放進程式碼 |
| Image | 照食譜做好的冷凍便當 | `booking-api-web` |
| Container | 加熱後正在吃的便當（執行中的 image） | `web`、`db`、`redis` 三個 |
| Volume | 外接硬碟，container 刪掉資料還在 | `postgres_data` |

### Docker Compose
一個專案通常不只一個 container（Django + PostgreSQL + Redis）。
`docker-compose.yml` 用一個檔案描述「要開哪些 container、彼此怎麼連線」，一個指令 `docker compose up` 全部啟動。

**重點觀念：container 之間用「服務名稱」當主機名稱互連。**
Django 連資料庫寫的是 `db:5432`，不是 `localhost:5432`，因為在 web container 裡，`localhost` 指的是它自己。

### Dockerfile 的分層快取（面試常問）
```dockerfile
COPY requirements.txt .      # 1. 先只複製套件清單
RUN pip install -r requirements.txt   # 2. 安裝套件（這層會被快取）
COPY . .                     # 3. 最後才複製程式碼
```
每一行指令是一層（layer）。只改程式碼時，前兩層會直接用快取，不用重新 `pip install`，build 從幾分鐘變幾秒。
**反過來寫（先 `COPY . .` 再 `pip install`）是常見錯誤。**

## 2. 設定與機密：12-Factor App

[12-Factor App](https://12factor.net/) 是雲端服務的設計原則，其中第 III 條：**設定存在環境變數裡，不寫死在程式碼。**

- `.env`：本機真正的設定與密碼，**不進 Git**（寫在 `.gitignore`）
- `.env.example`：範本，只有欄位名稱、沒有真實密碼，**要進 Git**，讓別人知道要設哪些變數
- 程式碼用 `django-environ` 讀取：`env("SECRET_KEY")`
- 上雲端（Day 5）時，改由 GCP Secret Manager 提供這些值，**程式碼完全不用改**，這就是這個原則的好處

## 3. DRF 的請求流程

```
HTTP Request
  → urls.py（Router 決定交給哪個 ViewSet）
  → ViewSet（認證 → 權限 → 決定要做 list / create / retrieve...）
  → Serializer（驗證輸入 / 把 Model 轉成 JSON）
  → Model（ORM 讀寫 PostgreSQL）
  → HTTP Response (JSON)
```

| 元件 | 負責什麼 | 一句話記憶 |
|---|---|---|
| Model | 資料表結構 | 資料長什麼樣 |
| Serializer | 驗證 + 轉換格式 | 資料進出的海關 |
| ViewSet | 處理請求邏輯 | 誰可以做什麼 |
| Router | 自動產生 URL | `/services/`、`/services/{id}/` |

### ModelViewSet 自動提供的 6 個動作
| HTTP | URL | action |
|---|---|---|
| GET | `/api/services/` | list |
| POST | `/api/services/` | create |
| GET | `/api/services/{id}/` | retrieve |
| PUT | `/api/services/{id}/` | update |
| PATCH | `/api/services/{id}/` | partial_update |
| DELETE | `/api/services/{id}/` | destroy |

## 4. RESTful API 設計原則

1. **URL 是名詞（資源），HTTP 方法是動詞**：`POST /bookings/`，而不是 `/createBooking`
2. **用複數**：`/services/`、`/bookings/`
3. **狀態碼要正確**：
   - `200` 成功、`201` 建立成功、`204` 刪除成功（無內容）
   - `400` 輸入錯誤、`401` 沒登入、`403` 登入了但沒權限、`404` 找不到
   - `500` 伺服器錯誤（不應該讓使用者看到）
4. **冪等性（Idempotent）**：GET、PUT、DELETE 呼叫一次和呼叫十次，結果一樣；POST 不是（會建立十筆）

## 5. OpenAPI 與 drf-spectacular

**OpenAPI** 是描述 API 的標準格式（以前叫 Swagger）。
`drf-spectacular` 會讀你的 Serializer 和 ViewSet，**自動產生** API 文件：

- `/api/schema/`：機器看的 OpenAPI YAML（可以拿去產生前端 SDK）
- `/api/docs/`：人看的 Swagger UI，可以直接在網頁上試打 API

**好處**：文件跟著程式碼走，不會過時。這也是職缺寫「REST API／OpenAPI」的原因。

## 6. 本專案的資料設計

```
User（Django 內建）
  │ 1
  │
  │ N
Booking（預約單）── N ──── 1 ── ServiceItem（服務項目）
  - scheduled_at 預約時間          - name 名稱
  - status 狀態                    - price 價格
  - note 備註                      - duration_minutes 時長
                                   - is_active 是否上架
```

設計重點：
- **價格用 `DecimalField`，不用 `FloatField`**：浮點數有誤差（`0.1 + 0.2 != 0.3`），錢一定要用 Decimal
- **狀態用 `TextChoices`**：限制只能是 pending / confirmed / cancelled / completed
- **`on_delete=PROTECT`**：服務項目已經有人預約，就不能直接刪掉（要改成 `is_active=False` 下架）
- **`created_at` / `updated_at`**：幾乎每張表都該有，查問題時很有用

---

## 面試自我檢測（Day 1）

1. Docker image 和 container 差在哪？
2. 為什麼 Dockerfile 要先 COPY requirements.txt 再 COPY 程式碼？
3. docker-compose 裡，Django 要怎麼連到 PostgreSQL？為什麼不是 localhost？
4. 密碼和 SECRET_KEY 要怎麼管理？`.env` 和 `.env.example` 差在哪？
5. Serializer 在 DRF 裡負責什麼？
6. 401 和 403 差在哪？
7. 金額為什麼用 DecimalField？
8. PUT 和 PATCH 差在哪？哪些 HTTP 方法是冪等的？

---

## 面試版答案（12/10 蘇格拉底問答整理）

**1. Image 與 Container**
Image 是唯讀的範本，包含程式碼、套件與執行環境；container 是從 image 啟動的執行實例，彼此隔離，同一個 image 可跑出多個 container。我的專案用 Docker Compose 管理三個 container：Django 的 image 用 Dockerfile 自己 build，PostgreSQL 與 Redis 用官方 image。開發時用 volume 掛載程式碼、改了立刻生效；正式環境一定把程式碼 build 進 image，因為雲端機器沒有本機資料夾，而且每個 image 都有版本標籤，出問題可以 rollback。

**2. Dockerfile 分層快取**
每一行指令是一層 layer，某層內容改變時，該層與之後所有層都要重建。原則是「越常改的放越後面」：先複製 requirements.txt 並 pip install，最後才複製程式碼。平常只改程式碼時 pip install 直接用快取，build 從幾分鐘變幾秒；只有新增套件時才重裝。

**3. Compose 內部連線**
Compose 建立內部網路與 DNS，container 之間用服務名稱互連，所以 Django 連 `db:5432`。不能寫 localhost，因為每個 container 有獨立網路空間，localhost 只指向自己。從本機連進 container 要靠 port mapping，格式是 `主機:容器`（例如 `55432:5432`），port 衝突時只改主機那側。

**4. 機密管理**
機密放環境變數。本機用 `.env` 並寫進 `.gitignore`；`.env.example` 只列變數名稱讓別人知道要設定什麼；上雲端改由 Secret Manager 注入，程式碼不用改。萬一機密被 push，刪檔不夠（Git 歷史還在、可能已被掃描機器人拿走），第一步是**立刻輪替（rotate）密碼**，再清除 Git 歷史。

**5. Serializer**
負責兩件事：格式轉換（序列化：物件 → JSON；反序列化：JSON → 物件）與驗證（例如 `validate_scheduled_at`）。它也是安全防線：`customer`、`status` 設為 `read_only_fields`，忽略前端送來的值，防止 **Mass Assignment**。

**6. 401 vs 403（以及刻意的 404）**
401 是未認證（不知道你是誰），403 是已認證但權限不足。規格上 401 必須附 `WWW-Authenticate` header，所以 DRF 用 Session 認證時沒登入會回 403，改用 JWT 才回 401。查別人的資源時刻意回 404：在 `get_queryset` 先過濾成自己的資料，避免攻擊者從狀態碼差異推敲哪些 id 存在（防範 BOLA／列舉攻擊）。

**7. DecimalField**
float 是二進位浮點數，無法精確表示 0.1，`0.1 + 0.2 = 0.30000000000000004`。金額比對會失敗（客人付對錢卻判定付款失敗），大量加總誤差會累積。Decimal 以十進位精確計算。建立時要傳字串：`Decimal("0.1")`。

**8. PUT vs PATCH、冪等性**
PATCH 部分更新，只改送出的欄位；PUT 整筆取代，必須送完整資料，少了必填欄位會回 400。冪等是「送一次與送多次，伺服器最後狀態相同」，看的是資料狀態而非回應：GET、PUT、DELETE 冪等（DELETE 第二次回 404，但資料一樣是不存在）；POST 不冪等，網路重送會建立多筆，實務上用 Idempotency-Key 防重複。
