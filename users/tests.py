from __future__ import annotations

from typing import Any
from django.test import TestCase, override_settings, Client

from .models import AuthenticationCode


@override_settings(
    SMSAERO_USE_REAL_SENDING=False,
    SMSAERO_DEV_MODE=True,
    SMSAERO_STRICT_MODE=False,
    DEBUG=True,
    RETURN_DEBUG_AUTH_CODE=True,
    AUTH_CODE_TTL_SECONDS=300
)
class UsersApiTests(TestCase):
    """
    Тестирование API.
    """
    def setUp(self) -> None:
        self.client_http: Client = Client()

    def test_request_code_returns_debug_code_in_dev(self) -> None:
        """
        request-code должен вернуть debug_code при включенном RETURN_DEBUG_AUTH_CODE.
        """
        url: str = "/api/auth/request-code/"
        response: Any = self.client_http.post(url, data={"phone": 79999999998}, content_type="application/json")
        self.assertEqual(response.status_code, 200)

        payload: dict[str, Any] = response.json()
        self.assertEqual(payload.get("detail"), "code_sent")
        self.assertTrue(payload.get("debug_code"))
        self.assertTrue(AuthenticationCode.objects.filter(phone="79999999998").exists())
