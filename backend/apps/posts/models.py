"""Maqolalar: admin React panelda CKEditor bilan yozadi (matn ichida rasm bo'lishi mumkin).

Matn (`body_html_*`) saqlashdan oldin tozalanadi (`apps.content.rich.sanitize`),
`excerpt_*` bo'sh bo'lsa matn boshidan avtomatik olinadi.
"""

from django.db import models
from django.utils import timezone


class Post(models.Model):
    title_uz = models.CharField("Sarlavha (uz)", max_length=255)
    title_ru = models.CharField("Sarlavha (ru)", max_length=255, blank=True)
    title_cry = models.CharField("Sarlavha (кирилл)", max_length=255, blank=True)
    excerpt_uz = models.CharField("Qisqa matn (uz)", max_length=300, blank=True)
    excerpt_ru = models.CharField("Qisqa matn (ru)", max_length=300, blank=True)
    excerpt_cry = models.CharField("Qisqa matn (кирилл)", max_length=300, blank=True)
    body_html_uz = models.TextField("Matn (uz)", blank=True)
    body_html_ru = models.TextField("Matn (ru)", blank=True)
    body_html_cry = models.TextField("Matn (кирилл)", blank=True)
    cover = models.CharField("Muqova rasm", max_length=255, blank=True)
    is_published = models.BooleanField("E'lon qilingan", default=False, db_index=True)
    pinned = models.BooleanField("Tepada", default=False)
    published_at = models.DateTimeField("E'lon sanasi", default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-pinned", "-published_at", "-id")
        verbose_name = "Maqola"
        verbose_name_plural = "Maqolalar"

    def __str__(self):
        return self.title_uz
