"""限流測試：登入端點超過額度回 429。只用假資料。

計數器存在 Redis cache；conftest 的 autouse fixture 每個測試都會清空，所以額度從 0 開始算。
"""

import pytest

from bookings.factories import UserFactory

LOGIN_URL = "/api/auth/token/"


@pytest.mark.django_db
def test_login_is_throttled_after_5_attempts(api_client):
    """防暴力破解：同一個 IP 一分鐘內第 6 次登入 → 429，並告訴對方要等多久"""
    UserFactory(username="victim")
    wrong = {"username": "victim", "password": "guess-wrong"}

    for _ in range(5):
        assert api_client.post(LOGIN_URL, wrong).status_code == 401  # 密碼錯，但還沒被擋

    response = api_client.post(LOGIN_URL, wrong)

    assert response.status_code == 429
    assert "Retry-After" in response  # 告訴 client 幾秒後再試


@pytest.mark.django_db
def test_throttled_even_with_correct_password(api_client):
    """被擋住後，就算猜對密碼也拿不到 token（不然攻擊者還是能確認猜中）"""
    UserFactory(username="victim", password="fake-pass")
    for _ in range(5):
        api_client.post(LOGIN_URL, {"username": "victim", "password": "guess-wrong"})

    response = api_client.post(LOGIN_URL, {"username": "victim", "password": "fake-pass"})

    assert response.status_code == 429
    assert "access" not in response.data


@pytest.mark.django_db
def test_login_limit_does_not_affect_other_endpoints(api_client):
    """scoped throttle 只管登入：登入額度用光，照樣能看服務列表"""
    for _ in range(6):
        api_client.post(LOGIN_URL, {"username": "nobody", "password": "x"})

    assert api_client.get("/api/services/").status_code == 200
