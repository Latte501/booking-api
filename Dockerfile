# ---- 基底映像：官方 Python 3.12 精簡版 ----
FROM python:3.12-slim

# 不產生 .pyc；log 直接輸出不緩衝（container 的 log 才看得即時）
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# 1. 先只複製套件清單並安裝 → 這一層會被快取
#    只改程式碼時，不用重新 pip install
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2. 最後才複製程式碼（最常變動的放最後）
COPY . .

# 3. build 時就收集靜態檔，包進 image（冷啟動不用再跑，每個 instance 內容都一樣）
#    collectstatic 會載入 settings，所以要給「只在這一行有效」的假值；
#    它只複製檔案、不會連資料庫或 Redis。不用 ENV，避免假值永久留在 image 裡
RUN SECRET_KEY=build-only \
    DATABASE_URL=sqlite:///:memory: \
    REDIS_URL=redis://localhost:6379/0 \
    python manage.py collectstatic --noinput

# 安全性：不要用 root 執行服務
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# Cloud Run 會用 PORT 環境變數告訴我們要聽哪個 port（預設 8080）
ENV PORT=8080
EXPOSE 8080

# 正式環境用 gunicorn（WSGI server），不用 runserver
# Cloud Run 一個 instance 通常 1 vCPU，擴展靠「加開 instance」，官方建議少 worker、多 thread。
# 預設 1 worker：沒有 Redis 時 LocMemCache 存在 process 記憶體，多個 worker 會各算各的。
# 有 Redis 時可用環境變數 GUNICORN_WORKERS 調高。--timeout 0 交給 Cloud Run 的請求逾時來管。
CMD gunicorn config.wsgi:application --bind 0.0.0.0:${PORT} \
    --workers ${GUNICORN_WORKERS:-1} --threads ${GUNICORN_THREADS:-8} --timeout 0
