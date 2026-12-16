# Day 1 學習紀錄（12/10）

> 這一段是紀錄與複習入口，原本的觀念筆記從下面「Day 1 觀念筆記」開始，內容沒有改動。

## 做了什麼
- **專案骨架**：建立 `booking-api` Django 專案與 `bookings` app
- **Docker Compose**：web（Django + gunicorn，非 root 使用者）、db（PostgreSQL）、redis 三個服務；healthcheck + `depends_on: condition: service_healthy`
  - 本機 port：web `8001`、Postgres `55432`、Redis `6380`（格式 `主機:容器`）
- **設定**：`django-environ` 讀環境變數；`.env` 不進 Git、`.env.example` 進 Git；`USE_TZ = True`
- **Model / Serializer / ViewSet**：`ServiceItem`、`Booking`；`read_only_fields` 防 Mass Assignment；`validate_scheduled_at`；`get_queryset` 只回自己的資料；`select_related` 解 N+1
- **OpenAPI**：drf-spectacular 產生 `/api/schema/` 與 Swagger UI `/api/docs/`
- **假資料 seed**：用假資料填服務項目與預約（不含任何真實個資）

## 八題面試題結果
| 題號 | 主題 | 結果 | 卡在哪 |
|---|---|---|---|
| 1 | Image vs Container | 一次答對 | 回答偏短，後來補上 volume 與 rollback |
| 2 | Dockerfile 分層快取 | 一次答對 | — |
| 3 | Compose 內部連線 | 一次答對 | — |
| 4 | 機密管理 | 一次答對 | — |
| 5 | Serializer | 一次答對 | — |
| 6 | 401 / 403 / 404 | 一次答對 | — |
| 7 | DecimalField | 修正後答對 | 一開始誤判 `0.1 + 0.2 == 0.3` 的比對結果（實際是 `False`） |
| 8 | PUT / PATCH、冪等性 | 修正後答對 | 一開始把「回應不同」當成「不冪等」；冪等看的是**伺服器最後的狀態**，不是回應 |

## 要改進的習慣
- **第一次回答太短**。每題都用三段式：
  1. **是什麼**（定義）
  2. **為什麼**（不這樣做會怎樣）
  3. **我的專案怎麼做**（具體檔案、設定、數字）

## 複習資源
- 字卡（d1-1～d1-8）：`flashcards/cards.json`
- 語音字卡頁：https://claude.ai/artifact/AUDP7uLm4Wr1UN7a3CYkpm
- 本檔最後的「Day 1 複習題」（12 題，換角度問）

## 複習紀錄
### 12/13 第一次複習（選擇題）
| 題 | 結果 | 卡在哪 |
|---|---|---|
| R1–R5 | 一次答對 | — |
| R6 Mass Assignment | 修正後答對 | 以為唯讀欄位會回 400／403；其實是**忽略**，403 由 ViewSet 權限決定 |
| R7 Decimal | 修正後答對 | 沒注意 `Decimal(0.1)` 沒引號，float 誤差在建立前就存在 |
| R8 float 後果 | 修正後答對 | 以為 float 不能存負數；真正問題是**累積誤差** |
| R9 DELETE 冪等 | 一次答對 | Day 1 弱點已補上 |
| R10 PATCH 冪等 | 修正後答對 | 以為 PATCH 一定冪等；要看操作是「設定」還是「累加」 |
| R11 401/403/404、N+1 | 一次答對 | — |
| R12 OpenAPI、時區 | 修正後答對 | 把方向弄反；本專案是 **code-first**（程式碼 → 文件） |

一次答對 7 題、修正後答對 5 題；總複習 5 題換題再考，**全部答對**。弱點做成字卡 r1-1～r1-5。

### 12/15 第二次複習（選擇題，8 題）
| 題 | 主題 | 結果 | 卡在哪 |
|---|---|---|---|
| 1 | Mass Assignment（拿掉防護） | 修正後答對 | 把「有防護時」的結果套到「沒防護時」；`save(customer=...)` 的參數會覆蓋 `validated_data`，但 `status` 沒人覆蓋 |
| 2 | `Decimal * float` | 修正後答對 | 以為會自動轉成 float；實際是丟 `TypeError`（寧可報錯，不要悄悄失去精確度） |
| 3 | float 容許誤差 | 一次答對 | — |
| 4 | 冪等性（POST 也能設計成冪等） | 一次答對 | — |
| 5 | code-first vs API-first | 一次答對 | 上次弱點已補上 |
| 6 | volume vs build 進 image | 一次答對 | — |
| 7 | JWT 下的 401／403／404 | 一次答對 | — |
| 8 | 反向關聯用 `prefetch_related` | 一次答對 | — |

一次答對 6 題、修正後答對 2 題；總複習 2 題，第 1 題修正後答對、第 2 題一次答對。**Mass Assignment 連兩次沒有一次答對，下次優先考。** 新字卡 r1-6、r1-7。

---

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

---

# Day 1 複習題

> 用法：先遮住提示自己答，用三段式（是什麼 → 為什麼 → 我的專案怎麼做）。卡住再看提示，最後才看文末「參考答案」。
> 第 7、8 題的弱點（浮點比對、冪等性）多出了幾題：R7～R10。

**R1. Docker／分層快取**
同事抱怨「我只改了一行 `views.py`，`docker compose build` 卻重新跑了整個 `pip install`」。你打開他的 Dockerfile，第一眼會找什麼？
- 提示：哪一行讓 Docker 以為「套件清單之前的東西變了」？

**R2. Compose 啟動順序**
`docker compose up` 後 web 一直報 `connection refused` 連不到 db，但幾秒後 db 明明好了。只寫 `depends_on: [db]` 為什麼不夠？要怎麼改？
- 提示：「container 開始跑」和「資料庫可以接連線」是同一件事嗎？

**R3. Port mapping**
你的 Mac 上已經有一個 PostgreSQL 佔用 5432。在 Mac 上要用 DBeaver 連 container 裡的資料庫該連哪個 port？web container 裡的 Django 又該連哪個 port？
- 提示：左邊給你的電腦用，右邊給 container 網路用。

**R4. 非 root 與 gunicorn**
為什麼 Dockerfile 要建立一般使用者再 `USER appuser`？正式環境為什麼用 gunicorn 而不是 `runserver`？
- 提示：如果程式被打穿，攻擊者拿到的是誰的權限？`runserver` 文件自己怎麼說？

**R5. 機密外洩應變**
你發現三天前把含有資料庫密碼的 `.env` push 到公開 repo。請排出處理步驟的先後順序，並說明為什麼這個順序不能顛倒。
- 提示：清掉 Git 歷史之後，那組密碼還有效嗎？

**R6. Mass Assignment**
前端送 `POST /api/bookings/`，body 裡夾帶 `"status": "confirmed", "customer": 2`。你的 API 會建立出什麼樣的資料？是哪一行程式擋下來的？
- 提示：`read_only_fields` 遇到前端送來的值，會報錯還是忽略？`customer` 最後從哪裡來？

**R7. 浮點比對（第 7 題弱點）**
在 Python 裡 `0.1 + 0.2 == 0.3` 是 `True` 還是 `False`？`Decimal("0.1") + Decimal("0.2") == Decimal("0.3")` 呢？`Decimal(0.1)`（沒有引號）印出來會是什麼樣子？
- 提示：float 是二進位，0.1 在二進位是不是循環小數？傳 float 給 Decimal 時，誤差已經在哪裡發生了？

**R8. 金額的實際後果（第 7 題弱點）**
訂單金額 0.3 元，客人分兩筆各付 0.1 和 0.2。如果用 float 存，`if paid == price:` 會發生什麼事？除了比對，大量加總還會有什麼問題？
- 提示：把 R7 的結果代進這個 `if`。一萬筆小誤差加起來呢？

**R9. 冪等性判斷（第 8 題弱點）**
`DELETE /api/bookings/5/` 第一次回 204，第二次回 404。有人說「回應不一樣，所以 DELETE 不冪等」。你怎麼反駁？
- 提示：冪等看「回應」還是看「伺服器最後的狀態」？兩次之後第 5 筆在哪裡？

**R10. 冪等性換情境（第 8 題弱點）**
`PATCH /api/bookings/5/` 送 `{"note": "改到下午"}` 十次，是冪等的嗎？如果改成送 `{"increase_count": 1}`（伺服器把計數加 1）呢？再問：使用者按「預約」按鈕時網路卡住、App 自動重送 POST，要怎麼防止建立兩筆？
- 提示：每次送完，最後狀態一樣嗎？第三問想想 Idempotency-Key 存在哪、怎麼比對。

**R11. 401 / 403 / 404 與 N+1**
(a) 沒帶登入資訊呼叫 API，Session 認證回 403、換成 JWT 卻回 401，為什麼？(b) 使用者 A 查 `GET /api/bookings/99/`（是 B 的），為什麼回 404 而不是 403？(c) 預約列表 100 筆，每筆都顯示服務名稱，SQL 跑了 101 次，怎麼改？
- 提示：(a) 401 規定要附哪個 header？(b) 403 等於透露了什麼？(c) ForeignKey 一次 JOIN 進來的方法叫什麼？

**R12. OpenAPI 與時區**
(a) 面試官問「你的 API 文件怎麼維護？會不會過時？」怎麼答？(b) `USE_TZ = True` 時，資料庫存的是什麼時間？前端送 `2026-12-18T10:00:00+08:00` 進來會怎樣？
- 提示：(a) 文件是誰「讀程式碼」產生的？說明書和廚房的比喻。(b) 存 UTC，顯示時再換時區。

---

## 參考答案

<details>
<summary>R1</summary>

找 `COPY . .` 是不是寫在 `pip install` 前面。每行是一層 layer，某層一變，之後全部重建；程式碼一改，`COPY . .` 那層就變了，後面的 `pip install` 也跟著重跑。改法：先 `COPY requirements.txt .` → `RUN pip install` → 最後 `COPY . .`。原則：越常改的放越後面。
</details>

<details>
<summary>R2</summary>

`depends_on: [db]` 只保證 db container「先啟動」，不保證 PostgreSQL「已經能接受連線」（初始化需要幾秒）。改法：db 加 `healthcheck`（例如 `pg_isready`），web 寫 `depends_on: db: condition: service_healthy`，等健康檢查通過才啟動 web。
</details>

<details>
<summary>R3</summary>

Mac 上連 `localhost:55432`（compose 寫 `55432:5432`，衝突時只改左邊主機側）。Django 在 container 網路裡連 `db:5432`：用服務名稱當主機名，port 是 container 內部的 5432，不受主機側影響。
</details>

<details>
<summary>R4</summary>

最小權限：程式被打穿時，攻擊者只拿到一般使用者權限，不是 container 的 root，能做的破壞小很多。`runserver` 是開發用、單執行緒、Django 文件明說不要用在正式環境；gunicorn 是正式的 WSGI server，可開多個 worker 同時處理請求，worker 掛了會自動重啟。
</details>

<details>
<summary>R5</summary>

1. **立刻輪替（rotate）密碼**：改資料庫密碼、換 SECRET_KEY，讓外洩的值失效。
2. 檢查這三天有沒有異常存取（log）。
3. 清除 Git 歷史（例如 `git filter-repo`）並 force push，確認 `.env` 在 `.gitignore`。
順序不能顛倒：公開 repo 幾分鐘內就可能被掃描機器人抓走，清歷史只是「把公告撕掉」，鑰匙早被複製了，只有換鎖才真正止血。
</details>

<details>
<summary>R6</summary>

會建立一筆 `status = pending`、`customer = 目前登入的使用者` 的預約。`status`、`customer` 在 Serializer 的 `read_only_fields` 裡，前端送來的值會被**忽略**（不報錯）；`customer` 是在 ViewSet 的 `perform_create` 用 `serializer.save(customer=request.user)` 從登入者帶入，`status` 用 Model 預設值。這就是防 Mass Assignment。
</details>

<details>
<summary>R7</summary>

`0.1 + 0.2 == 0.3` 是 **`False`**（結果是 `0.30000000000000004`）。`Decimal("0.1") + Decimal("0.2") == Decimal("0.3")` 是 **`True`**。`Decimal(0.1)` 會印出 `0.1000000000000000055511151231257827...`：因為 0.1 先變成 float 時誤差就已經產生，Decimal 只是忠實記下那個錯的值，所以一定要傳字串。
</details>

<details>
<summary>R8</summary>

`paid` 會是 `0.30000000000000004`，`paid == price` 為 `False`，客人付了正確金額卻被判定付款失敗（或被要求補款）。大量加總時每筆小誤差累積，月結報表會對不上帳。所以金額用 `DecimalField(max_digits=..., decimal_places=2)`。
</details>

<details>
<summary>R9</summary>

冪等的定義是「送一次和送多次，**伺服器最後的狀態**相同」，不是「回應相同」。第一次刪掉後第 5 筆不存在；第二次之後第 5 筆仍然不存在，狀態一樣，所以 DELETE 是冪等的。回 404 只是告訴你「這筆現在不在」，沒有改變任何資料。
</details>

<details>
<summary>R10</summary>

- 送 `{"note": "改到下午"}` 十次：最後 note 都是「改到下午」，**冪等**。
- 送 `{"increase_count": 1}` 十次：計數變成 +10，每次狀態都不同，**不冪等**。所以 PATCH 本身「不保證」冪等，要看操作內容；PUT 是整筆取代，規格上要求冪等。
- 防重送：前端每次「使用者意圖」產生一個 Idempotency-Key（UUID）放在 header；伺服器收到後先查（例如存 Redis，設過期時間），已處理過就直接回上次的結果，不再建立新的一筆。
</details>

<details>
<summary>R11</summary>

(a) 規格規定 401 必須附 `WWW-Authenticate` header，告訴客戶端怎麼認證。Session 認證沒有這種 header 可給，所以 DRF 回 403；JWT（Bearer）有，所以回 401。
(b) `get_queryset` 先過濾成 `Booking.objects.filter(customer=request.user)`，別人的資料在「我的範圍」裡根本不存在，所以 404。回 403 等於承認「這個 id 存在，只是你不能看」，攻擊者可以逐一試 id 列舉出有哪些資料（BOLA／列舉攻擊）。
(c) N+1：1 次查列表 + 100 次各查一個 service。用 `select_related("service")`（ForeignKey、一對一，用 SQL JOIN），變成 1 次查詢；多對多或反向關聯用 `prefetch_related`。
</details>

<details>
<summary>R12</summary>

(a) 用 drf-spectacular 讀 Serializer 和 ViewSet **自動產生** OpenAPI schema（`/api/schema/`）和 Swagger UI（`/api/docs/`），文件跟著程式碼走，改程式文件就跟著變，不會過時；前端也能拿 schema 產生 SDK。比喻：DRF 是廚房，`/api/docs/` 是照廚房實際做法自動印出來的菜單說明書。
(b) 存 UTC（timezone-aware datetime）。`+08:00` 的 10:00 會被換算成 UTC 02:00 存進去，回傳或顯示時再依 `TIME_ZONE` 轉回當地時間。好處是跨時區、夏令時間都不會亂。
</details>
