"""Notifications backing the mobile Profile badge + Notifications screen.

A notification is either broadcast (audience=all, visible to everyone) or
targeted at the selected `recipients`. Read state lives in a separate table so a broadcast
row is stored once no matter how many users read it.
"""

from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        EXAM = "exam", "Imtihon"
        LESSON = "lesson", "Dars"
        PRO = "pro", "PRO obuna"
        OCTAGON = "octagon", "Octagon"
        INFO = "info", "Ma'lumot"

    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.INFO)
    title_uz = models.CharField(max_length=255)
    title_ru = models.CharField(max_length=255, blank=True)
    title_cry = models.CharField(max_length=255, blank=True)
    body_uz = models.TextField(blank=True)
    body_ru = models.TextField(blank=True)
    body_cry = models.TextField(blank=True)

    class Audience(models.TextChoices):
        ALL = "all", "Hammaga"
        SELECTED = "selected", "Tanlanganlarga"

    class Target(models.TextChoices):
        """Bildirishnoma bosilganda ilovada ochiladigan joy."""
        NOTIFICATIONS = "notifications", "Bildirishnomalar ro'yxati"
        HOME = "home", "Bosh sahifa"
        PRO = "pro", "PRO sahifasi"
        LESSONS = "lessons", "Darslar"
        LESSON = "lesson", "Aniq dars (ID)"
        BILETLAR = "biletlar", "Biletlar"
        TICKET = "ticket", "Aniq bilet (raqami)"
        EXAM = "exam", "Imtihon"
        TOPICS = "topics", "Mavzular"
        MISTAKES = "mistakes", "Xatolar"
        SAVED = "saved", "Sevimlilar"
        STATS = "stats", "Statistika"
        PROFILE = "profile", "Profil"
        RULES = "rules", "Qoidalar"
        SIGNS = "signs", "Yo'l belgilari"
        RULES_TEXT = "rules_text", "Yo'l harakati qoidalari (matn)"
        CHEATS = "cheats", "Shpargalkalar"
        POSTS = "posts", "Maqolalar"
        POST = "post", "Aniq maqola (ID)"
        URL = "url", "Havola (sayt / Telegram)"

    # Raqam/ID talab qiladigan joylar (target_param)
    PARAM_TARGETS = ("lesson", "ticket", "post")

    class PushStatus(models.TextChoices):
        NONE = "none", "Yuborilmaydi"
        PENDING = "pending", "Navbatda"
        SENDING = "sending", "Yuborilmoqda"
        DONE = "done", "Yuborildi"
        FAILED = "failed", "Xato"

    audience = models.CharField(
        "Kimga", max_length=16, choices=Audience.choices, default=Audience.ALL
    )
    recipients = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="targeted_notifications",
        blank=True,
        verbose_name="Qabul qiluvchilar",
    )
    # Ikki alohida joy: push bosilganda (masalan Bildirishnomalar — xabar ajratib
    # ko'rsatiladi) va ilovadagi ro'yxatda bosilganda (masalan PRO / to'lov).
    push_target = models.CharField(
        "Push bosilganda", max_length=16, choices=Target.choices,
        default=Target.NOTIFICATIONS,
        help_text="Telefonga kelgan push bosilganda ochiladigan joy.",
    )
    target = models.CharField(
        "Ro'yxatda bosilganda", max_length=16, choices=Target.choices,
        default=Target.NOTIFICATIONS,
        help_text="Ilovadagi Bildirishnomalar ro'yxatida shu xabar bosilganda ochiladigan joy.",
    )
    url = models.URLField("Havola", blank=True,
                          help_text="Faqat «Havola» tanlanganda (push yoki ro'yxat uchun).")
    target_param = models.CharField(
        "Raqam / ID", max_length=32, blank=True,
        help_text="«Aniq dars» — dars ID, «Aniq bilet» — bilet raqami, «Aniq maqola» — maqola ID.",
    )
    # Yuborish usullari (admin'da multiselect): push — telefon panelida, toast —
    # ilova ochiq bo'lsa tepada, ro'yxat — ilovadagi Bildirishnomalar ro'yxatida.
    via_push = models.BooleanField("Push (telefon panelida)", default=True)
    via_toast = models.BooleanField("Toast (ilova ochiq bo'lsa tepada)", default=True)
    in_list = models.BooleanField("Bildirishnomalar ro'yxatida", default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    # Push (FCM) holati — admin `pending` qo'yadi, `push_worker` yuboradi.
    push_status = models.CharField(
        "Push", max_length=16, choices=PushStatus.choices, default=PushStatus.NONE,
        db_index=True,
    )
    push_sent = models.PositiveIntegerField("Yetkazildi", default=0)
    push_failed = models.PositiveIntegerField("Xato", default=0)
    pushed_at = models.DateTimeField("Push vaqti", null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["audience", "is_active", "-created_at"])]
        verbose_name = "Bildirishnoma"
        verbose_name_plural = "Bildirishnomalar"

    def __str__(self) -> str:
        return self.title_uz

    def clean(self):
        from django.core.exceptions import ValidationError

        targets = (self.target, self.push_target)
        if self.Target.URL in targets and not self.url:
            raise ValidationError({"url": "«Havola» uchun manzil kiriting."})
        if any(t in self.PARAM_TARGETS for t in targets) and not (self.target_param or "").isdigit():
            raise ValidationError({"target_param": "Tanlangan joy uchun raqam (ID) kiriting."})

    @property
    def is_broadcast(self) -> bool:
        return self.audience == self.Audience.ALL


class NotificationRead(models.Model):
    notification = models.ForeignKey(
        Notification, on_delete=models.CASCADE, related_name="reads"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_reads"
    )
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("notification", "user")
        indexes = [models.Index(fields=["user", "notification"])]

    def __str__(self) -> str:
        return f"{self.user_id} read {self.notification_id}"


class PushDevice(models.Model):
    """Telefonning FCM tokeni. Bitta token — bitta egasi (oxirgi kirgan foydalanuvchi)."""

    class Platform(models.TextChoices):
        ANDROID = "android", "Android"
        IOS = "ios", "iOS"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="push_devices"
    )
    token = models.CharField(max_length=255, unique=True)
    platform = models.CharField(max_length=16, choices=Platform.choices)
    app_version = models.CharField(max_length=32, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    last_error = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Push qurilma"
        verbose_name_plural = "Push qurilmalar"
        indexes = [models.Index(fields=["user", "is_active"])]

    def __str__(self) -> str:
        return f"{self.user} · {self.get_platform_display()}"
