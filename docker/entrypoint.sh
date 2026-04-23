#!/bin/sh
set -e
echo "Waiting for PostgreSQL..."
i=0
while ! nc -z "${POSTGRES_HOST:-db}" "${POSTGRES_PORT:-5432}"; do
  i=$((i + 1))
  if [ "$i" -gt 60 ]; then
    echo "Postgres did not become ready in time."
    exit 1
  fi
  sleep 1
done
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec gunicorn team_finder.wsgi:application --bind 0.0.0.0:8000 --workers "${GUNICORN_WORKERS:-2}"
