from __future__ import annotations

from datetime import timedelta, datetime
from typing import Any

from celery import shared_task
from django.conf import settings
from django.utils import timezone
from django_redis.exceptions import ConnectionInterrupted
from redis.exceptions import RedisError

from .models import AuthenticationCode
from .sms_aero import SmsAeroClient, SmsAeroError
from .utils import cache_set, smsaero_health_cache_key


@shared_task(name="users.tasks.cleanup_authentication_codes")
def cleanup_authentication_codes() -> dict[str, Any]:
    """
    Периодическая очистка таблицы AuthenticationCode.
    """
    ttl_seconds: int = int(getattr(settings, "AUTH_CODE_TTL_SECONDS", 300))
    cutoff: datetime = timezone.now() - timedelta(seconds=ttl_seconds)
    deleted_used, _ = AuthenticationCode.objects.filter(used_at__isnull=False).delete()
    deleted_expired, _ = AuthenticationCode.objects.filter(used_at__isnull=True, created_at__lt=cutoff).delete()

    return {"deleted_used": int(deleted_used), "deleted_expired": int(deleted_expired)}


@shared_task(name="users.tasks.smsaero_healthcheck")
def smsaero_healthcheck() -> dict[str, Any]:
    """
    Периодическая задача healthcheck SMS Aero.
    """
    enabled: bool = bool(getattr(settings, "SMSAERO_HEALTHCHECK_ENABLED", True))
    key: str = smsaero_health_cache_key()

    if not enabled:
        result: dict[str, Any] = {"ok": True, "skipped": True, "reason": "SMSAERO_HEALTHCHECK_ENABLED is False"}
        try:
            cache_set(key, result, timeout=3600)
        except (ConnectionInterrupted, RedisError):
            pass
        return result

    client: SmsAeroClient = SmsAeroClient()

    try:
        response = client.auth_check()
        result = {
            "ok": True,
            "provider": "smsaero",
            "success": bool(response.success),
            "message": response.message,
            "data": response.data
        }

        try:
            cache_set(key, result, timeout=600)
        except (ConnectionInterrupted, RedisError):
            pass
        return result
    except SmsAeroError as error:
        result = {"ok": False, "provider": "smsaero", "error": str(error)}

        try:
            cache_set(key, result, timeout=600)
        except (ConnectionInterrupted, RedisError):
            pass
        return result
