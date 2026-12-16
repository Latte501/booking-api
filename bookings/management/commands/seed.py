"""產生假資料：python manage.py seed

只用 Faker 產生的假資料，不放任何真實個資。
"""

import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from faker import Faker

from bookings.models import Booking, ServiceItem

SERVICES = [
    ("到府清潔 2 小時", 1800, 120),
    ("冷氣清洗", 2500, 90),
    ("水電維修檢查", 1200, 60),
    ("寵物到府照顧", 800, 60),
    ("家電安裝", 1500, 90),
]


class Command(BaseCommand):
    help = "建立假的使用者、服務項目與預約單"

    def add_arguments(self, parser):
        parser.add_argument("--users", type=int, default=5)
        parser.add_argument("--bookings", type=int, default=30)
        # 公開的正式環境（Cloud Run）只建服務項目：
        # 下面的假帳號密碼寫在公開 repo 裡，建在對外網站上 = 任何人都能用 staff 身分登入
        parser.add_argument(
            "--services-only",
            action="store_true",
            help="只建立服務項目，不建使用者與預約（公開環境用）",
        )

    @transaction.atomic  # 全部成功才寫入，中途出錯就全部還原
    def handle(self, *args, **options):
        fake = Faker("zh_TW")
        User = get_user_model()

        services = [
            ServiceItem.objects.get_or_create(
                name=name,
                defaults={
                    "description": fake.sentence(),
                    "price": Decimal(price),
                    "duration_minutes": minutes,
                },
            )[0]
            for name, price, minutes in SERVICES
        ]

        if options["services_only"]:
            self.stdout.write(self.style.SUCCESS(f"完成：{len(services)} 個服務（未建立任何帳號）"))
            return

        users = []
        for i in range(options["users"]):
            user, created = User.objects.get_or_create(username=f"demo{i + 1}")
            if created:
                user.set_password("demo-pass-123")  # 僅供本機練習的假帳號
                user.save()
            users.append(user)

        # 假的管理員帳號（is_staff），用來測試管理員權限；不是 superuser，進不了全部後台
        staff, created = User.objects.get_or_create(username="staff_demo", defaults={"is_staff": True})
        if created:
            staff.set_password("demo-pass-123")  # 僅供本機練習的假帳號
            staff.save()

        now = timezone.now()
        Booking.objects.bulk_create(
            Booking(
                customer=random.choice(users),
                service=random.choice(services),
                scheduled_at=now + timedelta(days=random.randint(1, 30), hours=random.randint(0, 10)),
                status=random.choice(Booking.Status.values),
                note=fake.sentence(),
            )
            for _ in range(options["bookings"])
        )

        self.stdout.write(self.style.SUCCESS(
            f"完成：{len(services)} 個服務、{len(users)} 位使用者＋1 位管理員（staff_demo）、{options['bookings']} 筆預約"
        ))
