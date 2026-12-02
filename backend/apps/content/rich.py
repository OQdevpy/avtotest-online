"""Formatlangan (CKEditor) matn: xavfsiz HTML va undan oddiy matn.

Admin CKEditor'da yozgan HTML saqlashdan oldin tozalanadi — faqat ruxsat
etilgan teglar/atributlar qoladi (skript, iframe, on* hodisalar olib tashlanadi).
Matn ichidagi rasmlar `/media/...` nisbiy yo'l bilan saqlanadi va API javobida
to'liq manzilga aylantiriladi (domen o'zgarsa ham buzilmaydi). Eski ilovalar
uchun xuddi shu matnning oddiy (tegsiz) varianti ham saqlanadi.
"""

import html as html_lib
import re

import nh3
from django.conf import settings

TAGS = {
    "p", "br", "strong", "b", "em", "i", "u", "s", "sub", "sup", "span", "mark",
    "h2", "h3", "h4", "ul", "ol", "li", "blockquote", "a", "img", "figure", "figcaption",
    "table", "thead", "tbody", "tr", "th", "td", "hr",
}
ATTRS = {
    "a": {"href"},
    "img": {"src", "alt", "width", "height", "data-sign"},
    "span": {"style"},
    "mark": {"class"},
    "p": {"style"},
    "figure": {"class", "style"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan"},
}
STYLES = {"color", "background-color", "text-align", "width"}


def _media_prefix() -> str:
    return "/" + settings.MEDIA_URL.strip("/") + "/"


def sanitize(raw: str) -> str:
    """CKEditor HTML'ini tozalaydi; o'z serverimizdagi rasm manzilini nisbiy qiladi."""
    if not raw or not raw.strip():
        return ""
    prefix = _media_prefix()
    # https://<istalgan domen>/media/... -> /media/...  (admin boshqa domendan yuklagan bo'lsa ham)
    raw = re.sub(r'(src=["\'])https?://[^/"\']+' + re.escape(prefix), r"\1" + prefix, raw)
    clean = nh3.clean(
        raw, tags=TAGS, attributes=ATTRS, url_schemes={"http", "https", "mailto", "tel"},
        filter_style_properties=STYLES, link_rel="noopener noreferrer",
    )
    # bo'sh paragraflar: <p>&nbsp;</p>, <p></p>
    clean = re.sub(r"<p>(?:\s|&nbsp;|<br\s*/?>)*</p>", "", clean).strip()
    return clean


def to_text(clean_html: str) -> str:
    """Oddiy matn: bloklar yangi qatorda, ro'yxat elementlari "• " bilan, rasm tashlanadi."""
    if not clean_html:
        return ""
    s = re.sub(r"<li[^>]*>", "\n• ", clean_html)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(p|h2|h3|h4|ul|ol|blockquote|figure|tr)>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html_lib.unescape(s).replace("\xa0", " ")
    lines = [ln.strip() for ln in s.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def absolutize(clean_html: str, request) -> str:
    """API javobi uchun: src="/media/..." -> to'liq manzil."""
    if not clean_html or request is None:
        return clean_html or ""
    prefix = _media_prefix()
    base = request.build_absolute_uri("/").rstrip("/")
    return re.sub(r'(src=["\'])' + re.escape(prefix), r"\1" + base + prefix, clean_html)
