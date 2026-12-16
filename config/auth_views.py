"""登入端點：在 SimpleJWT 的 TokenObtainPairView 上加嚴格限流。"""

from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView


class LoginView(TokenObtainPairView):
    """登入是唯一收密碼的地方 → 用 scope "login" 的嚴格額度（settings 裡 5/minute），
    防暴力破解、撞庫。超過回 429，並帶 Retry-After header。

    throttle_classes 會「取代」全站預設的 Anon/UserRateThrottle（不是疊加），
    所以這個端點只受 login 額度管。
    """

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"
