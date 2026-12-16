"""共用 fixture（公用餐具櫃）：pytest 會自動載入，所有測試檔不用 import 就能用。"""

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from bookings.factories import UserFactory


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
