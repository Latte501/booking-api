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


# ---------- X-Forwarded-For 偽造：限流不能被「換假 IP」繞過 ----------
# Cloud Run 的 Google 前端會把「它看到的真實來源 IP」加在 X-Forwarded-For 的最右邊；
# 左邊的部分 client 可以自己亂寫。以下用測試模擬「經過 Google 前端之後」的 header。
REAL_IP = "203.0.113.7"  # 文件用的保留 IP（RFC 5737），不是真的位址


@pytest.mark.django_db
def test_login_throttle_cannot_be_bypassed_by_spoofed_xff(api_client):
    """攻擊者每次在 XFF 左邊塞不同的假 IP，但真實 IP（最右邊）都一樣 → 第 6 次還是要 429"""
    wrong = {"username": "victim", "password": "guess-wrong"}

    for i in range(5):
        api_client.post(LOGIN_URL, wrong, HTTP_X_FORWARDED_FOR=f"10.0.0.{i}, {REAL_IP}")

    response = api_client.post(LOGIN_URL, wrong, HTTP_X_FORWARDED_FOR=f"10.0.0.99, {REAL_IP}")

    assert response.status_code == 429


@pytest.mark.django_db
def test_different_real_clients_have_separate_login_quota(api_client):
    """反向檢查：真實 IP 不同的兩個人，額度各算各的（別修過頭，把所有人算成同一個）"""
    wrong = {"username": "victim", "password": "guess-wrong"}
    for _ in range(5):
        api_client.post(LOGIN_URL, wrong, HTTP_X_FORWARDED_FOR=REAL_IP)

    response = api_client.post(LOGIN_URL, wrong, HTTP_X_FORWARDED_FOR="198.51.100.20")

    assert response.status_code == 401  # 密碼錯，但沒有被別人的額度連坐
