from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("list/", views.project_list, name="project_list"),
    path("favorites/", views.favorite_list, name="favorite_list"),
    path("create-project/", views.project_create, name="project_create"),
    path(
        "skills/", views.project_skill_autocomplete, name="project_skill_autocomplete"
    ),
    path(
        "<int:project_id>/skills/add/",
        views.project_skill_add,
        name="project_skill_add",
    ),
    path(
        "<int:project_id>/skills/<int:skill_id>/remove/",
        views.project_skill_remove,
        name="project_skill_remove",
    ),
    path("<int:project_id>/", views.project_detail, name="project_detail"),
    path("<int:project_id>/edit/", views.project_edit, name="project_edit"),
    path("<int:project_id>/complete/", views.project_complete, name="project_complete"),
    path(
        "<int:project_id>/toggle-participate/",
        views.toggle_participate,
        name="toggle_participate",
    ),
    path(
        "<int:project_id>/toggle-favorite/",
        views.toggle_favorite,
        name="toggle_favorite",
    ),
]
