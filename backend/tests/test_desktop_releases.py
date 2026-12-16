"""Admin panel: desktop .exe ni bo'laklab yuklash va latest.yml."""

import base64
import hashlib
import io

import pytest
from rest_framework.test import APIClient
from django.core.files.uploadedfile import SimpleUploadedFile

pytestmark = pytest.mark.django_db
BASE = "/api/v1/manage/desktop/"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


@pytest.fixture
def admin_user(admin_user):
    """Desktop bo'limi faqat «can_manage_desktop» belgilangan shefga ochiq."""
    admin_user.can_manage_desktop = True
    admin_user.save(update_fields=["can_manage_desktop"])
    return admin_user


def fake_exe(size=3 * 1024 * 1024 + 7):
    return b"MZ" + bytes((i * 7) % 251 for i in range(size - 2))


def upload(client, app, name, data, chunk=1024 * 1024):
    r = client.post(BASE + "uploads/", {"app": app, "file_name": name, "size": len(data)}, format="json")
    if r.status_code != 201:
        return r
    uid = r.data["upload_id"]
    for off in range(0, len(data), chunk):
        part = SimpleUploadedFile("chunk", data[off:off + chunk])
        c = client.post(f"{BASE}uploads/{uid}/chunk/", {"offset": off, "chunk": part}, format="multipart")
        assert c.status_code == 200, c.data
    return client.post(f"{BASE}uploads/{uid}/finish/")


def test_upload_publishes_latest_yml(api, auth, admin_user, media):
    client = auth(api, admin_user)
    data = fake_exe()
    r = upload(client, "student", "Avto Quiz Setup 2.1.7.exe", data)
    assert r.status_code == 200, r.data
    folder = media / "desktop" / "student"
    assert (folder / "Avto Quiz Setup 2.1.7.exe").read_bytes() == data
    yml = (folder / "latest.yml").read_text()
    sha = base64.b64encode(hashlib.sha512(data).digest()).decode()
    assert "version: 2.1.7" in yml and f"sha512: {sha}" in yml and f"size: {len(data)}" in yml
    assert "path: Avto Quiz Setup 2.1.7.exe" in yml
    status = client.get(BASE).data
    assert status[0]["published"] == "2.1.7" and status[1]["published"] == ""


def test_older_or_same_version_rejected(api, auth, admin_user):
    client = auth(api, admin_user)
    assert upload(client, "teacher", "Avto Teacher Setup 2.2.5.exe", fake_exe()).status_code == 200
    r = upload(client, "teacher", "Avto Teacher Setup 2.2.5.exe", fake_exe())
    assert r.status_code == 400 and "2.2.5" in r.data["detail"]
    assert upload(client, "teacher", "Avto Teacher Setup 2.2.4.exe", fake_exe()).status_code == 400


def test_wrong_app_or_name_rejected(api, auth, admin_user):
    client = auth(api, admin_user)
    assert upload(client, "student", "Avto Teacher Setup 2.2.5.exe", fake_exe()).status_code == 400
    assert upload(client, "student", "../evil Setup 1.0.0.exe", fake_exe()).status_code == 400
    assert upload(client, "student", "Avto Quiz Setup.exe", fake_exe()).status_code == 400


def test_not_an_exe_rejected(api, auth, admin_user):
    client = auth(api, admin_user)
    r = upload(client, "student", "Avto Quiz Setup 3.0.0.exe", b"PK" + b"x" * (2 * 1024 * 1024))
    assert r.status_code == 400 and "exe" in r.data["detail"]


def test_chunk_out_of_order_rejected(api, auth, admin_user):
    client = auth(api, admin_user)
    r = client.post(BASE + "uploads/", {"app": "student", "file_name": "Avto Quiz Setup 3.0.0.exe",
                                        "size": 2 * 1024 * 1024}, format="json")
    uid = r.data["upload_id"]
    part = SimpleUploadedFile("chunk", b"MZ" + b"0" * 1000)
    c = client.post(f"{BASE}uploads/{uid}/chunk/", {"offset": 5, "chunk": part}, format="multipart")
    assert c.status_code == 400


def test_only_admin(auth, student, api):
    assert auth(APIClient(), student).get(BASE).status_code == 403
    assert api.get(BASE).status_code == 401


def test_keeps_current_and_previous(api, auth, admin_user, media):
    client = auth(api, admin_user)
    for v in ("2.1.7", "2.1.8", "2.1.9"):
        assert upload(client, "student", f"Avto Quiz Setup {v}.exe", fake_exe()).status_code == 200
    names = sorted(p.name for p in (media / "desktop" / "student").glob("*.exe"))
    assert names == ["Avto Quiz Setup 2.1.8.exe", "Avto Quiz Setup 2.1.9.exe"]


def test_blockmap_saved_next_to_installer(api, auth, admin_user, media):
    import gzip
    client = auth(api, admin_user)
    assert upload(client, "student", "Avto Quiz Setup 2.1.7.exe", fake_exe()).status_code == 200
    bm = SimpleUploadedFile("x.blockmap", gzip.compress(b'{"version":"2"}'))
    r = client.post(BASE + "blockmap/", {"app": "student", "version": "2.1.7", "file": bm}, format="multipart")
    assert r.status_code == 200, r.data
    assert (media / "desktop" / "student" / "Avto Quiz Setup 2.1.7.exe.blockmap").exists()
    assert client.get(BASE).data[0]["blockmap"] is True
    bad = SimpleUploadedFile("x.blockmap", b"not gzip")
    assert client.post(BASE + "blockmap/", {"app": "student", "version": "2.1.7", "file": bad},
                       format="multipart").status_code == 400
    bm2 = SimpleUploadedFile("x.blockmap", gzip.compress(b"{}"))
    assert client.post(BASE + "blockmap/", {"app": "student", "version": "9.9.9", "file": bm2},
                       format="multipart").status_code == 400


def test_shef_without_checkbox_has_no_access(api, auth, django_user_model):
    shef = django_user_model.objects.create_user(phone="+998901112233", role="admin")
    client = auth(api, shef)
    assert client.get(BASE).status_code == 403
    assert upload(client, "student", "Avto Quiz Setup 2.1.7.exe", fake_exe()).status_code == 403
    assert client.get("/api/v1/auth/me/").data["can_manage_desktop"] is False


def test_checkbox_alone_is_not_enough_for_student(api, auth, student):
    student.can_manage_desktop = True
    student.save(update_fields=["can_manage_desktop"])
    assert auth(api, student).get(BASE).status_code == 403


def test_me_exposes_flag_and_user_cannot_set_it(api, auth, admin_user):
    client = auth(api, admin_user)
    assert client.get("/api/v1/auth/me/").data["can_manage_desktop"] is True
    admin_user.can_manage_desktop = False
    admin_user.save(update_fields=["can_manage_desktop"])
    client.patch("/api/v1/auth/me/", {"can_manage_desktop": True}, format="json")
    admin_user.refresh_from_db()
    assert admin_user.can_manage_desktop is False
