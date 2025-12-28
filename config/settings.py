from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR: Path = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env", override=True)

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY: str = os.getenv("SECRET_KEY", "insecure-dev-key")

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG: bool = os.getenv("DEBUG", False) == True

ALLOWED_HOSTS: list[str] = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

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
LANGUAGE_CODE = "en-us"

TIME_ZONE = "Asia/Yekaterinburg"

USE_I18N = True

USE_TZ = True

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

AUTH_CODE_TTL_SECONDS: int = int(os.getenv("AUTH_CODE_TTL_SECONDS", "300"))
RETURN_DEBUG_AUTH_CODE: bool = os.getenv("RETURN_DEBUG_AUTH_CODE", False) == True

SMSAERO_BASE_URL: str = os.getenv("SMSAERO_BASE_URL", "https://gate.smsaero.ru/v2")
SMSAERO_EMAIL: str = os.getenv("SMSAERO_EMAIL", "")
SMSAERO_API_KEY: str = os.getenv("SMSAERO_API_KEY", "")
SMSAERO_SIGN: str = os.getenv("SMSAERO_SIGN", "SMS Aero")
SMSAERO_USE_REAL_SENDING: bool = os.getenv("SMSAERO_USE_REAL_SENDING", False) == True
SMSAERO_TEST_AUTH_ON_START: bool = os.getenv("SMSAERO_TEST_AUTH_ON_START", False) == True

# Redis
CACHE_ENABLED = True

REDIS_URL = os.getenv("REDIS_URL",)

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': os.getenv('REDIS_URL', REDIS_URL),
    }
}

# Celery
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", os.getenv("REDIS_URL", REDIS_URL))

CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", CELERY_BROKER_URL)

CELERY_TIMEZONE = "Asia/Yekaterinburg"

CELERY_TASK_TRACK_STARTED = True

CELERY_TASK_TIME_LIMIT = 30 * 60

CELERY_BEAT_SCHEDULE = {
    "send-due-habit-reminders-every-minute": {
        "task": "habits.tasks.send_due_habit_reminders",
        "schedule": 60.0,
        "args": (),
    },
}