# Day 2 觀念筆記：DRF 進階

## 1. JWT 認證

### 1.1 Session 與 Token：伺服器要不要「記得」你？

**Session（有狀態，stateful）**
```
登入 → 伺服器在資料庫存一筆 session → 回傳 cookie: sessionid=abc123
之後每次請求 → 瀏覽器自動帶 cookie → 伺服器去資料庫查 abc123 是誰
```

**JWT（無狀態，stateless）**
```
登入 → 伺服器把「你是誰、何時過期」簽名成一串 token 回傳，自己不存
之後每次請求 → 前端在 header 帶 Authorization: Bearer <token>
→ 伺服器只要驗證簽名正確、沒過期，就知道你是誰，不用查資料庫
```

| | Session | JWT |
|---|---|---|
| 伺服器存狀態 | 要（資料庫或 Redis） | 不用 |
| 怎麼送 | Cookie（瀏覽器自動帶） | `Authorization` header（前端自己帶） |
| 適合 | 傳統網站、同網域 | 手機 App、前後端分離、多個服務 |
| 登出 | 刪掉 session，立刻失效 | **難**：token 在過期前都有效 |
| CSRF 風險 | 有（cookie 會自動帶） | 沒有（header 不會被自動帶） |
| 水平擴展 | 多台伺服器要共用 session 儲存 | 每台都能獨立驗證 |

### 1.2 JWT 長什麼樣子？

```
eyJhbGciOiJIUzI1NiJ9 . eyJ1c2VyX2lkIjoxLCJleHAiOjE3MzQ... . SflKxwRJSMeKKF2QT4fwpM...
└──── Header ────┘   └──────────── Payload ────────────┘   └───── Signature ─────┘
  演算法 HS256          user_id、exp（過期時間）等            用 SECRET_KEY 簽名
```

**重點觀念（面試常考）**：
- Header 和 Payload 只是 **Base64 編碼，不是加密**，任何人都能解開來看
  → **絕對不要在 payload 放密碼、身分證號等敏感資料**
- Signature 保證 **內容沒被竄改**：改了 payload 裡的 user_id，簽名就對不上
- 簽名用的是 Django 的 `SECRET_KEY`，**SECRET_KEY 外洩 = 任何人都能偽造任何使用者的 token**

### 1.3 為什麼要兩種 token？

| | Access Token | Refresh Token |
|---|---|---|
| 用途 | 呼叫 API | 換發新的 access token |
| 壽命 | **短**（本專案 15 分鐘） | **長**（本專案 7 天） |
| 多常送出 | 每個請求 | 只有 access 過期時 |

**為什麼這樣設計？** 為了在「安全」和「方便」之間取得平衡：
- Access token 每個請求都會送，被偷的機會高 → 讓它很快過期，被偷了損害也有限
- Refresh token 很少送出，被偷的機會低 → 可以活久一點，使用者不用一直重新登入

### 1.4 JWT 最大的弱點：登出

JWT 是無狀態的，伺服器沒有存它，所以**無法讓某個 token 立刻失效**。

本專案的對策：
1. **Access token 壽命短**（15 分鐘）：就算被偷，也很快失效
2. **Refresh token 輪替（rotation）**：每次換發都給一支新的 refresh token，舊的作廢
3. **黑名單（blacklist）**：登出時把 refresh token 加進黑名單，之後就不能再換發

> 注意：黑名單需要查資料庫，等於部分犧牲了「無狀態」的優點。這是取捨，面試時講出這點會加分。

### 1.5 Token 被偷了怎麼辦？（面試題）

1. **預防**：一律走 HTTPS，access token 壽命短，前端不要存在 `localStorage`（XSS 可以偷走）
2. **發現後**：把該使用者的 refresh token 加入黑名單；最壞情況是**輪替 SECRET_KEY**，讓所有 token 一起失效（所有人都要重新登入）

### 1.6 為什麼現在沒登入會回 401 了？

Day 1 用 Session 認證時，沒登入回 **403**。原因是 HTTP 規格要求 **401 必須附上 `WWW-Authenticate` header**，告訴客戶端「該用什麼方式認證」，但 Session 認證沒有這種 header，DRF 只好回 403。

JWT 認證會回 `WWW-Authenticate: Bearer realm="api"`，所以 DRF 能正確回 **401**。
DRF 會以 `DEFAULT_AUTHENTICATION_CLASSES` 裡**排第一個**的認證方式決定這個 header，所以 JWT 要放在 Session 前面。

### 1.7 本專案的 JWT API

| 方法 | 路徑 | 送什麼 | 拿到什麼 |
|---|---|---|---|
| POST | `/api/auth/token/` | `username`、`password` | `access`、`refresh` |
| POST | `/api/auth/token/refresh/` | `refresh` | 新的 `access`、新的 `refresh`（舊的作廢） |
| POST | `/api/auth/logout/` | `refresh` | 把 refresh token 加入黑名單 |

---

## 面試自我檢測（JWT）

1. Session 和 JWT 的差別？各適合什麼情境？
2. JWT 的三個部分是什麼？Payload 可以放密碼嗎？為什麼？
3. 為什麼要分 access token 和 refresh token？
4. JWT 要怎麼做登出？這樣做有什麼取捨？
5. Token 被偷了怎麼辦？SECRET_KEY 外洩會怎樣？
6. 為什麼用 JWT 不需要 CSRF 保護？
7. 為什麼改用 JWT 之後，沒登入會從 403 變成 401？

---

## 2. 自訂權限（Permissions）

### 2.1 認證 vs 授權

| | 認證（Authentication） | 授權（Authorization） |
|---|---|---|
| 回答的問題 | **你是誰？** | **你可以做什麼？** |
| DRF 元件 | `JWTAuthentication`、`SessionAuthentication` | `permission_classes` |
| 失敗時 | 401 | 403 |
| 比喻 | 進大樓刷員工證 | 員工證能不能開這間會議室 |

### 2.2 DRF 權限的兩層檢查

```python
class MyPermission(BasePermission):
    def has_permission(self, request, view):
        # 第 1 層：「能不能使用這個 API？」
        # 每個請求都會檢查，還不知道是哪一筆資料
        ...

    def has_object_permission(self, request, view, obj):
        # 第 2 層：「能不能操作這一筆資料？」
        # 只有在 view 呼叫 get_object() 時才會檢查
        ...
```

| | `has_permission` | `has_object_permission` |
|---|---|---|
| 檢查時機 | 每個請求一進來 | 呼叫 `get_object()` 時 |
| 會被呼叫的 action | 全部 | **只有** retrieve、update、partial_update、destroy |
| 拿得到資料嗎 | 拿不到 | 拿得到 `obj` |
| 典型用途 | 「只有管理員能新增」 | 「只有本人能修改自己的預約」 |

### 2.3 ⚠️ 最常見的權限漏洞（面試必考）

**`has_object_permission` 不會在 list（列表）時被呼叫。**

```python
class BookingViewSet(ModelViewSet):
    queryset = Booking.objects.all()           # ❌ 撈出所有人的預約
    permission_classes = [IsOwner]             # 只擋得住 /bookings/5/
```

結果：`GET /bookings/5/`（別人的）→ 403，**但 `GET /bookings/` 會列出所有人的預約**。

**正確做法：兩層都要做**
1. **`get_queryset` 過濾**：列表只回自己的資料（主要防線）
2. **`has_object_permission`**：單筆操作再檢查一次（縱深防禦）

> **縱深防禦（Defense in Depth）**：不依賴單一防線。就算有人改了 `get_queryset`，物件權限還是會擋住。

### 2.4 本專案的權限設計

| 資源 | 動作 | 未登入 | 一般使用者 | 管理員（is_staff） |
|---|---|---|---|---|
| 服務項目 | 查看 | ✅（只看上架的） | ✅（只看上架的） | ✅（含已下架） |
| 服務項目 | 新增／修改／刪除 | ❌ 401 | ❌ 403 | ✅ |
| 預約單 | 查看列表 | ❌ 401 | ✅ 只有自己的 | ✅ 所有人的 |
| 預約單 | 查看／修改單筆 | ❌ 401 | ✅ 自己的；別人的 404 | ✅ |

### 2.5 為什麼別人的預約回 404 而不是 403？

- 回 **403**：等於告訴攻擊者「這個 id 存在，只是你不能看」
- 回 **404**：攻擊者無法分辨「不存在」還是「沒權限」，就沒辦法列舉出系統裡有哪些 id

這種漏洞叫 **BOLA（Broken Object Level Authorization）**，是 [OWASP API Security Top 10](https://owasp.org/API-Security/) 的**第一名**。

### 2.6 `permission_classes` 是 AND

```python
permission_classes = [IsAuthenticated, IsOwnerOrStaff]  # 兩個都要通過
```
DRF 3.9 之後也可以用 `|`（OR）、`&`（AND）、`~`（NOT）組合：
```python
permission_classes = [IsAdminUser | ReadOnly]
```

---

## 面試自我檢測（權限）

1. 認證和授權差在哪？各自失敗時回什麼狀態碼？
2. `has_permission` 和 `has_object_permission` 差在哪？
3. 只寫了 `has_object_permission` 檢查擁有者，會有什麼漏洞？怎麼修？
4. 什麼是 BOLA？為什麼別人的資源要回 404？
5. 什麼是縱深防禦？在這個專案裡怎麼做的？
