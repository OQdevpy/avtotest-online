"""Profilni tahrirlash: avatar rasmini yuklash/o'chirish va ism-familiyani o'zgartirish."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

pytestmark = pytest.mark.django_db
URL = "/api/v1/auth/me/avatar/"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def image_file(w=1200, h=800, fmt="PNG", name="a.png"):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (200, 30, 30)).save(buf, fmt)
    return SimpleUploadedFile(name, buf.getvalue(), content_type=f"image/{fmt.lower()}")


def test_upload_resizes_to_square_jpeg(api, auth, student):
    auth(api, student)
    r = api.post(URL, {"avatar": image_file()}, format="multipart")
    assert r.status_code == 200, r.content
    assert r.json()["avatar_url"].startswith("http")
    student.refresh_from_db()
    with Image.open(student.avatar.path) as im:
        assert im.format == "JPEG" and im.size == (512, 512)


def test_me_returns_avatar_url(api, auth, student):
    auth(api, student)
    assert api.get("/api/v1/auth/me/").json()["avatar_url"] is None
    api.post(URL, {"avatar": image_file()}, format="multipart")
    assert "/media/avatars/" in api.get("/api/v1/auth/me/").json()["avatar_url"]


def test_replacing_deletes_old_file(api, auth, student):
    auth(api, student)
    api.post(URL, {"avatar": image_file()}, format="multipart")
    student.refresh_from_db()
    old = student.avatar.path
    api.post(URL, {"avatar": image_file(300, 300)}, format="multipart")
    student.refresh_from_db()
    import os
    assert not os.path.exists(old) and os.path.exists(student.avatar.path)


def test_delete_avatar(api, auth, student):
    auth(api, student)
    api.post(URL, {"avatar": image_file()}, format="multipart")
    r = api.delete(URL)
    assert r.status_code == 200 and r.json()["avatar_url"] is None
    student.refresh_from_db()
    assert not student.avatar


def test_rejects_non_image(api, auth, student):
    auth(api, student)
    bad = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
    r = api.post(URL, {"avatar": bad}, format="multipart")
    assert r.status_code == 400


def test_requires_auth(api):
    assert api.post(URL, {"avatar": image_file()}, format="multipart").status_code == 401


def test_change_full_name(api, auth, student):
    auth(api, student)
    r = api.patch("/api/v1/auth/me/", {"full_name": "  Ali Valiyev  "}, format="json")
    assert r.status_code == 200 and r.json()["full_name"] == "Ali Valiyev"


def test_full_name_cannot_be_blank(api, auth, student):
    auth(api, student)
    r = api.patch("/api/v1/auth/me/", {"full_name": "   "}, format="json")
    assert r.status_code == 400
