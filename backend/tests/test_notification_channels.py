"""Bildirishnoma yuborish usullari (admin'da multiselect): push, toast, ro'yxat —
va kengaytirilgan joylar (maqola, dars, bilet raqami bilan)."""

import pytest
from django.core.exceptions import ValidationError

from apps.notifications import push
from apps.notifications.models import Notification, PushDevice

pytestmark = pytest.mark.django_db
T = Notification.Target


@pytest.fixture
def sent(monkeypatch):
    calls = []
    monkeypatch.setattr(push, "is_configured", lambda: True)
    monkeypatch.setattr(push, "_send_multicast",
                        lambda tokens, title, body, data: calls.append(data) or [(True, None)] * len(tokens))
    return calls


@pytest.fixture
def device(student):
    return PushDevice.objects.create(user=student, token="t", platform="android")


def test_default_is_push_toast_and_list(sent, device):
    n = Notification.objects.create(title_uz="X", body_uz="B", push_status="pending")
    assert (n.via_push, n.via_toast, n.in_list) == (True, True, True)
    push.deliver(n)
    assert (sent[0]["push"], sent[0]["toast"]) == ("1", "1")
    # data-only (toast) xabar uchun matn data ichida ham bo'lishi kerak
    assert (sent[0]["title"], sent[0]["body"]) == ("X", "B")


def test_toast_only_flags_in_data(sent, device):
    n = Notification.objects.create(title_uz="X", push_status="pending",
                                    via_push=False, via_toast=True, in_list=False)
    push.deliver(n)
    assert (sent[0]["push"], sent[0]["toast"]) == ("0", "1")


def test_toast_only_message_has_no_system_notification(monkeypatch):
    """Faqat toast — FCM'ga `notification` qismisiz (telefon panelida chiqmaydi)."""
    from firebase_admin import messaging

    captured = {}

    def fake_send(message, app=None):
        captured["m"] = message

        class R:
            responses = [type("X", (), {"success": True, "exception": None})()]
        return R()

    monkeypatch.setattr(messaging, "send_each_for_multicast", fake_send)
    monkeypatch.setattr(push, "_firebase", lambda: None)
    push._send(messaging, ["t"], "Sarlavha", "Matn", {"push": "0", "toast": "1"})
    m = captured["m"]
    assert m.notification is None
    assert m.android.notification is None
    push._send(messaging, ["t"], "Sarlavha", "Matn", {"push": "1", "toast": "1"})
    assert captured["m"].notification.title == "Sarlavha"


def test_list_hides_toast_only(api, auth, student):
    Notification.objects.create(title_uz="Ro'yxatda")
    Notification.objects.create(title_uz="Faqat toast", via_push=False, in_list=False)
    auth(api, student)
    data = api.get("/api/v1/notifications/").json()
    rows = data["results"] if isinstance(data, dict) else data
    assert [r["title"] for r in rows] == ["Ro'yxatda"]
    assert api.get("/api/v1/notifications/unread-count/").json()["unread"] == 1


def test_param_targets_require_number():
    for target in (T.POST, T.LESSON, T.TICKET):
        with pytest.raises(ValidationError):
            Notification(title_uz="X", target=target, target_param="").full_clean()
        with pytest.raises(ValidationError):
            Notification(title_uz="X", push_target=target, target_param="abc").full_clean()
        Notification(title_uz="X", push_target=target, target_param="12").full_clean()


def test_param_in_push_data_and_api(sent, device, api, auth, student):
    n = Notification.objects.create(title_uz="X", push_status="pending",
                                    push_target=T.TICKET, target=T.POST, target_param="15")
    push.deliver(n)
    assert (sent[0]["screen"], sent[0]["param"]) == ("ticket", "15")
    auth(api, student)
    data = api.get("/api/v1/notifications/").json()
    row = (data["results"] if isinstance(data, dict) else data)[0]
    assert (row["target"], row["target_param"]) == ("post", "15")


def test_new_targets_exist():
    values = set(T.values)
    for v in ("rules", "signs", "rules_text", "cheats", "posts", "post", "topics",
              "mistakes", "saved", "stats", "profile", "lesson", "ticket"):
        assert v in values


@pytest.fixture
def admin_client(client, django_user_model, settings):
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    client.force_login(django_user_model.objects.create_superuser("+998901119999", "Admin12345"))
    return client


BASE = {"kind": "info", "is_active": "on", "audience": "all", "title_uz": "Salom",
        "push_target": "notifications", "target": "notifications", "url": "", "target_param": "",
        "title_ru": "", "title_cry": "", "body_uz": "", "body_ru": "", "body_cry": ""}


def test_admin_channels_toast_only(admin_client):
    r = admin_client.post("/admin/notifications/notification/add/", {**BASE, "channels": ["toast"]})
    assert r.status_code == 302, r.context["adminform"].form.errors if r.context else r
    n = Notification.objects.get()
    assert (n.via_push, n.via_toast, n.in_list, n.push_status) == (False, True, False, "pending")


def test_admin_channels_list_only_no_push(admin_client):
    r = admin_client.post("/admin/notifications/notification/add/", {**BASE, "channels": ["list"]})
    assert r.status_code == 302
    n = Notification.objects.get()
    assert (n.via_push, n.via_toast, n.in_list, n.push_status) == (False, False, True, "none")


def test_admin_channels_required(admin_client):
    r = admin_client.post("/admin/notifications/notification/add/", {**BASE})
    assert r.status_code == 200 and r.context["adminform"].form.errors["channels"]


def test_user_action_channels(admin_client, student):
    r = admin_client.post("/admin/accounts/user/", {
        "action": "send_notification", "_selected_action": [student.pk], "apply": "1",
        "kind": "pro", "title_uz": "Chegirma", "channels": ["push", "toast"],
        "push_target": "post", "target": "pro", "target_param": "7", "url": ""})
    assert r.status_code == 302
    n = Notification.objects.get()
    assert (n.via_push, n.via_toast, n.in_list, n.push_target, n.target_param) == (True, True, False, "post", "7")
