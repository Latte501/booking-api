"""JWT 驗證：走真的 token 流程（不用 force_authenticate），確認驗票機有在運作。"""

import pytest


@pytest.mark.django_db
def test_valid_jwt_can_list_bookings(jwt_client):
    """帶正確的 JWT → 200"""
    response = jwt_client.get("/api/bookings/")
    assert response.status_code == 200


@pytest.mark.django_db
def test_invalid_jwt_returns_401(api_client):
    """帶亂寫的 token → 401（身分驗證失敗，不是 403 權限不足）"""
    api_client.credentials(HTTP_AUTHORIZATION="Bearer abc123")
    response = api_client.get("/api/bookings/")
    assert response.status_code == 401
