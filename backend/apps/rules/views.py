from django.db.models import Prefetch
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics

from common.lang import LangSerializerContextMixin

from .models import CheatSheet, MarkingGroup, RoadMarking, RoadSign, RuleChapter, SignGroup
from .serializers import (
    CheatSheetSerializer, MarkingGroupSerializer, RuleChapterSerializer, SignGroupSerializer,
)

LANG = OpenApiParameter("lang", str, description="uz | kr | ru")


@extend_schema(tags=["rules"], parameters=[LANG])
class SignGroupListView(LangSerializerContextMixin, generics.ListAPIView):
    """Yo'l belgilari: guruhlar va ularning belgilari (rasm bo'lmasa image_url = null)."""

    serializer_class = SignGroupSerializer
    pagination_class = None

    def get_queryset(self):
        return SignGroup.objects.prefetch_related(
            Prefetch("signs", queryset=RoadSign.objects.order_by("order", "id"))
        ).order_by("order", "num")


@extend_schema(tags=["rules"], parameters=[LANG])
class MarkingGroupListView(LangSerializerContextMixin, generics.ListAPIView):
    """Yo'l chiziqlari: guruhlar (yotiq / tik) va chiziqlar (rasm bo'lmasa image_url = null)."""

    serializer_class = MarkingGroupSerializer
    pagination_class = None

    def get_queryset(self):
        return MarkingGroup.objects.prefetch_related(
            Prefetch("markings", queryset=RoadMarking.objects.order_by("order", "id"))
        ).order_by("order", "num")


@extend_schema(tags=["rules"], parameters=[LANG])
class RuleTextView(LangSerializerContextMixin, generics.ListAPIView):
    """Yo'l harakati qoidalari matni: boblar va bandlar."""

    serializer_class = RuleChapterSerializer
    pagination_class = None

    def get_queryset(self):
        return RuleChapter.objects.prefetch_related("items").order_by("order", "num")


@extend_schema(tags=["rules"], parameters=[LANG])
class CheatSheetListView(LangSerializerContextMixin, generics.ListAPIView):
    """Shpargalkalar: tez-tez so'raladigan raqamlar jadvallari."""

    serializer_class = CheatSheetSerializer
    pagination_class = None

    def get_queryset(self):
        return CheatSheet.objects.filter(is_active=True).order_by("order", "id")
