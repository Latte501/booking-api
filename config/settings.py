"""
Booking API 設定檔。

原則（12-Factor App）：會隨環境改變的值（密碼、DEBUG、資料庫位置）
一律從環境變數讀取，不寫死在程式碼裡。
本機從 .env 讀；上 GCP 後由 Cloud Run 的環境變數 / Secret Manager 提供。
"""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

# env() 會依照這裡宣告的型別轉換，並在沒設定時使用預設值
env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
)
# 有 .env 才讀（在 Docker / 雲端上，變數會直接注入，不一定有這個檔案）
environ.Env.read_env(BASE_DIR / ".env")

# 沒有預設值：忘記設定時會直接報錯，避免用不安全的值上線
SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

# ---------- 部署在代理後面（Cloud Run）的 HTTPS 設定 ----------
# admin 用 session cookie 登入，需要 CSRF。Django 4+ 會比對 Origin header，
# 協定（https）也要對上，所以正式網址要列在這裡。例：https://booking-api-xxx.run.app
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

# ---------- admin 後台要不要掛（前後台分離）----------
# 同一個 image 部署成兩個 Cloud Run 服務：
#   booking-api   （公開）  ADMIN_ENABLED=False → /admin/ 直接 404，外人連登入頁都看不到
#   booking-admin （開 IAP）ADMIN_ENABLED=True  → 只有公司帳號通過 IAP 才進得來
# 預設跟著 DEBUG：本機開發（DEBUG=True）照常有 admin；正式環境沒明確打開就是關的（安全的預設值）
ADMIN_ENABLED = env.bool("ADMIN_ENABLED", default=DEBUG)

# Cloud Run 的 Google 前端已經把 HTTPS 解開，送進來的是 http，
# 但會加上 X-Forwarded-Proto: https。告訴 Django 相信這個 header，
# request.is_secure() 才會是 True。
# 注意：只有前面「一定」有代理會覆蓋這個 header 時才能這樣設，否則可被偽造。
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# 正式環境 cookie 只走 HTTPS；本機開發是 http，DEBUG=True 時關掉才登入得了 admin
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # 第三方套件
    "rest_framework",
    "drf_spectacular",
    "rest_framework_simplejwt.token_blacklist",  # 登出時把 refresh token 加入黑名單
    "django_filters",
    # 本專案
    "bookings",
]

MIDDLEWARE = [
    # 放第一個：最早開始計時、最晚結束，量到的是整個請求的時間
    "config.logging.RequestLogMiddleware",
    "django.middleware.security.SecurityMiddleware",
    # 緊接在 SecurityMiddleware 後面：靜態檔請求在這裡就直接回應，
    # 不用再經過 session、auth 等後面的 middleware（官方建議的位置）
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# DATABASE_URL 格式：postgres://使用者:密碼@主機:port/資料庫名稱
DATABASES = {
    "default": env.db("DATABASE_URL"),
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hant"
TIME_ZONE = "Asia/Taipei"
USE_I18N = True
USE_TZ = True  # 資料庫一律存 UTC，顯示時才轉成台北時間

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# WhiteNoise：Cloud Run 上沒有 Nginx，靜態檔由 Django 自己送
# CompressedManifest = 預先壓縮（gzip/brotli）+ 檔名加 hash（app.3f2a1b.css），
# 內容一改檔名就變，所以可以放心叫瀏覽器長期快取
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# 登入後導向 Swagger（Django 預設是不存在的 /accounts/profile/）
LOGIN_REDIRECT_URL = "/api/docs/"

# ---------- Log（結構化 JSON，印到 stdout）----------
# 容器 / Cloud Run 的慣例：app 只管印到 stdout，收集和保存交給平台（12-Factor）
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "config.logging.JsonFormatter"}},
    "handlers": {
        "stdout": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "json",
        }
    },
    "root": {"handlers": ["stdout"], "level": "INFO"},
}

# Cloud Logging 的 trace 欄位要用到專案 ID（projects/<ID>/traces/...）。
# 本機 / CI 不設 → 不輸出 trace 欄位；Cloud Run 由 CD 的 deploy 步驟設定
GOOGLE_CLOUD_PROJECT = env("GOOGLE_CLOUD_PROJECT", default="")

# ---------- 快取（Redis）----------
# 位址從環境變數讀：容器內是 redis://redis:6379/0，上雲端換成 Memorystore 的位址
# Day 5 決策：GCP 練習環境先不開 Memorystore（約每月 35 美元起，還要接 VPC）。
# 沒設 REDIS_URL 時退回 LocMemCache（存在各自 process 的記憶體）。
# ⚠️ LocMemCache 不跨 instance / worker 共用：快取失效、限流計數都會各算各的，
#    所以部署時要搭配 --max-instances=1 和 gunicorn 單一 worker（見 Dockerfile）。
REDIS_URL = env("REDIS_URL", default="")
if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django_redis.cache.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }

# ---------- Django REST Framework ----------
REST_FRAMEWORK = {
    # 預設：沒登入只能讀，登入後才能寫（下一段會再細分權限）
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
    # 順序很重要：DRF 用「第一個」決定 401 的 WWW-Authenticate header
    # JWT 放第一個 → 沒登入回 401；Session 留著給 browsable API 和 admin 用
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    # 列表一次最多回傳 20 筆，避免一次撈出整張表
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    # 限流（計數器存在上面的 Redis cache，多個 worker 共用同一份）
    # 全站預設寬鬆：防單一用戶 / 爬蟲拖垮服務；超過回 429 Too Many Requests
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",  # 沒登入：用 IP 計數
        "rest_framework.throttling.UserRateThrottle",  # 有登入：用 user id 計數
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/minute",
        "user": "1000/minute",
        # 登入端點專用（ScopedRateThrottle，見 config/urls.py）：防暴力破解、撞庫
        "login": "5/minute",
    },
    # 匿名 / 登入限流用 IP 計數，IP 從 X-Forwarded-For 讀。
    # 代理會把真實來源 IP 加在「最右邊」，左邊 client 可以亂寫 → 只信從右邊數第 N 個。
    # 沒設的話 DRF 會拿整串 header 當 key，攻擊者每次換假 IP 就能繞過限流。
    # Cloud Run 前面一層 Google 前端 → 1；之後加了 HTTPS 負載平衡器要再確認 header 有幾段。
    # 本機沒有代理（沒有 XFF header）時，DRF 會退回用 REMOTE_ADDR，不受影響。
    "NUM_PROXIES": env.int("NUM_PROXIES", default=1),
    # 讓 drf-spectacular 負責產生 OpenAPI 文件
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Booking API",
    "DESCRIPTION": "預約服務 API：服務項目與預約單管理",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    # 重新整理 Swagger 頁面後，Authorize 填過的 token 不會消失
    "SWAGGER_UI_SETTINGS": {"persistAuthorization": True},
}

# ---------- JWT（djangorestframework-simplejwt）----------
SIMPLE_JWT = {
    # access token 每個請求都送，被偷機會高 → 壽命短
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    # refresh token 只在換發時送 → 可以活久一點
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    # 每次換發都給新的 refresh token，舊的加入黑名單（被偷的舊 token 會失效）
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    # 每次換發時更新 last_login，方便稽核
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}
