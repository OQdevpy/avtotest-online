"""Yo'l chiziqlari: lex.uz dan yig'ilgan ma'lumot importi, API va rasmlar (Commons)."""

import pytest
from django.core.files.base import ContentFile
from django.core.management import call_command

from apps.rules.management.commands import import_markings as cmd
from apps.rules.models import MarkingGroup, RoadMarking

pytestmark = pytest.mark.django_db
URL = "/api/v1/rules/markings/"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def test_import_loads_groups_and_markings():
    call_command("import_markings", "--no-images")
    assert MarkingGroup.objects.count() == 2
    assert RoadMarking.objects.count() >= 40
    m = RoadMarking.objects.get(code="1.14.1")
    assert "zebra" in m.name_uz and m.name_ru and m.name_cry
    assert RoadMarking.objects.get(code="2.7").group.num == 2


def test_api_groups_by_language(api, auth, student):
    call_command("import_markings", "--no-images")
    assert api.get(URL).status_code == 401
    auth(api, student)
    data = api.get(URL, {"lang": "ru"}).json()
    assert [g["num"] for g in data] == [1, 2]
    first = data[0]["markings"][0]
    assert first["code"] == "1.1" and first["image_url"] is None
    assert any("зебра" in m["name"] for m in data[0]["markings"])
    uz = api.get(URL, {"lang": "uz"}).json()
    assert uz[0]["name"].startswith("Yotiq")


def test_reimport_keeps_admin_image_and_text_edits():
    call_command("import_markings", "--no-images")
    m = RoadMarking.objects.get(code="1.1")
    m.image.save("x.png", ContentFile(b"png"), save=False)
    m.name_uz = "Admin tahriri"
    m.save()
    call_command("import_markings", "--no-images")
    m.refresh_from_db()
    assert m.image and m.name_uz == "Admin tahriri"


def test_images_from_commons_map(monkeypatch):
    calls = []
    monkeypatch.setattr(cmd, "fetch", lambda url, log, retries=4: calls.append(url) or b"\x89PNG fake")
    monkeypatch.setattr(cmd.time, "sleep", lambda s: None)
    call_command("import_markings")
    m = RoadMarking.objects.get(code="1.29")  # sun'iy notekislik -> RU 1.25
    assert m.image and "1.25" in m.image_credit and "Wikimedia Commons" in m.image_credit
    assert not RoadMarking.objects.get(code="1.30").image  # xaritada yo'q
    assert any("1.25_Russian_road_marking" in u for u in calls)
