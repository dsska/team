from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "status", "is_published", "created_at")
    list_filter = ("status", "is_published")
    search_fields = ("name", "description")
    raw_id_fields = ("owner",)
    filter_horizontal = ("participants", "required_skills")
