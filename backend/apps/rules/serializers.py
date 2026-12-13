from rest_framework import serializers

from common.lang import DEFAULT_LANG, TranslatedField

from .models import CheatSheet, MarkingGroup, RoadMarking, RoadSign, RuleChapter, RuleItem, SignGroup
from .cheat_images import Resolver
from .rich import render_rich


def _tr(value, lang):
    """{"uz","ru","cry"} lug'atdan tilni tanlaydi (bo'lmasa uz)."""
    if not isinstance(value, dict):
        return value
    return value.get(lang) or value.get(DEFAULT_LANG) or ""


class RichField(TranslatedField):
    """Tarjima + formatlangan matnni (HTML) chiqarish: rasm manzillari to'liq."""

    def to_representation(self, obj):
        return render_rich(super().to_representation(obj), self.context.get("request"))


class RoadSignSerializer(serializers.ModelSerializer):
    name = TranslatedField("name")
    description = RichField("description")
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = RoadSign
        fields = ("id", "code", "name", "description", "image_url", "image_credit")

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url


class SignGroupSerializer(serializers.ModelSerializer):
    name = TranslatedField("name")
    intro = RichField("intro")
    signs = serializers.SerializerMethodField()

    class Meta:
        model = SignGroup
        fields = ("id", "num", "name", "intro", "signs")

    def get_signs(self, obj):
        signs = [s for s in obj.signs.all() if s.is_active]
        return RoadSignSerializer(signs, many=True, context=self.context).data


class RoadMarkingSerializer(RoadSignSerializer):
    class Meta:
        model = RoadMarking
        fields = ("id", "code", "name", "description", "image_url", "image_credit")


class MarkingGroupSerializer(serializers.ModelSerializer):
    name = TranslatedField("name")
    intro = RichField("intro")
    markings = serializers.SerializerMethodField()

    class Meta:
        model = MarkingGroup
        fields = ("id", "num", "name", "intro", "markings")

    def get_markings(self, obj):
        items = [m for m in obj.markings.all() if m.is_active]
        return RoadMarkingSerializer(items, many=True, context=self.context).data


class RuleItemSerializer(serializers.ModelSerializer):
    text = RichField("text")

    class Meta:
        model = RuleItem
        fields = ("num", "text")


class RuleChapterSerializer(serializers.ModelSerializer):
    title = TranslatedField("title")
    guide = RichField("guide")
    items = RuleItemSerializer(many=True, read_only=True)

    class Meta:
        model = RuleChapter
        fields = ("num", "title", "guide", "items")


class CheatSheetSerializer(serializers.ModelSerializer):
    title = TranslatedField("title")
    subtitle = TranslatedField("subtitle")
    sections = serializers.SerializerMethodField()

    class Meta:
        model = CheatSheet
        fields = ("slug", "icon", "title", "subtitle", "bands", "sections")

    def get_sections(self, obj):
        lang = self.context.get("lang", DEFAULT_LANG)
        resolver = self.context.setdefault("_cheat_images", Resolver(self.context.get("request"), lang))
        return [
            {
                "title": _tr(sec.get("title"), lang),
                "rows": [
                    {"value": r.get("value", ""), "unit": _tr(r.get("unit") or "", lang),
                     "label": _tr(r.get("label"), lang), "images": resolver.resolve(r.get("images"))}
                    for r in sec.get("rows", [])
                ],
            }
            for sec in obj.sections or []
        ]
