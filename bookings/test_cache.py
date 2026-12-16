"""服務列表快取（cache-aside）測試：命中、失效、不洩漏下架服務。只用假資料。"""

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from bookings.factories import ServiceItemFactory, UserFactory

URL = "/api/services/"


@pytest.mark.django_db
def test_second_request_is_served_from_cache(api_client, django_assert_num_queries):
    """第一次 miss 會查 DB；第二次 hit，一個 SQL 都不用跑"""
    ServiceItemFactory.create_batch(3)
    api_client.get(URL)  # miss：查 DB 並寫入快取

    with django_assert_num_queries(0):
        response = api_client.get(URL)  # hit：直接看紙條

    assert response.status_code == 200
    assert response.data["count"] == 3


@pytest.mark.django_db
def test_update_invalidates_cache(api_client):
    """改價格（不管從 API 還是 admin，都會經過 save()）→ 快取被清，看到新價格"""
    service = ServiceItemFactory(price=Decimal("100"))
    api_client.get(URL)  # 抄一張紙條：100 元

    service.price = Decimal("120")
    service.save()  # 模擬從 /admin/ 後台改，完全不經過 ViewSet

    response = api_client.get(URL)
    assert response.data["results"][0]["price"] == "120.00"


@pytest.mark.django_db
def test_create_and_delete_invalidate_cache(api_client):
    """新增、刪除也要撕紙條"""
    service = ServiceItemFactory()
    api_client.get(URL)

    ServiceItemFactory()  # 新增
    assert api_client.get(URL).data["count"] == 2

    service.delete()  # 刪除
    assert api_client.get(URL).data["count"] == 1


@pytest.mark.django_db
def test_admin_list_is_not_cached_and_does_not_leak(api_client):
    """管理員看得到下架服務；他先查了，一般人也不能因此看到下架服務"""
    ServiceItemFactory(name="上架中")
    ServiceItemFactory(name="已下架", is_active=False)

    admin_client = APIClient()
    admin_client.force_authenticate(UserFactory(is_staff=True))
    assert admin_client.get(URL).data["count"] == 2  # 管理員先查

    response = api_client.get(URL)  # 一般人後查
    names = [item["name"] for item in response.data["results"]]
    assert names == ["上架中"]


@pytest.mark.django_db
def test_each_page_has_its_own_cache_key(api_client):
    """第 2 頁不能拿到第 1 頁的紙條（PAGE_SIZE=20，做 21 筆 → 第 2 頁只有 1 筆）"""
    ServiceItemFactory.create_batch(21)

    page1 = api_client.get(URL).data  # 第 1 頁先被快取
    page2 = api_client.get(URL, {"page": 2}).data

    assert len(page1["results"]) == 20
    assert len(page2["results"]) == 1


LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


@pytest.mark.django_db
def test_invalidation_works_without_redis(api_client, settings):
    """GCP 練習環境沒開 Redis（LocMemCache 沒有 delete_pattern）：
    改資料不能 500，而且快取仍要失效"""
    settings.CACHES = LOCMEM  # pytest-django 的 settings fixture，測完自動還原
    service = ServiceItemFactory(price=Decimal("100"))
    api_client.get(URL)  # 寫入 LocMemCache

    service.price = Decimal("200")
    service.save()  # 觸發 signal → invalidate_service_list()，不能丟 AttributeError

    response = api_client.get(URL)
    assert response.data["results"][0]["price"] == "200.00"
