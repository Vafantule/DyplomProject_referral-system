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
        self.sign: str = settings.SMSAERO_SIGN


    def _request(self, method: str, path: str, parameters: dict[str, Any] | None = None) -> SmsAeroResponse:
        """
        Отправка запроса в SMS Aero и анализ стандартного конвертированного ответа.
        """
        if not self.user or not self.api_key:
            raise SmsAeroError("Параметры SMSAERO_EMAIL/SMSAERO_API_KEY не настроены.")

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
            raise SmsAeroError(f"Ответ SMS Aero, не в формате JSON: {response.text}") from error

        if "success" not in payload:
            raise SmsAeroError(f"Ответ SMS Aero без поля success: {payload}")

        success: bool = bool(payload.get("success"))
        data: Any = payload.get("data")
        message: str | None = payload.get("message")

        if not response.ok or not success:
            raise SmsAeroError(f"Ошибка Sms Aero: http={response.status_code}, message={message}, data={data}")
        return SmsAeroResponse(success=success, data=data, message=message, raw_json=payload)

    def auth_check(self) -> SmsAeroResponse:
        """
        Проверка авторизации, используя конечную точку /auth.
        """
        return self._request(method="GET", path="/auth", parameters=None)

    def send_sms(self, number: str, text: str) -> int:
        """
        Отправка одного SMS-сообщения через /sms/send и
        получение идентификатора сообщения от провайдера.
        """
        parameters: dict[str, Any] = {"number": number, "text": text, "sign": self.sigh}

        # Тестовый запрос для проверки работы.
        # response: SmsAeroResponse = self._request(method="GET", path="/sms/testsend", parameters=parameters)

        # Рабочий запрос для проведения отправки сообщений.
        response: SmsAeroResponse = self._request(method="GET", path="/sms/send", parameters=parameters)

        # if not isinstance(response.data, list) or not response.data:
        #     raise SmsAeroError(f"Неожиданные данные для send_sms: {response.data}")
        #
        # first_element: Any = response.data[0]
        # if not isinstance(first_element, dict) or "id" not in first_element:
        #     raise SmsAeroError(f"Неожиданный элемент send_sms: {first_element}")
        # return int(first_element["id"])

        if isinstance(response.data, dict):
            if "id" not in response.data:
                raise SmsAeroError(f"Неожиданный data(dict) для send_sms без id: {response.data}")
            return int(response.data["id"])
        if isinstance(response.data, list):
            if not response.data:
                raise SmsAeroError("Неожиданные данные для send_sms: пустой список data.")
            first_element: Any = response.data[0]
            if not isinstance(first_element, dict) or "id" not in first_element:
                raise SmsAeroError(f"Неожиданный элемент send_sms: {first_element}")
            return int(first_element["id"])
        raise SmsAeroError(f"Неожиданный тип data для send_sms: "
                           f"type={type(response.data).__name__}, "
                           f"value={response.data}")

    def sms_status(self, message_id: int) -> dict[str, Any]:
        """
        Получение статуса SMS через /sms/status и
        возврат словаря данных в ответ.
        """
        response: SmsAeroResponse = self._request(method="GET", path="/sms/status", parameters={"id": message_id})

        if not  isinstance(response.data, dict):
            raise SmsAeroError(f"Неожиданные данные для sms_status: {response.data}")
        return response.data

    def sms_list(self, page: int | None = None) -> Any:
        """
        Получение списка SMS через /sms/list (опционально с помощью страницы).
        """
        parameters: dict[str, Any] | None = {"page": page} if page is not None else None
        response: SmsAeroResponse = self._request(method="GET", path="/sms/list", parameters=parameters)
        return response.data
