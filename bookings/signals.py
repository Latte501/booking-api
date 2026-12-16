"""倉庫門上的門鈴：ServiceItem 一被新增、修改、刪除，就清掉服務列表快取。

綁在 Model 層（signal）而不是 ViewSet：資料不只從 API 改，也會從 /admin/ 後台、
shell、管理指令改。只要經過 save() / delete()，門鈴就會響。

⚠️ 不會響的情況：queryset.update()、bulk_create() 直接下 SQL，不呼叫 save()，
用到時要自己呼叫 invalidate_service_list()；TTL 是最後保險。
"""

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache import invalidate_service_list
from .models import ServiceItem


@receiver(post_save, sender=ServiceItem)  # 新增、修改（含下架 is_active=False）
@receiver(post_delete, sender=ServiceItem)  # 刪除
def clear_service_list_cache(sender, **kwargs):
    invalidate_service_list()
