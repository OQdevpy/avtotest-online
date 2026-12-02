"""Yo'l belgilari rasmlarini Wikimedia Commons'dan yuklaydi (faqat rasmi yo'q belgilarga).

    python manage.py import_sign_images --dry-run     # nima qo'yilishini ko'rish
    python manage.py import_sign_images               # yuklash

Har bir belgi uchun tartib:
 1. O'zbekiston fayli — "UZ road sign <kod>.svg" yoki "<kod> Uzbekistan road sign.svg";
 2. bo'lmasa `data/sign_image_map.json` — MDH (GOST) namunasi, ruscha nomi bo'yicha
    solishtirilgan; muallif satrida "MDH namunasi — tekshiring" deb yoziladi.
Commons API ishlatilmaydi: Wikimedia tavsiya qilgan 330px PNG thumbnail to'g'ridan-to'g'ri
olinadi (cheklovga kam tushadi). Admin yuklagan rasmlar ustidan yozilmaydi.
"""

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from apps.rules.models import RoadSign

UA = "Prava777RoadSigns/1.2 (https://prava777.uz; road sign catalogue for a driving theory app)"
MAP = Path(__file__).resolve().parents[2] / "data" / "sign_image_map.json"


def thumb_url(fname: str, width: int = 330) -> str:
    name = fname.replace(" ", "_")
    h = hashlib.md5(name.encode()).hexdigest()
    q = urllib.parse.quote(name)
    suffix = ".png" if name.lower().endswith(".svg") else ""
    return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{width}px-{q}{suffix}"


def page_url(fname: str) -> str:
    return "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(fname.replace(" ", "_"))


def fetch(url, log, retries=4):
    """Rasm baytlari; 404 bo'lsa None. 429/5xx da kutib qayta urinadi."""
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            wait = int(e.headers.get("Retry-After") or 0) or 20 * (i + 1)
            log(f"  Wikimedia {e.code} — {wait} s kutilmoqda")
        except (urllib.error.URLError, TimeoutError) as e:
            wait = 20 * (i + 1)
            log(f"  tarmoq xatosi ({e}) — {wait} s kutilmoqda")
        time.sleep(min(wait, 120))
    return None


class Command(BaseCommand):
    help = "Belgi rasmlarini Wikimedia Commons'dan yuklaydi (O'zbekiston fayli, bo'lmasa MDH namunasi)"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--overwrite", action="store_true", help="Rasmi borlarini ham almashtirish")
        parser.add_argument("--no-uz", action="store_true", help="O'zbekiston fayllarini sinamaslik (tezroq)")
        parser.add_argument("--pause", type=float, default=1.0, help="So'rovlar orasidagi pauza (s)")

    def handle(self, *args, dry_run, overwrite, no_uz, pause, **opts):
        log = lambda m: (self.stdout.write(m), self.stdout.flush())  # noqa: E731
        mapping = json.loads(MAP.read_text(encoding="utf-8"))["signs"] if MAP.exists() else {}
        signs = list(RoadSign.objects.order_by("order"))
        if not overwrite:
            signs = [s for s in signs if not s.image]
        log(f"Rasmsiz belgilar: {len(signs)}; moslik jadvalida: {len(mapping)} ta")
        uz = mdh = 0
        for s in signs:
            got = None
            if not no_uz:
                for fname in (f"UZ road sign {s.code}.svg", f"{s.code} Uzbekistan road sign.svg"):
                    data = None if dry_run else fetch(thumb_url(fname), log)
                    if dry_run:
                        # dry-run: faqat mavjudligini tekshiramiz (kichik thumbnail)
                        data = fetch(thumb_url(fname, 60), log)
                    time.sleep(pause)
                    if data:
                        got = (fname, data, f"Wikimedia Commons · {fname} · {page_url(fname)}")
                        uz += 1
                        break
            if got is None and s.code in mapping:
                fname = mapping[s.code]["file"]
                data = fetch(thumb_url(fname, 60 if dry_run else 330), log)
                time.sleep(pause)
                if data:
                    got = (fname, data, f"Wikimedia Commons · {fname} · MDH namunasi — tekshiring")
                    mdh += 1
            if got is None:
                continue
            fname, data, credit = got
            log(f"{s.code:8} <- {fname}")
            if not dry_run:
                s.image.save(f"{s.code}.png", ContentFile(data), save=False)
                s.image_credit = credit[:255]
                s.save(update_fields=["image", "image_credit"])
        verb = "topildi" if dry_run else "yuklandi"
        self.stdout.write(self.style.SUCCESS(
            f"{uz + mdh} ta {verb} (O'zbekiston fayli: {uz}, MDH namunasi: {mdh}); "
            f"{len(signs) - uz - mdh} ta rasmsiz — admin'dan yuklang"))
