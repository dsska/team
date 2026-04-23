FROM python:3.12-slim-bookworm

WORKDIR /app

# При обрывах TLS к pypi.org можно собрать с другим индексом, например:
# docker compose build --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ARG PIP_INDEX_URL=https://pypi.org/simple

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        libpq5 \
        netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# Обновление pip убрано: лишний запрос к индексу; образ уже содержит актуальный pip.
RUN pip install --no-cache-dir --retries 15 --timeout 120 \
    -i "${PIP_INDEX_URL}" \
    -r requirements.txt

COPY . .
RUN chmod +x docker/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["docker/entrypoint.sh"]
