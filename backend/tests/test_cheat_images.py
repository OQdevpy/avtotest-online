"""Shpargalka qatorlariga izoh rasmlari: belgi/chiziq havolasi yoki yuklangan rasm."""

import io

import pytest
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from PIL import Image

from apps.accounts.models import User
from apps.rules.management.commands import import_cheat_images as cmd
from apps.rules.models import CheatSheet, MarkingGroup, RoadMarking, RoadSign, SignGroup

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


@pytest.fixture
def sheet():
    g, _ = SignGroup.objects.get_or_create(num=5, defaults={"name_uz": "Axborot"})
    s, _ = RoadSign.objects.update_or_create(code="5.16.1", defaults={
        "group": g, "name_uz": "Piyodalar o'tish joyi", "name_ru": "Пешеходный переход"})
    s.image.save("5.16.1.png", ContentFile(b"png"), save=True)
    mg, _ = MarkingGroup.objects.get_or_create(num=1, defaults={"name_uz": "Yotiq"})
    m, _ = RoadMarking.objects.update_or_create(code="1.14.1", defaults={"group": mg, "name_uz": "Zebra", "name_ru": ""})
    m.image.save("1.14.1.png", ContentFile(b"png"), save=True)
    CheatSheet.objects.filter(slug="toxtash").delete()
    return CheatSheet.objects.create(slug="toxtash", title_uz="To'xtash", sections=[
        {"title": {"uz": "To'xtash"}, "rows": [
            {"value": "10", "unit": {"uz": "metr"}, "label": {"uz": "Piyodalar o'tish joyidan oldin"},
             "images": ["sign:5.16.1", "marking:1.14.1", {"src": "cheats/x.jpg", "credit": "Wikimedia Commons"}, "sign:9.99"]},
            {"value": "3", "unit": {"uz": "metr"}, "label": {"uz": "Boshqa"}},
        ]},
    ])


def test_api_resolves_images(api, auth, student, sheet):
    auth(api, student)
    rows = api.get("/api/v1/rules/cheatsheets/?lang=ru").json()[0]["sections"][0]["rows"]
    imgs = rows[0]["images"]
    assert [i["caption"] for i in imgs] == ["5.16.1 — Пешеходный переход", "1.14.1 — Zebra", "Wikimedia Commons"]
    assert all(i["url"].startswith("http") for i in imgs)  # 9.99 yo'q belgi — tashlanadi
    assert rows[1]["images"] == []


def test_upload_endpoint(api, auth, django_user_model):
    admin = django_user_model.objects.create_user("+998900000001", "x", role=User.Role.ADMIN)
    auth(api, admin)
    buf = io.BytesIO(); Image.new("RGB", (2400, 1200), "red").save(buf, "PNG")
    r = api.post("/api/v1/manage/rules/cheatsheets/upload/",
                 {"file": SimpleUploadedFile("a.png", buf.getvalue(), content_type="image/png")}, format="multipart")
    assert r.status_code == 201, r.content
    assert r.json()["src"].startswith("cheats/") and r.json()["url"].startswith("http")
    bad = api.post("/api/v1/manage/rules/cheatsheets/upload/",
                   {"file": SimpleUploadedFile("a.png", b"nope", content_type="image/png")}, format="multipart")
    assert bad.status_code == 400


def test_import_fills_only_empty_rows(monkeypatch, sheet):
    monkeypatch.setattr(cmd, "fetch", lambda url, log, retries=4: b"\xff\xd8 jpg")
    monkeypatch.setattr(cmd.time, "sleep", lambda s: None)
    monkeypatch.setattr(cmd, "load_map", lambda: {
        "toxtash/0/0": ["sign:1.1"],               # admin rasmlari bor — tegilmaydi
        "toxtash/0/1": ["marking:1.1", "commons:Towing rope.jpg"],
    })
    call_command("import_cheat_images")
    rows = CheatSheet.objects.get(slug="toxtash").sections[0]["rows"]
    assert rows[0]["images"][0] == "sign:5.16.1"
    assert rows[1]["images"][0] == "marking:1.1"
    assert rows[1]["images"][1]["src"].startswith("cheats/") and "Towing rope.jpg" in rows[1]["images"][1]["credit"]
