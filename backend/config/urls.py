import mimetypes

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.decorators.cache import cache_control
from django.views.static import serve as serve_static


# python:slim image'da /etc/mime.types yo'q — busiz .webp/.m4a
# `application/octet-stream` bo'lib ketadi.
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mp4", ".m4a")

# Media (rasm/audio) — mijozda uzoq HTTP-kesh (30 kun), qayta so'ralmaydi.
@cache_control(public=True, max_age=60 * 60 * 24 * 30)
def serve_media(request, path):
    return serve_static(request, path, document_root=settings.MEDIA_ROOT)
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from common.tunnel import tunnel, tunnel_key
from common.views import privacy_policy
from apps.payments.calllist import CallListView
from apps.payments.dashboard import DashboardView
from apps.releases import desktop_views

api_v1 = [
    # Web ilovalar uchun shifrlangan kanal (common/tunnel.py)
    path("s/", tunnel, name="tunnel"),
    path("s/key/", tunnel_key, name="tunnel-key"),
    path("auth/", include("apps.accounts.urls")),
    path("auth/", include("apps.telegramauth.urls")),
    path("teacher/", include("apps.accounts.teacher_urls")),
    path("manage/", include("apps.accounts.manage_urls")),
    path("manage/", include("apps.content.manage_urls")),
    path("manage/", include("apps.billing.urls")),
    path("", include("apps.content.urls")),
    path("exams/", include("apps.exams.urls")),
    path("progress/", include("apps.progress.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("payments/", include("apps.payments.urls")),
    path("app/", include("apps.releases.urls")),
    path("slides/", include("apps.promo.urls")),
    path("rules/", include("apps.rules.urls")),
    path("posts/", include("apps.posts.urls")),
    path("manage/", include("apps.posts.manage_urls")),
    path("manage/rules/", include("apps.rules.manage_urls")),
    path("manage/dashboard/", DashboardView.as_view(), name="manage-dashboard"),
    path("manage/call-list/", CallListView.as_view(), name="manage-call-list"),
    path("manage/desktop/", desktop_views.DesktopStatusView.as_view(), name="manage-desktop"),
    path("manage/desktop/blockmap/", desktop_views.DesktopBlockmapView.as_view(),
         name="manage-desktop-blockmap"),
    path("manage/desktop/uploads/", desktop_views.DesktopUploadStartView.as_view(),
         name="manage-desktop-upload"),
    path("manage/desktop/uploads/<str:upload_id>/chunk/", desktop_views.DesktopUploadChunkView.as_view(),
         name="manage-desktop-chunk"),
    path("manage/desktop/uploads/<str:upload_id>/finish/", desktop_views.DesktopUploadFinishView.as_view(),
         name="manage-desktop-finish"),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("privacy/", privacy_policy),   # App Store/Play maxfiylik siyosati
    path("api/v1/", include(api_v1)),
    # OpenAPI
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

# Savol rasmlari. Docker'da oldida nginx bo'lmagani uchun media DEBUG=False
# rejimida ham shu yerdan uzatiladi.
_media_prefix = settings.MEDIA_URL.lstrip("/")
urlpatterns += [
    re_path(rf"^{_media_prefix}(?P<path>.*)$", serve_media),
]
