# Day 6 觀念筆記：GitHub Actions CI/CD ＋ Cloud Logging / Monitoring

## 0. 檔案地圖

| 功能 | 檔案 / 資源 |
|---|---|
| CI（test job） | `.github/workflows/ci.yml`：postgres:16-alpine ＋ redis:7-alpine service container、`pytest --cov` |
| CD（deploy job） | 同一個 `ci.yml`：WIF 登入 → build（`linux/amd64`）→ push `web:<SHA>` → migrate job → `gcloud run deploy` → `curl --fail /health` |
| WIF 設定 | `scripts/setup-wif.sh`（使用者自己執行） |
| trace 串接 | `config/logging.py` 的 `_trace_id()`、`JsonFormatter` 輸出 `logging.googleapis.com/trace` |
| severity 分級 | `config/logging.py` 的 `_level_for()`：5xx→ERROR、4xx→WARNING、其他→INFO |
| 告警設定（monitoring as code） | `monitoring/uptime-alert.json`、`monitoring/error-rate-alert.json` |
| GCP 資源 | `docs/gcp-resources.md`（metric、uptime check、通知管道、2 個 alert policy） |
| 測試 | 57 passed，覆蓋率 94%，`config/logging.py` 100% |

## 1. CI

- **為什麼要 CI**：不靠人記得跑測試；消除「在我電腦上可以跑」（例如漏 `git add` 的 migration、版本不同）。
- **service container**：steps 直接跑在 runner VM 上，container 的 port 映射到 VM 本身 → `DATABASE_URL` 用 **`localhost:5432`**。
  - 對照：Compose 裡用服務名稱 `db`；Mac 本機用 `localhost:55432`。
  - 要加 health-cmd（`pg_isready`），不然 pytest 可能比 DB 先起來。
- **CI 不連正式 DB**：會動到正式資料，而且密碼要放進 CI，不安全。CI 用假帳密（ci/ci/ci）、假 SECRET_KEY（≥32 bytes，不然 JWT 會警告）。
- `ports` 格式是 `"主機:容器"`，例如 `"5432:5432"`。

## 2. CD

- **WIF（Workload Identity Federation）**：GitHub 發 OIDC token → GCP 檢查「哪個 repo、哪個分支」→ 換**短期**憑證。
  - 不用 JSON key：JSON key **預設永不過期**，外洩就能一直被拿去用。
  - workflow 要 `permissions: id-token: write`（**write**，因為要「申請」token）。
  - WIF 的 attribute-condition 是第二道防線（就算 workflow 被改，別的分支也換不到憑證）。
- **最小權限**：artifactregistry.writer 只綁在 repo；run.developer；serviceAccountUser 只綁在 `booking-api-run`。
  - 不限制 actAs → 可以部署一個「用更高權限帳號跑」的版本 → 權限提升。
- **image tag 用 `${{ github.sha }}`**（小寫）：不可變、知道線上是哪一版、可以 rollback。
- **`--platform linux/amd64`**：Mac 是 ARM，Cloud Run 是 amd64。
- `needs: test` ＋ `if: github.event_name == 'push' && github.ref == 'refs/heads/main'`：測試過、而且是 push 到 main 才部署（PR 不部署）。
- `concurrency: production`：兩次 push 不會同時部署。
- **先 migrate 再部署**；破壞性變更用 **expand / contract**：先改程式不用舊欄位，下一次部署再刪欄位（不然舊版程式還在讀，會出錯）。
- 部署後跑煙霧測試（`curl --fail /health`）。

## 3. Cloud Logging

- 特殊欄位：`severity`（寫成 `level` 會變 DEFAULT，篩「錯誤」找不到）、`message`、`logging.googleapis.com/trace`。
- trace 格式：`projects/<專案ID>/traces/<TRACE_ID>`，來源是 header `X-Cloud-Trace-Context: TRACE_ID/SPAN_ID;o=1` → `.split("/")[0]`，並用 regex 驗證 32 碼 hex。
- **severity 依狀態碼分級**：不分級的話，凌晨出 500 時點「嚴重性：錯誤」會看不到任何一筆。
- 404 時 Django 自己的 `django.request` logger 也會記一筆 → 一個錯誤兩筆 log；用 `jsonPayload.logger="booking.request"` 篩。
- Log Explorer：換行 = AND；`jsonPayload.status >= 400`；**查不到先檢查時間範圍**。

## 4. Cloud Monitoring

- **log-based metric**：把符合 filter 的 log 變成計數器（`DELTA`、`INT64`）。filter 只管「哪些 log 算進來」；「5 分鐘超過幾次」是 alert policy 的事。只從建立後開始計數。
- **白箱 vs 黑箱**：
  - 白箱（log-based metric）：app 有跑、但回錯誤。盲點：app 沒跑就沒有 log。
  - 黑箱（uptime check 打 `/health`）：服務整個掛、DNS、憑證、網路。盲點：只知道壞了，不知道原因。
- **告警要少誤報**：uptime 設「≥2 個地區失敗（`REDUCE_COUNT_FALSE` `> 1`）且持續 5 分鐘（`duration: 300s`）」。誤報太多 → alert fatigue。
- alert policy 寫 `documentation`（收到告警先查什麼 → runbook）。
- 用 `/health` 不用 `/healthz`：Cloud Run 前端會攔下 `/healthz`。

## 5. log / metric / trace

| | 回答的問題 | 什麼時候看 |
|---|---|---|
| metric | 有沒有出事？多嚴重？從何時開始？ | 第一個（告警來源） |
| log | 發生了什麼事？錯誤訊息、哪個 path、哪個 user？ | 第二個 |
| trace | 這個 request 的時間花在哪一段？ | 第三個（從 log 的 trace 欄位點過去） |

## 6. 面試版本

- **CI**：「每次 push 和 PR 都會在 GitHub Actions 起 Postgres、Redis service container 跑 pytest 加 coverage，消除『在我電腦上可以跑』。CI 用假帳密，不連正式 DB。」
- **CD / WIF**：「部署用 Workload Identity Federation，GitHub 的 OIDC token 換 GCP 短期憑證，限定只有這個 repo 的 main 分支可以換，不存任何長期 JSON key。部署帳號最小權限，actAs 只綁在執行用的 service account，防止權限提升。」
- **image tag**：「用 commit SHA 當 tag，不可變，知道線上跑哪一版，也能直接 rollback。」
- **migration**：「部署前先跑 migrate job；破壞性變更拆成 expand / contract 兩次部署，避免新舊版本同時在線時出錯。」
- **severity**：「request log 依狀態碼決定 severity，5xx ERROR、4xx WARNING，才能用 severity 篩選並建立 log-based metric。」
- **trace**：「log 裡帶 `logging.googleapis.com/trace`，Cloud Logging 會把 app log 和 Cloud Run 的 request、Cloud Trace 串在一起。」
- **監控**：「白箱看 app 回報的 5xx（log-based metric），黑箱用 uptime check 從外部打 `/health`。告警條件要避免誤報，例如兩個地區以上失敗且持續 5 分鐘，避免 alert fatigue。」
- **三支柱**：「metric 告訴我有沒有出事，log 告訴我發生什麼事，trace 告訴我時間花在哪。」

## 7. 弱點（要多複習）

- `DATABASE_URL` 主機：CI 是 `localhost`（不是 Cloud SQL、不是 `db`）
- service container 的 image 欄位填了 Python 版本；`ports` 格式只寫一個數字
- `id-token: write`（先答 read）
- `github.sha` 大小寫
- `--platform linux/amd64` 兩次忘記
- `split("/")[0]` 忘記
- JSON key 以為會過期（實際預設永不過期）
- Log Explorer 查詢語法、`severity` 特殊欄位需要提示
- log-based metric 的 filter 混入時間窗（`duration=5min` 應該在 alert policy）
- log / metric / trace 的查看順序（先 log 再 trace）

## 8. 答得好的

CI 的價值、WIF 要檢查 repo 和分支、actAs 權限提升、SHA tag、`needs` ＋ push 條件、expand / contract、trace 的來源、severity 分級、metric 比 log 適合告警、白箱 vs 黑箱、降低誤報的條件設計。
