from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import MagicMock, patch

from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from .models import AuthenticationCode, User
from .services import (PhoneFormatError, request_auth_code,
                       verify_authentication_code)
from .sms_aero import SmsAeroClient, SmsAeroResponse
from .tasks import cleanup_authentication_codes, smsaero_healthcheck


@override_settings(
    SMSAERO_USE_REAL_SENDING=False,
    SMSAERO_DEV_MODE=True,
    SMSAERO_STRICT_MODE=False,
    DEBUG=True,
    RETURN_DEBUG_AUTH_CODE=True,
    AUTH_CODE_TTL_SECONDS=300,
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "test-cache",
        }
    },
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

    def test_verify_code_returns_tokens(self) -> None:
        """
        verify-code должен вернуть refresh/access при корректном коде.
        """
        request_1 = self.client_http.post(
            "/api/auth/request-code/",
            data={"phone": "+79999999997"},
            content_type="application/json"
        )
        code: str = request_1.json()["debug_code"]
        request_2 = self.client_http.post(
            "/api/auth/verify-code/",
            data={"phone": "+79999999997", "code": code},
            content_type="application/json"
        )
        self.assertEqual(request_2.status_code, 200)

        payload: dict[str, Any] = request_2.json()
        self.assertTrue(payload.get("access"))
        self.assertTrue(payload.get("refresh"))
        self.assertEqual(payload["user"]["phone"], "+79999999997")

    def test_profile_requires_jwt(self) -> None:
        """
        Профиль без JWT должен вернуть 401.
        """
        request = self.client_http.get("/api/profile/")
        self.assertEqual(request.status_code, 401)

    def test_profile_with_jtw_returns_user_data(self) -> None:
        """
        Профиль с JWT должен вернуть данные пользователя.
        """
        request_1 = self.client_http.post(
            "/api/auth/request-code/",
            data={"phone": "+79999999996"},
            content_type="application/json"
        )
        code: str = request_1.json()["debug_code"]
        request_2 = self.client_http.post(
            "/api/auth/verify-code/",
            data={"phone": "+79999999996", "code": code},
            content_type="application/json"
        )
        access: str = request_2.json()["access"]

        request_3 = self.client_http.get("/api/profile/", HTTP_AUTHORIZATION=f"Bearer {access}")
        self.assertEqual(request_3.status_code, 200)

        profile: dict[str, Any] = request_3.json()
        self.assertEqual(profile["phone"], "+79999999996")
        self.assertTrue(profile["invite_code"])

    def test_activate_invite_code_success(self) -> None:
        """
        Пользователь B должен суметь активировать invite_code пользователя A.
        """
        request_user_a_1 = self.client_http.post(
            "/api/auth/request-code/",
            data={"phone": "+79999999995"},
            content_type="application/json"
        )
        code_user_a: str = request_user_a_1.json()["debug_code"]
        request_user_a_2 = self.client_http.post(
            "/api/auth/verify-code/",
            data={"phone": "+79999999995", "code": code_user_a},
            content_type="application/json"
        )
        access_user_a: str = request_user_a_2.json()["access"]
        invite_user_a: str = request_user_a_2.json()["user"]["invite_code"]

        request_user_b_1 = self.client_http.post(
            "/api/auth/request-code/",
            data={"phone": "+79999999994"},
            content_type="application/json"
        )
        code_user_b: str = request_user_b_1.json()["debug_code"]
        request_user_b_2 = self.client_http.post(
            "/api/auth/verify-code/",
            data={"phone": "+79999999994", "code": code_user_b},
            content_type="application/json"
        )
        access_user_b: str = request_user_b_2.json()["access"]

        request_activate = self.client_http.post(
            "/api/profile/activate-invite/",
            data={"invite_code": invite_user_a},
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {access_user_b}"
        )
        self.assertEqual(request_activate.status_code, 200)
        profile_user_b: dict[str, Any] = request_activate.json()
        self.assertEqual(profile_user_b["activated_invite_code"], invite_user_a)

        request_profile_user_a = self.client_http.get(
            "/api/profile/",
            HTTP_AUTHORIZATION=f"Bearer {access_user_a}"
        )
        self.assertEqual(request_profile_user_a.status_code, 200)
        profile_user_a: dict[str, Any] = request_profile_user_a.json()
        self.assertIn("+79999999994", profile_user_a["referrals"])

    def test_activate_invite_code_rejects_self(self) -> None:
        """
        Нельзя активировать собственный invite_code.
        """
        request_1 = self.client_http.post(
            "/api/auth/request-code/",
            data={"phone": "+79999999993"},
            content_type="application/json"
        )
        code: str = request_1.json()["debug_code"]
        request_2 = self.client_http.post(
            "/api/auth/verify-code/",
            data={"phone": "+79999999993", "code": code},
            content_type="application/json"
        )
        access: str = request_2.json()["access"]
        invite: str = request_2.json()["user"]["invite_code"]

        request_3 = self.client_http.post(
            "/api/profile/activate-invite/",
            data={"invite_code": invite},
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {access}"
        )
        self.assertEqual(request_3.status_code, 400)
        payload: dict[str, Any] = request_3.json()
        self.assertIn("invite_code", payload)


@override_settings(
    AUTH_CODE_TTL_SECONDS=60,
    SMSAERO_USE_REAL_SENDING=False,
    SMSAERO_DEV_MODE=True,
    SMSAERO_STRICT_MODE=False,
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "test-cache",
        }
    },
)
class UsersServicesTests(TestCase):
    """
    Юнит-тесты services.
    """
    def test_request_auth_code_creates_record(self) -> None:
        """
        request_auth_code должен создавать запись AuthenticationCode.
        """
        result = request_auth_code("89999999910")
        self.assertEqual(result.phone, "89999999910")
        self.assertTrue(AuthenticationCode.objects.filter(phone="89999999910", code=result.code).exists())

    def test_request_auth_code_invalid_phone_raises(self) -> None:
        """
        Невалидный номер должен вызвать PhoneFormatError.
        """
        with self.assertRaises(PhoneFormatError):
            request_auth_code("xyz")

    def test_verify_authentication_code_creates_user(self) -> None:
        """
        verify_authentication_code должен создать пользователя, если его нет.
        """
        result = request_auth_code("89999999901")
        user = verify_authentication_code("89999999901", code=result.code)
        self.assertIsInstance(user, User)
        self.assertEqual(user.phone, "89999999901")
        self.assertTrue(user.invite_code)

    def test_verify_authentication_code_rejects_wrong_code(self) -> None:
        """
        Если телефон верный, но код неверный — ошибка "Неверный код активации".
        """
        phone = "89999999801"
        result = request_auth_code(phone)
        wrong_code = "0000" if result.code != "0000" else "1111"
        with self.assertRaisesMessage(ValueError, "Неверный код активации"):
            verify_authentication_code(phone="89999999801", code=wrong_code)

    def test_verify_authentication_code_accepts_correct_code(self) -> None:
        """
        Правильный код должен успешно аутентифицировать.
        """
        phone = "89999999701"
        result = request_auth_code(phone)
        user = verify_authentication_code(phone="89999999701", code=result.code)
        self.assertEqual(user.phone, phone)

    @override_settings(AUTH_CODE_TTL_SECONDS=1)
    def test_verify_authentication_code_rejects_expired_code_strict(self) -> None:
        """Если код существует, но просрочен — ошибка 'Код активации истек'."""
        phone = "89999999601"
        AuthenticationCode.objects.create(phone=phone, code="9876")
        AuthenticationCode.objects.filter(phone=phone, code="9876").update(
            created_at=timezone.now() - timezone.timedelta(seconds=5))
        with self.assertRaisesMessage(ValueError, "Код активации истек"):
            verify_authentication_code(phone=phone, code="9876")


@override_settings(
    AUTH_CODE_TTL_SECONDS=60,
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "test-cache",
        }
    },
)
class UsersTasksTests(TestCase):
    """
    Юнит-тесты задач Celery.
    """
    def test_cleanup_authentication_codes_deletes_used_and_expired(self) -> None:
        """
        cleanup_authentication_codes удаляет просроченные записи.
        """
        now = timezone.now()
        AuthenticationCode.objects.create(
            phone="89999999501",
            code="2222",
            used_at=now
        )
        expired = AuthenticationCode.objects.create(
            phone="89999999401",
            code="3333",
            used_at=None
        )
        AuthenticationCode.objects.filter(pk=expired.pk).update(
            created_at=now - timedelta(seconds=3600)
        )
        AuthenticationCode.objects.create(
            phone="89999999301",
            code="4444",
            used_at=None
        )
        result: dict[str, Any] = cleanup_authentication_codes.run()
        self.assertEqual(result["deleted_used"], 1)
        self.assertEqual(result["deleted_expired"], 1)

        remaining = list(AuthenticationCode.objects.values_list("phone", flat=True))
        self.assertEqual(remaining, ["89999999301"])

    @override_settings(SMSAERO_HEALTHCHECK_ENABLED=False)
    def test_smsaero_healthcheck_skipped_when_disabled(self) -> None:
        """
        smsaero_healthcheck должен возвращать skipped=True, если SMSAERO_HEALTHCHECK_ENABLED=False.
        """
        with patch("users.tasks.cache_set") as cache_set_mock:
            result: dict[str, Any] = smsaero_healthcheck.run()
        self.assertTrue(result["ok"])
        self.assertTrue(result["skipped"])
        self.assertIn("reason", result)

        cache_set_mock.assert_called()

    @override_settings(SMSAERO_HEALTHCHECK_ENABLED=True)
    def test_smsaero_healthcheck_success(self) -> None:
        """
        smsaero_healthcheck должен возвращать ok=True при успешном auth_check().
        """
        fake_response: MagicMock = MagicMock()
        fake_response.success = True
        fake_response.message = "OK"
        fake_response.data = {"balance": 50}

        with patch("users.tasks.SmsAeroClient") as client_cls_mock:
            client_instance = client_cls_mock.return_value
            client_instance.auth_check.return_value = fake_response

            with patch("users.tasks.cache_set") as cache_set_mock:
                result: dict[str, Any] = smsaero_healthcheck.run()

        self.assertTrue(result["ok"])
        self.assertEqual(result["provider"], "smsaero")
        self.assertTrue(result["success"])
        self.assertEqual(result["message"], "OK")
        self.assertEqual(result["data"], {"balance": 50})

        client_instance.auth_check.assert_called_once()
        cache_set_mock.assert_called()

    @override_settings(SMSAERO_HEALTHCHECK_ENABLED=True)
    def test_smsaero_healthcheck_error(self) -> None:
        """
        smsaero_healthcheck должен возвращать ok=False при SmsAeroError.
        """
        from .sms_aero import SmsAeroError

        with patch("users.tasks.SmsAeroClient") as client_cls_mock:
            client_instance = client_cls_mock.return_value
            client_instance.auth_check.side_effect = SmsAeroError("boop")

            with patch("users.tasks.cache_set") as cache_set_mock:
                result: dict[str, Any] = smsaero_healthcheck.run()

        self.assertFalse(result["ok"])
        self.assertEqual(result["provider"], "smsaero")
        self.assertIn("error", result)
        self.assertEqual(result["error"], "boop")

        client_instance.auth_check.assert_called_once()
        cache_set_mock.assert_called()


@override_settings(
    SMSAERO_BASE_URL="https://example.test/v2",
    SMSAERO_EMAIL="tests@example.com",
    SMSAERO_API_KEY="test-key",
    SMSAERO_SIGN="TEST"
)
class SmsAeroClientTests(SimpleTestCase):
    """
Ю   нит-тесты клиента SmsAeroClient.
    """
    def test__request_success_returns_response_envelope(self) -> None:
        """
        _request: при success=True и response.ok=True должен вернуть SmsAeroResponse.
        """
        fake_http_response: MagicMock = MagicMock()
        fake_http_response.ok = True
        fake_http_response.status_code = 200
        fake_http_response.text = '{"success": true}'
        fake_http_response.json.return_value = {
            "success": True,
            "data": {"ping": "pong"},
            "message": "OK"
        }

        with patch("users.sms_aero.requests.request", return_value=fake_http_response) as request_mock:
            client: SmsAeroClient = SmsAeroClient()
            result: SmsAeroResponse = client._request("GET", "/auth", parameters=None)

        request_mock.assert_called_once()
        self.assertTrue(result.success)
        self.assertEqual(result.data, {"ping": "pong"})
        self.assertEqual(result.message, "OK")
        self.assertIn("success", result.raw_json)

    def test_auth_check_calls__request_with_auth_path(self) -> None:
        """
        auth_check: должен вызывать _request с методом GET и путём /auth.
        """
        client: SmsAeroClient = SmsAeroClient()
        expected: SmsAeroResponse = SmsAeroResponse(
            success=True,
            data={"ok": 2},
            message="OK",
            raw_json={
                "success": True,
                "data": {"ok": 2},
                "message": "OK"
            }
        )

        with patch.object(client, "_request", return_value=expected) as request_method_mock:
            result: SmsAeroResponse = client.auth_check()

        request_method_mock.assert_called_once_with(method="GET", path="/auth", parameters=None)
        self.assertEqual(result, expected)

    def test_send_sms_returns_id_when_data_id_dict(self) -> None:
        """
        send_sms: если response.data — dict с ключом id, должен вернуть int(id).
        """
        client: SmsAeroClient = SmsAeroClient()
        fake_response: SmsAeroResponse = SmsAeroResponse(
            success=True,
            data={"id": 21},
            message="OK",
            raw_json={
                "success": True,
                "data": {"id": 21},
                "message": "OK"
            }
        )

        with patch.object(client, "_request", return_value=fake_response) as request_method_mock:
            message_id: int = client.send_sms(number="89990000100", text="hello")

        request_method_mock.assert_called_once_with(
            method="GET",
            path="/sms/send",
            parameters={"number": "89990000100", "text": "hello", "sign": "TEST"}
        )
        self.assertEqual(message_id, 21)

    def test_sms_status_returns_dict_data(self) -> None:
        """
        sms_status: если response.data — dict, должен вернуть этот dict.
        """
        client: SmsAeroClient = SmsAeroClient()
        status_payload: dict[str, Any] = {"id": 77, "status": "delivered"}
        fake_response: SmsAeroResponse = SmsAeroResponse(
            success=True,
            data=status_payload,
            message="OK",
            raw_json={
                "success": True,
                "data": status_payload,
                "message": "OK"
            }
        )

        with patch.object(client, "_request", return_value=fake_response) as request_method_mock:
            result: dict[str, Any] = client.sms_status(message_id=77)
        request_method_mock.assert_called_once_with(
            method="GET",
            path="/sms/status",
            parameters={"id": 77},
        )
        self.assertEqual(result, status_payload)

    def test_sms_list_returns_data_as_is(self) -> None:
        """
        sms_list: должен вернуть response.data “как есть” (тип может быть любым).
        """
        client: SmsAeroClient = SmsAeroClient()
        list_payload: Any = [{"id": 11}, {"id": 22}]
        fake_response: SmsAeroResponse = SmsAeroResponse(
            success=True,
            data=list_payload,
            message="OK",
            raw_json={
                "success": True,
                "data": list_payload,
                "message": "OK"
            }
        )

        with patch.object(client, "_request", return_value=fake_response) as request_method_mock:
            result: Any = client.sms_list(page=2)
        request_method_mock.assert_called_once_with(
            method="GET",
            path="/sms/list",
            parameters={"page": 2},
        )
        self.assertEqual(result, list_payload)
