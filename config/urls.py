from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    # API 都放在 /api/ 底下
    path("api/", include("bookings.urls")),
    # 讓 browsable API 右上角可以登入（Session 登入）
    path("api-auth/", include("rest_framework.urls")),
    # OpenAPI：機器看的 schema 與人看的 Swagger UI
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
