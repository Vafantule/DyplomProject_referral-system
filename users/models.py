from __future__ import annotations

from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone

from .utils import generate_invite_code


class UserManager(BaseUserManager):
    """
    Менеджер пользователей для аутентификации по телефону.
    """
    def create_user(self, phone: str, **extra_fields: object) -> "User":
        """
        Создает и сохраняет пользователя с указанным номером телефона.
        """
        if not phone:
            raise ValueError("Номер телефона должен быть указан.")
        phone_normalized: str = str(phone).strip()
        user: User = self.model(phone=phone_normalized, **extra_fields)
        user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone: str, password: str | None = None, **extra_fields: object) -> "User":
        """
        Создает и сохраняет суперпользователя с указанным номером телефона.
        """
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        user: User = self.create_user(phone=phone, **extra_fields)

        if password:
            user.set_password(password)
            user.save(update_fields=["password"])
        return user


class User(AbstractBaseUser, PermissionsMixin):
    """
    Модель пользователя, использующая телефон в качестве уникального идентификатора.
    """
    phone: models.CharField = models.CharField(max_length=32, unique=True, verbose_name="Номер телефона")
    invite_code: models.CharField = models.CharField(
        max_length=6,
        unique=True,
        blank=True,
        default="",
        verbose_name="Пригласительный код"
    )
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

    objects: UserManager = UserManager()

    USERNAME_FIELD: str = "phone"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """
        Перед сохранением убедиться, что параметр invite_code задан и является уникальным.
        """
        if not self.invite_code:
            for _ in range(50):
                candidate: str = generate_invite_code()
                if not User.objects.filter(invite_code=candidate).exists():
                    self.invite_code = candidate
                    break
        super().save(*args, **kwargs)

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
