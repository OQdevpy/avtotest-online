"""Shpargalka qatori rasmlari.

`row["images"]` elementlari:
  * "sign:5.16.1" / "marking:1.14.1" — mavjud belgi yoki chiziq rasmiga havola (izoh — uning nomi);
  * {"src": "cheats/x.jpg", "credit": "..."} yoki "cheats/x.jpg" — yuklangan rasm.
"""
from __future__ import annotations

import io
import uuid

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, ImageOps, UnidentifiedImageError

from common.lang import DEFAULT_LANG

from .models import RoadMarking, RoadSign

MAX_SIDE = 1600
MAX_BYTES = 10 * 1024 * 1024


class ImageError(ValueError):
    pass


def _name(obj, lang):
    return getattr(obj, f"name_{lang}", "") or obj.name_uz


class Resolver:
    """Bir so'rov ichida belgi/chiziqlarni bir marta o'qiydi."""

    def __init__(self, request=None, lang=DEFAULT_LANG):
        self.request, self.lang = request, lang
        self._signs = self._marks = None

    def _abs(self, url):
        return self.request.build_absolute_uri(url) if self.request else url

    def _lookup(self, kind):
        if kind == "sign":
            if self._signs is None:
                self._signs = {s.code: s for s in RoadSign.objects.exclude(image="")}
            return self._signs
        if self._marks is None:
            self._marks = {m.code: m for m in RoadMarking.objects.exclude(image="")}
        return self._marks

    def resolve(self, items) -> list[dict]:
        out = []
        for it in items or []:
            if isinstance(it, str) and it.split(":", 1)[0] in ("sign", "marking") and ":" in it:
                kind, code = it.split(":", 1)
                obj = self._lookup(kind).get(code.strip())
                if obj is not None:
                    out.append({"url": self._abs(obj.image.url), "caption": f"{obj.code} — {_name(obj, self.lang)}"})
                continue
            src = it.get("src") if isinstance(it, dict) else it
            if not src:
                continue
            url = src if src.startswith("http") else settings.MEDIA_URL + src.lstrip("/")
            if not url.startswith("http") and not url.startswith("/"):
                url = "/" + url
            out.append({"url": self._abs(url), "caption": (it.get("credit") if isinstance(it, dict) else "") or ""})
        return out


def save_upload(data: bytes, ext_hint: str = "jpg") -> str:
    """Rasmni tekshiradi, katta bo'lsa kichraytiradi va `cheats/` ga saqlaydi. Yo'lni qaytaradi."""
    if len(data) > MAX_BYTES:
        raise ImageError("Rasm 10 MB dan katta.")
    try:
        with Image.open(io.BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((MAX_SIDE, MAX_SIDE))
            alpha = im.mode in ("RGBA", "LA", "P")
            buf = io.BytesIO()
            if alpha:
                im.convert("RGBA").save(buf, "PNG", optimize=True); ext = "png"
            else:
                im.convert("RGB").save(buf, "JPEG", quality=85, optimize=True); ext = "jpg"
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ImageError("Rasm fayli o'qilmadi.") from exc
    return default_storage.save(f"cheats/{uuid.uuid4().hex[:12]}.{ext}", ContentFile(buf.getvalue()))
