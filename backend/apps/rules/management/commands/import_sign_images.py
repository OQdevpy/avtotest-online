"""Yo'l belgilari rasmlarini Wikimedia Commons'dan kod bo'yicha yuklaydi.

    python manage.py import_sign_images --dry-run     # nima topilishini ko'rish
    python manage.py import_sign_images               # rasmsiz belgilarga yuklash

Faqat O'zbekiston belgilari fayllari olinadi ("UZ road sign 3.1.svg" kabi nomlar).
`--ru-fallback` — 1–4 guruhlar uchun Rossiya (GOST) namunasini ham sinaydi; ba'zi
raqamlar mos kelmasligi mumkin, shuning uchun admin'da ko'rib chiqing (muallif
satrida "RU namunasi" deb yoziladi). Admin yuklagan rasmlar ustidan yozilmaydi
(`--overwrite` bo'lmasa). Litsenziya va muallif `image_credit` ga yoziladi —
CC BY-SA rasmlarida ilovada ko'rsatilishi shart.
"""

import json
import re
import time
import urllib.parse
import urllib.request
from html import unescape

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from apps.rules.models import RoadSign

API = "https://commons.wikimedia.org/w/api.php"
UA = "Prava777/1.0 (driving theory app; road sign catalogue)"


def uz_titles(code):
    return [f"File:UZ road sign {code}.svg", f"File:{code} Uzbekistan road sign.svg",
            f"File:Uzbekistan road sign {code}.svg", f"File:Uzbekistan road sign {code}.png"]


def ru_titles(code):
    return [f"File:{code} Russian road sign.svg", f"File:RU road sign {code}.svg"]


def http_get(url, *, retries=6, pause=1.0):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:  # 429 / tarmoq — kutib qayta urinamiz
            time.sleep(pause * 2 ** i)
    raise RuntimeError(f"yuklab bo'lmadi: {url}")


def strip_html(s):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def lookup(titles, pause):
    """{title: {"url", "credit"}} — mavjud fayllar (50 tadan so'raladi)."""
    found = {}
    for i in range(0, len(titles), 50):
        chunk = titles[i:i + 50]
        q = urllib.parse.urlencode({
            "action": "query", "format": "json", "formatversion": "2", "titles": "|".join(chunk),
            "prop": "imageinfo", "iiprop": "url|extmetadata",
        })
        data = json.loads(http_get(f"{API}?{q}", pause=pause))
        for p in data.get("query", {}).get("pages", []):
            info = (p.get("imageinfo") or [None])[0]
            if p.get("missing") or not info:
                continue
            meta = info.get("extmetadata", {})
            artist = strip_html(meta.get("Artist", {}).get("value"))
            lic = strip_html(meta.get("LicenseShortName", {}).get("value"))
            found[p["title"]] = {"url": info["url"],
                                 "credit": " · ".join(x for x in ("Wikimedia Commons", artist, lic) if x)}
        time.sleep(pause)
    return found


class Command(BaseCommand):
    help = "Belgi rasmlarini Wikimedia Commons'dan yuklaydi"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--overwrite", action="store_true", help="Rasmi borlarini ham almashtirish")
        parser.add_argument("--ru-fallback", action="store_true", help="1–4 guruhlar uchun RU namunasi")
        parser.add_argument("--pause", type=float, default=1.0, help="So'rovlar orasidagi pauza (s)")

    def handle(self, *args, dry_run, overwrite, ru_fallback, pause, **opts):
        signs = list(RoadSign.objects.select_related("group").order_by("order"))
        if not overwrite:
            signs = [s for s in signs if not s.image]
        plan = {}
        for s in signs:
            plan[s.code] = uz_titles(s.code) + (ru_titles(s.code) if ru_fallback and s.group.num <= 4 else [])
        found = lookup(sorted({t for ts in plan.values() for t in ts}), pause)

        done = missing = 0
        for s in signs:
            title = next((t for t in plan[s.code] if t in found), None)
            if title is None:
                missing += 1
                continue
            info = found[title]
            ru = title in ru_titles(s.code)
            credit = info["credit"] + (" · RU namunasi — tekshiring" if ru else "")
            self.stdout.write(f"{s.code:8} <- {title}")
            if dry_run:
                done += 1
                continue
            ext = info["url"].rsplit(".", 1)[-1].lower()
            s.image.save(f"{s.code}.{ext}", ContentFile(http_get(info["url"], pause=pause)), save=False)
            s.image_credit = credit[:255]
            s.save(update_fields=["image", "image_credit"])
            done += 1
            time.sleep(pause)
        verb = "topildi" if dry_run else "yuklandi"
        self.stdout.write(self.style.SUCCESS(f"{done} ta {verb}, {missing} ta topilmadi (admin'dan yuklang)"))
