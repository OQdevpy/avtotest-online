"""Admin panelga login (telefon) + parol bilan kirish.

Faqat `admin` (shef) va `operator` roli, faol hisob va o'rnatilgan parol bilan.
Parol `python manage.py panel_password <telefon>` bilan qo'yiladi.

Har qanday xato (raqam yo'q, rol mos emas, parol noto'g'ri, parol qo'yilmagan)
bir xil javob oladi — hisob borligi sezilmaydi. Noto'g'ri urinishlar Redis'da
sanaladi: bir raqamga va bir IP ga `WINDOW` soniyada cheklangan son.
"""

from __future__ import annotations

from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from common.net import client_ip

from .models import User, normalize_phone

WINDOW = 15 * 60
MAX_FAILS_PER_PHONE = 5
MAX_FAILS_PER_IP = 20

PANEL_ROLES = (User.Role.ADMIN, User.Role.OPERATOR)
INVALID = {"code": "invalid_credentials", "detail": "Login yoki parol noto'g'ri."}
LOCKED = {"code": "too_many_attempts",
          "detail": "Juda ko'p noto'g'ri urinish. 15 daqiqadan so'ng qayta urinib ko'ring."}


def _keys(phone: str, ip: str) -> tuple[str, str]:
    return f"panel:fail:phone:{phone or '-'}", f"panel:fail:ip:{ip or '-'}"


def _locked(r, phone_key: str, ip_key: str) -> bool:
    phone_fails, ip_fails = r.mget(phone_key, ip_key)
    return (int(phone_fails or 0) >= MAX_FAILS_PER_PHONE
            or int(ip_fails or 0) >= MAX_FAILS_PER_IP)


def _fail(r, *keys: str) -> None:
    for key in keys:
        if r.incr(key) == 1:
            r.expire(key, WINDOW)


def can_use_panel(user: User | None) -> bool:
    return bool(user and user.is_active and (user.role in PANEL_ROLES or user.is_superuser))


@extend_schema(tags=["auth"])
class PanelLoginView(APIView):
    """`{login, password}` -> `{user, tokens}` (faqat shef va operator)."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = ()

    def post(self, request):
        from apps.telegramauth import otpstore
        from apps.telegramauth.claim import is_blocked

        from .devices import DeviceLimitReached
        from .serializers import UserSerializer, issue_tokens
        from .views import DEVICE_LIMIT_MESSAGE

        try:
            phone = normalize_phone(str(request.data.get("login", "")))
        except DjangoValidationError:
            phone = ""
        password = str(request.data.get("password", ""))

        r = otpstore.client()
        phone_key, ip_key = _keys(phone, client_ip(request))
        if _locked(r, phone_key, ip_key):
            return Response(LOCKED, status=status.HTTP_429_TOO_MANY_REQUESTS)

        user = authenticate(request, username=phone, password=password) if phone and password else None
        if not can_use_panel(user) or is_blocked(user):
            _fail(r, phone_key, ip_key)
            return Response(INVALID, status=status.HTTP_400_BAD_REQUEST)

        r.delete(phone_key)
        try:
            tokens = issue_tokens(user, platform="web", label="Admin Panel")
        except DeviceLimitReached:
            return Response({"code": "device_limit", "detail": DEVICE_LIMIT_MESSAGE},
                            status=status.HTTP_403_FORBIDDEN)
        return Response({"user": UserSerializer(user).data, "tokens": tokens})
