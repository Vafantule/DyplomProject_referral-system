FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=on

WORKDIR /app

# Системные зависимости
RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential curl libpq-dev ca-certificates gcc && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Устанавливаем pipenv для установки зависимостей из Pipfile.lock
RUN pip install --no-cache-dir pipenv

# Копируем только файлы зависимостей для кеша слоёв
COPY Pipfile Pipfile.lock ./

# Ставим зависимости в системный python (без виртуального окружения)
RUN PIPENV_VENV_IN_PROJECT=0 pipenv install --system --deploy

# Копируем весь код в образ
COPY . /app

EXPOSE 8000

# Проверяем работоспособности веб-сервиса
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=5 \
  CMD curl --fail --silent --show-error http://127.0.0.1:8000/swagger/ || exit 1
