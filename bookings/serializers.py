from django.utils import timezone
from rest_framework import serializers

from .models import Booking, ServiceItem


class ServiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceItem
        fields = [
            "id",
            "name",
            "description",
            "price",
            "duration_minutes",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class BookingSerializer(serializers.ModelSerializer):
    # 讀取時多回傳服務名稱，前端不用再打一次 API 查
    service_name = serializers.CharField(source="service.name", read_only=True)
    # 預約人由「目前登入的使用者」決定，不讓前端自己填（避免冒用別人）
    customer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "customer",
            "service",
            "service_name",
            "scheduled_at",
            "status",
            "note",
            "created_at",
        ]
        # 狀態只能由後台或之後的流程變更，建立時一律是 pending
        read_only_fields = ["id", "customer", "status", "created_at"]

    # validate_<欄位名稱>：針對單一欄位的驗證
    def validate_scheduled_at(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("預約時間必須在未來。")
        return value

    def validate_service(self, value):
        if not value.is_active:
            raise serializers.ValidationError("此服務已下架，無法預約。")
        return value
