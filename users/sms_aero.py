from __future__ import annotations
from dataclasses import dataclass
from typing import Any

import requests
from django.conf import settings


@dataclass(frozen=True)
class SmsAeroResponse:
    """
    Ответ SMS Aero Gate API v2.
    """
    success: bool
    data: Any
    message: str | None
    raw_json: dict[str, Any]


class SmsAeroError(RuntimeError):
    """
    Возбуждение ошибки, SMS Aero возвращает сообщение об ошибке или неожиданный ответ.
    """


class SmsAeroClient:
    """
    Клиент SMS Aero Gate API v2 с HTTP Basic Auth (пользователь + api_key).
    """
    def __init__(self) -> None:
        """
        Инициализированный клиент из настроек Django.
        """
        self.base_url: str = settings.SMSAERO_BASE_URL.rstrip("/")
        self.user: str = settings.SMSAERO_EMAIL
        self.api_key: str = settings.SMSAERO_API_KEY
        self.sigh: str = settings.SMSAERO_SIGN


    def _request(self, method: str, path: str, parameters: dict[str, Any] | None = None) -> SmsAeroResponse:
        """
        Отправка запроса в SMS Aero и анализ стандартного конвертированного ответа.
        """
        if not self.user or not self.api_key:
            raise SmsAeroError("Параметры SMSAERO_USER/SMSAERO_API_KEY не настроены.")

        url: str = f"{self.base_url}{path}"
        response = requests.request(
            method=method,
            url=url,
            params=parameters,
            auth=(self.user, self.api_key),
            timeout=15
        )

        try:
            payload: dict[str, Any] = response.json()
        except ValueError as error:
            raise SmsAeroError(f": {response.text}") from error

        if "success" not in payload:
            raise SmsAeroError(f"Ответ от SMS Aero, не в формате JSON: {payload}")

        success: bool = bool(payload.get("success"))
        data: Any = payload.get("data")
        message: str | None = payload.get("message")

        if not response.ok or not success:
            raise SmsAeroError(f"Ошибка Sms Aero: http={response.status_code}, message={message}, data={data}")
        return SmsAeroResponse(success=success, data=data, message=message, raw_json=payload)
