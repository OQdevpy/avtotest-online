"""Shef (React admin): Qoidalar bo'limini to'liq boshqarish.

    manage/rules/groups/      — belgilar guruhlari
    manage/rules/signs/       — belgilar (+ {id}/image/ rasm yuklash/o'chirish)
    manage/rules/chapters/    — YHQ boblari (+ tushuntirish matni)
    manage/rules/items/       — YHQ bandlari (+ reorder/)
    manage/rules/cheatsheets/ — shpargalkalar

Matn maydonlari CKEditor HTML'i bo'lishi mumkin — saqlashdan oldin tozalanadi.
"""

import uuid

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from common.permissions import IsAdminRole

from .models import CheatSheet, RoadSign, RuleChapter, RuleItem, SignGroup, SIGN_IMAGE_EXT
from django.core.files.storage import default_storage

from .cheat_images import ImageError, save_upload
from .rich import clean_rich

LANGS = ("uz", "ru", "cry")


class RichCleanMixin:
    rich_fields: tuple = ()

    def validate(self, attrs):
        for base in self.rich_fields:
            for lang in LANGS:
                key = f"{base}_{lang}"
                if key in attrs:
                    attrs[key] = clean_rich(attrs[key])
        return super().validate(attrs)


class GroupSerializer(RichCleanMixin, serializers.ModelSerializer):
    rich_fields = ("intro",)
    sign_count = serializers.IntegerField(source="signs.count", read_only=True)

    class Meta:
        model = SignGroup
        fields = "__all__"


class SignSerializer(RichCleanMixin, serializers.ModelSerializer):
    rich_fields = ("description",)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = RoadSign
        fields = "__all__"
        read_only_fields = ("image",)

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url


class ItemSerializer(RichCleanMixin, serializers.ModelSerializer):
    rich_fields = ("text",)

    class Meta:
        model = RuleItem
        fields = "__all__"


class ChapterSerializer(RichCleanMixin, serializers.ModelSerializer):
    rich_fields = ("guide",)
    item_count = serializers.IntegerField(source="items.count", read_only=True)

    class Meta:
        model = RuleChapter
        fields = "__all__"


class CheatSheetSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheatSheet
        fields = "__all__"

    def validate_sections(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Ro'yxat bo'lishi kerak.")
        for sec in value:
            if not isinstance(sec, dict) or not isinstance(sec.get("rows", []), list):
                raise serializers.ValidationError("Har bo'lim: {title, rows: [...]}.")
        return value


class _Base(viewsets.ModelViewSet):
    permission_classes = (IsAdminRole,)
    pagination_class = None


class GroupViewSet(_Base):
    serializer_class = GroupSerializer
    queryset = SignGroup.objects.all().order_by("order", "num")


class SignViewSet(_Base):
    serializer_class = SignSerializer

    def get_queryset(self):
        qs = RoadSign.objects.select_related("group").order_by("order", "id")
        group = self.request.query_params.get("group")
        return qs.filter(group_id=group) if group else qs

    @extend_schema(request=None, responses={200: None})
    @action(detail=True, methods=["post", "delete"], parser_classes=[MultiPartParser])
    def image(self, request, pk=None):
        sign = self.get_object()
        if request.method == "DELETE":
            if sign.image:
                sign.image.delete(save=False)
            sign.image_credit = ""
        else:
            file = request.data.get("file")
            if not file:
                raise ValidationError({"file": "Fayl yuborilmadi."})
            ext = file.name.rsplit(".", 1)[-1].lower()
            if ext not in SIGN_IMAGE_EXT:
                raise ValidationError({"file": f"Ruxsat etilgan: {', '.join(SIGN_IMAGE_EXT)}"})
            if sign.image:
                sign.image.delete(save=False)
            # Har yuklashda yangi nom (3.1-a1b2c3d4.png): manzil o'zgaradi, shuning uchun
            # admin, ilova va saytda eski rasm keshdan chiqib qolmaydi
            # (nginx /media/ ni 30 kun keshlaydi, ilovalar rasmni manzil bo'yicha saqlaydi).
            sign.image.save(f"{sign.code}-{uuid.uuid4().hex[:8]}.{ext}", file, save=False)
            sign.image_credit = request.data.get("credit", "")[:255]
        sign.save(update_fields=["image", "image_credit"])
        return Response(self.get_serializer(sign).data)


class ChapterViewSet(_Base):
    serializer_class = ChapterSerializer
    queryset = RuleChapter.objects.all().order_by("order", "num")


class ItemViewSet(_Base):
    serializer_class = ItemSerializer

    def get_queryset(self):
        qs = RuleItem.objects.all().order_by("order", "id")
        chapter = self.request.query_params.get("chapter")
        return qs.filter(chapter_id=chapter) if chapter else qs

    @action(detail=False, methods=["post"])
    def reorder(self, request):
        ids = request.data.get("ids") or []
        rows = {o.pk: o for o in RuleItem.objects.filter(pk__in=ids)}
        if len(rows) != len(ids):
            return Response({"ids": "Topilmadi"}, status=status.HTTP_400_BAD_REQUEST)
        for pos, pk in enumerate(ids):
            rows[pk].order = pos + 1
        with transaction.atomic():
            RuleItem.objects.bulk_update(rows.values(), ["order"])
        return Response({"ids": ids})


class CheatSheetViewSet(_Base):
    serializer_class = CheatSheetSerializer
    queryset = CheatSheet.objects.all().order_by("order", "id")

    @extend_schema(request=None, responses={201: None})
    @action(detail=False, methods=["post"], parser_classes=[MultiPartParser])
    def upload(self, request):
        """Qator uchun izoh rasmini yuklaydi: {"src": "cheats/..", "url": "https://.."}."""
        file = request.data.get("file")
        if not file:
            raise ValidationError({"file": "Fayl yuborilmadi."})
        try:
            src = save_upload(file.read())
        except ImageError as exc:
            raise ValidationError({"file": str(exc)}) from exc
        url = request.build_absolute_uri(default_storage.url(src))
        return Response({"src": src, "url": url}, status=status.HTTP_201_CREATED)
