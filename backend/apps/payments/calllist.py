"""Operatorlar uchun qo'ng'iroq ro'yxati (admin panel → Dashboard → Foydalanuvchilar).

GET manage/call-list/?segment=abandoned|expiring|new_unpaid|expired|all&q=&page=
Faqat ro'yxatdan o'tganlar (mehmon, o'qituvchi, shef, operator emas), to'liq raqam bilan.
"""

from __future__ import annotations

from datetime import timedelta

from django.db.models import Count, Exists, OuterRef, Q, Subquery, Sum
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.notifications.models import PushDevice
from common.permissions import IsOperatorOrAdmin

from .models import ProOrder

PAGE = 50
ABANDONED_DAYS = 30   # shu kun ichidagi yarim qolgan to'lovlar
EXPIRING_DAYS = 7     # PRO shu kun ichida tugaydi
NEW_DAYS = 14         # "yangi" — so'nggi shu kunda ro'yxatdan o'tgan
SEGMENTS = ("abandoned", "expiring", "new_unpaid", "expired", "all")


def _segments(now):
    base = User.objects.filter(role=User.Role.STUDENT, is_active=True)
    paid = ProOrder.objects.filter(user=OuterRef("pk"), status=ProOrder.Status.PAID)
    pending_recent = ProOrder.objects.filter(user=OuterRef("pk"), status=ProOrder.Status.PENDING,
                                             created_at__gte=now - timedelta(days=ABANDONED_DAYS))
    last_pending_at = (ProOrder.objects.filter(user=OuterRef("pk"), status=ProOrder.Status.PENDING)
                       .order_by("-created_at").values("created_at")[:1])
    paid_after_pending = ProOrder.objects.filter(user=OuterRef("pk"), status=ProOrder.Status.PAID,
                                                 created_at__gte=OuterRef("last_pending_at"))
    abandoned = (base.annotate(has_pending=Exists(pending_recent), last_pending_at=Subquery(last_pending_at))
                 .filter(has_pending=True)
                 .annotate(recovered=Exists(paid_after_pending)).filter(recovered=False)
                 .order_by("-last_pending_at"))
    return {
        "abandoned": abandoned,
        "expiring": base.filter(pro_until__gt=now, pro_until__lte=now + timedelta(days=EXPIRING_DAYS))
                        .order_by("pro_until"),
        "new_unpaid": base.filter(date_joined__gte=now - timedelta(days=NEW_DAYS))
                          .annotate(has_paid=Exists(paid)).filter(has_paid=False).order_by("-date_joined"),
        "expired": base.annotate(has_paid=Exists(paid)).filter(has_paid=True, pro_until__lte=now)
                       .order_by("-pro_until"),
        "all": base.order_by("-date_joined"),
    }


@extend_schema(tags=["manage"])
class CallListView(APIView):
    permission_classes = (IsOperatorOrAdmin,)

    def get(self, request):
        now = timezone.now()
        segment = request.query_params.get("segment") or "abandoned"
        if segment not in SEGMENTS:
            segment = "abandoned"
        q = (request.query_params.get("q") or "").strip()
        try:
            page = max(1, int(request.query_params.get("page", 1)))
        except ValueError:
            page = 1

        segs = _segments(now)
        qs = segs[segment]
        if q:
            digits = "".join(ch for ch in q if ch.isdigit())
            cond = Q(full_name__icontains=q)
            if digits:
                cond |= Q(phone__contains=digits)
            qs = qs.filter(cond)
        total = qs.count()
        users = list(qs[(page - 1) * PAGE: page * PAGE])

        ids = [u.pk for u in users]
        stats = {r["user_id"]: r for r in ProOrder.objects.filter(user_id__in=ids, status=ProOrder.Status.PAID)
                 .values("user_id").annotate(n=Count("id"), s=Sum("amount"))}
        last = {}
        for o in ProOrder.objects.filter(user_id__in=ids).order_by("user_id", "-created_at"):
            last.setdefault(o.user_id, o)
        platforms = dict(PushDevice.objects.filter(user_id__in=ids, is_active=True)
                         .order_by("user_id", "-updated_at").values_list("user_id", "platform"))

        def row(u):
            o = last.get(u.pk)
            st = stats.get(u.pk, {})
            return {
                "id": u.pk, "full_name": u.full_name, "phone": u.phone, "language": u.language,
                "date_joined": u.date_joined, "pro_until": u.pro_until, "pro_active": u.pro_active,
                "paid_orders": st.get("n", 0), "paid_sum": st.get("s") or 0,
                "platform": platforms.get(u.pk, ""),
                "last_order": {"title": o.title, "amount": o.amount, "status": o.status,
                               "provider": o.provider, "created_at": o.created_at} if o else None,
            }

        return Response({
            "segment": segment,
            "counts": {name: segs[name].count() for name in SEGMENTS if name != "all"},
            "count": total, "page": page, "pages": max(1, -(-total // PAGE)),
            "results": [row(u) for u in users],
        })
