# Day 4 觀念筆記：快取、限流、結構化 log、健康檢查、FastAPI

## 0. 怎麼跑

```bash
docker compose up -d --build              # 改了 requirements.txt 一定要 --build
docker compose exec web python -m pytest -q       # Django：42 個測試
docker compose exec fastapi python -m pytest -q   # FastAPI：5 個測試
curl http://localhost:8001/healthz        # {"status": "ok", "db": "ok", "redis": "ok"}
open http://localhost:8002/docs           # FastAPI 自動產生的 Swagger
```

- 新套件要同時裝進 `.venv`（`.venv/bin/python -m pip install -r requirements.txt`）和 Docker image（`--build`）
- `.venv` 沒有 `pip` 指令，要用 `python -m pip`
- Docker build 的 layer 快取：`COPY requirements.txt` 那層一變，`pip install` 那層就要重跑

## 1. 今天做了什麼（檔案地圖）

| 功能 | 檔案 | 測試 |
|---|---|---|
| 快取 cache-aside | `bookings/cache.py`、`signals.py`、`apps.py` 的 `ready()`、`views.py` 的 `list` | `test_cache.py`（5） |
| 限流 | `settings.py` 的 `DEFAULT_THROTTLE_*`、`config/auth_views.py` 的 `LoginView` | `test_throttling.py`（3） |
| 結構化 log | `config/logging.py`、`settings.py` 的 `LOGGING` 和 `MIDDLEWARE` 第一個 | `test_logging.py`（5） |
| 健康檢查 | `config/health.py`、`urls.py` 的 `/healthz` | `test_health.py`（5） |
| FastAPI 範例 | `fastapi-demo/`、`docker-compose.yml` 的 `fastapi`（port 8002） | `fastapi-demo/tests/`（5） |

## 2. 重點觀念

### 快取（比喻：櫃檯紙條 vs 後面倉庫）
- **cache-aside**：先看 Redis → miss 就查 DB → 寫回 Redis（設 TTL）→ 回傳
- **一致性問題**：DB 改了、快取沒改 = 髒資料。解法：寫入後**刪除**快取（失效），下次讀取自然重建；TTL 是最後保險
- **key 設計**：含頁碼（`services:list:page=2`）；內容會因身分不同 → 管理員不走快取，避免把下架服務洩漏給客人
- **整組失效**：`cache.delete_pattern("services:list:*")`；key 很多時改用版本號 key
- **失效綁 Model signal**：`post_save` / `post_delete`，因為 admin 後台不經過 ViewSet。`queryset.update()`、`bulk_create` 不觸發 signal
- **測快取**：`django_assert_num_queries(0)` 證明第二次沒查 DB；只檢查內容是假綠燈。conftest 每個測試清快取

### 限流（比喻：ATM 錯 5 次鎖卡）
- 兩個用途：保護資源（公平）、保護安全（防暴力破解、撞庫）
- 全站 anon 100/min（IP）、user 1000/min（user id）；登入 `ScopedRateThrottle` scope `login` 5/min
- 超過回 **429** + `Retry-After`。限流擋在驗證密碼之前 → 猜對也拿不到 token
- 計數存在 Django cache → 多 worker / 多台一定要用 Redis，否則額度變 N 倍
- 在代理後面要設 `NUM_PROXIES` 才拿得到真實 IP

### 結構化 log（比喻：手寫便條 vs Excel 表）
- 一行一筆 JSON → Cloud Logging 自動解析成欄位，可篩選（`duration_ms > 1000`）、統計、告警
- **request id**：middleware 發號碼牌，沿用合法的 `X-Request-ID`，也放回 response header
- **白名單**欄位：method、path、status、duration_ms、user_id；不記 body、header、query string（密碼、token）
- 只印到 **stdout**（12-Factor 第 11 條）：容器檔案系統是暫時的；本機 Docker 收、Cloud Run 送進 Cloud Logging

### 健康檢查（比喻：店長打電話問分店能不能營業）
- 真的檢查：DB `SELECT 1`、Redis `ping()`；固定回 200 是假健康
- 不通回 **503**（暫時無法服務），不是 500（程式 bug）；錯誤細節只進 log
- 不登入、不限流、不快取 → 用純 Django view；被限流回 429 會讓平台誤判而重啟

### Django view vs DRF
- 純 Django view：request 進、response 出，全部自己來
- DRF：認證 → 權限 → 限流 → serializer 驗證與轉換；分頁、篩選、ViewSet + Router、自動文件
- 一般 API 用 DRF；刻意不要那套流程的（`/healthz`）用純 Django view

### Django vs FastAPI（比喻：全配套便當店 vs 很快的餐車）
- Django + DRF：完整產品（admin、帳號權限、ORM + migration 都內建）
- FastAPI：單一職責微服務、I/O 密集（等外部 API）；原生 async、Pydantic、自動 OpenAPI；ORM（SQLAlchemy）、migration（Alembic）、登入、admin 要自己帶
- async 對 CPU 密集沒幫助
- Flask：輕量、較早、預設同步、無內建型別驗證和自動文件

### 12-Factor（面試講三條）
- 設定放環境變數（第 3 條）、程式不存狀態（第 6 條，快取和限流計數放 Redis）、log 印到 stdout（第 11 條）

## 3. 今天的弱點（要再複習）

- `retrieve`（單筆）和 `list`（列表）搞混
- 不知道 admin 後台不會經過 ViewSet → 失效要綁 Model 層（提示後答對）
- `django_assert_num_queries(0)` 的用途（提示後答對：防假綠燈）
- 登入要嚴格的理由誤答「POST 會改資料」→ 正確是「它收密碼，是暴力破解入口」
- stdout 是什麼（已補講：排水孔比喻）

## 4. 總複習結果

選擇題 8 題全對（快取失效、管理員不走快取、429 擋在驗證前、計數放 Redis、log 白名單、request id、/healthz 503、何時選 FastAPI）。

## 字卡（先自己回答，再點開看答案）

**F1** 什麼是 cache-aside？快取和 DB 不一致怎麼處理？

<details><summary>答案</summary>

讀取時先查 Redis，miss 就查 DB 再寫回 Redis 並設 TTL。任何寫入（新增、修改、刪除）後把快取刪掉，下次讀取自動重建。刪除而不是更新，讓寫入邏輯單純。TTL 是漏刪時的最後保險。
</details>

**F2** 快取失效為什麼綁在 Model 的 signal，不是 ViewSet？

<details><summary>答案</summary>

資料也會從 admin 後台、shell 改，這些都不經過 ViewSet。`post_save` / `post_delete` 綁在 Model 層，任何 `save()` / `delete()` 都會觸發。signals 要在 `apps.py` 的 `ready()` import。`queryset.update()`、`bulk_create` 不觸發。
</details>

**F3** 為什麼管理員不走快取？key 為什麼要含頁碼？

<details><summary>答案</summary>

管理員看得到下架服務，他的清單被快取的話，一般客人會看到不該看的資料（資料洩漏）。不同頁是不同答案，key 不含頁碼的話第 2 頁會拿到第 1 頁。
</details>

**F4** 怎麼證明快取真的有效？

<details><summary>答案</summary>

用 `django_assert_num_queries(0)` 包住第二次請求，證明完全沒查 DB。只檢查回傳內容是假綠燈：快取壞了答案還是對的。
</details>

**F5** 限流的兩個用途？登入為什麼要特別嚴格？

<details><summary>答案</summary>

保護資源（不讓一個人拖垮所有人）和保護安全。登入是唯一收密碼的地方，是暴力破解、撞庫的入口，所以用 ScopedRateThrottle 設 5/minute，超過回 429 + Retry-After。
</details>

**F6** 被限流後猜對密碼為什麼也要回 429？計數器為什麼要放 Redis？

<details><summary>答案</summary>

限流擋在驗證之前，否則攻擊者能從回應分辨猜對猜錯。計數存在 Django cache，多個 worker 用本機記憶體會各自計數，額度變成 N 倍。
</details>

**F7** 為什麼 log 要結構化？request id 做什麼？哪些不能記？

<details><summary>答案</summary>

JSON 一行一筆，Cloud Logging 能自動解析成欄位來篩選、統計、告警。request id 把同一個請求的多行 log 串起來，也放回 response header。欄位用白名單，不記 body、header、query string（密碼、token）。
</details>

**F8** 容器裡的 log 為什麼只印到 stdout？

<details><summary>答案</summary>

容器檔案系統是暫時的，重啟就消失；多台機器會散落各處；檔案會塞爆磁碟。印到 stdout，本機由 Docker 收，Cloud Run 送進 Cloud Logging（12-Factor 第 11 條）。
</details>

**F9** `/healthz` 該怎麼設計？DB 掛了回什麼？

<details><summary>答案</summary>

真的跑 `SELECT 1`、ping Redis。都通回 200，任一不通回 503 並標出哪個壞了，錯誤細節只進 log。不登入、不限流、不快取，用純 Django view。
</details>

**F10** 什麼情況選 FastAPI 而不是 Django？

<details><summary>答案</summary>

完整產品（admin、帳號、複雜資料模型、migration）選 Django + DRF。單一職責、I/O 密集的微服務（AI 推論、轉發第三方 API）選 FastAPI：原生 async、Pydantic 自動驗證和文件；代價是 ORM、migration、登入要自己組。
</details>

## 5. 每日複習（Day 1–3、SDD）

5 題選擇題答對 4 題，補考 1 題答對：
- ✅ Day 1：`db` 是 Docker 內部網路名稱，Mac 上要用 `localhost:55432`
- ✅ Day 2：查別人的預約回 404（`get_queryset` 先過濾，防 BOLA）
- ✅ Day 2：ForeignKey 用 `select_related`（JOIN）
- ❌→✅ Day 3：**fixture 要寫在測試函式的參數裡**，pytest 自動遞進來，不是自己呼叫 `jwt_client()`（補考答對）
- ✅ SDD：驗收條件寫使用者看到的行為，不放技術字眼
