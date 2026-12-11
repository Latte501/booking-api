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
