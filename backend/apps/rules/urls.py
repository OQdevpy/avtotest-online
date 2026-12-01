from django.urls import path

from . import views

urlpatterns = [
    path("signs/", views.SignGroupListView.as_view(), name="rules-signs"),
    path("text/", views.RuleTextView.as_view(), name="rules-text"),
    path("cheatsheets/", views.CheatSheetListView.as_view(), name="rules-cheatsheets"),
]
