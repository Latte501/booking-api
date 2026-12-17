"""結構化 log 測試：欄位齊全、request id 串得起來、密碼和 token 絕不進 log。只用假資料。

caplog：pytest 內建 fixture，把這個測試期間印出的 log 紀錄（LogRecord）收集起來讓你檢查。
"""

import json
import logging

import pytest

from bookings.factories import UserFactory
from config.logging import JsonFormatter


def request_records(caplog):
    return [r for r in caplog.records if r.name == "booking.request"]


def as_json_lines(caplog):
    """用真正的 JsonFormatter 把收集到的 log 轉成上線時會印出的那幾行"""
    formatter = JsonFormatter()
    return [formatter.format(r) for r in caplog.records]


@pytest.mark.django_db
def test_request_log_has_structured_fields(jwt_client, user, caplog):
    caplog.set_level(logging.INFO, logger="booking.request")

    jwt_client.get("/api/services/?page=1")

    record = request_records(caplog)[-1]
    assert record.method == "GET"
    assert record.path == "/api/services/"  # 不含 query string
    assert record.status == 200
    assert record.user_id == user.pk  # JWT 驗證後讀得到是誰
    assert record.duration_ms >= 0


@pytest.mark.django_db
def test_log_line_is_valid_json(api_client, caplog):
    """上線時印出的是一行合法 JSON，Cloud Logging 才能解析成欄位"""
    caplog.set_level(logging.INFO, logger="booking.request")

    response = api_client.get("/api/services/")

    line = json.loads(as_json_lines(caplog)[-1])
    assert line["severity"] == "INFO"
    assert line["status"] == 200
    assert line["user_id"] is None  # 匿名
    assert line["request_id"] == response["X-Request-ID"]  # log 和回應的號碼牌一致


@pytest.mark.django_db
def test_request_id_reuses_valid_upstream_header(api_client):
    """上游（Nginx / Cloud Run）發過號碼就沿用，才能跨服務串起來"""
    response = api_client.get("/api/services/", HTTP_X_REQUEST_ID="trace-abc-123")
    assert response["X-Request-ID"] == "trace-abc-123"


@pytest.mark.django_db
def test_request_id_rejects_weird_upstream_header(api_client):
    """外部傳來的值不能全信：有換行之類的怪字元 → 自己發一個新的"""
    response = api_client.get("/api/services/", HTTP_X_REQUEST_ID="evil\ninjected")
    assert response["X-Request-ID"] != "evil\ninjected"
    assert len(response["X-Request-ID"]) == 32  # uuid4().hex


@pytest.mark.django_db
def test_password_and_token_never_logged(api_client, caplog):
    """白名單的價值：登入時的密碼、回傳的 token，一個字都不能出現在 log"""
    caplog.set_level(logging.INFO)
    UserFactory(username="logtest", password="super-secret-pw")

    response = api_client.post(
        "/api/auth/token/", {"username": "logtest", "password": "super-secret-pw"}
    )
    assert response.status_code == 200

    everything = "\n".join(as_json_lines(caplog))
    assert "super-secret-pw" not in everything
    assert response.data["access"] not in everything
    assert response.data["refresh"] not in everything


# ---------- Day 6：trace 欄位，讓 Cloud Logging 把 app log 和 Cloud Run request log 串在一起 ----------
TRACE_HEADER = "105445aa7843bc8bf206b12000100000/1;o=1"  # 假的 trace id（格式：TRACE_ID/SPAN_ID;o=1）
TRACE_KEY = "logging.googleapis.com/trace"  # Cloud Logging 認得的特殊欄位


@pytest.mark.django_db
def test_trace_field_links_log_to_cloud_run_request(api_client, caplog, settings):
    settings.GOOGLE_CLOUD_PROJECT = "demo-project"
    caplog.set_level(logging.INFO, logger="booking.request")

    api_client.get("/api/services/", HTTP_X_CLOUD_TRACE_CONTEXT=TRACE_HEADER)

    line = json.loads(as_json_lines(caplog)[-1])
    assert line[TRACE_KEY] == "projects/demo-project/traces/105445aa7843bc8bf206b12000100000"


@pytest.mark.django_db
def test_no_trace_field_outside_gcp(api_client, caplog, settings):
    """本機 / CI 沒設 GOOGLE_CLOUD_PROJECT：不輸出 trace（組不出完整格式）"""
    settings.GOOGLE_CLOUD_PROJECT = ""
    caplog.set_level(logging.INFO, logger="booking.request")

    api_client.get("/api/services/", HTTP_X_CLOUD_TRACE_CONTEXT=TRACE_HEADER)

    assert TRACE_KEY not in json.loads(as_json_lines(caplog)[-1])


@pytest.mark.django_db
def test_trace_header_with_weird_value_is_ignored(api_client, caplog, settings):
    """header 是外部輸入：不是 32 位 16 進位就不採用（跟 X-Request-ID 同一個原則）"""
    settings.GOOGLE_CLOUD_PROJECT = "demo-project"
    caplog.set_level(logging.INFO, logger="booking.request")

    api_client.get("/api/services/", HTTP_X_CLOUD_TRACE_CONTEXT="evil\ninjected/1;o=1")

    assert TRACE_KEY not in json.loads(as_json_lines(caplog)[-1])


# --- severity 依狀態碼分級：Cloud Logging 才能用「嚴重性：錯誤」篩出 5xx ---
@pytest.mark.parametrize(
    "status, level",
    [
        (200, logging.INFO),
        (302, logging.INFO),
        (401, logging.WARNING),
        (404, logging.WARNING),
        (500, logging.ERROR),
        (503, logging.ERROR),
    ],
)
def test_level_for_status(status, level):
    from config.logging import _level_for

    assert _level_for(status) == level


def test_404_request_log_is_warning_severity(api_client, caplog):
    caplog.set_level(logging.INFO, logger="booking.request")

    api_client.get("/api/does-not-exist/")

    # 404 時 Django 自己的 django.request 也會記一筆 Not Found，所以只挑我們的 request log
    line = json.loads(JsonFormatter().format(request_records(caplog)[-1]))
    assert line["status"] == 404
    assert line["severity"] == "WARNING"
