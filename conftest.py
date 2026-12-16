"""共用 fixture（公用餐具櫃）：pytest 會自動載入，所有測試檔不用 import 就能用。"""

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from bookings.factories import UserFactory


@pytest.fixture(autouse=True)
def clear_cache():
    """每個測試前後都清空快取：Redis 不像測試 DB 會自動 rollback，
    不清的話上一個測試抄的紙條會讓下一個測試讀到舊資料（測試互相污染）"""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def api_client():
    """沒登入的 client（匿名）"""
    return APIClient()


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def jwt_client(user):
    """帶真的 JWT 的 client：走完整的驗證流程，不是 force_authenticate"""
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client
