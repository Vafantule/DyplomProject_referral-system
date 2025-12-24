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
        verbose_name = "Владелец активированного кода"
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
        """
        Возвращает строковое представление.
        """
        return self.phone


class AuthenticationCode(models.Model):
    """
    Одноразовый 4-значный код подтверждения для номера телефона.
    """
    phone: models.CharField = models.CharField(max_length=32, db_index=True, verbose_name="Номер телефона")
    code: models.CharField =  models.CharField(max_length=4, verbose_name="Код активации")
    created_at: models.DateTimeField = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    used_at: models.DateTimeField = models.DateTimeField(blank=True, null=True, verbose_name="Дата использования")

    class Meta:
        verbose_name = "Код"
        indexes: list[models.Index] = [models.Index(fields=["phone", "created_at"])]

    @property
    def is_used(self) -> bool:
        """
        Возвращает True, если код был использован.
        """
        return self.used_at is not None
