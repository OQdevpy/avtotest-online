"""Admin panel dashboard: PRO buyurtmalar va foydalanuvchilar statistikasi."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User, guest_phone
from apps.payments.models import ProOrder, ProPlan

pytestmark = pytest.mark.django_db
URL = "/api/v1/manage/dashboard/"


@pytest.fixture
def admin(django_user_model):
    return django_user_model.objects.create_user("+998900000001", "pass1234", role=User.Role.ADMIN)


@pytest.fixture
def plan15():
    return ProPlan.objects.create(title_uz="15 kun", days=15, price=39000)


def order(user, plan, provider="payme", status="paid", ago_days=1, ago_hours=0):
    at = timezone.now() - timedelta(days=ago_days, hours=ago_hours)
    o = ProOrder.objects.create(user=user, plan=plan, title=plan.title_uz, days=plan.days,
                                amount=plan.price, provider=provider, status=status)
    ProOrder.objects.filter(pk=o.pk).update(created_at=at, paid_at=at if status == "paid" else None)
    return o


def test_requires_admin(api, auth, student):
    assert api.get(URL).status_code == 401
    auth(api, student)
    assert api.get(URL).status_code == 403


def test_kpis_and_previous_period(api, auth, admin, student, plan15):
    order(student, plan15, ago_days=2)
    order(student, plan15, provider="click", ago_days=3)
    order(student, plan15, ago_days=40)  # oldingi 30 kunlik davrda
    order(student, plan15, status="pending", ago_days=1)
    auth(api, admin)
    d = api.get(URL, {"days": 30}).json()
    k = d["kpi"]
    assert (k["revenue"], k["sales"], k["revenue_prev"], k["sales_prev"]) == (78000, 2, 39000, 1)
    assert k["avg_check"] == 39000
    # foydalanuvchi to'lagan (keyin) — pending yarim qolgan hisoblanmaydi
    assert d["providers"] == [{"provider": "click", "sales": 1, "revenue": 39000},
                              {"provider": "payme", "sales": 1, "revenue": 39000}]
    assert d["plans"][0] == {"title": "15 kun", "days": 15, "sales": 2, "revenue": 78000}


def test_abandoned_checkouts(api, auth, admin, django_user_model, plan15):
    lost = django_user_model.objects.create_user("+998901234567", "pass1234")
    order(lost, plan15, status="pending", ago_days=2)
    order(lost, plan15, status="pending", ago_days=1)
    auth(api, admin)
    k = api.get(URL, {"days": 30}).json()["kpi"]
    assert (k["abandoned_users"], k["abandoned_sum"]) == (1, 39000)  # bir kishi — oxirgisi


def test_daily_series_and_heatmap(api, auth, admin, student, plan15):
    order(student, plan15, ago_days=1)
    auth(api, admin)
    d = api.get(URL, {"days": 7}).json()
    assert len(d["revenue_daily"]) == 7
    assert sum(x["payme"] for x in d["revenue_daily"]) == 39000
    assert len(d["heatmap"]) == 7 and all(len(row) == 24 for row in d["heatmap"])
    assert sum(map(sum, d["heatmap"])) == 1
    assert len(d["users_daily"]) == 7


def test_recent_orders_mask_phone(api, auth, admin, student, plan15):
    order(student, plan15)
    auth(api, admin)
    r = api.get(URL).json()["recent"][0]
    assert r["phone"].startswith("+99890") and "*" in r["phone"]
    assert (r["amount"], r["status"], r["provider"]) == (39000, "paid", "payme")


def test_funnel_and_totals(api, auth, admin, django_user_model, plan15):
    g = User.objects.create(phone=guest_phone(), role=User.Role.GUEST)
    conv = django_user_model.objects.create_user("+998901111111", "x")
    User.objects.filter(pk=conv.pk).update(guest_converted_at=timezone.now())
    order(conv, plan15)
    order(conv, plan15, ago_days=2)
    auth(api, admin)
    d = api.get(URL, {"days": 30}).json()
    f = d["funnel"]
    assert f["paid_users"] == 1 and f["repeat_users"] == 1
    # adminlar va o'qituvchilar hisobga kirmaydi
    assert (d["totals"]["guests"], d["totals"]["users"]) == (1, 2)
    assert g.pk
