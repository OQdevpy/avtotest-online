"""Bo'lim bo'yicha oraliq test — /sections/<id>/test/."""

import pytest

from apps.content.models import Lesson, Section

pytestmark = pytest.mark.django_db


@pytest.fixture
def two_sections(section, make_question):
    l1 = Lesson.objects.create(section=section, name_uz="1-dars", order=1)
    l2 = Lesson.objects.create(section=section, name_uz="2-dars", order=2)
    other = Section.objects.create(name_uz="Boshqa", order=2)
    lo = Lesson.objects.create(section=other, name_uz="Begona dars", order=1)
    for i in range(15):
        make_question(l1, f"A{i}", order=i)
        make_question(l2, f"B{i}", order=i)
    make_question(lo, "Begona savol")
    make_question(l1, "Yashirin", published=False)
    return section


def test_random_questions_only_from_section(api, student, auth, two_sections):
    auth(api, student)
    body = api.get(f"/api/v1/sections/{two_sections.id}/test/?mode=study").json()
    texts = [q["text"] for q in body["questions"]]
    assert body["count"] == len(texts) == 20
    assert len(set(texts)) == 20
    assert all(t[0] in "AB" for t in texts)  # begona va yashirin savol yo'q
    assert body["minutes"] == 25 and body["pass_score"] == 18
    assert "is_true" in body["questions"][0]["answers"][0]


def test_small_section_uses_all_and_scales_rules(api, student, auth, lesson, make_question):
    for i in range(7):
        make_question(lesson, f"S{i}", order=i)
    auth(api, student)
    body = api.get(f"/api/v1/sections/{lesson.section_id}/test/").json()
    assert body["count"] == 7
    assert body["pass_score"] == 7  # ceil(7 * 0.9)
    assert "is_true" not in body["questions"][0]["answers"][0]  # study'siz kalit yopiq


def test_count_param_and_auth(api, student, auth, two_sections):
    assert api.get(f"/api/v1/sections/{two_sections.id}/test/").status_code == 401
    auth(api, student)
    assert api.get(f"/api/v1/sections/{two_sections.id}/test/?count=10").json()["count"] == 10
    assert api.get("/api/v1/sections/99999/test/").status_code == 404
