"""Bo'lim va darslar admin'dagi tartibda (order, id) keladi — tahrirlangan qator oxirga tushmaydi."""

import pytest

from apps.content.models import Lesson, Section

pytestmark = pytest.mark.django_db


def test_lessons_follow_order_not_update_time(api, student, auth, section):
    a = Lesson.objects.create(section=section, name_uz="B dars", order=2)
    b = Lesson.objects.create(section=section, name_uz="A dars", order=1)
    c = Lesson.objects.create(section=section, name_uz="C dars", order=3)
    b.name_uz = "A dars (tahrir)"
    b.save()  # Postgres'da yangilangan qator jadval oxiriga ko'chadi
    auth(api, student)
    expected = [b.id, a.id, c.id]
    detail = api.get(f"/api/v1/sections/{section.id}/").json()
    assert [l["id"] for l in detail["lessons"]] == expected
    listed = api.get(f"/api/v1/lessons/?section={section.id}").json()
    assert [l["id"] for l in listed] == expected
    topics = [t["id"] for t in api.get("/api/v1/topics/").json() if t["id"] in expected]
    assert topics == expected


def test_sections_follow_order(api, student, auth):
    s2 = Section.objects.create(name_uz="Ikkinchi", order=2)
    s1 = Section.objects.create(name_uz="Birinchi", order=1)
    auth(api, student)
    ids = [s["id"] for s in api.get("/api/v1/sections/").json() if s["id"] in (s1.id, s2.id)]
    assert ids == [s1.id, s2.id]
