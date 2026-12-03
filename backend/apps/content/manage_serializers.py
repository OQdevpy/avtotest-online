"""Shef uchun kontent serializerlari.

Bu yerda til **yig'ilmaydi** — shef uchala ustunni (`*_uz`, `*_ru`, `*_cry`)
o'zi tahrirlaydi, shuning uchun hammasi ochiq keladi va yoziladi.
`common.lang.TranslatedField` ataylab ishlatilmaydi.
"""

from pathlib import Path

from rest_framework import serializers

from .media import IMAGE_SUFFIXES, media_path, normalize_media_path
from .rich import sanitize, to_text

from .models import (
    Answer,
    Blits,
    BlitsQuestion,
    Lesson,
    Question,
    Section,
    Ticket,
    TicketQuestion,
)


class ManageSectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = "__all__"


class ManageLessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = "__all__"
        # Banner faqat `manage/lessons/{id}/banner/` orqali (WebP'ga o'giriladi)
        read_only_fields = ("banner",)


class ManageAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = "__all__"


class ManageQuestionSerializer(serializers.ModelSerializer):
    answers = ManageAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = "__all__"

    def validate_explanation_image(self, value):
        """Boshqa savoldan nusxalangan rasm yo'li: `images/...` yoki to'liq havola.

        Fayl serverda bo'lishi shart — aks holda ilovada rasm bo'sh chiqadi.
        """
        rel = normalize_media_path(value)
        if not rel:
            return ""
        if self.instance is not None and rel == self.instance.explanation_image:
            return rel  # o'zgarmagan (eski qiymat) — tekshirmaymiz
        path = Path(rel)
        if path.is_absolute() or ".." in path.parts or path.suffix.lower() not in IMAGE_SUFFIXES:
            raise serializers.ValidationError(
                "Rasm yo'li noto'g'ri. Masalan: images/q12_izoh_ab12cd.webp")
        if not media_path(rel).is_file():
            raise serializers.ValidationError(f"Serverda bunday rasm yo'q: {rel}")
        return rel

    def validate(self, attrs):
        # Formatlangan izoh tozalanadi va oddiy matni eski maydonga yoziladi —
        # HTML'ni ko'rsata olmaydigan ilovalar (eski mobil, desktop) matnni ko'radi.
        for lang in ("uz", "ru", "cry"):
            key = f"explanation_html_{lang}"
            if key in attrs:
                clean = sanitize(attrs[key] or "")
                attrs[key] = clean
                if clean or f"explanation_{lang}" not in attrs:
                    attrs[f"explanation_{lang}"] = to_text(clean)
        return super().validate(attrs)


class ManageTicketQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketQuestion
        fields = ("id", "question", "order")


class ManageTicketSerializer(serializers.ModelSerializer):
    items = ManageTicketQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = ("id", "number", "is_pro", "items")


class ManageBlitsQuestionSerializer(serializers.ModelSerializer):
    """Blits ichidagi savol bog'lanishi.

    `blits` maydoni yozish uchun ochiq — admin-panel bitta so'rov bilan qaysi
    blitsga qaysi savol tegishli ekanini bildiradi (`manage/blits-questions/`).
    """

    class Meta:
        model = BlitsQuestion
        fields = ("id", "blits", "question", "order")


class ManageBlitsSerializer(serializers.ModelSerializer):
    items = ManageBlitsQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Blits
        fields = ("id", "name_uz", "name_ru", "name_cry", "order", "is_active", "items")


class ReorderSerializer(serializers.Serializer):
    """Drag-and-drop tartibi — ro'yxatdagi o'rin `order` ga aylanadi."""

    ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)
