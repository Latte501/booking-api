"""
Booking API 設定檔。

原則（12-Factor App）：會隨環境改變的值（密碼、DEBUG、資料庫位置）
一律從環境變數讀取，不寫死在程式碼裡。
本機從 .env 讀；上 GCP 後由 Cloud Run 的環境變數 / Secret Manager 提供。
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

# env() 會依照這裡宣告的型別轉換，並在沒設定時使用預設值
env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, []),
)
# 有 .env 才讀（在 Docker / 雲端上，變數會直接注入，不一定有這個檔案）
environ.Env.read_env(BASE_DIR / ".env")

# 沒有預設值：忘記設定時會直接報錯，避免用不安全的值上線
SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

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
    # 本專案
    "bookings",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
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

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# 登入後導向 Swagger（Django 預設是不存在的 /accounts/profile/）
LOGIN_REDIRECT_URL = "/api/docs/"

# ---------- Django REST Framework ----------
REST_FRAMEWORK = {
    # 預設：沒登入只能讀，登入後才能寫（Day 2 會改成 JWT 並細分權限）
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    # 列表一次最多回傳 20 筆，避免一次撈出整張表
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    # 讓 drf-spectacular 負責產生 OpenAPI 文件
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Booking API",
    "DESCRIPTION": "預約服務 API：服務項目與預約單管理",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}
