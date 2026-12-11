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

# 安全性：不要用 root 執行服務
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# Cloud Run 會用 PORT 環境變數告訴我們要聽哪個 port（預設 8080）
ENV PORT=8080
EXPOSE 8080

# 正式環境用 gunicorn（多 worker 的 WSGI server），不用 runserver
CMD gunicorn config.wsgi:application --bind 0.0.0.0:${PORT} --workers 2
