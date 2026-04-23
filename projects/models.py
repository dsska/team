from django.conf import settings
from django.db import models


class Project(models.Model):
    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Открыт"),
        (STATUS_CLOSED, "Закрыт"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="joined_projects",
        blank=True,
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    github_url = models.URLField(blank=True)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_OPEN,
    )
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    required_skills = models.ManyToManyField(
        "users.Skill",
        blank=True,
        related_name="projects",
    )

    class Meta:
        ordering = ["-created_at"]

    @property
    def github_link_href(self):
        url = (self.github_url or "").strip()
        if not url:
            return ""
        if url.startswith(("http://", "https://")):
            return url
        return f"https://{url}"

    def __str__(self):
        return self.name
