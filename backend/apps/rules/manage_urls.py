from rest_framework.routers import DefaultRouter

from . import manage

router = DefaultRouter()
router.register(r"groups", manage.GroupViewSet, basename="manage-rules-group")
router.register(r"signs", manage.SignViewSet, basename="manage-rules-sign")
router.register(r"chapters", manage.ChapterViewSet, basename="manage-rules-chapter")
router.register(r"items", manage.ItemViewSet, basename="manage-rules-item")
router.register(r"cheatsheets", manage.CheatSheetViewSet, basename="manage-rules-cheatsheet")
urlpatterns = router.urls
