from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.content.media import UnreadableImage, remove_quietly, to_webp, unique_name
from common.lang import LangSerializerContextMixin
from common.permissions import IsAdminRole

from .models import Post
from .serializers import ManagePostSerializer, PostDetailSerializer, PostListSerializer


def _upload(request):
    file = request.data.get("file")
    if not file:
        raise ValidationError({"file": "Fayl yuborilmadi."})
    return file


@extend_schema(tags=["posts"])
class PostListView(LangSerializerContextMixin, generics.ListAPIView):
    """E'lon qilingan maqolalar (tepadagilar birinchi, keyin yangilari)."""

    serializer_class = PostListSerializer

    def get_queryset(self):
        return Post.objects.filter(is_published=True, published_at__lte=timezone.now())


@extend_schema(tags=["posts"])
class PostDetailView(LangSerializerContextMixin, generics.RetrieveAPIView):
    serializer_class = PostDetailSerializer

    def get_queryset(self):
        return Post.objects.filter(is_published=True, published_at__lte=timezone.now())


class ManagePostViewSet(viewsets.ModelViewSet):
    """Shef: maqolalar CRUD + muqova rasm."""

    permission_classes = (IsAdminRole,)
    serializer_class = ManagePostSerializer
    queryset = Post.objects.all()
    pagination_class = None

    @extend_schema(request=None, responses={200: None})
    @action(detail=True, methods=["post", "delete"], parser_classes=[MultiPartParser])
    def cover(self, request, pk=None):
        post = self.get_object()
        if request.method == "DELETE":
            remove_quietly(post.cover)
            post.cover = ""
        else:
            try:
                relative = to_webp(_upload(request), unique_name(f"post{post.pk}"), max_side=1600)
            except UnreadableImage as exc:
                raise ValidationError({"file": str(exc)}) from exc
            remove_quietly(post.cover)
            post.cover = relative
        post.save(update_fields=["cover", "updated_at"])
        return Response(self.get_serializer(post).data)


class RichImageUploadView(APIView):
    """Shef: CKEditor matni ichiga rasm (maqola, qoidalar...). Manzil qaytariladi."""

    permission_classes = (IsAdminRole,)
    parser_classes = (MultiPartParser,)

    @extend_schema(request=None, responses={200: None})
    def post(self, request):
        try:
            relative = to_webp(_upload(request), unique_name("rich"), max_side=1280)
        except UnreadableImage as exc:
            raise ValidationError({"file": str(exc)}) from exc
        path = "/" + settings.MEDIA_URL.strip("/") + "/" + relative
        return Response({"url": request.build_absolute_uri(path), "path": path})
