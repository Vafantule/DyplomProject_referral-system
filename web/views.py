from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, redirect
from django.views import View
from rest_framework.test import APIClient


def _response_data(response: Any) -> dict[str, Any]:
    """
    Возвращает response.data в виде dict, если это возможно.
    """
    data: Any = getattr(response, "data", None)
    if isinstance(data, dict):
        return data
    return {}


class RequestCodePageView(View):
    """
    Контроллер страницы пользовательского интерфейса для запроса кода авторизации.
    """
    template_name: str = "request_code.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        """
        Отображает страницу ввода телефона.
        """
        return render(request, self.template_name, {})

    def post(self, request: HttpRequest) -> HttpResponse:
        """
        Отправляет номер телефона в API /api/auth/request-code/.
        """
        phone: str = request.POST.get("phone", "").strip()
        client: APIClient = APIClient()
        response: Any = client.post("/api/auth/request-code/", {"phone": phone}, format="json")

        if response.status_code != 200:
            return render(
                request,
                self.template_name,
                {
                    "phone": phone,
                    "error": getattr(response, "data", None),
                    "status_code": response.status_code
                }
            )
        payload: dict[str, Any] = _response_data(response)

        request.session["phone"] = phone
        request.session["debug_code"] = payload.get("debug_code")
        return redirect("web:ui-verify-code")


class VerifyCodePageView(View):
    """
    Контроллер страницы пользовательского интерфейса
    для проверки кода и хранения JWT в сессии.
    """
    template_name: str = "verify_code.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        """
        Отображает страницу ввода кода.
        """
        return render(
            request,
            self.template_name,
            {"phone": request.session.get("phone"), "debug_code": request.session.get("debug_code")},
        )

    def post(self, request: HttpRequest) -> HttpResponse:
        """
        Отправляет phone+code в API /api/auth/verify-code/ и сохраняет access/refresh в сессии.
        """
        phone: str = str(request.session.get("phone", "")).strip()
        code: str = request.POST.get("code", "").strip()
        client: APIClient = APIClient()
        response: Any = client.post("/api/auth/verify-code/", {"phone": phone, "code": code}, format="json")

        if response.status_code != 200:
            return render(
                request,
                self.template_name,
                {
                    "phone": phone,
                    "debug_code": request.session.get("debug_code"),
                    "error": getattr(response, "data", None),
                    "status_code": response.status_code
                },
            )
        payload: dict[str, Any] = _response_data(response)

        request.session["access"] = payload.get("access")
        request.session["refresh"] = payload.get("refresh")
        return redirect("web:ui-profile")


class ProfilePageView(View):
    """
    Контроллер страницы пользовательского интерфейса
    для просмотра профиля и активации пригласительного кода.
    """
    template_name: str = "profile.html"

    def _api_client_with_auth(self, access: str) -> APIClient:
        """
        Возвращает APIClient с заголовком Authorization: Bearer <access>.
        """
        client: APIClient = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return client


    def get(self, request: HttpRequest) -> HttpResponse:
        """
        Загружает профиль из API /api/profile/ и отображает страницу.
        """
        access: str | None = request.session.get("access")
        if not access:
            return redirect("web:ui-request-code")
        client: APIClient = self._api_client_with_auth(access)
        response: Any = client.get("/api/profile/")

        if response.status_code != 200:
            return render(
                request,
                self.template_name,
                {
                    "error": getattr(response, "data", None),
                    "status_code": response.status_code,
                    "profile": {}
                }
            )
        return render(
            request,
            self.template_name,
            {"profile": _response_data(response)}
        )

    def post(self, request: HttpRequest) -> HttpResponse:
        """
        Активирует invite_code через API /api/profile/activate-invite/ и отображает обновлённый профиль.
        """
        access: str | None = request.session.get("access")
        if not access:
            return redirect("web:ui-request-code")
        invite_code: str = request.POST.get("invite_code", "").strip()
        client: APIClient = self._api_client_with_auth(access)
        response: Any = client.post(
            "/api/profile/activate-invite/",
            {"invite_code": invite_code},
            format="json"
        )
        if response.status_code != 200:
            profile_response: Any = client.get("/api/profile/")
            profile_data: dict[str, Any] = (
                _response_data(profile_response)) if profile_response.status_code == 200 else {}
            return render(
                request,
                self.template_name,
                {
                    "profile": profile_data,
                    "error": getattr(response, "data", None),
                    "status_code": response.status_code
                }
            )
        return render(request, self.template_name, {"profile": _response_data(response)})
