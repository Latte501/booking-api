# FastAPI 範例：和 Django 的 Dockerfile 同樣的分層技巧（先裝套件、最後才複製程式碼）
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser
ENV PORT=8080
EXPOSE 8080
# uvicorn 是 ASGI server（支援 async）；Django 那邊的 gunicorn 是 WSGI
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
