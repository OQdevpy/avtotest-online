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


def test_import_sign_images_prefers_uz_then_mapping(monkeypatch, tmp_path, settings):
    from apps.rules.management.commands import import_sign_images as cmd

    settings.MEDIA_ROOT = str(tmp_path)
    RoadSign.objects.filter(code="3.2").update(image="signs/old.png")
    asked = []

    def fake_fetch(url, log, retries=4):
        asked.append(url)
        if "UZ_road_sign_3.1.svg" in url:
            return b"UZ31"
        if "RU_road_sign_3.3.svg" in url:
            return b"RU33"
        return None

    monkeypatch.setattr(cmd, "fetch", fake_fetch)
    monkeypatch.setattr(cmd.time, "sleep", lambda s: None)
    call_command("import_sign_images", verbosity=0)
    s31, s33 = RoadSign.objects.get(code="3.1"), RoadSign.objects.get(code="3.3")
    assert s31.image.read() == b"UZ31" and "UZ road sign 3.1.svg" in s31.image_credit
    assert s33.image.read() == b"RU33" and "MDH namunasi" in s33.image_credit
    assert RoadSign.objects.get(code="3.2").image.name == "signs/old.png"
    assert not any(u.endswith(("/330px-UZ_road_sign_3.2.svg.png", "/330px-3.2_Uzbekistan_road_sign.svg.png"))
                   for u in asked)  # rasmi bor — so'ralmaydi


def test_thumb_url_is_standard_commons_path():
    from apps.rules.management.commands.import_sign_images import thumb_url

    import hashlib

    h = hashlib.md5(b"RU_road_sign_1.1.svg").hexdigest()
    assert thumb_url("RU road sign 1.1.svg") == (
        f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/RU_road_sign_1.1.svg/330px-RU_road_sign_1.1.svg.png")


def test_bundled_images_attached_only_to_signs_without_image(monkeypatch, tmp_path, settings):
    import json as _json

    from apps.rules.management.commands import import_rules as cmd

    settings.MEDIA_ROOT = str(tmp_path / "media")
    data = tmp_path / "data" / "sign_images"
    data.mkdir(parents=True)
    (data / "3.1.png").write_bytes(b"\x89PNG3.1")
    (data / "3.2.png").write_bytes(b"\x89PNG3.2")
    (data / "credits.json").write_text(_json.dumps({"3.1": "Wikimedia Commons · RU road sign 3.1.svg"}))
    RoadSign.objects.filter(code="3.2").update(image="signs/admin.png")
    monkeypatch.setattr(cmd, "DATA", tmp_path / "data")
    assert cmd.Command().attach_images() == 1
    s31 = RoadSign.objects.get(code="3.1")
    assert s31.image.name.startswith("signs/3.1") and "RU road sign 3.1" in s31.image_credit
    assert RoadSign.objects.get(code="3.2").image.name == "signs/admin.png"


def test_import_keeps_admin_edits_unless_reset():
    s = RoadSign.objects.get(code="3.1")
    s.name_uz = "Admin tahriri"
    s.save()
    ch = RuleChapter.objects.get(num=11)
    item = ch.items.first()
    item.text_uz = "<p>Tahrir</p>"
    item.save()
    call_command("import_rules", verbosity=0)
    assert RoadSign.objects.get(code="3.1").name_uz == "Admin tahriri"
    assert ch.items.first().text_uz == "<p>Tahrir</p>"
    call_command("import_rules", "--reset", verbosity=0)
    assert RoadSign.objects.get(code="3.1").name_uz == "Kirish taqiqlangan"


def test_guides_loaded_only_into_empty_fields(monkeypatch, tmp_path):
    import json as _json

    from apps.rules.management.commands import import_rules as cmd

    (tmp_path / "yhq_guides.json").write_text(_json.dumps({"chapters": {
        "11": {"guide_uz": '<p>Tez</p><img data-sign="3.24"><script>x</script>', "guide_ru": "<p>Быстро</p>", "guide_cry": "<p>Тез</p>"},
        "12": {"guide_uz": "<p>Quvib o'tish</p>", "guide_ru": "", "guide_cry": ""},
    }}))
    RuleChapter.objects.update(guide_uz="", guide_ru="", guide_cry="")
    RuleChapter.objects.filter(num=12).update(guide_uz="<p>Admin yozgan</p>")
    monkeypatch.setattr(cmd, "DATA", tmp_path)
    c = cmd.Command()
    c.reset = False
    assert c.load_guides() == 1
    ch11 = RuleChapter.objects.get(num=11)
    assert ch11.guide_uz == '<p>Tez</p><img data-sign="3.24">' and ch11.guide_ru == "<p>Быстро</p>"
    assert RuleChapter.objects.get(num=12).guide_uz == "<p>Admin yozgan</p>"


def test_bundled_guides_cover_all_chapters():
    # Migratsiya kontent menejer tushuntirishlarini barcha boblarga yozadi.
    assert not RuleChapter.objects.filter(guide_uz="").exists()
    assert not RuleChapter.objects.filter(guide_ru="").exists()
    assert "<script" not in RuleChapter.objects.get(num=11).guide_uz
