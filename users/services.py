from __future__ import annotations

import random
import re
from dataclasses import dataclass

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import User, AuthenticationCode
from .sms_aero import SmsAeroClient, SmsAeroError
from .utils import generate_invite_code


@dataclass(frozen=True)
class RequestCodeResult:
    """
    Результат запроса кода авторизации.
    """
    phone: str
    code: str
    normalized_phone: str

class PhoneFormatError(ValueError):
    """
    Ошибка формата номера телефона недействительного для отправки SMS.
    """

class SmsProviderUnavailableError(RuntimeError):
    """
    Ошибка, если поставщик услуг SMS недоступен или возвращает ошибку.
    """


def normalize_phone_for_smsaero(phone: str) -> str:
    """
    Приведение номера телефона в стандартный формат,
    состоящий только из цифр,
    используемый SMS Aero (например, 79990000000).
    """
    cleaned: str = re.sub(r"[^\d+]", "", phone)
    cleaned = cleaned.lstrip("+")
    return cleaned


def validate_phone_for_smsaero(phone:str) -> str:
    """
    Проверка номера телефона и возврат нормализованного номера, подходящего для SMS Aero.
    """
    normalized: str = normalize_phone_for_smsaero(phone)
    if not normalized.isdigit():
        raise PhoneFormatError("Телефон должен содержать только цифры после нормализации.")
    if len(normalized) < 10 or len(normalized) > 15:
        raise PhoneFormatError("Длина телефонного номера должна составлять от 10 до 15 цифр.")
    if normalized.startswith("8") and len(normalized) == 11:
        normalized = "7" + normalized[1:]
    if normalized.startswith("7") and len(normalized) != 11:
        raise PhoneFormatError("Российские телефонные номера должны состоять из 11 цифр и начинаться с цифры 7.")
    return normalized


def generate_4_digit_code() -> str:
    """
    Генерирование 4-значного числового кода в виде строки (0000-9999).
    """
    return f"{random.randint(0, 9999):04d}"


def _dev_mode_enabled() -> bool:
    """
    DEV-режим отправки: разрешает тестировать без реального SMS.
    """
    return (bool(getattr(settings, "SMSAERO_DEV_MODE", False))
            and not bool(getattr(settings, "SMSAERO_STRICT_MODE", True)))


def _send_auth_code_via_smsaero_strict(phone: str, code: str) -> int:
    """
    Отправка кода авторизации строго через SMS Aero:
    вызывание ошибки PhoneFormatError или SmsProviderUnavailableError.
    """
    normalized: str = validate_phone_for_smsaero(phone)

    if not settings.SMSAERO_USE_REAL_SENDING:
        if _dev_mode_enabled():
            return 0
        raise SmsProviderUnavailableError("Отправка SMS-сообщений отключена "
                                          "(SMSAERO_USE_REAL_SENDING=0 or False).")
    client: SmsAeroClient = SmsAeroClient()
    text: str = f"Ваш код авторизации: {code}"

    try:
        message_id: int = client.send_sms(number=normalized, text=text)
    except SmsAeroError as error:
        if _dev_mode_enabled():
            return 0
        raise SmsProviderUnavailableError(str(error)) from error
    return message_id


@transaction.atomic
def request_auth_code(phone: str) -> RequestCodeResult:
    """
    Создание и сохранение кода авторизации для телефона с имитацией задержки.
    """
    code: str = generate_4_digit_code()
    validate_phone_for_smsaero(phone)
    AuthenticationCode.objects.create(phone=phone, code=code)
    _send_auth_code_via_smsaero_strict(phone=phone, code=code)
    return RequestCodeResult(phone=phone, normalized_phone=normalize_phone_for_smsaero(phone), code=code)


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
        AuthenticationCode.objects.filter(phone=phone, code=code, used_at__isnull=True).order_by("-created_at").first()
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
    owner: User | None = User.objects.filter(invite_code=invite_code).first()
    if owner is None:
        raise ValueError("Пригласительный код не существует")
    if owner.id == user.id:
        raise ValueError("Невозможно активировать собственный пригласительный код.")
    if user.activated_invite is not None:
        if user.activated_invite_id == owner.id:
            raise ValueError("Этот пригласительный код уже активирован.")
        raise ValueError("Пригласительный код уже активирован.")

    user.activated_invite = owner
    user.save(update_fields=["activated_invite"])
    return user
