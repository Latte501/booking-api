"""測試用的假資料模具（factory_boy）。只產生假資料。

- Sequence：每做一筆編號 +1，名字不重複
- SubFactory：ForeignKey 需要另一張表的物件，就叫另一個模具順便做一個
- LazyFunction：每做一筆才當場計算（時間不會在載入檔案時就固定）
"""

from datetime import timedelta
from decimal import Decimal

import factory
from django.contrib.auth import get_user_model
from django.utils import timezone

from bookings.models import Booking, ServiceItem

User = get_user_model()


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"user{n}")
    password = factory.django.Password("fake-pass")


class ServiceItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ServiceItem

    name = factory.Sequence(lambda n: f"測試服務 {n}")
    price = Decimal("2300")
    duration_minutes = 120


class BookingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Booking

    customer = factory.SubFactory(UserFactory)
    service = factory.SubFactory(ServiceItemFactory)
    scheduled_at = factory.LazyFunction(lambda: timezone.now() + timedelta(days=3))
