from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    """共用欄位：每張表都記錄建立與更新時間，查問題時很有用。

    abstract=True 代表這個類別不會建立資料表，只是讓別的 Model 繼承欄位。
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ServiceItem(TimeStampedModel):
    """可預約的服務項目，例如「到府清潔 2 小時」。"""

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    # 金額一定用 Decimal：浮點數有誤差（0.1 + 0.2 != 0.3）
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_minutes = models.PositiveIntegerField()
    # 下架而不是刪除：已經有人預約過的服務，資料要保留
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Booking(TimeStampedModel):
    """預約單：某位使用者在某個時間預約某項服務。"""

    class Status(models.TextChoices):
        PENDING = "pending", "待確認"
        CONFIRMED = "confirmed", "已確認"
        CANCELLED = "cancelled", "已取消"
        COMPLETED = "completed", "已完成"

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,  # 使用者被刪除，他的預約一起刪除
        related_name="bookings",
    )
    service = models.ForeignKey(
        ServiceItem,
        on_delete=models.PROTECT,  # 服務有人預約過就不能刪，避免資料遺失
        related_name="bookings",
    )
    scheduled_at = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["-scheduled_at"]
        indexes = [
            models.Index(
                fields=["customer", "scheduled_at"],
                name="booking_customer_sched_idx",
            ),
        ]

    def __str__(self):
        return f"{self.customer} - {self.service} @ {self.scheduled_at:%Y-%m-%d %H:%M}"
