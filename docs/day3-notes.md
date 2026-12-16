# Day 3 觀念筆記：pytest 測試與重構

## 0. 怎麼跑測試

```bash
docker compose up -d db
# .env 裡的 DATABASE_URL 用 db（給 Docker），本機跑 pytest 時用環境變數覆蓋成 localhost:55432
DATABASE_URL=postgres://使用者:密碼@localhost:55432/資料庫名稱 .venv/bin/python -m pytest -q --cov
```

- `db` 是 Docker 內部網路的名字（公司內線），Mac 上要打外線 `localhost:55432`
- 不能直接改 `.env`：web 容器裡的 `localhost` 是容器自己，會連不到 Postgres
- django-environ 的 `read_env` 不會蓋掉已經存在的環境變數，所以指令前面的變數會優先
- `.venv` 是 uv 建的，沒有 `pip` 指令 → 用 `.venv/bin/python -m pip`

## 1. 為什麼寫測試、測試金字塔

- 沒有測試：問題要等到「上線後被使用者抱怨」才會發現，而且很難找到是哪一次改動造成的
- 有測試：改完程式的當下就會紅燈

```
        /  E2E  \        最少：最真實，但慢、貴、壞了很難找原因（試駕）
       / 整合測試 \      APIClient 打 API：URL + 權限 + queryset + DB
      /  單元測試   \    最多：serializer 驗證、service 規則（檢查零件）
```

## 2. 本專案的測試地圖（24 個，coverage 82%）

| 檔案 | 內容 | 層級 |
|---|---|---|
| `tests.py` | T1 取消預約 6 條驗收 + N+1 鎖定 | 整合 |
| `test_auth.py` | 真 JWT → 200、亂寫 token → 401 | 整合 |
| `test_security.py` | BOLA（list / detail 404）、403、401、防冒用 customer/status、下架服務隱藏 | 整合 |
| `test_validation.py` | 過去時間、下架服務、對照組、`?status=confirmd` → 400 | 單元 + 整合 |
| `test_services.py` | `cancel_booking` 規則（parametrize） | 單元 |

## 3. 重點觀念

- **N+1 鎖定**：`django_assert_num_queries(2)` = COUNT 1 次 + JOIN 1 次；拿掉 `select_related` 會變 2 + 3×2 = 8 次。要放多筆資料才測得出來，並且「先看它紅一次」
- **3A**：Arrange 準備 → Act 執行 → Assert 檢查
- **fixture（餐具）**：pytest 依參數名稱注入，負責「交給測試什麼」；共用的放 `conftest.py`
- **factory（模具）**：factory_boy 負責「怎麼造假資料」
  - `Sequence`：編號不重複
  - `SubFactory`：ForeignKey 要物件，叫另一個模具做
  - `LazyFunction`：每做一筆才當場計算（時間不要在載入檔案時就固定）
- **force_authenticate vs 真 JWT**：前者走後門，測權限邏輯；後者走驗票機，確認 token 流程沒壞
- **安全測試一定要準備「別人的資料」**，不然沒過濾也會通過
- **assert 右邊放「預期」**（測試自己準備的資料），不要拿 response 跟 response 比
- **對照組**：驗證測試要有「合法資料要能通過」，避免什麼都擋
- **400 而不是空清單**：拼錯的篩選要大聲失敗，避免靜默失敗
- **誠實的 coverage**：排除測試檔、factory、migrations（`.coveragerc`）；看「哪幾行沒跑到」比看數字重要
- **Service layer**：view（服務生）負責 HTTP；service（廚師）負責業務規則，失敗就 `raise`，由呼叫者用 `try/except` 決定怎麼處理

---

## 字卡（先自己回答，再點開看答案）

**F1** 有人刪掉 `select_related`，API 還是回 200。沒有測試的話，這個問題會怎麼被發現？只檢查 status code 抓得到嗎？

<details><summary>答案</summary>

上線後被使用者抱怨變慢才會發現，而且很難找到是哪一次改動造成的。只檢查 200 抓不到，要用 `django_assert_num_queries` 鎖住查詢次數。
</details>

**F2** 測試金字塔三層由下到上是什麼？哪一層數量最多？為什麼？

<details><summary>答案</summary>

單元 → 整合 → E2E。單元測試最多：快、便宜，失敗時能馬上知道是哪裡壞了。E2E 最少：慢、貴，壞了很難找原因。
</details>

**F3** list API 用分頁 + `select_related`，查詢次數是幾次？3 筆資料、拿掉 `select_related` 之後變成幾次？

<details><summary>答案</summary>

2 次（COUNT + JOIN）。拿掉後是 2 + 3 × 2 = 8 次（每筆各查一次 service、一次 customer）。
</details>

**F4** 為什麼 N+1 的測試要放多筆資料？為什麼要「先看它紅一次」？

<details><summary>答案</summary>

只放 1 筆的話，N+1 版本只多 1 次查詢，很難看出差別。先看它紅一次，是要證明這個測試真的抓得到問題，不是永遠都會過的假測試。
</details>

**F5** fixture 和 factory 的差別？「JWT 登入好的 client」該用哪一個？

<details><summary>答案</summary>

fixture 是 pytest 依參數名稱注入的「準備好的東西」，像餐具。factory 是產生假資料的模具，可以做很多筆、只改某個欄位。登入好的 client 是共用的工具，用 fixture（放在 conftest.py）。兩者常常搭配：fixture 裡面呼叫 factory。
</details>

**F6** `SubFactory`、`Sequence`、`LazyFunction` 各自解決什麼問題？

<details><summary>答案</summary>

`Sequence`：名字不重複。`SubFactory`：ForeignKey 需要另一張表的物件。`LazyFunction`：每做一筆才當場計算，例如 `timezone.now() + timedelta(days=3)`，不會在載入檔案時就把時間固定下來。
</details>

**F7** `force_authenticate` 有什麼抓不到的？真 JWT 測試要怎麼帶 token？

<details><summary>答案</summary>

它跳過了 token 驗證，所以 JWT 流程壞掉也抓不到。寫法：`client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")`，token 用 `RefreshToken.for_user(user).access_token` 產生。
</details>

**F8** 防 BOLA 的 list 測試，Arrange 和 Assert 要怎麼設計？

<details><summary>答案</summary>

一定要準備別人的資料（自己 2 筆、別人 3 筆）。Assert：`count == 2`，而且 `{item["customer"] ...} == {user.username}`。右邊放預期的值（測試自己準備的資料）。
</details>

**F9** 看別人的 detail 為什麼回 404 而不是 403？非 staff 新增服務回什麼？匿名呢？

<details><summary>答案</summary>

404：不洩漏這個 id 存在，防止列舉攻擊。非 staff 新增服務回 403（知道你是誰，但你沒有權限）。匿名回 401（不知道你是誰）。
</details>

**F10** serializer 的單元測試怎麼寫？為什麼要加「合法資料要能通過」的對照組？

<details><summary>答案</summary>

`assert serializer.is_valid() is False`、`assert "scheduled_at" in serializer.errors`。對照組是用來證明「擋下來是因為規則」，而不是 serializer 有 bug、變成什麼都擋。
</details>

**F11** `?status=confirmd` 為什麼要回 400 而不是空清單？coverage 為什麼要排除測試檔？

<details><summary>答案</summary>

空清單會變成靜默失敗：看起來像正常的結果，沒有人知道是拼錯字。測試檔一定會跑到，把它算進去等於自己出題、自己改考卷，數字會灌水（87% → 誠實的 79%）。
</details>

**F12** 為什麼把取消規則搬到 service layer？service 失敗時為什麼用 `raise` 而不是 `return Response(400)`？

<details><summary>答案</summary>

API、後台、排程都需要同一條規則，寫在 view 裡會重複，規則改了也容易漏改。service 不認識 HTTP，用 `raise BookingNotCancellable`，由呼叫的人用 `try/except` 決定怎麼處理：view 轉成 400，排程寫進 log。
</details>
