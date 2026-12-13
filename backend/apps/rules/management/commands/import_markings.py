"""Yo'l chiziqlarini `data/markings.json` dan yuklaydi va rasmlarini Wikimedia Commons'dan oladi.

    python manage.py import_markings                # matn + rasmsiz chiziqlarga rasm
    python manage.py import_markings --no-images    # faqat matn
    python manage.py import_markings --reset        # matnni lex.uz nusxasiga qaytarish

Matn manbai — lex.uz (VMQ 172, 12.04.2022), `scripts/build_markings.py` bilan yig'ilgan.
Standart holatda faqat YETISHMAYOTGAN yozuvlar qo'shiladi — admin tahrirlari saqlanadi.
Rasmlar: `data/marking_image_map.json` — MDH (RU GOST) diagrammasi, mazmun bo'yicha moslangan;
faqat rasmi yo'q chiziqlarga qo'yiladi (admin yuklaganlari ustidan yozilmaydi).
"""
import json
import time
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.rules.models import MarkingGroup, RoadMarking

from .import_sign_images import fetch, page_url, thumb_url

DATA = Path(__file__).resolve().parents[2] / "data"
LANGS = ("uz", "ru", "cry")


def langs(src, base):
    return {f"{base}_{lang}": src.get(f"{base}_{lang}") or "" for lang in LANGS}


class Command(BaseCommand):
    help = "Yo'l chiziqlarini (lex.uz matni + Commons rasmlari) yuklaydi"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Matnlarni lex.uz nusxasiga qaytarish")
        parser.add_argument("--no-images", action="store_true", help="Rasmlarni yuklamaslik")
        parser.add_argument("--pause", type=float, default=1.0, help="Commons so'rovlari orasidagi pauza (s)")

    def put(self, model, lookup, defaults, reset):
        if reset:
            return model.objects.update_or_create(**lookup, defaults=defaults)[0]
        return model.objects.get_or_create(**lookup, defaults=defaults)[0]

    def handle(self, *args, reset, no_images, pause, **opts):
        data = json.loads((DATA / "markings.json").read_text(encoding="utf-8"))
        with transaction.atomic():
            groups = {}
            for g in data["groups"]:
                groups[g["num"]] = self.put(MarkingGroup, {"num": g["num"]},
                                            {"order": g["order"], **langs(g, "name"), **langs(g, "intro")}, reset)
            for m in data["markings"]:
                self.put(RoadMarking, {"code": m["code"]}, {
                    "group": groups[m["group"]], "order": m["order"],
                    **langs(m, "name"), **langs(m, "description"),
                }, reset)
        self.stdout.write(f"Chiziqlar: {RoadMarking.objects.count()}, guruhlar: {MarkingGroup.objects.count()}")
        if no_images:
            return

        mapping = json.loads((DATA / "marking_image_map.json").read_text(encoding="utf-8"))["map"]
        log = lambda s: (self.stdout.write(s), self.stdout.flush())  # noqa: E731
        got = 0
        for m in RoadMarking.objects.filter(image="").order_by("order"):
            fname = mapping.get(m.code)
            if not fname:
                continue
            img = fetch(thumb_url(fname, 500), log)  # Wikimedia faqat standart o'lchamlarni beradi (480 → 400)
            time.sleep(pause)
            if not img:
                log(f"{m.code:8} — Commons'da topilmadi: {fname}")
                continue
            m.image.save(f"{m.code}.png", ContentFile(img), save=False)
            m.image_credit = f"Wikimedia Commons · {fname} · MDH (GOST) namunasi — {page_url(fname)}"[:255]
            m.save(update_fields=["image", "image_credit"])
            got += 1
            log(f"{m.code:8} <- {fname}")
        left = RoadMarking.objects.filter(image="").count()
        self.stdout.write(self.style.SUCCESS(f"{got} ta rasm yuklandi; {left} ta rasmsiz — admin'dan yuklash mumkin"))
