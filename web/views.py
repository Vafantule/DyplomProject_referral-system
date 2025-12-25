from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, redirect
from django.views import View
from rest_framework.test import APIClient


class RequestCodePageView(View):
    """
    Контроллер страницы пользовательского интерфейса для запроса кода авторизации.
    """
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "request_code.html", {})

    def post(self, request: HttpRequest) -> HttpResponse:
        phone: str = request.POST.get("phone", "")
        client: APIClient = APIClient()
        response = client.post("/api/auth/request-code/", {"phone": phone}, format="json")
        request.session["phone"] = phone
        request.session["debug-code"] = (getattr(response, "data", {}) or {}).get("debug_code")
        return redirect("ui-verify-code")


class VerifyCodePageView(View):
    """
    Контроллер страницы пользовательского интерфейса
    для проверки кода и хранения JWT в сессии.
    """
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(
            request,
            "verify_code.html",
            {"phone": request.session.get("phone"), "debug_code": request.sessioin.get("debug_code")},
        )

    def post(self, request: HttpRequest) -> HttpResponse:
        phone: str = request.session.get("phone", "")
        code: str = request.POST.get("code", "")
        client: APIClient = APIClient()
        response = client.post("/api/auth/verify-code/", {"phone": phone, "code": code}, format="json")
        if response.status_code != 200:
            return render(
                request,
                "verify_code.html",
                {
                    "phone": phone,
                    "error": getattr(response, "data", None),
                },
            )
        request.session["access"] = response.data["access"]
        request.session["refresh"] = response.data["refresh"]
        return redirect("ui-profile")
