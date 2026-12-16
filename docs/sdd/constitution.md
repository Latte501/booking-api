# Booking API 專案原則（Constitution）

## 1. 技術選型
框架使用Django、DRF、JWT、drf-spectacular
DB使用PostgreSQL
## 2. 安全底線
金額欄位一律使用 DecimalField
區分後台管理員權限與使用者權限，兩者不可混再一起，當角色為使用者時，不可以更改其他人資料
金鑰要從環境變數讀取，不寫進程式碼裡面，也不進repo
不信任前端來的資料，擁有者、狀態這類欄位由後端決定
密碼一律雜湊儲存
## 3. 測試要求
通過CRUD測試當角色為使用者時，不可以更改其他人權限
使用pytest自動跑，每個驗收對應一個測試條件