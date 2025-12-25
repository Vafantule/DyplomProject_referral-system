from __future__ import annotations

from django.shortcuts import render, redirect
from django.views import View
from rest_framework.request import Request
from rest_framework.test import APIClient


class RequestCodePageView(View):
    """
    Контроллер страницы пользовательского интерфейса для запроса кода авторизации.
    """
    def get(self, request: Request):
        return render(request, "request_code.html", {})

    def post(self, request: Request):
        phone: str = request.POST.get("phone", "")
        client: APIClient = APIClient()
        response = client.post("/api/auth/request-code/", {"phone": phone}, format="json")
        request.session["phone"] = phone
        request.session["debug-code"] = response.data.get("debug-code")
        return redirect("ui-verify-code")
