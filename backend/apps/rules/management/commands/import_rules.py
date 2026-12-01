"""Qoidalar bo'limini `apps/rules/data/*.json` dan yuklaydi (qayta ishga tushirish xavfsiz).

    python manage.py import_rules

Matnlar yangilanadi; admin yuklagan belgi rasmlari va qo'lda o'chirilgan
(`is_active=False`) holat saqlanib qoladi.
"""

import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.rules.models import CheatSheet, RoadSign, RuleChapter, RuleItem, SignGroup

DATA = Path(__file__).resolve().parents[2] / "data"
LANGS = ("uz", "ru", "cry")


def langs(src, base):
    return {f"{base}_{lang}": src.get(f"{base}_{lang}") or "" for lang in LANGS}


class Command(BaseCommand):
    help = "Yo'l belgilari, YHQ matni va shpargalkalarni yuklaydi"

    @transaction.atomic
    def handle(self, *args, **opts):
        signs = json.loads((DATA / "signs.json").read_text(encoding="utf-8"))
        groups = {}
        for g in signs["groups"]:
            groups[g["num"]], _ = SignGroup.objects.update_or_create(
                num=g["num"], defaults={"order": g["order"], **langs(g, "name"), **langs(g, "intro")})
        for s in signs["signs"]:
            RoadSign.objects.update_or_create(code=s["code"], defaults={
                "group": groups[s["group"]], "order": s["order"],
                **langs(s, "name"), **langs(s, "description")})

        yhq = json.loads((DATA / "yhq.json").read_text(encoding="utf-8"))
        n_items = 0
        for c in yhq["chapters"]:
            ch, _ = RuleChapter.objects.update_or_create(
                num=c["num"], defaults={"order": c["order"], **langs(c, "title")})
            ch.items.all().delete()
            RuleItem.objects.bulk_create([
                RuleItem(chapter=ch, num=it["num"], order=it["order"], **langs(it, "text"))
                for it in c["items"]
            ])
            n_items += len(c["items"])

        sheets = json.loads((DATA / "cheatsheets.json").read_text(encoding="utf-8"))
        for sh in sheets["sheets"]:
            CheatSheet.objects.update_or_create(slug=sh["slug"], defaults={
                "icon": sh.get("icon", ""), "order": sh["order"], "bands": sh.get("bands", ""),
                "sections": sh["sections"],
                **{f"title_{lang}": sh["title"][lang] for lang in LANGS},
                **{f"subtitle_{lang}": sh["subtitle"][lang] for lang in LANGS},
            })

        self.stdout.write(self.style.SUCCESS(
            f"Belgilar: {len(signs['signs'])} ({len(groups)} guruh), "
            f"YHQ: {len(yhq['chapters'])} bob / {n_items} band, "
            f"shpargalka: {len(sheets['sheets'])}"))
