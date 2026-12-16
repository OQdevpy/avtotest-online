from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.notifications.admin import (
    HasPushDeviceFilter,
    can_send,
    send_notification,
)

from .models import AccessCode, Device, SocialAccount, User


class GuestConvertedFilter(admin.SimpleListFilter):
    title = "Mehmondan o'tganmi"
    parameter_name = "from_guest"

    def lookups(self, request, model_admin):
        return (("yes", "Ha, mehmondan o'tgan"), ("no", "Yo'q, to'g'ridan-to'g'ri"))

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(guest_converted_at__isnull=False)
        if self.value() == "no":
            return queryset.filter(guest_converted_at__isnull=True).exclude(role=User.Role.GUEST)
        return queryset


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("-date_joined",)
    list_display = ("phone", "full_name", "role", "branch", "hujjat",
                    "is_pro", "pro_left", "is_active", "date_joined", "guest_until", "guest_converted_at")
    list_filter = ("role", GuestConvertedFilter, "branch", "is_active", "is_staff", "is_pro",
                   "hujjat", "language", HasPushDeviceFilter)
    search_fields = ("phone", "full_name")
    list_select_related = ("branch",)
    actions = (send_notification,)

    def has_notify_permission(self, request):
        return can_send(request)
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Profil", {"fields": ("full_name", "language", "dark_theme")}),
        # Rol biznes huquqini belgilaydi; `is_staff` faqat admin paneliga kirishni.
        ("Rol va filial", {"fields": ("role", "branch", "hujjat")}),
        ("PRO", {"fields": ("is_pro", "pro_until")}),
        ("Do'kon tekshiruvi", {"fields": ("review_account",),
                               "description": "Faqat Apple/Google tekshiruvchisi uchun test hisob: "
                                              "telefon + parol bilan kira oladi."}),
        ("Sessiya", {"fields": ("max_devices",),
                     "description": "Bo'sh qoldirilsa platforma bo'yicha "
                                    "standart limit amal qiladi."}),
        ("Desktop versiyalar", {"fields": ("can_manage_desktop",),
                                "description": "Admin paneldagi «Desktop versiyalar» bo'limi "
                                               "(dasturchi uchun). Shef rolining o'zi yetmaydi."}),
        ("Ruxsatlar", {"fields": ("is_active", "is_staff", "is_superuser",
                                  "groups", "user_permissions")}),
        ("Sanalar", {"fields": ("last_login", "date_joined", "guest_converted_at")}),
    )
    @admin.display(description="PRO muddati", ordering="pro_until")
    def pro_left(self, obj):
        """PRO qachongacha va necha kun qoldi (PRO'siz — —)."""
        from django.utils import timezone
        from django.utils.formats import date_format

        if obj.is_guest:
            return "Mehmon sinovi"
        if not obj.is_pro:
            return "—"
        if obj.pro_until is None:
            return "Muddatsiz"
        now = timezone.now()
        if obj.pro_until <= now:
            return f"Tugagan ({date_format(timezone.localtime(obj.pro_until), 'd.m.Y')})"
        # To'liq kun va soat — "1 kun 23 soat" ni "1 kun" deb ko'rsatmaslik uchun
        rest = obj.pro_until - now
        hours = rest.seconds // 3600
        if rest.days:
            left = f"{rest.days} kun {hours} soat qoldi"
        elif hours:
            left = f"{hours} soat qoldi"
        else:
            left = f"{max(1, rest.seconds // 60)} daqiqa qoldi"
        return f"{date_format(timezone.localtime(obj.pro_until), 'd.m.Y H:i')} · {left}"

    @admin.display(description="Mehmon muddati")
    def guest_until(self, obj):
        """Mehmon sessiyasi qachon tugaydi (mehmon bo'lmasa —)."""
        if not obj.is_guest:
            return "—"
        device = obj.devices.order_by("-created_at").first()
        return device.expires_at if device else "—"

    add_fieldsets = (
        (None, {"classes": ("wide",),
                "fields": ("phone", "password1", "password2", "full_name",
                           "role", "branch")}),
    )


@admin.register(SocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):
    list_display = ("provider", "uid", "user", "created_at")
    list_filter = ("provider",)
    search_fields = ("uid", "email", "user__phone")


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "platform", "label", "created_at",
                    "expires_at", "is_active")
    list_filter = ("platform", "is_active")
    search_fields = ("user__phone", "user__full_name", "label")
    readonly_fields = ("refresh_jti", "created_at", "last_seen")


@admin.register(AccessCode)
class AccessCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "user", "is_bound", "bound_at", "is_active", "created_by")
    list_filter = ("is_active",)
    search_fields = ("code", "user__phone", "user__full_name")
    readonly_fields = ("code", "activated_at", "expires_at", "created_at", "bound_at")
    exclude = ("device_id",)
    autocomplete_fields = ("user", "created_by")
    actions = ("unbind", "deactivate")

    @admin.display(boolean=True, description="Kompyuterga biriktirilgan")
    def is_bound(self, obj):
        return obj.is_bound

    @admin.action(description="Nofaol qilish (kompyuter darhol ishlamay qoladi)")
    def deactivate(self, request, queryset):
        for code in queryset:
            code.revoke()
        self.message_user(request, f"{queryset.count()} ta kod nofaol qilindi.")

    @admin.action(description="Kompyuter bog'lanishini bekor qilish (yangi kompyuter uchun)")
    def unbind(self, request, queryset):
        for code in queryset:
            code.unbind()
        self.message_user(request, f"{queryset.count()} ta kod bo'shatildi.")

    def save_model(self, request, obj, form, change):
        # `code` faqat o'qish uchun — yangi yozuvga kodni shu yerda beramiz,
        # aks holda bo'sh kod saqlanib, ikkinchisi unique xatosiga tushardi.
        if not obj.code:
            obj.code = AccessCode.new_code()
        if obj.created_by_id is None:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
        if change and not obj.is_active:
            obj.close_sessions()  # "Faol" belgisi olib tashlansa kompyuter darhol to'xtaydi
