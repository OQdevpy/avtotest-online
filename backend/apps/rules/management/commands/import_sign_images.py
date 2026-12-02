"""Yo'l belgilari rasmlarini Wikimedia Commons'dan kod bo'yicha yuklaydi.

    python manage.py import_sign_images --dry-run     # nima topilishini ko'rish
    python manage.py import_sign_images               # rasmsiz belgilarga yuklash

Fayl nomlari taxmin qilinmaydi: avval O'zbekiston belgilari kategoriyalaridagi
fayllar ro'yxati olinadi (bir necha so'rov), nomidagi raqam (masalan
"UZ road sign 3.1.svg") belgi kodi bilan solishtiriladi. Faqat O'zbekiston
belgilari olinadi. Admin yuklagan rasmlar ustidan yozilmaydi (`--overwrite`
bo'lmasa). Muallif va litsenziya `image_credit` ga yoziladi — CC BY-SA
rasmlarida ilovada ko'rsatilishi shart.
"""

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html import unescape

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from apps.rules.models import RoadSign

API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia talabi: tushunarli User-Agent (aks holda tez cheklanadi)
UA = "Prava777RoadSigns/1.1 (https://prava777.uz; road sign catalogue for a driving theory app) python-urllib"
CATEGORIES = [
    "Category:SVG warning road signs of Uzbekistan",
    "Category:SVG prohibitory road signs of Uzbekistan",
    "Category:SVG regulatory road signs of Uzbekistan",
    "Category:SVG information road signs of Uzbekistan",
    "Category:SVG service road signs of Uzbekistan",
    "Category:SVG additional road signs of Uzbekistan",
    "Category:SVG road signs in Uzbekistan",
    "Category:Diagrams of warning road signs of Uzbekistan",
    "Category:Diagrams of road signs of Uzbekistan",
]
CODE_RE = re.compile(r"(?<![\d.])(\d\.\d{1,2}(?:\.\d{1,2})?)(?![\d])")


class CommonsError(RuntimeError):
    pass


def http_get(url, data=None, *, log=print, retries=5):
    """GET (yoki POST, `data` berilsa). 429/5xx da Retry-After bo'yicha kutadi."""
    body = urllib.parse.urlencode(data).encode() if data else None
    for i in range(retries):
        req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("Retry-After") or 0) or 5 * (i + 1)
            log(f"  Commons {e.code} — {wait} s kutilmoqda ({i + 1}/{retries})")
            if e.code not in (429, 500, 502, 503, 504):
                raise CommonsError(f"HTTP {e.code}: {url[:120]}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            wait = 5 * (i + 1)
            log(f"  tarmoq xatosi: {e} — {wait} s kutilmoqda ({i + 1}/{retries})")
        time.sleep(min(wait, 60))
    raise CommonsError(f"Commons javob bermadi: {url[:120]}")


def api(params, log):
    params = {**params, "format": "json", "formatversion": "2"}
    return json.loads(http_get(API, params, log=log))


def strip_html(s):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def category_files(log, pause):
    files = set()
    for cat in CATEGORIES:
        cont = {}
        while True:
            d = api({"action": "query", "list": "categorymembers", "cmtitle": cat,
                     "cmtype": "file", "cmlimit": "500", **cont}, log)
            got = [m["title"] for m in d.get("query", {}).get("categorymembers", [])]
            files.update(got)
            if "continue" not in d:
                break
            cont = {"cmcontinue": d["continue"]["cmcontinue"]}
            time.sleep(pause)
        log(f"  {cat.split(':', 1)[1]}: {len(got)} ta fayl")
        time.sleep(pause)
    return files


def pick_files(files, codes):
    """{code: title} — SVG PNG'dan afzal; bitta kod uchun bitta fayl."""
    best = {}
    for t in sorted(files):
        if not re.search(r"\.(svg|png)$", t, re.I) or "historic" in t.lower():
            continue
        m = CODE_RE.search(t.rsplit(".", 1)[0])
        if not m or m.group(1) not in codes:
            continue
        code = m.group(1)
        if code not in best or (best[code].lower().endswith(".png") and t.lower().endswith(".svg")):
            best[code] = t
    return best


def file_info(titles, log, pause):
    out = {}
    titles = list(titles)
    for i in range(0, len(titles), 25):
        d = api({"action": "query", "titles": "|".join(titles[i:i + 25]),
                 "prop": "imageinfo", "iiprop": "url|extmetadata"}, log)
        for p in d.get("query", {}).get("pages", []):
            info = (p.get("imageinfo") or [None])[0]
            if p.get("missing") or not info:
                continue
            meta = info.get("extmetadata", {})
            artist = strip_html(meta.get("Artist", {}).get("value"))
            lic = strip_html(meta.get("LicenseShortName", {}).get("value"))
            out[p["title"]] = {"url": info["url"],
                               "credit": " · ".join(x for x in ("Wikimedia Commons", artist, lic) if x)}
        time.sleep(pause)
    return out


class Command(BaseCommand):
    help = "Belgi rasmlarini Wikimedia Commons'dan yuklaydi"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--overwrite", action="store_true", help="Rasmi borlarini ham almashtirish")
        parser.add_argument("--pause", type=float, default=1.0, help="So'rovlar orasidagi pauza (s)")

    def handle(self, *args, dry_run, overwrite, pause, **opts):
        log = lambda m: (self.stdout.write(m), self.stdout.flush())  # noqa: E731
        signs = list(RoadSign.objects.order_by("order"))
        if not overwrite:
            signs = [s for s in signs if not s.image]
        log(f"Rasmsiz belgilar: {len(signs)}. Commons kategoriyalari o'qilmoqda...")
        try:
            files = category_files(log, pause)
            chosen = pick_files(files, {s.code for s in signs})
            log(f"Kod bo'yicha mos fayl: {len(chosen)} ta. Muallif/litsenziya olinmoqda...")
            info = file_info(chosen.values(), log, pause)
        except CommonsError as e:
            self.stderr.write(self.style.ERROR(f"To'xtatildi: {e}. Birozdan keyin qayta ishga tushiring."))
            return

        done = 0
        for s in signs:
            title = chosen.get(s.code)
            if not title or title not in info:
                continue
            log(f"{s.code:8} <- {title}")
            if dry_run:
                done += 1
                continue
            try:
                content = http_get(info[title]["url"], log=log)
            except CommonsError as e:
                log(f"  {s.code}: yuklab bo'lmadi ({e})")
                continue
            ext = info[title]["url"].rsplit(".", 1)[-1].lower()
            s.image.save(f"{s.code}.{ext}", ContentFile(content), save=False)
            s.image_credit = info[title]["credit"][:255]
            s.save(update_fields=["image", "image_credit"])
            done += 1
            time.sleep(pause)
        verb = "topildi" if dry_run else "yuklandi"
        self.stdout.write(self.style.SUCCESS(
            f"{done} ta {verb}, {len(signs) - done} ta rasmsiz qoldi (admin'dan yuklang)"))
