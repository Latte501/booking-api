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

---

## 補充：面試怎麼講、不知道怎麼下手時怎麼辦

### Code First vs SDD
- Day 1–2 用 Code First 搭骨架（探索技術、速度快）；取消預約這類有業務規則的功能改用 SDD：spec → tasks 驗收條件 → 測試 → 程式
- `tasks.md` T1 的 6 條驗收條件 ↔ `tests.py` 的 6 個測試，一一對應（可追溯）

### 檔案位置
- 根目錄：`pytest.ini`、`.coveragerc`、`conftest.py`，是整個專案共用的（conftest 放在哪一層，底下所有測試都能用）
- `bookings/`：這個 app 自己的 factory 和測試，依主題拆檔
- `tests.py` 是 Django startapp 的預設檔案（T1 寫在這裡），裡面的 `make_booking` 等函式之後可以改用 factory，統一放進 `bookings/tests/`

### 跟面試官講測試：4 句話
① 工具和架構 → ② 測試從哪來（SDD 驗收條件 / 回頭補）→ ③ 2～3 個有故事的例子（N+1、BOLA、防冒用）→ ④ 怎麼證明有用（噴煙測試、誠實的 coverage、重構時保持綠燈）

### 不知道從哪下手：5 步驟
1. 用一句中文寫「誰 做了 什麼，應該 得到什麼結果」（有 spec 就抄驗收條件）
2. 拆成 Arrange / Act / Assert
3. 查工具箱，把中文換成程式（jwt_client、BookingFactory、client.get、refresh_from_db、pytest.raises……）
4. 從最像的舊測試複製一份來改，不要從空白開始寫
5. 跑綠燈之後，做一次噴煙測試

每個 API 都用 5 類問題檢查一遍：**正常（200/201）、沒登入（401）、權限不足（403）、別人的資料（404）、壞資料（400）**

### 噴煙測試（故意把程式改壞）
原則：**這個測試在保護哪一行，就把那一行改壞**（刪掉、條件寫反、拿掉擋人的規則），一次只改一行，看完用 `git checkout -- 檔案` 還原，再跑一次確認恢復綠燈。

| 測試 | 改壞的方式 | 結果 |
|---|---|---|
| N+1 | 刪掉 `select_related` | 2 次 → 8 次 |
| list 防 BOLA | `get_queryset` 直接 `return qs` | count 2 → 5 |
| 取消規則 | `CANCELLABLE_STATUSES` 加入 COMPLETED | `pytest.raises` 沒等到例外 |
| 過去的時間 | `<=` 改成 `>=` | 該擋的沒擋、對照組反而被擋 |
| 非 staff 回 403 | 拿掉 `request.user.is_staff` | 非 staff **和匿名**都失敗（AnonymousUser 是 truthy） |

---

## 補充字卡

**F13** 「先看它紅一次」是把測試寫錯嗎？具體要怎麼做？

<details><summary>答案</summary>

不是。測試完全不動，是**故意把程式改壞**（像對煙霧偵測器噴煙），確認測試會變紅。看完用 `git checkout -- 檔案` 還原，再跑一次確認恢復綠燈。這是用來證明它不是一個永遠會過的假測試。
</details>

**F14** 防 BOLA 的 list 測試，`count` 的預期值是怎麼知道的？如果 Arrange 只放「自己 2 筆、別人 0 筆」會怎樣？

<details><summary>答案</summary>

count 來自分頁回應的 `count` 欄位。預期值來自 Arrange：資料是測試自己放的（每個測試的資料庫都是乾淨的，結束後 rollback），所以知道正確是 2，過濾壞掉會變 5。如果別人 0 筆，壞掉時 count 還是 2，抓不到 bug。原則：**Arrange 要讓「正確」和「壞掉」的結果不一樣。**
</details>

**F15** `return bool(request.user and request.user.is_staff)` 裡，真正擋人的是哪一段？只寫 `bool(request.user)` 會怎樣？

<details><summary>答案</summary>

是 `is_staff`。沒登入時 `request.user` 是 `AnonymousUser` 物件，不是 None，bool 之後是 True。所以只寫 `bool(request.user)` 的話，一般顧客**和匿名的人**都能新增服務（噴煙測試時兩個測試都變紅了）。
</details>

**F16** 寫測試不知道從哪下手時，有哪 5 個步驟？每個 API 要檢查哪 5 類情況？

<details><summary>答案</summary>

步驟：①一句中文（誰／做什麼／得到什麼）②拆 3A ③查工具箱換成程式 ④複製最像的舊測試來改 ⑤噴煙測試。
5 類情況：正常 200/201、沒登入 401、權限不足 403、別人的資料 404、壞資料 400。
</details>

**F17** Code First 和 SDD 怎麼選？你在這個專案是怎麼用的？

<details><summary>答案</summary>

骨架和探索階段用 Code First，比較快；有明確業務規則的功能用 SDD，需求不容易漏，測試也有依據。本專案 Day 1–2 用 Code First 搭好 JWT、權限、篩選；取消預約用 SDD，tasks.md 的 6 條驗收條件對應 6 個測試，早期的功能則回頭補測試（N+1、BOLA）。
</details>

**F18** `@pytest.mark.django_db` 背後做了什麼？為什麼前一個測試建的資料不會影響下一個？

<details><summary>答案</summary>

允許這個測試存取資料庫。pytest-django 會建一個獨立的測試資料庫，每個測試在一個交易裡執行，結束後 rollback，所以每個測試開始時資料庫都是乾淨的。
</details>

**F19** coverage 會自己產生測試嗎？它實際上在做什麼？「排除測試檔」是不是代表測試檔不會執行？

<details><summary>答案</summary>

不會。pytest 負責執行測試，coverage 在旁邊記錄「產品程式碼有哪幾行被跑到」，就像地板上的腳印。排除測試檔只是「算分數時不數它」，測試照樣會執行；測試檔一定是 100%，算進去會灌水。腳印只代表「有走過」，不代表「有檢查」，沒有 assert 的測試也會讓 coverage 變高。
</details>

**F20** 把防冒用的測試刪掉，會發生什麼事？要怎麼防止這種情況？

<details><summary>答案</summary>

`views.py` 第 48 行（`perform_create`）變成沒被測到，coverage 下降，但剩下的測試全部還是綠燈，保護就悄悄消失了。用 `pytest --cov --cov-fail-under=80` 在 CI 設門檻，coverage 低於門檻就算失敗（Day 6 GitHub Actions 加上）。
</details>

**F21** `assert` 是什麼？一個測試沒有 assert 會怎樣？寫 assert 有哪 3 個重點？

<details><summary>答案</summary>

`assert 條件`：條件是 True 就繼續，False 就讓測試失敗，pytest 會印出實際值和預期值（例如 `assert 5 == 2`）。pytest 不會強制要寫 assert，沒有檢查的測試只要不報錯就永遠是綠燈。「檢查」也可以是 `pytest.raises`、`django_assert_num_queries`。三個重點：① 不只檢查 status code，還要檢查資料庫裡的結果 ② 預期值來自 Arrange，不要拿 response 跟 response 比 ③ 每個測試至少要有一個有意義的檢查。
</details>

**F22** `refresh_from_db()` 在做什麼？忘了寫的話，什麼情況會變成「假綠燈」？

<details><summary>答案</summary>

Python 物件像一張照片，不會自動同步資料庫；`refresh_from_db()` 是重新去資料庫拍一張最新的。最危險的是檢查「應該沒被改」的時候：例如「取消別人的預約回 404，B 的狀態不變」，如果 API 偷偷改了資料庫，但測試忘了 refresh，看到的還是舊照片上的「待確認」，結果是綠燈，bug 溜走了。規則：只要 assert 資料庫裡的值，就先 refresh。
</details>

**F23** BOLA 的全名是什麼？跟 BFLA 差在哪？在你的專案裡各用什麼擋、哪個測試在防？

<details><summary>答案</summary>

BOLA = Broken **Object** Level Authorization（OWASP API Top 10 第 1 名）：只檢查有沒有登入，沒檢查「這筆資料是不是你的」，改個 id 就能碰別人的資料（打開別人的房間）。用 `get_queryset` 過濾、別人的資料回 404 擋住；測試是 `test_list_only_shows_own_bookings`、`test_cannot_retrieve_other_users_booking`。

BFLA = Broken **Function** Level Authorization：一般使用者用到只有管理員能用的功能（走進員工機房）。用 `IsAdminOrReadOnly` 擋，回 403；測試是 `test_non_staff_cannot_create_service`。SDD 的 T3「顧客確認預約 → 403」也是在防 BFLA。

分辨口訣：「把 id 換成別人的就能做到？」是 → BOLA；「這個動作本來就不該讓我做」→ BFLA。
</details>
