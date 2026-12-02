from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"posts", views.ManagePostViewSet, basename="manage-post")

urlpatterns = router.urls + [
    path("rich-image/", views.RichImageUploadView.as_view(), name="manage-rich-image"),
]
