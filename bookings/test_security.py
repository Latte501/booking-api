"""安全測試：資料隔離（防 BOLA）、權限（401 / 403 / 404）。只用假資料。"""

from datetime import timedelta

import pytest
from django.utils import timezone

from bookings.factories import BookingFactory, ServiceItemFactory, UserFactory
from bookings.models import Booking


@pytest.mark.django_db
def test_list_only_shows_own_bookings(jwt_client, user):
    """防 BOLA：list 只看得到自己的預約，看不到別人的"""
    BookingFactory.create_batch(2, customer=user)  # 自己的 2 筆
    BookingFactory.create_batch(3)  # 別人的 3 筆

    response = jwt_client.get("/api/bookings/")

    assert response.status_code == 200
    assert response.data["count"] == 2
    customers = {item["customer"] for item in response.data["results"]}
    assert customers == {user.username}  # 實際回傳的 == 預期（測試自己準備的資料）


@pytest.mark.django_db
def test_cannot_retrieve_other_users_booking(jwt_client):
    """防 BOLA：看別人的 detail → 404（不是 403，不洩漏這個 id 存在）"""
    others_booking = BookingFactory()  # SubFactory 會做一個別人當 customer

    response = jwt_client.get(f"/api/bookings/{others_booking.id}/")

    assert response.status_code == 404


SERVICE_PAYLOAD = {"name": "假服務", "price": "1000.00", "duration_minutes": 60}


@pytest.mark.django_db
def test_non_staff_cannot_create_service(jwt_client):
    """一般顧客新增服務 → 403（知道你是誰，但你沒有權限）"""
    response = jwt_client.post("/api/services/", SERVICE_PAYLOAD, format="json")

    assert response.status_code == 403


@pytest.mark.django_db
def test_anonymous_cannot_create_service(api_client):
    """匿名新增服務 → 401（不知道你是誰）"""
    response = api_client.post("/api/services/", SERVICE_PAYLOAD, format="json")

    assert response.status_code == 401


@pytest.mark.django_db
def test_anonymous_cannot_list_bookings(api_client):
    """匿名看預約列表 → 401"""
    response = api_client.get("/api/bookings/")

    assert response.status_code == 401


@pytest.mark.django_db
def test_create_booking_ignores_customer_and_status_from_client(jwt_client, user):
    """防冒用：前端偷塞別人的 customer、想直接設成 confirmed → 後端一律忽略"""
    victim = UserFactory()
    service = ServiceItemFactory()
    payload = {
        "service": service.id,
        "scheduled_at": (timezone.now() + timedelta(days=2)).isoformat(),
        "customer": victim.id,  # 想冒用別人
        "status": "confirmed",  # 想跳過審核
    }

    response = jwt_client.post("/api/bookings/", payload, format="json")

    assert response.status_code == 201
    booking = Booking.objects.get(id=response.data["id"])
    assert booking.customer == user  # 預約人是「登入的人」，不是前端傳的
    assert booking.status == Booking.Status.PENDING  # 狀態由後端決定


@pytest.mark.django_db
def test_non_staff_only_sees_active_services(jwt_client):
    """一般使用者只看得到上架中的服務"""
    ServiceItemFactory(name="上架中")
    ServiceItemFactory(name="已下架", is_active=False)

    response = jwt_client.get("/api/services/")

    names = {item["name"] for item in response.data["results"]}
    assert names == {"上架中"}
