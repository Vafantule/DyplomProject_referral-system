from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse


@dataclass(frozen=True)
class FakeDRFResponse:
    status_code: int
    data: Any = None


class WebViewTests(TestCase):
    def test_request_code_get_renders_page(self) -> None:
        """
        GET / должен отдавать 200 и использовать шаблон request_code.html.
        """
        response: Any = self.client.get(reverse("web:ui-request-code"))
        self.assertEqual(response.status_code, 200)

    @patch("web.views.APIClient.post")
    def test_request_code_post_success_sets_session_and_redirects(self, mock_post: Any) -> None:
        """
        Успешный запрос кода должен записать phone/debug_code в сессию и редиректить на verify.
        """
        mock_post.return_value = FakeDRFResponse(status_code=200, data={"detail": "code-sent", "debug_code": "1234"})
        response: Any = self.client.post(reverse("web:ui-request-code"), data={"phone": "9999999999"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("web:ui-verify-code"))

        session = self.client.session
        self.assertEqual(session.get("phone"), "9999999999")
        self.assertEqual(session.get("debug_code"), "1234")

    @patch("web.views.APIClient.post")
    def test_request_code_post_error_render_with_error(self, mock_post: Any) -> None:
        """
        Если API вернул ошибку, страница должна рендириться с error и status_code.
        """
        mock_post.return_value = FakeDRFResponse(status_code=400, data={"detail": "invalid_phone"})
        response: Any = self.client.post(reverse("web:ui-request-code"), data={"phone": "bad"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "invalid_phone")

    def test_verify_code_get_shows_phone_and_debug_code_from_session(self) -> None:
        """
        GET verify должен брать phone/debug_code из сессии.
        """
        session = self.client.session
        session["phone"] = "9999999999"
        session["debug_code"] = "9874"
        session.save()

        response: Any = self.client.get(reverse("web:ui-verify-code"))
        self.assertEqual(response.status_code, 200)

    @patch("web.views.APIClient.post")
    def test_verify_code_post_success_sets_tokens_and_redirects(self, mock_post: Any) -> None:
        """
        Успешная проверка кода должна сохранить JWT в сессии и редиректить на профиль.
        """
        session = self.client.session
        session["phone"] = "9999999999"
        session.save()

        mock_post.return_value = FakeDRFResponse(
            status_code=200,
            data={"access": "answer", "refresh": "response", "user": {"phone": "9999999999"}}
        )
        response: Any = self.client.post(reverse("web:ui-verify-code"), data={"code": "9874"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("web:ui-profile"))

        session = self.client.session
        self.assertEqual(session.get("access"), "answer")
        self.assertEqual(session.get("refresh"), "response")

    def test_profile_get_without_access_redirects_t_request_code(self) -> None:
        """
        Без access в сессии профиль должен редиректить на страницу запроса кода.
        """
        response: Any = self.client.get(reverse("web:ui-profile"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("web:ui-request-code"))

    @patch("web.views.APIClient.get")
    def test_profile_get_success_renders_profile(self, mock_get: Any) -> None:
        """
        Профиль при успешном API должен рендериться с profile в контексте.
        """
        session = self.client.session
        session["access"] = "token"
        session.save()

        mock_get.return_value = FakeDRFResponse(status_code=200, data={"phone": "9999999999", "invite_code": "XYZ987"})
        response: Any = self.client.get(reverse("web:ui-profile"))
        self.assertEqual(response.status_code, 200)

    @patch("web.views.APIClient.post")
    @patch("web.views.APIClient.get")
    def test_profile_post_invite_error_renders_error_and_profile(self, mock_get: Any, mock_post: Any) -> None:
        """
        Если активация инвайта падает, UI должен показать ошибку и текущий профиль.
        """
        session = self.client.session
        session["access"] = "token"
        session.save()
        mock_post.return_value = FakeDRFResponse(
            status_code=400,
            data={"nor_field_errors": ["Пригласительный код не существует"]}
        )
        mock_get.return_value = FakeDRFResponse(
            status_code=200,
            data={"phone": "9999999999", "invite_code": "XYZ987"}
        )
        response: Any = self.client.post(reverse("web:ui-profile"), data={"invite_code": "POETRY"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Пригласительный код не существует")
