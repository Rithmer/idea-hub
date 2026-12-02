"""Именованные маршруты каталога идей."""
from django.urls import path

from . import views


app_name = "catalog"


urlpatterns = [
    path("", views.IdeaListView.as_view(), name="ideas"),
    path("available/", views.available_ideas, name="available"),
    path("mine/", views.MyIdeasView.as_view(), name="my_ideas"),
    path("selected/", views.selected_ideas, name="selected"),
    path("authors/", views.authors, name="authors"),
    path("statistics/", views.statistics, name="statistics"),
    path("create/", views.IdeaCreateView.as_view(), name="idea_create"),
    path("<int:idea_id>/", views.IdeaDetailView.as_view(), name="idea_detail"),
    path("<int:idea_id>/edit/", views.IdeaUpdateView.as_view(), name="idea_edit"),
    path("<int:idea_id>/select/", views.idea_select, name="idea_select"),
    path("<int:idea_id>/release/", views.idea_release, name="idea_release"),
]
