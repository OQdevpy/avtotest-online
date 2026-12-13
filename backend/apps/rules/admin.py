from django.contrib import admin
from django.utils.html import format_html

from .models import CheatSheet, MarkingGroup, RoadMarking, RoadSign, RuleChapter, RuleItem, SignGroup


class RoadSignInline(admin.TabularInline):
    model = RoadSign
    extra = 0
    fields = ("code", "name_uz", "image", "is_active")
    show_change_link = True


@admin.register(SignGroup)
class SignGroupAdmin(admin.ModelAdmin):
    list_display = ("num", "name_uz", "sign_count", "without_image")
    ordering = ("order", "num")
    inlines = [RoadSignInline]

    @admin.display(description="Belgilar")
    def sign_count(self, obj):
        return obj.signs.count()

    @admin.display(description="Rasmsiz")
    def without_image(self, obj):
        return obj.signs.filter(image="").count()


class HasImageFilter(admin.SimpleListFilter):
    title = "rasm"
    parameter_name = "rasm"

    def lookups(self, request, model_admin):
        return (("bor", "Bor"), ("yoq", "Yo'q"))

    def queryset(self, request, qs):
        if self.value() == "bor":
            return qs.exclude(image="")
        if self.value() == "yoq":
            return qs.filter(image="")
        return qs


@admin.register(RoadSign)
class RoadSignAdmin(admin.ModelAdmin):
    list_display = ("thumb", "code", "name_uz", "group", "is_active")
    list_display_links = ("thumb", "code")
    list_filter = ("group", HasImageFilter, "is_active")
    search_fields = ("code", "name_uz", "name_ru", "name_cry")
    readonly_fields = ("preview",)
    fieldsets = (
        (None, {"fields": ("group", "code", "order", "is_active")}),
        ("Rasm", {"fields": ("image", "preview", "image_credit")}),
        ("Nomi", {"fields": ("name_uz", "name_ru", "name_cry")}),
        ("Izoh", {"fields": ("description_uz", "description_ru", "description_cry")}),
    )

    @admin.display(description="")
    def thumb(self, obj):
        if not obj.image:
            return "—"
        return format_html('<img src="{}" style="height:36px;width:36px;object-fit:contain">', obj.image.url)

    @admin.display(description="Ko'rinishi")
    def preview(self, obj):
        if not obj.image:
            return "Rasm yuklanmagan"
        return format_html('<img src="{}" style="height:140px;width:140px;object-fit:contain;background:#fff">', obj.image.url)


@admin.register(MarkingGroup)
class MarkingGroupAdmin(admin.ModelAdmin):
    list_display = ("num", "name_uz", "order")
    fields = ("num", "order", "name_uz", "name_ru", "name_cry", "intro_uz", "intro_ru", "intro_cry")


@admin.register(RoadMarking)
class RoadMarkingAdmin(RoadSignAdmin):
    """Yo'l chiziqlari — belgilar admini bilan bir xil ko'rinish."""


class RuleItemInline(admin.StackedInline):
    model = RuleItem
    extra = 0
    fields = ("num", "order", "text_uz", "text_ru", "text_cry")


@admin.register(RuleChapter)
class RuleChapterAdmin(admin.ModelAdmin):
    list_display = ("num", "title_uz", "item_count")
    ordering = ("order", "num")
    inlines = [RuleItemInline]

    @admin.display(description="Bandlar")
    def item_count(self, obj):
        return obj.items.count()


@admin.register(CheatSheet)
class CheatSheetAdmin(admin.ModelAdmin):
    list_display = ("order", "title_uz", "bands", "is_active")
    list_display_links = ("title_uz",)
    ordering = ("order",)
