from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR: Path = Path(__file__).resolve().parent.parent

ENV: str = os.getenv("ENV", "dev").strip().lower()

ENV_FILE_BY_NAME: dict[str, str] = {"dev": ".env.dev", "production": ".env.prod"}

env_filename: str = ENV_FILE_BY_NAME.get(ENV, ".env")

load_dotenv(BASE_DIR / env_filename, override=True)
load_dotenv(BASE_DIR / ".env", override=False)

# Хелперы парсинга env
def env_str(name: str, default: str = "") -> str:
    """
    Безопасное преобразование переменной окружения в строку.
    """
    return str(os.getenv(name, default))


def env_int(name: str, default: int) -> int:
    """
    Безопасное преобразование переменной окружения в число.
    """
    value: str = str(os.getenv(name, str(default)))
    try:
        return int(value)
    except ValueError:
        return default


def env_list(name: str, default: str = "") -> list[str]:
    """
    Безопасное преобразование переменной окружения в список строк.
    """
    value: str = str(os.getenv(name, default))
    items: list[str] = [element.strip() for element in value.split(",")] if value else []
    return [element for element in items if element]


def env_bool(name: str, default: bool = False) -> bool:
    """
    Безопасное преобразование переменной окружения в логическое значение (True/False).
    """
    value: str = str(os.getenv(name, str(default)))
    return value.strip().lower() in ("1", "true", "yes", "y", "on")

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY: str = env_str("SECRET_KEY", "insecure-dev-key")

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG: bool = env_bool("DEBUG", False)

ALLOWED_HOSTS: list[str] = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")

# Application definition
INSTALLED_APPS: list[str] = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "drf_spectacular",
    "users",
    "web",
]

MIDDLEWARE: list[str] = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF: str = "config.urls"

TEMPLATES: list[dict[str, object]] = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "web" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION: str = "config.wsgi.application"

# Database
DATABASES: dict[str, dict[str, str]] = {
    "default": {
        "ENGINE": "django.db.backends.postgresql_psycopg2",
        "HOST": os.getenv("DATABASE_HOST", "localhost"),
        "PORT": os.getenv("DATABASE_PORT", default="5432"),
        "NAME": os.getenv("DATABASE_NAME"),
        "USER": os.getenv("DATABASE_USER"),
        "PASSWORD": os.getenv("DATABASE_PASSWORD"),
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS: list[dict[str, str]] = []

# Internationalization
LANGUAGE_CODE: str = env_str("LANGUAGE_CODE", "en-us")

TIME_ZONE: str = env_str("TIME_ZONE", "Asia/Yekaterinburg")

USE_I18N: bool = True

USE_TZ: bool = True

# Static files (CSS, JavaScript, Images)
STATIC_URL: str = "/static/"
STATIC_ROOT: str = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_DIRS: list[str] = []

MEDIA_URL: str= '/media/'
MEDIA_ROOT: str = os.path.join(BASE_DIR, "media")

# Default primary key field type
DEFAULT_AUTO_FIELD: str = "django.db.models.BigAutoField"

AUTH_USER_MODEL: str = "users.User"

# Настройки DRF
REST_FRAMEWORK: dict[str, object] = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

# Настройки spectacular
SPECTACULAR_SETTINGS: dict[str, object] = {
    "TITLE": "Referral System API",
    "DESCRIPTION": "Phone auth + invite codes",
    "VERSION": "1.0.0",
}

# Настройки JWT
SIMPLE_JWT: dict[str, object] = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

AUTH_CODE_TTL_SECONDS: int = env_int("AUTH_CODE_TTL_SECONDS", 300)
RETURN_DEBUG_AUTH_CODE: bool = env_bool("RETURN_DEBUG_AUTH_CODE", False)

SMSAERO_BASE_URL: str = env_str("SMSAERO_BASE_URL", "https://gate.smsaero.ru/v2")
SMSAERO_EMAIL: str = env_str("SMSAERO_EMAIL", "")
SMSAERO_API_KEY: str = env_str("SMSAERO_API_KEY", "")
SMSAERO_SIGN: str = env_str("SMSAERO_SIGN", "SMS Aero")
SMSAERO_USE_REAL_SENDING: bool = env_bool("SMSAERO_USE_REAL_SENDING", False)
SMSAERO_TEST_AUTH_ON_START: bool = env_bool("SMSAERO_TEST_AUTH_ON_START", False)

SMSAERO_DEV_MODE: bool = env_bool("SMSAERO_DEV_MODE", True)
SMSAERO_STRICT_MODE: bool = env_bool("SMSAERO_STRICT_MODE", False)

# Redis
CACHE_ENABLED: bool = env_bool("CACHE_ENABLED", True)

REDIS_URL: str = env_str("REDIS_URL", "")

CACHES: dict[str, dict[str, str]] = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': os.getenv('REDIS_URL', REDIS_URL),
    }
}

# Celery
CELERY_BROKER_URL: str = env_str("CELERY_BROKER_URL", os.getenv("REDIS_URL", REDIS_URL))

CELERY_RESULT_BACKEND: str = env_str("CELERY_RESULT_BACKEND", CELERY_BROKER_URL)

CELERY_TIMEZONE: str = "Asia/Yekaterinburg"

CELERY_TASK_TRACK_STARTED: bool = env_bool("CELERY_TASK_TRACK_STARTED", True)

CELERY_TASK_TIME_LIMIT: int = env_int("CELERY_TASK_TIME_LIMIT", 30 * 60)

CELERY_BEAT_SCHEDULE: dict[str, object] = {
    "send-due-habit-reminders-every-minute": {
        "task": "habits.tasks.send_due_habit_reminders",
        "schedule": 60.0,
        "args": (),
    },
}
