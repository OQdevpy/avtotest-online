"""Admin panel: desktop ilova versiyasini bo'laklab yuklash (faqat shef)."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from common.permissions import CanManageDesktop

from . import desktop


def _error(exc):
    return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=["manage"])
class DesktopStatusView(APIView):
    """Har ilova uchun serverdagi versiya va yuklash tarixi."""

    permission_classes = [CanManageDesktop]

    def get(self, request):
        return Response(desktop.status())


@extend_schema(tags=["manage"])
class DesktopUploadStartView(APIView):
    """`{app, file_name, size}` -> `{upload_id, version, chunk_size}`."""

    permission_classes = [CanManageDesktop]
    parser_classes = [JSONParser]

    def post(self, request):
        try:
            data = desktop.start_upload(str(request.data.get("app", "")),
                                        str(request.data.get("file_name", "")),
                                        int(request.data.get("size") or 0))
        except (desktop.DesktopError, ValueError) as exc:
            return _error(exc)
        return Response(data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["manage"])
class DesktopUploadChunkView(APIView):
    """multipart `{offset, chunk}` — bo'laklar ketma-ket, 20 MB dan."""

    permission_classes = [CanManageDesktop]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, upload_id):
        chunk = request.FILES.get("chunk")
        if chunk is None:
            return _error("Bo'lak yo'q.")
        try:
            received = desktop.add_chunk(upload_id, int(request.data.get("offset", -1)), chunk)
        except (desktop.DesktopError, ValueError) as exc:
            return _error(exc)
        return Response({"received": received})


@extend_schema(tags=["manage"])
class DesktopUploadFinishView(APIView):
    """Faylni tekshirib e'lon qiladi: `latest.yml` yoziladi."""

    permission_classes = [CanManageDesktop]

    def post(self, request, upload_id):
        try:
            release = desktop.finish(upload_id, request.user)
        except desktop.DesktopError as exc:
            return _error(exc)
        return Response({"app": release.app, "version": release.version,
                         "file_name": release.file_name, "size": release.size})


@extend_schema(tags=["manage"])
class DesktopBlockmapView(APIView):
    """multipart `{app, version, file}` — yuklangan versiyaning `.blockmap` fayli."""

    permission_classes = [CanManageDesktop]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            return _error("Fayl yo'q.")
        try:
            name = desktop.save_blockmap(str(request.data.get("app", "")),
                                         str(request.data.get("version", "")), upload)
        except desktop.DesktopError as exc:
            return _error(exc)
        return Response({"file_name": name})
