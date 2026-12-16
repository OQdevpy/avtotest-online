"""Kontent matnlarini xavfsiz tuzatish (korrektura).

Har bir yozuv: `{model, pk, field, old, new, old_after_auto?}`. Maydon faqat
bazadagi joriy qiymat `old` (yoki `old_after_auto`) ga teng bo'lsa yoziladi —
dump olingandan keyin admin'da o'zgartirilgan matn ustidan yozilmaydi. Faqat
`*_uz`, `*_ru`, `*_cry` matn maydonlari. Savol/javobda `updated_at` yangilanadi,
desktop ilovalar kontent versiyasi o'zgarganini shu orqali sezadi.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

from django.utils import timezone

HERE = Path(__file__).resolve().parent
MODEL_NAMES = {"question": "Question", "answer": "Answer", "section": "Section",
               "lesson": "Lesson", "blits": "Blits"}
STAMPED = {"question", "answer"}


def load(name: str) -> list[dict]:
    with gzip.open(HERE / name, "rt", encoding="utf-8") as f:
        return json.load(f)


def apply_fixes(get_model, changes: list[dict], *, write: bool) -> dict:
    """`get_model(name)` — modelni qaytaradi (migratsiyada `apps.get_model`).

    Natija: `{stats, backup}`; `backup` — yozilgan maydonlarning oldingi qiymati.
    """
    final = {(c["model"], c["pk"], c["field"]): c["new"] for c in changes}
    stats = {"yozildi": 0, "allaqachon": 0, "admin'da o'zgargan": 0, "topilmadi": 0}
    backup = []
    now = timezone.now()
    for c in changes:
        if c["field"].rsplit("_", 1)[-1] not in ("uz", "ru", "cry"):
            raise ValueError(f"taqiqlangan maydon: {c['field']}")
        model = get_model(MODEL_NAMES[c["model"]])
        qs = model.objects.filter(pk=c["pk"])
        current = qs.values_list(c["field"], flat=True).first()
        if current is None and not qs.exists():
            stats["topilmadi"] += 1
            continue
        if current in (c["new"], final[(c["model"], c["pk"], c["field"])]):
            stats["allaqachon"] += 1
            continue
        if current not in (c["old"], c.get("old_after_auto", c["old"])):
            stats["admin'da o'zgargan"] += 1
            continue
        if write:
            extra = {"updated_at": now} if c["model"] in STAMPED else {}
            qs.update(**{c["field"]: c["new"]}, **extra)
        backup.append({"model": c["model"], "pk": c["pk"], "field": c["field"],
                       "before": current, "after": c["new"]})
        stats["yozildi"] += 1
    return {"stats": stats, "backup": backup}
