from rest_framework.permissions import SAFE_METHODS, BasePermission

from .access import is_parent_role, is_staff_role


class IsStaffUser(BasePermission):
    def has_permission(self, request, view):
        return is_staff_role(request.user)


class IsParentUser(BasePermission):
    def has_permission(self, request, view):
        return is_parent_role(request.user)


class IsStaffOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return is_staff_role(request.user)
