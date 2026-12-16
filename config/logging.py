"""結構化 JSON log：每個請求一行 JSON，帶 request id。

比喻：文字 log 是一疊手寫便條，JSON log 是一張 Excel 表，每個欄位位置固定，
Cloud Logging 會自動解析成可以篩選、統計、告警的欄位（例如 duration_ms > 1000）。

安全原則：欄位用「白名單」— 只記下面 SAFE_FIELDS 列的，
絕不記 request body、header、query string（密碼、token 可能藏在裡面）。
"""

import json
import logging
import re
import time
import uuid
from contextvars import ContextVar

# 這個請求的號碼牌。ContextVar：每個請求各自一份，同時有很多請求也不會互相蓋掉
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

# 只允許這些欄位進 log（白名單）
SAFE_FIELDS = ("method", "path", "status", "duration_ms", "user_id")

# 上游傳來的 X-Request-ID 是外部輸入，不能全信：只接受英數字和 -，最長 64 字
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")

request_logger = logging.getLogger("booking.request")


# 每一筆 log「產生的那一刻」就把號碼牌釘上去，而不是等印出來時才讀：
# log 可能晚一點才被處理（例如背景 handler），那時請求早就結束、號碼牌已收回
_default_record_factory = logging.getLogRecordFactory()


def _record_factory(*args, **kwargs):
    record = _default_record_factory(*args, **kwargs)
    record.request_id = request_id_var.get()
    return record


logging.setLogRecordFactory(_record_factory)


class JsonFormatter(logging.Formatter):
    """把一筆 log 轉成一行 JSON。"""

    def format(self, record: logging.LogRecord) -> str:
        data = {
            "severity": record.levelname,  # Cloud Logging 認得 severity，會自動上色、分級
            "logger": record.name,
            "message": record.getMessage(),
            # 不只 request log，同一個請求裡任何地方印的 log 都會自動帶上號碼牌
            "request_id": getattr(record, "request_id", "-"),
        }
        for field in SAFE_FIELDS:
            if hasattr(record, field):
                data[field] = getattr(record, field)
        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)
        return json.dumps(data, ensure_ascii=False)


class RequestLogMiddleware:
    """店門口的取號機：發號碼牌、計時，請求結束時記一行 JSON log。"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.headers.get("X-Request-ID", "")
        # 上游（Nginx / Cloud Run）發過號碼就沿用，才能跨服務串起來；沒有或格式怪就自己發
        request_id = incoming if _VALID_REQUEST_ID.match(incoming) else uuid.uuid4().hex
        token = request_id_var.set(request_id)
        start = time.monotonic()  # monotonic：不受系統校時影響，適合量經過時間
        try:
            response = self.get_response(request)
            response["X-Request-ID"] = request_id  # 還給客人，回報問題時給這串號碼就好
            request_logger.info(
                "request finished",
                extra={
                    "method": request.method,
                    "path": request.path,  # 只記 path，不記 query string（可能有 token）
                    "status": response.status_code,
                    "duration_ms": round((time.monotonic() - start) * 1000, 1),
                    "user_id": self._user_id(request),
                },
            )
            return response
        finally:
            request_id_var.reset(token)

    @staticmethod
    def _user_id(request):
        # JWT 是在 DRF view 裡才驗證；DRF 驗證完會把 user 寫回 Django 的 request，
        # 所以請求結束時讀得到。只記 id，不記 username / email（個資）
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            return user.pk
        return None
