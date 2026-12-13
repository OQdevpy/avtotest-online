"""Admin panel dashboard: PRO buyurtmalar va foydalanuvchilar statistikasi (faqat shef).

GET manage/dashboard/?days=30 — davr (1..365 kun) va undan oldingi teng davr bilan
solishtirish. Barcha sanalar loyiha vaqt zonasida (Asia/Tashkent).
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from django.db.models import Count, Exists, OuterRef, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.notifications.models import PushDevice
from common.permissions import IsAdminRole

from .models import ProOrder

PAID = ProOrder.Status.PAID
PENDING = ProOrder.Status.PENDING


def _mask(phone: str) -> str:
    """+998901234567 -> +99890***4567 (admin ekranida to'liq raqam ko'rinmasin)."""
    if not phone or len(phone) < 9:
        return phone or ""
    return phone[:6] + "***" + phone[-4:]


def _days_range(start: date, days: int) -> list[date]:
    return [start + timedelta(days=i) for i in range(days)]


def _paid_summary(qs) -> tuple[int, int]:
    agg = qs.aggregate(n=Count("id"), s=Sum("amount"))
    return agg["n"] or 0, agg["s"] or 0


@extend_schema(tags=["manage"])
class DashboardView(APIView):
    permission_classes = (IsAdminRole,)

    def get(self, request):
        try:
            days = max(1, min(365, int(request.query_params.get("days", 30))))
        except ValueError:
            days = 30
        tz = timezone.get_current_timezone()
        now = timezone.now()
        today = timezone.localdate(now)
        first_day = today - timedelta(days=days - 1)
        start = timezone.make_aware(datetime.combine(first_day, time.min), tz)
        prev_start = start - timedelta(days=days)

        paid = ProOrder.objects.filter(status=PAID)
        cur = paid.filter(paid_at__gte=start)
        prev = paid.filter(paid_at__gte=prev_start, paid_at__lt=start)
        sales, revenue = _paid_summary(cur)
        sales_prev, revenue_prev = _paid_summary(prev)

        users = User.objects.exclude(role__in=(User.Role.ADMIN, User.Role.TEACHER))
        new_users = users.filter(date_joined__gte=start).count()
        new_users_prev = users.filter(date_joined__gte=prev_start, date_joined__lt=start).count()
        converted = users.filter(guest_converted_at__gte=start).count()
        converted_prev = users.filter(guest_converted_at__gte=prev_start, guest_converted_at__lt=start).count()

        # Yarim qolgan to'lovlar: davrda ochilgan, lekin keyin to'lanmagan buyurtmalar —
        # har foydalanuvchidan bittasi (oxirgisi) hisoblanadi.
        paid_later = ProOrder.objects.filter(user=OuterRef("user"), status=PAID,
                                             created_at__gte=OuterRef("created_at"))
        abandoned = (ProOrder.objects.filter(status=PENDING, created_at__gte=start, user__isnull=False)
                     .annotate(recovered=Exists(paid_later)).filter(recovered=False)
                     .order_by("user_id", "-created_at"))
        last_by_user: dict[int, int] = {}
        for uid, amount in abandoned.values_list("user_id", "amount"):
            last_by_user.setdefault(uid, amount)

        # Kunlik daromad (provayder bo'yicha) va kunlik foydalanuvchilar
        series = {d: {"date": d.isoformat(), "payme": 0, "click": 0, "sales": 0}
                  for d in _days_range(first_day, days)}
        for row in (cur.annotate(d=TruncDate("paid_at", tzinfo=tz))
                    .values("d", "provider").annotate(s=Sum("amount"), n=Count("id"))):
            if row["d"] in series:
                series[row["d"]][row["provider"]] = row["s"] or 0
                series[row["d"]]["sales"] += row["n"]
        udaily = {d: {"date": d.isoformat(), "guests": 0, "direct": 0, "converted": 0}
                  for d in _days_range(first_day, days)}
        for row in (users.filter(date_joined__gte=start)
                    .annotate(d=TruncDate("date_joined", tzinfo=tz))
                    .values("d").annotate(
                        g=Count("id", filter=Q(role=User.Role.GUEST) | Q(guest_converted_at__isnull=False)),
                        n=Count("id", filter=Q(role=User.Role.STUDENT, guest_converted_at__isnull=True)))):
            if row["d"] in udaily:
                udaily[row["d"]]["guests"] = row["g"]
                udaily[row["d"]]["direct"] = row["n"]
        for row in (users.filter(guest_converted_at__gte=start)
                    .annotate(d=TruncDate("guest_converted_at", tzinfo=tz)).values("d").annotate(n=Count("id"))):
            if row["d"] in udaily:
                udaily[row["d"]]["converted"] = row["n"]

        # Haftaning kuni × soat (to'lovlar) — push yuborish uchun eng yaxshi vaqt
        heat = [[0] * 24 for _ in range(7)]
        for at in cur.values_list("paid_at", flat=True):
            local = timezone.localtime(at, tz)
            heat[local.weekday()][local.hour] += 1

        plans = [{"title": r["title"], "days": r["days"], "sales": r["n"], "revenue": r["s"] or 0}
                 for r in cur.values("title", "days").annotate(n=Count("id"), s=Sum("amount")).order_by("-n", "days")]
        providers = [{"provider": r["provider"], "sales": r["n"], "revenue": r["s"] or 0}
                     for r in cur.values("provider").annotate(n=Count("id"), s=Sum("amount")).order_by("provider")]

        # Voronka (davrda): yangi kelganlar → ro'yxatdan o'tgan → to'lagan → qayta to'lagan
        payers = cur.values("user_id").annotate(n=Count("id"))
        paid_users = payers.count()
        repeat_users = (paid.values("user_id").annotate(n=Count("id")).filter(n__gte=2)
                        .filter(user_id__in=cur.values("user_id")).count())

        active_pro = users.exclude(role=User.Role.GUEST).filter(pro_until__gt=now)
        recent = [{
            "id": o.pk, "title": o.title, "amount": o.amount, "provider": o.provider, "status": o.status,
            "created_at": o.created_at, "paid_at": o.paid_at,
            "name": (o.user.full_name if o.user else "") or "",
            "phone": _mask(o.user.phone if o.user else ""),
        } for o in ProOrder.objects.select_related("user").order_by("-created_at")[:12]]

        return Response({
            "period": {"days": days, "start": first_day, "end": today},
            "kpi": {
                "revenue": revenue, "revenue_prev": revenue_prev,
                "sales": sales, "sales_prev": sales_prev,
                "avg_check": round(revenue / sales) if sales else 0,
                "new_users": new_users, "new_users_prev": new_users_prev,
                "converted": converted, "converted_prev": converted_prev,
                "active_pro": active_pro.count(),
                "expiring_7d": active_pro.filter(pro_until__lte=now + timedelta(days=7)).count(),
                "abandoned_users": len(last_by_user), "abandoned_sum": sum(last_by_user.values()),
            },
            "revenue_daily": list(series.values()),
            "users_daily": list(udaily.values()),
            "plans": plans,
            "providers": providers,
            "funnel": {"new_users": new_users, "registered": converted + udaily_direct(udaily),
                       "paid_users": paid_users, "repeat_users": repeat_users},
            "heatmap": heat,
            "platforms": {r["platform"]: r["n"] for r in PushDevice.objects.filter(is_active=True)
                          .values("platform").annotate(n=Count("user_id", distinct=True))},
            "languages": {r["language"]: r["n"] for r in users.values("language").annotate(n=Count("id"))},
            "totals": {
                "users": users.count(),
                "students": users.filter(role=User.Role.STUDENT).count(),
                "guests": users.filter(role=User.Role.GUEST).count(),
                "revenue": paid.aggregate(s=Sum("amount"))["s"] or 0,
                "sales": paid.count(),
            },
            "recent": recent,
        })


def udaily_direct(udaily: dict) -> int:
    return sum(v["direct"] for v in udaily.values())
