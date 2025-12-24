from __future__ import annotations

import random
import string
import time
from dataclasses import dataclass

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import User, AuthenticationCode


@dataclass(frozen=True)
class RequestCodeResult:
    """
    Результат запроса кода авторизации.
    """
    phone: str
    code: str


def _sleep_imitate_sms_sending() -> None:
    """
    Имитация задержки отправки внешнего SMS-сообщения — 1-2 секунды.
    """
    time.sleep(random.uniform(1.0, 2.0))


def generate_4_digit_code() -> str:
    """
    Генерирование 4-значного числового кода в виде строки (0000-9999).
    """
    return f"{random.randint(0, 9999):04d}"


def generate_invite_code() -> str:
    """
    Генерирование 6-символьного пригласительного кода.
    """
    alphabet: str = string.ascii_letters + string.digits
    return "".join(random.choice(alphabet) for _ in range(6))


@transaction.atomic
def request_auth_code(phone: str) -> RequestCodeResult:
    """
    Создание и сохранение кода авторизации для телефона с имитацией задержки.
    """
    _sleep_imitate_sms_sending()
    code: str = generate_4_digit_code()
    AuthenticationCode.objects.create(phone=phone, code=code)
    return RequestCodeResult(phone=phone, code=code)


def _is_code_expired(created_at) -> bool:
    """
    Возвращает True, если срок действия кода истек в соответствии с параметром settings.AUTH_CODE_TTL_SECONDS.
    """
    ttl: int = settings.AUTH_CODE_TTL_SECONDS
    return (timezone.now() - created_at).total_seconds() > ttl


@transaction.atomic
def verify_authentication_code(phone: str, code: str) -> User:
    """
    Проверяет код авторизации;
    создает пользователя при необходимости;
    возвращает пользователя.
    """
    auth_code: AuthenticationCode | None = (
        AuthenticationCode.objects.filter(phone=phone, code=code, used_at__is_null=True).order_by("-created_at").first()
    )
    if auth_code is None:
        raise ValueError("Неверный код активации")
    if _is_code_expired(auth_code.created_at):
        raise ValueError("Код активации истек")
    auth_code.used_at = timezone.now()
    auth_code.save(update_fields=["used_at"])

    user: User | None = User.objects.filter(phone=phone).first()
    if user is None:
        user = User(phone=phone, invite_code="------")
        user.set_unusable_password()
        user.save()

        for _ in range(20):
            candidate: str = generate_invite_code()
            if not User.objects.filter(invite_code=candidate).exists():
                user.invite_code = candidate
                user.save(update_fields=["invite_code"])
                break
        else:
            raise RuntimeError("Не удалось сгенерировать уникальный код приглашения.")
    return user


@transaction.atomic
def activate_invite_code(user: User, invite_code: str) -> User:
    """
    Активация пригласительного кода для пользователя (только один раз).
    """
    if user.activated_invite is not None:
        raise ValueError("Пригласительный код уже активирован.")
    owner: User | None = User.objects.filter(invite_code=invite_code).first()
    if owner is None:
        raise ValueError("Пригласительный код не существует")
    if owner.id == user.id:
        raise ValueError("Невозможно активировать собственный пригласительный код.")

    user.activated_invite = owner
    user.save(update_fields=["activated_invite"])
    return user
