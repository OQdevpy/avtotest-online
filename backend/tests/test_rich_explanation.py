"""Formatlangan izoh (CKEditor): tozalash, oddiy matn, matn ichidagi rasm, API."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.content.rich import sanitize, to_text

pytestmark = pytest.mark.django_db


def test_sanitize_removes_scripts_and_events_keeps_formatting():
    raw = ('<p onclick="x()">Salom <strong>qalin</strong> <span style="color:#f00;position:fixed">qizil</span></p>'
           '<script>alert(1)</script><iframe src="x"></iframe><p>&nbsp;</p>'
           '<img src="javascript:alert(1)"><a href="javascript:x">yomon</a>')
    clean = sanitize(raw)
    assert "<script" not in clean and "iframe" not in clean and "onclick" not in clean
    assert "<strong>qalin</strong>" in clean and "color:#f00" in clean and "position" not in clean
    assert "javascript" not in clean and "<p>&nbsp;</p>" not in clean


def test_own_media_url_stored_relative():
    clean = sanitize('<p>a</p><img src="https://admin.prava777.uz/media/images/q1_rich_ab.webp" alt="x">')
    assert 'src="/media/images/q1_rich_ab.webp"' in clean


def test_to_text_for_old_clients():
    html = "<h3>Qoida</h3><p>Birinchi<br>qator</p><ul><li>bir</li><li>ikki</li></ul><img src='/media/x.webp'>"
    assert to_text(html) == "Qoida\nBirinchi\nqator\n\n• bir\n• ikki"


def png():
    buf = io.BytesIO()
    Image.new("RGB", (3000, 1500), "blue").save(buf, "PNG")
    return buf.getvalue()


def test_rich_image_upload_resized_and_html_saved(api, admin_user, auth, question, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    auth(api, admin_user)
    r = api.post(f"/api/v1/manage/questions/{question.id}/rich-image/",
                 {"file": SimpleUploadedFile("a.png", png(), "image/png")})
    assert r.status_code == 200
    path = r.json()["path"]
    assert path.startswith("/media/images/") and r.json()["url"].endswith(path)
    with Image.open(tmp_path / path.removeprefix("/media/")) as img:
        assert max(img.size) == 1280

    html = f'<p>Izoh <strong>muhim</strong></p><figure class="image"><img src="{r.json()["url"]}"></figure><script>x</script>'
    r = api.patch(f"/api/v1/manage/questions/{question.id}/", {"explanation_html_uz": html}, format="json")
    assert r.status_code == 200
    question.refresh_from_db()
    assert "<script" not in question.explanation_html_uz
    assert f'src="{path}"' in question.explanation_html_uz
    assert question.explanation_uz == "Izoh muhim"


def test_public_api_returns_absolute_html_and_plain_text(api, student, auth, question):
    question.explanation_uz = "Oddiy"
    question.explanation_html_uz = '<p><b>Oddiy</b></p><img src="/media/images/a.webp">'
    question.explanation_ru = "Простой"
    question.save()
    auth(api, student)
    uz = api.get(f"/api/v1/lessons/{question.lesson_id}/?lang=uz").json()["questions"][0]
    assert uz["explanation"] == "Oddiy"
    assert uz["explanation_html"].startswith("<p><b>Oddiy</b></p>")
    assert 'src="http://testserver/media/images/a.webp"' in uz["explanation_html"]
    ru = api.get(f"/api/v1/lessons/{question.lesson_id}/?lang=ru").json()["questions"][0]
    assert ru["explanation"] == "Простой" and ru["explanation_html"] == ""  # ruscha HTML yo'q — matn


def test_rich_image_admin_only(api, student, auth, question):
    auth(api, student)
    r = api.post(f"/api/v1/manage/questions/{question.id}/rich-image/",
                 {"file": SimpleUploadedFile("a.png", png(), "image/png")})
    assert r.status_code == 403
