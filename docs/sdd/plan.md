# Booking API 技術設計（Plan）

## 1. 資料模型
- User：使用 Django 內建，不自建會員表（故事 1）
- Booking（故事 2、3）
  - customer：FK → User
  - service：FK → ServiceItem，PROTECT
  - scheduled_at：DateTime
  - status：待確認 / 已確認 / 已取消 / 已完成
- ServiceItem(故事4)
  - name: 服務名稱
  - description: 服務說明
  - price: 價格，DecimalField
  - is_active: 可預約 / 不可預約
  - duration_minutes: 該服務所花費時間
## 2. API 端點
（例如 GET/POST /api/bookings/ … 各對應哪個故事）
- /api/services/：GET 所有人可看；POST/PUT/PATCH 僅管理員（故事 4）
- /api/bookings/：GET 只回自己的；POST 建立預約（故事 2、3）
- /api/bookings/{id}/：GET / PATCH（故事 3）
- POST /api/bookings/{id}/cancel/：顧客取消自己的預約，後端把狀態設成「已取消」（故事 3）
- POST /api/bookings/{id}/confirm/：只有管理員能用，後端把狀態設成「已確認」（故事 5）


## 3. 規則放在哪一層
| 規則 | 放在哪一層 | 故事 |
|---|--|---|
| 預約時間不能是過去 | Serializer（validate_scheduled_at） | 2 |
| 顧客只看得到自己的預約 | ViewSet（get_queryset） | 3 |
| 只有管理員能改服務項目 | Permission（IsAdminOrReadOnly） | 4 |
| 只有管理員能 confirm 預約 | Permission(IsAdminUser) | 5 |
| 預約的擁有者 = 目前登入的人 | perform_create | 2 |
| customer、status 前端不能改 | Serializer(read_only_fields) | constitution |

## 4. 與現有程式的差異
- 新增：註冊 API（故事 1）
- 新增：時段衝突檢查（故事 2）⚠️ 「時段」定義待釐清，先問清楚再做
- 修改：關閉 DELETE，改用 POST /bookings/{id}/cancel/ 軟刪除（故事 3）
- 新增：POST /bookings/{id}/confirm/，僅管理員（故事 5）