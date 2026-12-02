"""Qoidalar bo'limini `apps/rules/data/*.json` dan yuklaydi (qayta ishga tushirish xavfsiz).

    python manage.py import_rules

Standart holatda faqat YETISHMAYOTGAN yozuvlar qo'shiladi — React admin'da
qilingan tahrirlar o'zgarmaydi. `--reset` — matnlarni lex.uz nusxasiga qaytaradi
(belgi rasmlari baribir saqlanadi). `data/sign_images/<kod>.png` dagi
tayyor rasmlar faqat rasmi yo'q belgilarga qo'yiladi (manbasi `credits.json`).
"""

import json
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.content.rich import sanitize
from apps.rules.models import CheatSheet, RoadSign, RuleChapter, RuleItem, SignGroup

DATA = Path(__file__).resolve().parents[2] / "data"
LANGS = ("uz", "ru", "cry")


def langs(src, base):
    return {f"{base}_{lang}": src.get(f"{base}_{lang}") or "" for lang in LANGS}


class Command(BaseCommand):
    help = "Yo'l belgilari, YHQ matni va shpargalkalarni yuklaydi"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Matnlarni lex.uz nusxasiga qaytarish")

    def put(self, model, lookup, defaults):
        if self.reset:
            return model.objects.update_or_create(**lookup, defaults=defaults)[0]
        return model.objects.get_or_create(**lookup, defaults=defaults)[0]

    @transaction.atomic
    def handle(self, *args, reset=False, **opts):
        self.reset = reset
        signs = json.loads((DATA / "signs.json").read_text(encoding="utf-8"))
        groups = {}
        for g in signs["groups"]:
            groups[g["num"]] = self.put(SignGroup, {"num": g["num"]},
                                        {"order": g["order"], **langs(g, "name"), **langs(g, "intro")})
        for s in signs["signs"]:
            self.put(RoadSign, {"code": s["code"]}, {
                "group": groups[s["group"]], "order": s["order"],
                **langs(s, "name"), **langs(s, "description")})

        n_img = self.attach_images()

        yhq = json.loads((DATA / "yhq.json").read_text(encoding="utf-8"))
        n_items = 0
        for c in yhq["chapters"]:
            ch = self.put(RuleChapter, {"num": c["num"]}, {"order": c["order"], **langs(c, "title")})
            if ch.items.exists() and not self.reset:
                continue
            ch.items.all().delete()
            RuleItem.objects.bulk_create([
                RuleItem(chapter=ch, num=it["num"], order=it["order"], **langs(it, "text"))
                for it in c["items"]
            ])
            n_items += len(c["items"])

        n_guides = self.load_guides()

        sheets = json.loads((DATA / "cheatsheets.json").read_text(encoding="utf-8"))
        for sh in sheets["sheets"]:
            self.put(CheatSheet, {"slug": sh["slug"]}, {
                "icon": sh.get("icon", ""), "order": sh["order"], "bands": sh.get("bands", ""),
                "sections": sh["sections"],
                **{f"title_{lang}": sh["title"][lang] for lang in LANGS},
                **{f"subtitle_{lang}": sh["subtitle"][lang] for lang in LANGS},
            })

        self.stdout.write(self.style.SUCCESS(
            f"Belgilar: {len(signs['signs'])} ({len(groups)} guruh), "
            f"YHQ: {len(yhq['chapters'])} bob / {n_items} band, "
            f"shpargalka: {len(sheets['sheets'])}, yangi rasm: {n_img}, tushuntirish: {n_guides}"))

    def load_guides(self) -> int:
        """Bob tushuntirishlari — faqat bo'sh maydonlarga (admin tahriri saqlanadi)."""
        path = DATA / "yhq_guides.json"
        if not path.exists():
            return 0
        n = 0
        for num, g in json.loads(path.read_text(encoding="utf-8"))["chapters"].items():
            ch = RuleChapter.objects.filter(num=int(num)).first()
            if ch is None:
                continue
            changed = [f"guide_{lang}" for lang in LANGS
                       if g.get(f"guide_{lang}") and (self.reset or not getattr(ch, f"guide_{lang}"))]
            for field in changed:
                setattr(ch, field, sanitize(g[field]))
            if changed:
                ch.save(update_fields=changed)
                n += 1
        return n

    def attach_images(self) -> int:
        folder = DATA / "sign_images"
        credits_file = folder / "credits.json"
        if not credits_file.exists():
            return 0
        credits = json.loads(credits_file.read_text(encoding="utf-8"))
        n = 0
        for sign in RoadSign.objects.filter(image=""):
            path = folder / f"{sign.code}.png"
            if not path.exists():
                continue
            with path.open("rb") as fh:
                sign.image.save(f"{sign.code}.png", File(fh), save=False)
            sign.image_credit = credits.get(sign.code, "")[:255]
            sign.save(update_fields=["image", "image_credit"])
            n += 1
        return n
