"""T1：取消預約端點（POST /api/bookings/{id}/cancel/）

每個測試對應 docs/sdd/tasks.md T1 的一條驗收條件（spec 故事 3）。
只用假資料。
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking, ServiceItem

User = get_user_model()


def cancel_url(booking):
    return f"/api/bookings/{booking.id}/cancel/"


@pytest.fixture
def service(db):
    return ServiceItem.objects.create(
        name="到府清潔 2 小時", price=Decimal("1800.00"), duration_minutes=120
    )


@pytest.fixture
def customer_a(db):
    return User.objects.create_user(username="customer_a", password="fake-pass-a")


@pytest.fixture
def customer_b(db):
    return User.objects.create_user(username="customer_b", password="fake-pass-b")


@pytest.fixture
def admin(db):
    return User.objects.create_user(
        username="admin_user", password="fake-pass-admin", is_staff=True
    )


def make_booking(customer, service, status=Booking.Status.PENDING):
    return Booking.objects.create(
        customer=customer,
        service=service,
        scheduled_at=timezone.now() + timedelta(days=3),
        status=status,
    )


def client_for(user=None):
    client = APIClient()
    if user is not None:
        client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_customer_can_cancel_own_booking(customer_a, service):
    """顧客取消自己的預約 → 成功，狀態變已取消，資料仍在"""
    booking = make_booking(customer_a, service)

    response = client_for(customer_a).post(cancel_url(booking))

    assert response.status_code == 200
    booking.refresh_from_db()  # 資料仍在（軟刪除）
    assert booking.status == Booking.Status.CANCELLED


@pytest.mark.django_db
def test_customer_cannot_cancel_other_customers_booking(customer_a, customer_b, service):
    """顧客 A 取消 B 的預約 → 查不到（404），B 的狀態不變"""
    booking_b = make_booking(customer_b, service)

    response = client_for(customer_a).post(cancel_url(booking_b))

    assert response.status_code == 404
    booking_b.refresh_from_db()
    assert booking_b.status == Booking.Status.PENDING


@pytest.mark.django_db
def test_completed_booking_cannot_be_cancelled(customer_a, service):
    """已完成的預約不能取消 → 400，狀態仍是已完成"""
    booking = make_booking(customer_a, service, status=Booking.Status.COMPLETED)

    response = client_for(customer_a).post(cancel_url(booking))

    assert response.status_code == 400
    booking.refresh_from_db()
    assert booking.status == Booking.Status.COMPLETED


@pytest.mark.django_db
def test_cancelled_booking_cannot_be_cancelled_again(customer_a, service):
    """已取消的預約再取消一次 → 400，狀態仍是已取消"""
    booking = make_booking(customer_a, service, status=Booking.Status.CANCELLED)

    response = client_for(customer_a).post(cancel_url(booking))

    assert response.status_code == 400
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED


@pytest.mark.django_db
def test_admin_can_cancel_customer_booking(admin, customer_b, service):
    """管理員取消顧客 B 的預約 → 成功，狀態變已取消"""
    booking_b = make_booking(customer_b, service)

    response = client_for(admin).post(cancel_url(booking_b))

    assert response.status_code == 200
    booking_b.refresh_from_db()
    assert booking_b.status == Booking.Status.CANCELLED


@pytest.mark.django_db
def test_anonymous_cannot_cancel(customer_a, service):
    """未登入取消 → 401，狀態不變"""
    booking = make_booking(customer_a, service)

    response = client_for(None).post(cancel_url(booking))

    assert response.status_code == 401
    booking.refresh_from_db()
    assert booking.status == Booking.Status.PENDING

@pytest.mark.django_db
def test_booking_list_has_no_n_plus_one(customer_a, service, django_assert_num_queries):
    """list API 的查詢次數固定，不會因為預約變多而增加（鎖住 select_related）"""
    # Arrange：幫 customer_a 建 3 筆預約
    for _ in range(3):
        make_booking(customer_a, service)

    client = client_for(customer_a)

    # Act：在計數器裡面打 list API
    with django_assert_num_queries(2):
        response = client.get("/api/bookings/")

    # Assert
    assert response.status_code == 200
    assert response.data["count"] == 3
