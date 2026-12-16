"""Kontent korrekturasi (2026-12-17 dump bo'yicha, shef tasdiqlagan).

3858 ta matn tuzatishi: apostrof va tutuq belgilari, qo'shtirnoqlar, krill/lotin
aralash harflar, imlo va 90 ta qo'lda tekshirilgan mazmun tuzatishi. Faqat
bazadagi qiymat dumpdagidek qolgan maydonlar yoziladi. Yozishdan oldin eski
qiymatlar `media/backups/` ga saqlanadi (qaytarish uchun).
"""

import json
import sys
from pathlib import Path

from django.conf import settings
from django.db import migrations
from django.utils import timezone

FIXES = "korrektura_2026_12_17.json.gz"


def forward(apps, schema_editor):
    from apps.content.fixes import apply_fixes, load

    def get_model(name):
        return apps.get_model("content", name)

    changes = load(FIXES)
    plan = apply_fixes(get_model, changes, write=False)
    if plan["backup"]:
        folder = Path(settings.MEDIA_ROOT) / "backups"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = timezone.now().strftime("%Y%m%d-%H%M%S")
        (folder / f"korrektura-2026-12-17-oldin-{stamp}.json").write_text(
            json.dumps(plan["backup"], ensure_ascii=False, indent=1), encoding="utf-8")
    result = apply_fixes(get_model, changes, write=True)
    print(f"\n  Kontent korrekturasi: {result['stats']}", file=sys.stderr)


class Migration(migrations.Migration):
    dependencies = [
        ("content", "0014_question_explanation_html"),
    ]

    operations = [
        migrations.RunPython(forward, migrations.RunPython.noop),
    ]
