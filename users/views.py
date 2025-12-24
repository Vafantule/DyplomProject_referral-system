from __future__ import annotations

from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RequestCodeSerializer


class RequestCodeView(APIView):
    """
    Контроллер запроса 4-значного кода авторизации для телефонного номера.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request: Request) -> Response:
        serializer: RequestCodeSerializer = RequestCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload: dict = serializer.save()
        return Response(payload, status=status.HTTP_200_OK)
