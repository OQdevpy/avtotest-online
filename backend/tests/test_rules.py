"""Qoidalar: yo'l belgilari, YHQ matni, shpargalkalar (lex.uz dan yuklangan)."""

import pytest
from django.core.management import call_command

from apps.rules.models import RoadSign, RuleChapter

pytestmark = pytest.mark.django_db


def test_import_loaded_by_migration_and_idempotent():
    n = RoadSign.objects.count()
    assert n > 250 and RuleChapter.objects.count() == 29
    sign = RoadSign.objects.get(code="1.1")
    sign.image = "signs/1.1.svg"
    sign.save()
    call_command("import_rules", verbosity=0)
    assert RoadSign.objects.count() == n
    assert RoadSign.objects.get(code="1.1").image.name == "signs/1.1.svg"  # rasm saqlanadi


def test_signs_api_three_languages(api, student, auth):
    auth(api, student)
    uz = api.get("/api/v1/rules/signs/?lang=uz").json()
    ru = api.get("/api/v1/rules/signs/?lang=ru").json()
    kr = api.get("/api/v1/rules/signs/?lang=kr").json()
    assert [g["num"] for g in uz] == [1, 2, 3, 4, 5, 6, 7]
    s_uz, s_ru, s_kr = uz[2]["signs"][0], ru[2]["signs"][0], kr[2]["signs"][0]
    assert s_uz["code"] == "3.1" and s_uz["name"] == "Kirish taqiqlangan"
    assert s_ru["name"] == "Въезд запрещен"
    assert s_kr["name"] == "Кириш тақиқланган"
    assert s_uz["image_url"] is None
    codes = [s["code"] for s in uz[0]["signs"]]
    assert codes.index("1.4.1") < codes.index("1.10") < codes.index("1.11.1")  # raqam bo'yicha tartib


def test_rules_text_and_cheatsheets(api, student, auth):
    auth(api, student)
    chapters = api.get("/api/v1/rules/text/").json()
    speed = next(c for c in chapters if c["num"] == 11)
    assert "70 kilometr" in " ".join(i["text"] for i in speed["items"])
    sheets = api.get("/api/v1/rules/cheatsheets/?lang=ru").json()
    tez = next(s for s in sheets if s["slug"] == "tezlik")
    assert tez["title"] == "Разрешённая скорость"
    assert tez["sections"][0]["rows"][0]["value"] == "70"


def test_rules_require_auth(api):
    assert api.get("/api/v1/rules/signs/").status_code == 401
