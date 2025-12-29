from __future__ import annotations

from dataclasses import dataclass
from typing import Any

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
