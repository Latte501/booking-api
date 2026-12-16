from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Booking, ServiceItem
from .permissions import IsAdminOrReadOnly, IsOwnerOrStaff
from .serializers import BookingSerializer, ServiceItemSerializer
from .services import BookingNotCancellable, cancel_booking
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

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """取消預約（服務生）：找資料、呼叫 service、把結果轉成 HTTP 回應。

        前端不送任何狀態值，只表達「我要取消」，狀態由後端決定。
        get_object() 走 get_queryset（別人的預約 → 404，防 BOLA）
        再走 IsOwnerOrStaff（第二道防線）。
        """
        booking = self.get_object()
        try:
            cancel_booking(booking)
        except BookingNotCancellable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(booking).data)
