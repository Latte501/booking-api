"""健康檢查：平台（Cloud Run / 負載平衡器）定時來敲，決定要不要送流量、要不要重啟。

比喻：店長每 10 秒打電話問分店「還能營業嗎？」— 不能自動回答「可以」，
要真的去確認倉庫（Postgres）和櫃檯紙條（Redis）都拿得到東西。

設計重點：
1. 用純 Django view，不用 DRF：不需要登入、不受限流（平台很頻繁地敲，不能被 429 擋掉）
2. 任一依賴不通 → 503（暫時無法服務），不是 500（程式有 bug）
3. 錯誤細節只寫進 log，回應只說 "error"：例外訊息可能含主機名稱、連線字串等內部資訊
"""

import logging

from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django_redis import get_redis_connection

logger = logging.getLogger("booking.health")


def _check_db() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")  # 真的跑一個查詢，不只是「看起來有連線」
        return True
    except Exception:
        logger.exception("health check: database unreachable")
        return False


def _redis_configured() -> bool:
    """沒設 REDIS_URL 時（GCP 練習環境）快取是 LocMemCache，沒有 Redis 可以檢查"""
    return "django_redis" in settings.CACHES["default"]["BACKEND"]


def _check_redis() -> bool:
    try:
        return bool(get_redis_connection("default").ping())
    except Exception:
        logger.exception("health check: redis unreachable")
        return False


@never_cache  # 健康狀態一定要即時，不能被任何一層快取住
def healthz(request):
    checks = {
        "db": "ok" if _check_db() else "error",
        # 沒用 Redis 就回 "skipped"：不能因為「本來就沒有的東西」回 503，否則 Cloud Run 會一直重啟
        "redis": ("ok" if _check_redis() else "error") if _redis_configured() else "skipped",
    }
    healthy = all(value in ("ok", "skipped") for value in checks.values())
    return JsonResponse(
        {"status": "ok" if healthy else "error", **checks},
        status=200 if healthy else 503,
    )
