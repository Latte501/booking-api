"""前後台分離：ADMIN_ENABLED 決定這個服務有沒有 /admin/。

urls.py 是 import 時就決定好的，改 setting 之後要清掉 URL 快取、重新載入 config.urls，
測完一定要再載入一次，不然會影響其他測試。
"""

import importlib
from contextlib import contextmanager

import pytest
from django.test import override_settings
from django.urls import clear_url_caches

import config.urls


def _reload_urls():
    clear_url_caches()
    importlib.reload(config.urls)


@contextmanager
def admin_enabled(value):
    try:
        with override_settings(ADMIN_ENABLED=value):
            _reload_urls()
            yield
    finally:
        _reload_urls()  # 還原成原本設定的 urls


@pytest.mark.django_db
def test_public_service_has_no_admin(client):
    """公開服務（ADMIN_ENABLED=False）：/admin/ 回 404，外人連登入頁都看不到"""
    with admin_enabled(False):
        assert client.get("/admin/login/").status_code == 404


@pytest.mark.django_db
def test_admin_service_serves_admin_login(client):
    """admin 服務（ADMIN_ENABLED=True）：登入頁正常出現"""
    # 正式環境用 Manifest storage，要先 collectstatic；測試改用一般 storage，不用先建靜態檔
    plain_static = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    with admin_enabled(True), override_settings(STORAGES=plain_static):
        assert client.get("/admin/login/").status_code == 200


@pytest.mark.django_db
def test_public_service_api_still_works(client):
    """關掉 admin 不影響 API"""
    with admin_enabled(False):
        assert client.get("/api/services/").status_code == 200
