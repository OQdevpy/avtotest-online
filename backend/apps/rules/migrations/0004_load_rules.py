"""Qoidalar matnini (lex.uz) yuklaydi — faqat yetishmayotganlarini; admin tahrirlariga tegmaydi."""

from django.core.management import call_command
from django.db import migrations


def load(apps, schema_editor):
    call_command("import_rules", verbosity=0)


class Migration(migrations.Migration):
    dependencies = [("rules", "0003_chapter_guide")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
