import random
import string
from typing import Any

from django.core.cache import cache


def generate_invite_code() -> str:
    """
    Генерирование 6-символьного пригласительного кода.
    """
    alphabet: str = string.ascii_letters + string.digits
    return "".join(random.choice(alphabet) for _ in range(6))


def profile_cache_key(user_id: int) -> str:
    """
    Формирует ключ кеша для профиля пользователя.
    """
    return f"users:profile:{user_id}"


def smsaero_health_cache_key() -> str:
    """
    Формирует ключ кеша для статуса healthcheck SMS Aero.
    """
    return "smsaero:health:last"


def cache_get(key: str) -> Any:
    """
    Унифицированное получение из кеша.
    """
    return cache.get(key)


def cache_set(key: str, value: Any, timeout: int | None = None) -> None:
    """
    Унифицированная запись в кеш.
    """
    cache.set(key, value, timeout=timeout)


def cache_delete(key: str) -> None:
    """
    Унифицированное удаление из кеша.
    """
    cache.delete(key)
