from django.urls import path

from . import views

urlpatterns = [
    path("signs/", views.SignGroupListView.as_view(), name="rules-signs"),
    path("markings/", views.MarkingGroupListView.as_view(), name="rules-markings"),
    path("text/", views.RuleTextView.as_view(), name="rules-text"),
    path("cheatsheets/", views.CheatSheetListView.as_view(), name="rules-cheatsheets"),
]
