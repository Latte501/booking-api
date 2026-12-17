from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenBlacklistView, TokenRefreshView

from config.auth_views import LoginView
from config.health import healthz

urlpatterns = [
    # 健康檢查：給 Cloud Run / 負載平衡器用，會真的檢查 DB 和 Redis
    path("healthz", healthz, name="healthz"),
    # Cloud Run 的 Google 前端保留了某些「以 z 結尾」的路徑（/healthz 會被攔下回 Google 404），
    # 從外部打不到；平台內部探針直接敲 container 不受影響。對外檢查改用 /health
    path("health", healthz, name="health"),
    # JWT：登入拿 token、換發 token、登出（把 refresh token 加入黑名單）
    # 登入用加了嚴格限流（5/minute）的 LoginView，防暴力破解
    path("api/auth/token/", LoginView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/auth/logout/", TokenBlacklistView.as_view(), name="token_logout"),
    # API 都放在 /api/ 底下
    path("api/", include("bookings.urls")),
    # 讓 browsable API 右上角可以登入（Session 登入）
    path("api-auth/", include("rest_framework.urls")),
    # OpenAPI：機器看的 schema 與人看的 Swagger UI
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]

# 前後台分離：只有 admin 服務（ADMIN_ENABLED=True，前面有 IAP）才掛 admin。
# 公開的 booking-api 不掛 → /admin/ 回 404，不是 403：連「這裡有後台」都不透露
if settings.ADMIN_ENABLED:
    urlpatterns.append(path("admin/", admin.site.urls))
