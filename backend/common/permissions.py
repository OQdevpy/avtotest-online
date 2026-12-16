"""Rolga asoslangan ruxsat sinflari.

`User.role` biznes huquqini belgilaydi; Django'ning `is_staff` esa faqat admin
paneliga kirishni. Ikkisi bir-biridan mustaqil.
"""

from rest_framework.permissions import BasePermission


class IsStudent(BasePermission):
    message = "Bu amal faqat o'quvchilar uchun."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.role == user.Role.STUDENT)


class IsRegistered(BasePermission):
    message = "Bu amal uchun ro'yxatdan o'ting."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and not user.is_guest)


class IsTeacherOrAdmin(BasePermission):
    message = "Bu amal faqat o'qituvchi va shef uchun."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_teacher)


class IsAdminRole(BasePermission):
    message = "Bu amal faqat shef uchun."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_content_admin)


class CanManageDesktop(BasePermission):
    """Desktop versiyalar (exe yuklash): shef yoki superuser + «can_manage_desktop» belgisi."""

    message = "Desktop versiyalar bo'limiga ruxsatingiz yo'q."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_content_admin
                    and getattr(user, "can_manage_desktop", False))


class IsOperatorOrAdmin(BasePermission):
    """Qo'ng'iroq ro'yxati: operator yoki shef."""

    message = "Bu bo'lim faqat operator va shef uchun."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated
                    and (user.role == user.Role.OPERATOR or user.is_content_admin))
