from __future__ import annotations

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """
    Модель пользователя, использующая телефон в качестве уникального идентификатора.
    """
    phone: models.CharField = models.CharField(max_length=32, unique=True, verbose_name="Номер телефона")
    invite_code: models.CharField = models.CharField(max_length=6, unique=True, verbose_name="Пригласительный код")
    activated_invite: models.ForeignKey = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="referrals",
        verbose_name = "Владелец Активированного кода"
    )
    is_staff: models.BooleanField = models.BooleanField(default=False, verbose_name = "Администрирование")
    is_active: models.BooleanField = models.BooleanField(default=True, verbose_name = "Активный")
    date_joined: models.DateTimeField = models.DateTimeField(default=timezone.now, verbose_name = "Дата регистрации")

    USERNAME_FIELD: str = "phone"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self) -> str:
        return self.phone
