"""Operatorlar uchun qo'ng'iroq ro'yxati: yarim qolgan to'lovlar, PRO tugayotganlar,
yangi to'lamaganlar, PRO tugaganlar — to'liq raqam bilan (faqat operator va shef)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User, guest_phone
from apps.payments.models import ProOrder, ProPlan

pytestmark = pytest.mark.django_db
URL = "/api/v1/manage/call-list/"


@pytest.fixture
def operator(django_user_model):
    return django_user_model.objects.create_user("+998900000002", "pass1234", role=User.Role.OPERATOR)


@pytest.fixture
def plan():
    return ProPlan.objects.create(title_uz="15 kun", days=15, price=39000)


def user(django_user_model, phone, name="", days_ago=1, **extra):
    u = django_user_model.objects.create_user(phone, "pass1234", full_name=name, **extra)
    User.objects.filter(pk=u.pk).update(date_joined=timezone.now() - timedelta(days=days_ago))
    return u


def order(u, plan, status="paid", days_ago=1):
    at = timezone.now() - timedelta(days=days_ago)
    o = ProOrder.objects.create(user=u, plan=plan, title=plan.title_uz, days=plan.days,
                                amount=plan.price, provider="payme", status=status)
    ProOrder.objects.filter(pk=o.pk).update(created_at=at, paid_at=at if status == "paid" else None)


def phones(resp):
    return [r["phone"] for r in resp.json()["results"]]


def test_permissions(api, auth, student, operator):
    assert api.get(URL).status_code == 401
    auth(api, student)
    assert api.get(URL).status_code == 403
    auth(api, operator)
    assert api.get(URL).status_code == 200
    # operator daromad statistikasini ko'rmaydi
    assert api.get("/api/v1/manage/dashboard/").status_code == 403


def test_abandoned_excludes_recovered(api, auth, operator, django_user_model, plan):
    lost = user(django_user_model, "+998901000001", "Lost")
    saved = user(django_user_model, "+998901000002", "Saved")
    order(lost, plan, "pending", days_ago=2)
    order(saved, plan, "pending", days_ago=3)
    order(saved, plan, "paid", days_ago=2)  # keyin to'lagan
    auth(api, operator)
    r = api.get(URL, {"segment": "abandoned"})
    assert phones(r) == ["+998901000001"]  # to'liq raqam
    assert r.json()["results"][0]["last_order"]["status"] == "pending"


def test_expiring_and_expired(api, auth, operator, django_user_model, plan):
    now = timezone.now()
    soon = user(django_user_model, "+998901000003", is_pro=True)
    User.objects.filter(pk=soon.pk).update(pro_until=now + timedelta(days=3))
    later = user(django_user_model, "+998901000004", is_pro=True)
    User.objects.filter(pk=later.pk).update(pro_until=now + timedelta(days=30))
    gone = user(django_user_model, "+998901000005")
    order(gone, plan, "paid", days_ago=40)
    User.objects.filter(pk=gone.pk).update(pro_until=now - timedelta(days=5))
    auth(api, operator)
    assert phones(api.get(URL, {"segment": "expiring"})) == ["+998901000003"]
    assert phones(api.get(URL, {"segment": "expired"})) == ["+998901000005"]


def test_new_unpaid_excludes_payers_guests_and_old(api, auth, operator, django_user_model, plan):
    user(django_user_model, "+998901000006", days_ago=2)
    payer = user(django_user_model, "+998901000007", days_ago=2)
    order(payer, plan)
    user(django_user_model, "+998901000008", days_ago=40)  # eski
    User.objects.create(phone=guest_phone(), role=User.Role.GUEST)
    auth(api, operator)
    r = api.get(URL, {"segment": "new_unpaid"})
    assert phones(r) == ["+998901000006"]
    assert r.json()["counts"]["new_unpaid"] == 1


def test_search_across_registered(api, auth, operator, django_user_model):
    user(django_user_model, "+998901000009", "Aziz Karimov")
    user(django_user_model, "+998901000010", "Boshqa")
    auth(api, operator)
    assert phones(api.get(URL, {"segment": "all", "q": "aziz"})) == ["+998901000009"]
    assert phones(api.get(URL, {"segment": "all", "q": "1000010"})) == ["+998901000010"]


def test_staff_not_listed(api, auth, operator, django_user_model):
    django_user_model.objects.create_user("+998901000011", "x", role=User.Role.TEACHER)
    auth(api, operator)
    assert "+998901000011" not in phones(api.get(URL, {"segment": "all"}))
    assert "+998900000002" not in phones(api.get(URL, {"segment": "all"}))
