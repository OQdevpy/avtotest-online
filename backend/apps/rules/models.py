"""Qoidalar bo'limi: yo'l belgilari katalogi, YHQ matni va shpargalkalar.

Matn lex.uz dagi Yo'l harakati qoidalaridan (VMQ 172, 12.04.2022) olinadi —
`import_rules` buyrug'i `data/*.json` dan yuklaydi. Belgi rasmlarini admin
yuklaydi (rasm yo'q belgi ilovada kodi bilan ko'rsatiladi).
"""

from django.core.validators import FileExtensionValidator
from django.db import models

SIGN_IMAGE_EXT = ["svg", "png", "webp", "jpg", "jpeg"]


def code_key(code: str) -> tuple:
    return tuple(int(x) for x in code.split(".") if x.isdigit())


class SignGroup(models.Model):
    num = models.PositiveSmallIntegerField("Raqami", unique=True)
    name_uz = models.CharField("Nomi (uz)", max_length=160)
    name_ru = models.CharField("Nomi (ru)", max_length=160, blank=True)
    name_cry = models.CharField("Nomi (кирилл)", max_length=160, blank=True)
    intro_uz = models.TextField("Izoh (uz)", blank=True)
    intro_ru = models.TextField("Izoh (ru)", blank=True)
    intro_cry = models.TextField("Izoh (кирилл)", blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ("order", "num")
        verbose_name = "Belgilar guruhi"
        verbose_name_plural = "Belgilar guruhlari"

    def __str__(self):
        return f"{self.num}. {self.name_uz}"


class RoadSign(models.Model):
    group = models.ForeignKey(SignGroup, on_delete=models.CASCADE, related_name="signs")
    code = models.CharField("Raqami", max_length=16, unique=True, help_text="Masalan 1.1, 3.18.2")
    name_uz = models.CharField("Nomi (uz)", max_length=255)
    name_ru = models.CharField("Nomi (ru)", max_length=255, blank=True)
    name_cry = models.CharField("Nomi (кирилл)", max_length=255, blank=True)
    description_uz = models.TextField("Izoh (uz)", blank=True)
    description_ru = models.TextField("Izoh (ru)", blank=True)
    description_cry = models.TextField("Izoh (кирилл)", blank=True)
    image = models.FileField("Rasm", upload_to="signs/", blank=True,
                             validators=[FileExtensionValidator(SIGN_IMAGE_EXT)],
                             help_text="SVG yoki PNG/WEBP, oq yoki shaffof fon, kvadrat.")
    image_credit = models.CharField("Rasm manbai / muallif", max_length=255, blank=True,
                                    help_text="Masalan: Wikimedia Commons, Muallif, CC BY-SA 4.0")
    order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        ordering = ("order", "id")
        verbose_name = "Yo'l belgisi"
        verbose_name_plural = "Yo'l belgilari"

    def __str__(self):
        return f"{self.code} {self.name_uz}"


class MarkingGroup(models.Model):
    """Yo'l chiziqlari guruhi: 1 — yotiq, 2 — tik (YHQ, «Yo'l chiziqlari» qismi)."""

    num = models.PositiveSmallIntegerField("Raqami", unique=True)
    name_uz = models.CharField("Nomi (uz)", max_length=160)
    name_ru = models.CharField("Nomi (ru)", max_length=160, blank=True)
    name_cry = models.CharField("Nomi (кирилл)", max_length=160, blank=True)
    intro_uz = models.TextField("Izoh (uz)", blank=True)
    intro_ru = models.TextField("Izoh (ru)", blank=True)
    intro_cry = models.TextField("Izoh (кирилл)", blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ("order", "num")
        verbose_name = "Chiziqlar guruhi"
        verbose_name_plural = "Chiziqlar guruhlari"

    def __str__(self):
        return f"{self.num}. {self.name_uz}"


class RoadMarking(models.Model):
    """Yo'l chizig'i (masalan 1.1, 1.14.1). Kodi belgilar bilan to'qnashmasligi uchun alohida jadval."""

    group = models.ForeignKey(MarkingGroup, on_delete=models.CASCADE, related_name="markings")
    code = models.CharField("Raqami", max_length=16, unique=True, help_text="Masalan 1.1, 1.14.1")
    name_uz = models.CharField("Nomi (uz)", max_length=255)
    name_ru = models.CharField("Nomi (ru)", max_length=255, blank=True)
    name_cry = models.CharField("Nomi (кирилл)", max_length=255, blank=True)
    description_uz = models.TextField("Izoh (uz)", blank=True)
    description_ru = models.TextField("Izoh (ru)", blank=True)
    description_cry = models.TextField("Izoh (кирилл)", blank=True)
    image = models.FileField("Rasm", upload_to="markings/", blank=True,
                             validators=[FileExtensionValidator(SIGN_IMAGE_EXT)],
                             help_text="SVG yoki PNG/WEBP — chiziq sxemasi.")
    image_credit = models.CharField("Rasm manbai / muallif", max_length=255, blank=True)
    order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        ordering = ("order", "id")
        verbose_name = "Yo'l chizig'i"
        verbose_name_plural = "Yo'l chiziqlari"

    def __str__(self):
        return f"{self.code} {self.name_uz}"


class RuleChapter(models.Model):
    num = models.PositiveSmallIntegerField("Bob", unique=True)
    # Kontent menejer yozgan sodda tushuntirish (HTML, belgi rasmlari bilan) — rasmiy
    # bandlardan oldin ko'rsatiladi. Bo'sh bo'lsa faqat rasmiy matn.
    guide_uz = models.TextField("Tushuntirish (uz)", blank=True)
    guide_ru = models.TextField("Tushuntirish (ru)", blank=True)
    guide_cry = models.TextField("Tushuntirish (кирилл)", blank=True)
    title_uz = models.CharField("Nomi (uz)", max_length=255)
    title_ru = models.CharField("Nomi (ru)", max_length=255, blank=True)
    title_cry = models.CharField("Nomi (кирилл)", max_length=255, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ("order", "num")
        verbose_name = "YHQ bobi"
        verbose_name_plural = "YHQ boblari"

    def __str__(self):
        return f"{self.num}-bob. {self.title_uz}"


class RuleItem(models.Model):
    chapter = models.ForeignKey(RuleChapter, on_delete=models.CASCADE, related_name="items")
    num = models.CharField("Band", max_length=12, blank=True)
    text_uz = models.TextField("Matn (uz)")
    text_ru = models.TextField("Matn (ru)", blank=True)
    text_cry = models.TextField("Matn (кирилл)", blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("chapter__order", "order", "id")
        verbose_name = "YHQ bandi"
        verbose_name_plural = "YHQ bandlari"

    def __str__(self):
        return f"{self.num}. {self.text_uz[:60]}"


class CheatSheet(models.Model):
    """Shpargalka: bo'limlar va qatorlar (qiymat + birlik + izoh), 3 tilda JSON'da."""

    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=32, blank=True)
    title_uz = models.CharField("Nomi (uz)", max_length=160)
    title_ru = models.CharField("Nomi (ru)", max_length=160, blank=True)
    title_cry = models.CharField("Nomi (кирилл)", max_length=160, blank=True)
    subtitle_uz = models.CharField("Qisqa izoh (uz)", max_length=255, blank=True)
    subtitle_ru = models.CharField("Qisqa izoh (ru)", max_length=255, blank=True)
    subtitle_cry = models.CharField("Qisqa izoh (кирилл)", max_length=255, blank=True)
    bands = models.CharField("YHQ bandlari", max_length=60, blank=True)
    sections = models.JSONField("Bo'limlar", default=list,
                                help_text='[{"title": {"uz","ru","cry"}, "rows": [{"value", "unit": {...}, "label": {...}}]}]')
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        ordering = ("order", "id")
        verbose_name = "Shpargalka"
        verbose_name_plural = "Shpargalkalar"

    def __str__(self):
        return self.title_uz
