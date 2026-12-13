from rest_framework import permissions, viewsets

from .models import Booking, ServiceItem
from .permissions import IsAdminOrReadOnly, IsOwnerOrStaff
from .serializers import BookingSerializer, ServiceItemSerializer
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter


class ServiceItemViewSet(viewsets.ModelViewSet):
    """服務項目：所有人都能看，只有管理員能新增、修改、刪除。"""

    serializer_class = ServiceItemSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        # 管理員看得到已下架的服務（才能重新上架）；其他人只看上架中的
        if self.request.user.is_staff:
            return ServiceItem.objects.all()
        return ServiceItem.objects.filter(is_active=True)


class BookingViewSet(viewsets.ModelViewSet):
    """預約單：必須登入；一般使用者只能看、操作自己的預約，管理員可以看全部。"""

    serializer_class = BookingSerializer
    # 兩個都要通過（AND）：先確認有登入，再確認是本人或管理員
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrStaff]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status", "customer", "service"]  # 精確篩選
    search_fields = ["service__name", "note"]  # 關鍵字搜尋
    ordering_fields = ["scheduled_at", "created_at"]  # 排序

    def get_queryset(self):
        # 第一道防線：從 queryset 層就過濾。
        # list 不會呼叫 has_object_permission，只靠這裡擋住別人的資料；
        # 別人的預約在 retrieve 時會變成 404，不洩漏 id 是否存在（防 BOLA）
        # select_related：一次 JOIN 撈出 service 和 customer，避免 N+1 查詢
        qs = Booking.objects.select_related("service", "customer")
        if self.request.user.is_staff:
            return qs
        return qs.filter(customer=self.request.user)

    def perform_create(self, serializer):
        # 預約人一律是目前登入的使用者
        serializer.save(customer=self.request.user)
