"""健康檢查測試：都通回 200；DB 或 Redis 不通回 503，且不洩漏錯誤細節。

monkeypatch：pytest 內建 fixture，測試期間暫時把某個函式換掉，測試結束自動換回來。
用它模擬「DB 掛了」，不用真的去關掉 Postgres。
"""

import pytest

from config import health

URL = "/healthz"


@pytest.mark.django_db
def test_healthy_returns_200(api_client):
    response = api_client.get(URL)  # 不用登入

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok", "redis": "ok"}


@pytest.mark.django_db
def test_db_down_returns_503(api_client, monkeypatch):
    monkeypatch.setattr(health, "_check_db", lambda: False)

    response = api_client.get(URL)

    assert response.status_code == 503  # 暫時無法服務，不是 500
    assert response.json() == {"status": "error", "db": "error", "redis": "ok"}


@pytest.mark.django_db
def test_redis_down_returns_503(api_client, monkeypatch):
    monkeypatch.setattr(health, "_check_redis", lambda: False)

    response = api_client.get(URL)

    assert response.status_code == 503
    assert response.json()["redis"] == "error"


@pytest.mark.django_db
def test_redis_not_configured_is_skipped(api_client, monkeypatch):
    """GCP 練習環境沒開 Memorystore：Redis 標成 skipped，整體仍是健康的 200"""
    monkeypatch.setattr(health, "_redis_configured", lambda: False)

    response = api_client.get(URL)

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok", "redis": "skipped"}


@pytest.mark.django_db
def test_error_details_are_not_leaked(api_client, monkeypatch):
    """真的讓連線丟出例外：回應只說 error，不能把例外訊息（可能含主機、密碼）送出去"""

    class BrokenRedis:
        def ping(self):
            raise ConnectionError("redis://:secret-password@10.0.0.5:6379 refused")

    monkeypatch.setattr(health, "get_redis_connection", lambda alias: BrokenRedis())

    response = api_client.get(URL)

    assert response.status_code == 503
    assert "secret-password" not in response.content.decode()
    assert "10.0.0.5" not in response.content.decode()


@pytest.mark.django_db
def test_healthz_is_never_throttled(api_client):
    """平台很頻繁地敲：超過匿名額度（100/minute）也不能被 429 擋掉"""
    statuses = {api_client.get(URL).status_code for _ in range(105)}
    assert statuses == {200}


@pytest.mark.django_db
def test_health_alias_for_cloud_run(api_client):
    """Cloud Run 前端會攔下 /healthz，對外改用 /health，行為要一模一樣"""
    response = api_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
