"""驗證與篩選測試。

- serializer 的規則：單元測試（不打 API，直接交給 serializer 檢查）
- 篩選參數錯誤：整合測試（要經過 DjangoFilterBackend）
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from bookings.factories import ServiceItemFactory
from bookings.serializers import BookingSerializer


@pytest.mark.django_db
def test_scheduled_at_in_the_past_is_invalid():
    """過去的時間不能預約"""
    service = ServiceItemFactory()
    yesterday = timezone.now() - timedelta(days=1)

    serializer = BookingSerializer(
        data={"service": service.id, "scheduled_at": yesterday}
    )

    assert serializer.is_valid() is False
    assert "scheduled_at" in serializer.errors


@pytest.mark.django_db
def test_inactive_service_cannot_be_booked():
    """已下架的服務不能預約"""
    service = ServiceItemFactory(is_active=False)
    tomorrow = timezone.now() + timedelta(days=1)

    serializer = BookingSerializer(
        data={"service": service.id, "scheduled_at": tomorrow}
    )

    assert serializer.is_valid() is False
    assert "service" in serializer.errors


@pytest.mark.django_db
def test_valid_booking_data_passes():
    """對照組：合法的資料要能通過（不然上面兩個測試可能是「什麼都擋」）"""
    service = ServiceItemFactory()
    tomorrow = timezone.now() + timedelta(days=1)

    serializer = BookingSerializer(
        data={"service": service.id, "scheduled_at": tomorrow}
    )

    assert serializer.is_valid(), serializer.errors


@pytest.mark.django_db
def test_invalid_status_filter_returns_400(jwt_client):
    """?status=confirmd（拼錯）→ 400，而不是默默回傳空清單"""
    response = jwt_client.get("/api/bookings/", {"status": "confirmd"})

    assert response.status_code == 400
    assert "status" in response.data
