from django.contrib.auth.models import AbstractUser
from django.db import models


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class User(AbstractUser):
    email = models.EmailField("email", unique=True)
    name = models.CharField(max_length=150)
    surname = models.CharField(max_length=150)
    about = models.TextField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    github_url = models.URLField(blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    skills = models.ManyToManyField(
        Skill,
        blank=True,
        related_name="skilled_users",
    )
    favorites = models.ManyToManyField(
        "projects.Project",
        blank=True,
        related_name="favorited_by_users",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    def save(self, *args, **kwargs):
        self.username = self.email
        super().save(*args, **kwargs)

    @property
    def github_link_href(self):
        url = (self.github_url or "").strip()
        if not url:
            return ""
        if url.startswith(("http://", "https://")):
            return url
        return f"https://{url}"

    def __str__(self):
        return f"{self.name} {self.surname} <{self.email}>"
