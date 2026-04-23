from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("list/", views.participants_list, name="participants_list"),
    path(
        "skills/autocomplete/",
        views.user_skill_autocomplete,
        name="user_skill_autocomplete",
    ),
    path("<int:user_id>/skills/add/", views.user_skill_add, name="user_skill_add"),
    path(
        "<int:user_id>/skills/<int:skill_id>/remove/",
        views.user_skill_remove,
        name="user_skill_remove",
    ),
    path("<int:user_id>/", views.user_profile, name="user_profile"),
    path("edit-profile/", views.edit_profile, name="edit_profile"),
    path("change-password/", views.change_password, name="change_password"),
]
