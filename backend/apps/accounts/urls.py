from django.urls import path
from rest_framework_simplejwt.views import TokenVerifyView

from . import views
from .panel_login import PanelLoginView, PanelPasswordView

urlpatterns = [
    path("register/", views.UpdateRequiredView.as_view(), name="register"),
    # Faqat do'kon tekshiruvi hisobi; qolganlarga update_required (views.ReviewLoginView)
    path("login/", views.ReviewLoginView.as_view(), name="login"),
    # Admin panel: telefon + parol (faqat shef va operator)
    path("panel-login/", PanelLoginView.as_view(), name="panel-login"),
    path("panel-password/", PanelPasswordView.as_view(), name="panel-password"),
    path("guest/", views.GuestView.as_view(), name="guest"),
    path("login-code/", views.AccessCodeLoginView.as_view(), name="login-code"),
    path("social/", views.UpdateRequiredView.as_view(), name="social-login"),
    path("token/refresh/", views.DeviceAwareTokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("devices/", views.DeviceListView.as_view(), name="device-list"),
    path("devices/<int:pk>/", views.DeviceDeleteView.as_view(), name="device-delete"),
    path("token/verify/", TokenVerifyView.as_view(), name="token-verify"),
    path("me/", views.MeView.as_view(), name="me"),
    path("me/avatar/", views.AvatarView.as_view(), name="me-avatar"),
    path("change-password/", views.UpdateRequiredView.as_view(), name="change-password"),
]
