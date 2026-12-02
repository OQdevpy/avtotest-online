from django.conf import settings
from rest_framework import serializers

from apps.content.rich import absolutize, sanitize, to_text
from common.lang import DEFAULT_LANG, TranslatedField

from .models import Post

LANGS = ("uz", "ru", "cry")


def media_url(path, request):
    if not path:
        return None
    url = "/" + settings.MEDIA_URL.strip("/") + "/" + path
    return request.build_absolute_uri(url) if request else url


class PostListSerializer(serializers.ModelSerializer):
    title = TranslatedField("title")
    excerpt = TranslatedField("excerpt")
    cover_url = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ("id", "title", "excerpt", "cover_url", "pinned", "published_at")

    def get_cover_url(self, obj):
        return media_url(obj.cover, self.context.get("request"))


class PostDetailSerializer(PostListSerializer):
    body_html = serializers.SerializerMethodField()

    class Meta(PostListSerializer.Meta):
        fields = PostListSerializer.Meta.fields + ("body_html",)

    def get_body_html(self, obj):
        lang = self.context.get("lang", DEFAULT_LANG)
        for code in (lang, DEFAULT_LANG, "ru", "cry"):
            html = getattr(obj, f"body_html_{code}", "")
            if html:
                return absolutize(html, self.context.get("request"))
        return ""


class ManagePostSerializer(serializers.ModelSerializer):
    cover_url = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = "__all__"
        read_only_fields = ("cover", "created_at", "updated_at")

    def get_cover_url(self, obj):
        return media_url(obj.cover, self.context.get("request"))

    def validate(self, attrs):
        for lang in LANGS:
            key = f"body_html_{lang}"
            if key in attrs:
                attrs[key] = sanitize(attrs[key] or "")
                excerpt_key = f"excerpt_{lang}"
                current = attrs.get(excerpt_key, getattr(self.instance, excerpt_key, "") if self.instance else "")
                if not current:
                    text = " ".join(to_text(attrs[key]).split())
                    attrs[excerpt_key] = (text[:197] + "…") if len(text) > 200 else text
        return super().validate(attrs)
