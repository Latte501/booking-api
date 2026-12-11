from rest_framework import permissions, viewsets

from .models import Booking, ServiceItem
from .serializers import BookingSerializer, ServiceItemSerializer


class ServiceItemViewSet(viewsets.ModelViewSet):
    """服務項目：所有人都能看，登入後可以新增或修改。

    （Day 2 會改成只有管理員能新增或修改。）
    """

    queryset = ServiceItem.objects.filter(is_active=True)
    serializer_class = ServiceItemSerializer


class BookingViewSet(viewsets.ModelViewSet):
    """預約單：必須登入，而且只能看到、操作自己的預約。"""

    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # 重點：從 queryset 層就過濾成「自己的」，
        # 別人的預約連 retrieve 都會回 404，不會洩漏資料是否存在
        # select_related：一次 JOIN 撈出 service 和 customer，避免 N+1 查詢
        return (
            Booking.objects.filter(customer=self.request.user)
            .select_related("service", "customer")
        )

    def perform_create(self, serializer):
        # 預約人一律是目前登入的使用者
        serializer.save(customer=self.request.user)
