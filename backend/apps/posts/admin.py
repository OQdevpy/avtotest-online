from django.contrib import admin

from .models import Post


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title_uz", "is_published", "pinned", "published_at")
    list_filter = ("is_published", "pinned")
    search_fields = ("title_uz", "title_ru")
