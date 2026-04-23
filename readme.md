# Team Finder

## О проекте

**Team Finder** — веб-приложение для поиска команды под учебные или pet-проекты: пользователи регистрируются, заполняют профиль и навыки, создают и просматривают проекты, участвуют в них, отмечают избранное и завершённые задачи. Реализованы регистрация и вход по email, редактирование профиля, смена пароля, списки участников с пагинацией и варианты задания с разными шаблонами (`templates_var1` / `templates_var2` / `templates_var3`).

## Стек

- **Backend:** Python 3.10–3.12, Django 5.2, Gunicorn (ставится только из `requirements.txt`), PostgreSQL, Pillow, python-decouple.
- **Frontend:** серверный рендеринг Django-шаблонов, статика (CSS/JS) в каталоге `static/`.
- **Инфраструктура:** Docker / Docker Compose, Nginx (контейнер `gateway`) как reverse proxy и раздача статики и медиа, GitHub Actions (ruff, ruff format, pycodestyle, тесты, сборка и push образов, уведомление в Telegram).

## Переменные окружения (`.env`)

Скопируйте пример и отредактируйте значения:

```bash
cp .env_example .env
```

| Переменная | Назначение |
|------------|------------|
| **SECRET_KEY** | Секретный ключ Django. Желательно сгенерировать (`python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`). Поддерживается старое имя **DJANGO_SECRET_KEY**, если **SECRET_KEY** не задан. |
| **ALLOWED_HOSTS** | Список хостов через запятую (например `localhost,127.0.0.1,web`). Для Docker добавьте имя сервиса приложения (`web`). Поддерживается **DJANGO_ALLOWED_HOSTS**. |
| **TIME_ZONE** | Часовой пояс в формате `Континент/Город` (например `Europe/Moscow`). |
| **DJANGO_DEBUG** | `True` для разработки, `False` на продакшене. |
| **POSTGRES_*** | Имя БД, пользователь, пароль, хост и порт PostgreSQL. В Docker Compose для приложения хост БД подставляется как `db`. |
| **TASK_VERSION** | Вариант задания (`1`, `2` или `3`) — выбор каталога шаблонов. |

Файл `.env` в репозиторий не коммитится.

## Локальная разработка без Nginx

1. Создайте виртуальное окружение и установите зависимости:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Запустите только PostgreSQL, если нужно:

   ```bash
   docker compose up -d db
   ```

   В `.env` укажите `POSTGRES_HOST=localhost` и согласованные `POSTGRES_*`.

3. Миграции и демо-данные (несколько пользователей и по одному проекту — для ревью):

   ```bash
   python manage.py migrate
   python manage.py seed_demo_data
   ```

   Логины вида `alice.demo@example.com` (см. вывод команды); пароль для созданных учёток: **`DemoPass123!`**.

4. Сервер разработки:

   ```bash
   python manage.py runserver
   ```

   Сайт: [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Запуск в Docker (БД + приложение + Nginx)

Полный стек: **db** (PostgreSQL), **web** (Django + Gunicorn), **gateway** (Nginx).

- Том **`pg_data`** — данные PostgreSQL.
- Том **`static`** — собранная статика (`collectstatic`) и файлы для отдачи Nginx по `/static/`.
- Том **`media`** — загрузки пользователей (`/media/`).

```bash
cp .env_example .env
docker compose up --build -d
docker compose exec web python manage.py seed_demo_data
```

Сайт открывается **через Nginx (gateway)**, не напрямую у Gunicorn:

- [http://127.0.0.1](http://127.0.0.1) или [http://localhost](http://localhost) — порт **80**
- [http://127.0.0.1:8080](http://127.0.0.1:8080) — запасной проброс **8080** (если 80 занят или не открывается)

Адрес **http://localhost:8000** с хоста **не** подойдёт: контейнер `web` не публикует порт 8000 наружу, только `gateway` публикует 80/8080.

Используйте **http**, не **https** (сертификата нет).

Nginx: `server_tokens off`, `client_max_body_size 10M`, `proxy_set_header Host $http_host;`, раздача `/static/` и `/media/`.

В `docker-compose.yml` для сборки `web` по умолчанию задано зеркало индекса **Tsinghua** (реже рвётся TLS, чем прямой `pypi.org`). Вернуть официальный PyPI: в `web.build.args` укажите `PIP_INDEX_URL: https://pypi.org/simple`.

Если всё равно ошибки **`SSL: UNEXPECTED_EOF_WHILE_READING`**, попробуйте другую сеть или сборку с явным аргументом:

```bash
docker compose build --no-cache --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple web
```

## Качество кода и pre-commit

Дополнительные инструменты в `requirements-dev.txt`: **ruff** и **pycodestyle**. Длина строки в `pyproject.toml` и `.pycodestyle` задана **100** символов (в духе PEP 8 с допуском ревью).

Установка хуков перед коммитами:

```bash
pip install pre-commit
pre-commit install
```

## GitHub Actions

Файл `.github/workflows/main.yml`:

- Запускается при **push и pull_request во все ветки**: линтеры и тесты.
- Сборка и **push образов на Docker Hub** — только при **push в `main` или `master`**.
- Имя пользователя Docker Hub берётся из секрета **`DOCKERHUB_USERNAME`**, пароль/токен — **`DOCKERHUB_TOKEN`**.
- Тесты бэкенда выполняются на **matrix** Python **3.10, 3.11, 3.12**.
- После успешной публикации образов отправляется сообщение в **Telegram** (секреты **`TELEGRAM_TOKEN`**, **`TELEGRAM_TO`**), в тексте указываются автор push, сообщение коммита и ссылка на коммит.

Образы: **`${{ secrets.DOCKERHUB_USERNAME }}/team-finder:latest`** (приложение) и **`.../team-finder-gateway:latest`** (Nginx).

---

Если способ развёртывания изменится, обновите этот файл для ревьюера.
