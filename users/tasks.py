from __future__ import annotations

from datetime import timedelta
from typing import Any

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from .models import AuthenticationCode


@shared_task(bind=True, name="users.tasks.cleanup_authentication_codes")
def cleanup_authentication_codes(self: Any) -> dict[str, Any]:
    """
    Периодическая очистка таблицы AuthenticationCode.
    """
    ttl_seconds: int = int(getattr(settings, "AUTH_CODE_TTL_SECONDS", 300))
    cutoff = timezone.now() - timedelta(seconds=ttl_seconds)
    deleted_used, _ = AuthenticationCode.objects.filter(used_at__isnull=False).delete()
    deleted_expired, _ = AuthenticationCode.objects.filter(used_at__isnull=True, created_at__lt=cutoff).delete()

    return {"deleted_used": int(deleted_used), "deleted_expired": int(deleted_expired)}
