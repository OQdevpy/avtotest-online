"""Shpargalka qatorlariga izoh rasmlarini qo'yadi (`data/cheatsheet_images.json`).

    python manage.py import_cheat_images

Faqat rasmi YO'Q qatorlarga qo'yiladi — admin qo'shgan rasmlar o'zgarmaydi.
`sign:` / `marking:` — mavjud belgi/chiziq rasmiga havola (alohida fayl saqlanmaydi);
`commons:<fayl>` — Wikimedia Commons'dan yuklab olinib `cheats/` ga saqlanadi.
"""
import hashlib
import json
import time
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand

from apps.rules.models import CheatSheet

from .import_sign_images import fetch, page_url, thumb_url

DATA = Path(__file__).resolve().parents[2] / "data"


def load_map() -> dict:
    return json.loads((DATA / "cheatsheet_images.json").read_text(encoding="utf-8"))["map"]


class Command(BaseCommand):
    help = "Shpargalka qatorlariga izoh rasmlarini qo'yadi (belgi/chiziq havolalari va Commons)"

    def handle(self, *args, **opts):
        mapping = load_map()
        log = lambda s: (self.stdout.write(s), self.stdout.flush())  # noqa: E731
        commons_cache: dict[str, dict] = {}
        filled = 0

        def commons(fname):
            if fname in commons_cache:
                return commons_cache[fname]
            data = fetch(thumb_url(fname, 960), log)  # Wikimedia faqat standart o'lchamlar
            time.sleep(1)
            if not data:
                log(f"  Commons'da topilmadi: {fname}")
                commons_cache[fname] = None
                return None
            ext = "png" if fname.lower().endswith((".svg", ".png")) else "jpg"
            name = f"cheats/commons-{hashlib.md5(fname.encode()).hexdigest()[:10]}.{ext}"
            if not default_storage.exists(name):
                name = default_storage.save(name, ContentFile(data))
            commons_cache[fname] = {"src": name, "credit": f"Wikimedia Commons · {fname} · {page_url(fname)}"[:255]}
            return commons_cache[fname]

        for sheet in CheatSheet.objects.all():
            changed = False
            for si, sec in enumerate(sheet.sections or []):
                for ri, row in enumerate(sec.get("rows", [])):
                    want = mapping.get(f"{sheet.slug}/{si}/{ri}")
                    if not want or row.get("images"):
                        continue
                    images = []
                    for item in want:
                        if item.startswith("commons:"):
                            got = commons(item.split(":", 1)[1])
                            if got:
                                images.append(got)
                        else:
                            images.append(item)
                    if images:
                        row["images"] = images
                        changed = True
                        filled += 1
            if changed:
                sheet.save(update_fields=["sections"])
        self.stdout.write(self.style.SUCCESS(f"{filled} ta qatorga rasm qo'yildi"))
