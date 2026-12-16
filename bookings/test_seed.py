"""seed 指令測試：公開環境用 --services-only 時，絕對不能建出帳號（密碼寫在公開 repo 裡）。"""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from bookings.models import Booking, ServiceItem


@pytest.mark.django_db
def test_services_only_creates_no_accounts():
    call_command("seed", "--services-only")

    assert ServiceItem.objects.count() == 5
    assert get_user_model().objects.count() == 0  # 沒有 demo 帳號、沒有 staff_demo
    assert Booking.objects.count() == 0


@pytest.mark.django_db
def test_services_only_is_idempotent():
    """Job 可能被重跑：跑兩次也不能多出重複的服務"""
    call_command("seed", "--services-only")
    call_command("seed", "--services-only")

    assert ServiceItem.objects.count() == 5
