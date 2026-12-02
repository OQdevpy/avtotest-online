"""Qoidalar matnidagi formatlash: `<img data-sign="3.1">` — yo'l belgisi rasmi.

Kontent menejer matn ichiga belgini kod bilan qo'yadi; rasm keyin almashtirilsa
ham matn yangilanadi. Javobda src belgining joriy rasmiga to'ldiriladi.
"""

import re

from apps.content.rich import absolutize, sanitize

from .models import RoadSign

SIGN_IMG = re.compile(r"<img\b[^>]*\bdata-sign=\"([\d.]+)\"[^>]*>")


def clean_rich(value: str) -> str:
    """HTML bo'lsa tozalaydi, oddiy matn bo'lsa o'zgarishsiz qoldiradi."""
    if value and "<" in value:
        return sanitize(value)
    return value or ""


def render_rich(value: str, request) -> str:
    if not value or "<" not in value:
        return value or ""
    codes = set(SIGN_IMG.findall(value))
    images = {}
    if codes:
        for s in RoadSign.objects.filter(code__in=codes).only("code", "image", "name_uz"):
            if s.image:
                images[s.code] = request.build_absolute_uri(s.image.url) if request else s.image.url

    def repl(m):
        code = m.group(1)
        src = images.get(code)
        if not src:
            return f'<img data-sign="{code}" alt="{code}">'
        return f'<img data-sign="{code}" alt="{code}" src="{src}">'

    return absolutize(SIGN_IMG.sub(repl, value), request)
