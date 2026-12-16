"""Admin panelga login (telefon) + parol bilan kirish: `auth/panel-login/`."""

import pytest
from django.core.management import CommandError, call_command

pytestmark = pytest.mark.django_db
URL = "/api/v1/auth/panel-login/"
PANEL_PASSWORD = "Shef-parol-2026"


@pytest.fixture(autouse=True)
def _redis(fake_redis):
    return fake_redis


@pytest.fixture
def shef(admin_user):
    admin_user.set_password(PANEL_PASSWORD)
    admin_user.save()
    return admin_user


def login(api, login, password, ip="10.0.0.1"):
    return api.post(URL, {"login": login, "password": password}, format="json",
                    HTTP_X_REAL_IP=ip)


def test_admin_logs_in_with_phone_and_password(api, shef):
    r = login(api, "90 111 00 04", PANEL_PASSWORD)
    assert r.status_code == 200, r.data
    assert r.data["user"]["role"] == "admin"
    me = api.get("/api/v1/auth/me/", HTTP_AUTHORIZATION=f"Bearer {r.data['tokens']['access']}")
    assert me.status_code == 200 and me.data["phone"] == shef.phone


def test_operator_logs_in(api, django_user_model):
    django_user_model.objects.create_user("+998901110009", PANEL_PASSWORD, role="operator")
    assert login(api, "+998901110009", PANEL_PASSWORD).status_code == 200


def test_student_with_right_password_rejected_same_as_wrong(api, student):
    r = login(api, student.phone, "pass1234")
    assert r.status_code == 400 and r.data["code"] == "invalid_credentials"


def test_wrong_password_and_unknown_phone_look_the_same(api, shef):
    a = login(api, shef.phone, "notogri-parol")
    b = login(api, "+998909999999", PANEL_PASSWORD)
    assert a.status_code == b.status_code == 400 and a.data == b.data


def test_inactive_admin_rejected(api, shef):
    shef.is_active = False
    shef.save()
    assert login(api, shef.phone, PANEL_PASSWORD).status_code == 400


def test_admin_without_password_cannot_log_in(api, admin_user):
    admin_user.set_unusable_password()
    admin_user.save()
    assert login(api, admin_user.phone, "").status_code == 400
    assert login(api, admin_user.phone, "pass1234").status_code == 400


def test_locked_after_five_wrong_attempts_per_phone(api, shef):
    for i in range(5):
        assert login(api, shef.phone, f"xato-{i}", ip=f"10.0.1.{i}").status_code == 400
    # To'g'ri parol ham, boshqa IP dan ham — 15 daqiqa yopiq
    r = login(api, shef.phone, PANEL_PASSWORD, ip="10.0.2.1")
    assert r.status_code == 429 and r.data["code"] == "too_many_attempts"


def test_locked_after_twenty_wrong_attempts_per_ip(api, shef, django_user_model):
    for i in range(20):
        login(api, f"+99890222{i:04d}", "xato", ip="10.0.3.3")
    assert login(api, shef.phone, PANEL_PASSWORD, ip="10.0.3.3").status_code == 429
    assert login(api, shef.phone, PANEL_PASSWORD, ip="10.0.3.4").status_code == 200


def test_success_resets_phone_counter(api, shef, fake_redis):
    for i in range(4):
        login(api, shef.phone, "xato")
    assert login(api, shef.phone, PANEL_PASSWORD).status_code == 200
    assert fake_redis.get(f"panel:fail:phone:{shef.phone}") is None


def test_command_sets_password(admin_user, monkeypatch, api):
    monkeypatch.setattr("apps.accounts.management.commands.panel_password.getpass",
                        lambda prompt="": PANEL_PASSWORD)
    call_command("panel_password", "901110004")
    assert login(api, admin_user.phone, PANEL_PASSWORD).status_code == 200
    call_command("panel_password", admin_user.phone, "--off")
    assert login(api, admin_user.phone, PANEL_PASSWORD).status_code == 400


def test_command_refuses_student_and_short_password(student, admin_user, monkeypatch):
    monkeypatch.setattr("apps.accounts.management.commands.panel_password.getpass",
                        lambda prompt="": "qisqa123")
    with pytest.raises(CommandError, match="shef yoki operator"):
        call_command("panel_password", student.phone)
    with pytest.raises(CommandError, match="kamida 10"):
        call_command("panel_password", admin_user.phone)


PW_URL = "/api/v1/auth/panel-password/"


def bearer(api, user):
    from apps.accounts.serializers import issue_tokens
    access = issue_tokens(user, platform="web", label="t")["access"]
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return api


def test_admin_sets_first_password_from_panel(api, admin_user):
    admin_user.set_unusable_password()
    admin_user.save()
    client = bearer(api, admin_user)
    assert client.get(PW_URL).data["has_password"] is False
    r = client.post(PW_URL, {"password": PANEL_PASSWORD}, format="json")
    assert r.status_code == 200 and r.data["has_password"] is True
    api.credentials()
    admin_user.devices.all().delete()  # panel sessiyasi qurilma limitini egallamasin
    assert login(api, admin_user.phone, PANEL_PASSWORD).status_code == 200


def test_changing_password_requires_current(api, shef):
    client = bearer(api, shef)
    r = client.post(PW_URL, {"password": "Yangi-parol-2027"}, format="json")
    assert r.status_code == 400 and r.data["code"] == "wrong_current"
    r = client.post(PW_URL, {"password": "Yangi-parol-2027", "current": PANEL_PASSWORD}, format="json")
    assert r.status_code == 200


def test_short_password_rejected(api, admin_user):
    admin_user.set_unusable_password()
    admin_user.save()
    r = bearer(api, admin_user).post(PW_URL, {"password": "qisqa"}, format="json")
    assert r.status_code == 400 and r.data["code"] == "too_short"


def test_student_cannot_use_panel_password(api, student):
    assert bearer(api, student).post(PW_URL, {"password": PANEL_PASSWORD}, format="json").status_code == 403


def test_anonymous_cannot_set_password(api):
    assert api.post(PW_URL, {"password": PANEL_PASSWORD}, format="json").status_code == 401
