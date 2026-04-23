from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import Skill, User


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("email",)
    list_display = ("email", "name", "surname", "is_staff")
    search_fields = ("email", "name", "surname")
    readonly_fields = ("username", "last_login", "date_joined")

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return ("last_login", "date_joined")
        return self.readonly_fields

    def save_model(self, request, obj, form, change):
        obj.username = obj.email
        super().save_model(request, obj, form, change)

    fieldsets = (
        (None, {"fields": ("email", "username", "password")}),
        (
            "Профиль",
            {"fields": ("name", "surname", "about", "phone", "github_url", "avatar")},
        ),
        (
            "Права",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Даты", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "name", "surname", "password1", "password2"),
            },
        ),
    )
    raw_id_fields = ("favorites",)
    filter_horizontal = ("groups", "user_permissions", "skills")
