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


def test_import_sign_images_uses_uz_files_and_keeps_existing(monkeypatch, tmp_path, settings):
    import json as _json

    from apps.rules.management.commands import import_sign_images as cmd

    settings.MEDIA_ROOT = str(tmp_path)
    RoadSign.objects.filter(code="3.2").update(image="signs/old.png")
    downloads = []

    def fake_get(url, data=None, **kw):
        if data and data.get("list") == "categorymembers":
            files = ["File:UZ road sign 3.1.svg", "File:UZ road sign 3.2.svg", "File:Uzbekistan road sign 3.1.png",
                     "File:UZ road sign 9.99.svg", "File:Historic UZ road sign 1.1.svg"]
            return _json.dumps({"query": {"categorymembers": [{"title": t} for t in files]}}).encode()
        if data and data.get("prop") == "imageinfo":
            assert "File:UZ road sign 3.2.svg" not in data["titles"]  # rasmi bor — so'ralmaydi
            return _json.dumps({"query": {"pages": [{"title": "File:UZ road sign 3.1.svg", "imageinfo": [{
                "url": "https://upload.example/3.1.svg",
                "extmetadata": {"Artist": {"value": "<a>Ali</a>"}, "LicenseShortName": {"value": "CC BY-SA 4.0"}}}]}]}}).encode()
        downloads.append(url)
        return b"<svg/>"

    monkeypatch.setattr(cmd, "http_get", fake_get)
    monkeypatch.setattr(cmd.time, "sleep", lambda s: None)
    call_command("import_sign_images", verbosity=0)
    s31 = RoadSign.objects.get(code="3.1")
    assert s31.image.name.startswith("signs/3.1") and s31.image_credit == "Wikimedia Commons · Ali · CC BY-SA 4.0"
    assert RoadSign.objects.get(code="3.2").image.name == "signs/old.png"  # admin rasmi saqlandi
    assert downloads == ["https://upload.example/3.1.svg"]  # SVG PNG'dan afzal


def test_pick_files_matches_codes_exactly():
    from apps.rules.management.commands.import_sign_images import pick_files

    files = {"File:UZ road sign 1.11.1.svg", "File:UZ road sign 1.1.svg", "File:7.1.1 Uzbekistan road sign.svg"}
    got = pick_files(files, {"1.1", "1.11.1", "7.1.1", "1.11"})
    assert got == {"1.1": "File:UZ road sign 1.1.svg", "1.11.1": "File:UZ road sign 1.11.1.svg",
                   "7.1.1": "File:7.1.1 Uzbekistan road sign.svg"}
