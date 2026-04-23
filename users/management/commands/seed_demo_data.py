from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from projects.models import Project

User = get_user_model()

DEMO_PASSWORD = "DemoPass123!"

DEMO_USERS = [
    {
        "email": "alice.demo@example.com",
        "name": "Алиса",
        "surname": "Иванова",
        "about": "Демо-пользователь для ревью.",
        "phone": "+79001234567",
        "github_url": "https://github.com/alice-demo",
        "project": {
            "name": "Учебный проект «Каталог API»",
            "description": "Демо-проект Алисы для проверки списка и карточки.",
        },
    },
    {
        "email": "bob.demo@example.com",
        "name": "Борис",
        "surname": "Петров",
        "about": "Второй демо-пользователь.",
        "phone": "+79007654321",
        "github_url": "https://github.com/bob-demo",
        "project": {
            "name": "Мини-сервис уведомлений",
            "description": "Демо-проект Бориса.",
        },
    },
    {
        "email": "carol.demo@example.com",
        "name": "Каролина",
        "surname": "Сидорова",
        "about": "Третий демо-пользователь.",
        "phone": "",
        "github_url": "",
        "project": {
            "name": "Лендинг команды",
            "description": "Демо-проект Каролины.",
        },
    },
]


class Command(BaseCommand):
    help = (
        "Создаёт несколько демо-пользователей с паролем "
        f"{DEMO_PASSWORD!r} и по одному опубликованному проекту у каждого."
    )

    def handle(self, *args, **options):
        created_users = 0
        created_projects = 0
        for row in DEMO_USERS:
            user, u_created = User.objects.get_or_create(
                email=row["email"],
                defaults={
                    "name": row["name"],
                    "surname": row["surname"],
                    "about": row["about"],
                    "phone": row["phone"],
                    "github_url": row["github_url"],
                },
            )
            if u_created:
                user.set_password(DEMO_PASSWORD)
                user.save()
                created_users += 1
            else:
                self.stdout.write(f"Пользователь уже есть: {row['email']}")

            pdata = row["project"]
            proj, p_created = Project.objects.get_or_create(
                owner=user,
                name=pdata["name"],
                defaults={
                    "description": pdata["description"],
                    "is_published": True,
                },
            )
            if p_created:
                created_projects += 1
            else:
                self.stdout.write(f"  Проект уже есть: {proj.name}")

        self.stdout.write(
            self.style.SUCCESS(
                f"Готово. Создано пользователей: {created_users}, "
                f"проектов: {created_projects}. Пароль для новых: {DEMO_PASSWORD}",
            ),
        )
