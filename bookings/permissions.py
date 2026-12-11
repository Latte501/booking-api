from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAdminOrReadOnly(BasePermission):
    """所有人都能讀；只有管理員（is_staff）能新增、修改、刪除。

    SAFE_METHODS = ("GET", "HEAD", "OPTIONS")：不會改變資料的方法。
    """

    message = "只有管理員可以新增或修改服務項目。"

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class IsOwnerOrStaff(BasePermission):
    """物件層級：只有預約本人或管理員能操作這一筆資料。

    注意：has_object_permission 只會在 get_object() 時被呼叫
    （retrieve / update / partial_update / destroy），
    list 不會呼叫！所以 ViewSet 的 get_queryset 一定也要過濾。
    這裡是第二道防線（縱深防禦）。
    """

    message = "你只能操作自己的預約。"

    def has_object_permission(self, request, view, obj):
        return request.user.is_staff or obj.customer_id == request.user.id
