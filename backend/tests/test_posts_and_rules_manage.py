"""Maqolalar (public + manage) va Qoidalarni React admin'dan boshqarish."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from apps.posts.models import Post
from apps.rules.models import RoadSign, RuleChapter, RuleItem

pytestmark = pytest.mark.django_db


def png(w=10, h=10):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), "red").save(buf, "PNG")
    return buf.getvalue()


def test_manage_post_crud_sanitizes_and_makes_excerpt(api, admin_user, auth):
    auth(api, admin_user)
    body = "<p>Birinchi <strong>gap</strong>.</p><script>x</script>" + "<p>" + "so'z " * 80 + "</p>"
    r = api.post("/api/v1/manage/posts/", {"title_uz": "Yangi qoida", "body_html_uz": body,
                                           "is_published": True}, format="json")
    assert r.status_code == 201, r.content
    post = Post.objects.get()
    assert "<script" not in post.body_html_uz
    assert post.excerpt_uz.startswith("Birinchi gap.") and len(post.excerpt_uz) <= 200


def test_public_posts_only_published_and_detail_html(api, student, auth):
    Post.objects.create(title_uz="Qoralama", body_html_uz="<p>x</p>")
    Post.objects.create(title_uz="Kelajak", is_published=True, published_at=timezone.now() + timezone.timedelta(days=1))
    p = Post.objects.create(title_uz="E'lon", is_published=True, body_html_uz='<p>Salom</p><img src="/media/images/a.webp">')
    auth(api, student)
    lst = api.get("/api/v1/posts/").json()["results"]
    assert [x["title"] for x in lst] == ["E'lon"]
    d = api.get(f"/api/v1/posts/{p.id}/").json()
    assert 'src="http://testserver/media/images/a.webp"' in d["body_html"]


def test_post_cover_and_rich_image_upload(api, admin_user, auth, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    auth(api, admin_user)
    post = Post.objects.create(title_uz="A")
    r = api.post(f"/api/v1/manage/posts/{post.id}/cover/", {"file": SimpleUploadedFile("c.png", png(), "image/png")})
    assert r.status_code == 200 and r.json()["cover_url"].endswith(".webp")
    r = api.post("/api/v1/manage/rich-image/", {"file": SimpleUploadedFile("r.png", png(2000, 400), "image/png")})
    assert r.status_code == 200 and r.json()["path"].startswith("/media/images/rich_")


def test_manage_requires_admin(api, student, auth):
    auth(api, student)
    assert api.get("/api/v1/manage/posts/").status_code == 403
    assert api.get("/api/v1/manage/rules/signs/").status_code == 403


def test_manage_rules_edit_rich_and_sign_image_in_text(api, admin_user, student, auth, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    auth(api, admin_user)
    sign = RoadSign.objects.get(code="3.1")
    r = api.post(f"/api/v1/manage/rules/signs/{sign.id}/image/",
                 {"file": SimpleUploadedFile("x.png", png(), "image/png"), "credit": "O'zim"})
    assert r.status_code == 200 and r.json()["image_url"]
    r = api.patch(f"/api/v1/manage/rules/signs/{sign.id}/",
                  {"description_uz": "<p>Kirish <b>mumkin emas</b></p><script>1</script>"}, format="json")
    assert r.status_code == 200
    ch = RuleChapter.objects.get(num=11)
    r = api.patch(f"/api/v1/manage/rules/chapters/{ch.id}/",
                  {"guide_uz": '<p>Tezlikni eslab qoling</p><img data-sign="3.1">'}, format="json")
    assert r.status_code == 200
    items = list(RuleItem.objects.filter(chapter=ch).values_list("id", flat=True))
    assert api.post("/api/v1/manage/rules/items/reorder/", {"ids": items[::-1]}, format="json").status_code == 200

    auth(api, student)
    groups = api.get("/api/v1/rules/signs/").json()
    s31 = next(s for g in groups for s in g["signs"] if s["code"] == "3.1")
    assert s31["description"] == "<p>Kirish <b>mumkin emas</b></p>"
    chapters = api.get("/api/v1/rules/text/").json()
    c11 = next(c for c in chapters if c["num"] == 11)
    assert 'data-sign="3.1"' in c11["guide"] and 'src="http://testserver/' in c11["guide"]
    assert c11["items"][0]["num"] == RuleItem.objects.get(id=items[-1]).num


def test_sign_image_reupload_changes_url_and_removes_old_file(api, admin_user, auth, settings, tmp_path):
    """Rasm almashtirilsa manzil yangi bo'ladi (kesh eski rasmni ko'rsatmasin), eski fayl o'chadi."""
    settings.MEDIA_ROOT = tmp_path
    auth(api, admin_user)
    sign = RoadSign.objects.get(code="3.1")
    url = f"/api/v1/manage/rules/signs/{sign.id}/image/"
    first = api.post(url, {"file": SimpleUploadedFile("a.png", png(), "image/png"), "credit": "Men"}).json()
    sign.refresh_from_db()
    old_path = sign.image.path
    second = api.post(url, {"file": SimpleUploadedFile("a.png", png(20, 20), "image/png")}).json()
    sign.refresh_from_db()
    assert first["image_url"] != second["image_url"]
    assert sign.image.name.startswith("signs/3.1-") and sign.image.name.endswith(".png")
    assert not (tmp_path / old_path).exists() and (tmp_path / sign.image.name).exists()
    assert api.delete(url).json()["image_url"] is None
