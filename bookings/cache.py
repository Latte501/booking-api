"""服務列表的快取（cache-aside）：key 怎麼取、存多久、怎麼整組作廢。

比喻：Redis 是櫃檯旁的紙條，Postgres 是倉庫（正本）。
- 讀：先看紙條，沒有才跑倉庫，跑完順手抄一張（views.ServiceItemViewSet.list）
- 寫：倉庫一改就撕掉所有紙條，下一位客人來問時自然會重抄（signals.py）
"""

from django.core.cache import cache

# 所有服務列表的 key 都用這個開頭，失效時才能「前綴刪除」一次清光
SERVICE_LIST_PREFIX = "services:list"

# TTL：就算哪天漏撕紙條，最多錯 5 分鐘（最後一道保險）
SERVICE_LIST_TTL = 60 * 5


def service_list_key(page: str) -> str:
    """不同頁是不同的答案 → key 要含頁碼，例如 services:list:page=2"""
    return f"{SERVICE_LIST_PREFIX}:page={page}"


def invalidate_service_list() -> None:
    """撕掉所有服務列表的紙條（每一頁）。

    delete_pattern 是 django-redis 提供的，底層用 SCAN 分批找 key，不會卡住 Redis。
    key 很多時的替代方案：版本號 key（services:v3:...），失效時把版本 +1。
    """
    if hasattr(cache, "delete_pattern"):
        cache.delete_pattern(f"{SERVICE_LIST_PREFIX}:*")
    else:
        # LocMemCache（GCP 練習環境沒開 Redis）沒有 delete_pattern，
        # 直接呼叫會 AttributeError → 後台存檔回 500。退而求其次整個清空：
        # 單一 instance、單一 worker 下只有這份快取，代價是限流計數也一起歸零（只有管理員改資料時才會發生）
        cache.clear()
