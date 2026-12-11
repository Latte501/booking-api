from rest_framework.routers import DefaultRouter

from .views import BookingViewSet, ServiceItemViewSet

# Router 會自動產生 list / detail 的 URL：
#   /services/  /services/{id}/  /bookings/  /bookings/{id}/
router = DefaultRouter()
router.register("services", ServiceItemViewSet, basename="service")
router.register("bookings", BookingViewSet, basename="booking")

urlpatterns = router.urls
