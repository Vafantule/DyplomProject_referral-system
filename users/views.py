from __future__ import annotations

from typing import Any

from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (ActivateInviteSerializer, ProfileSerializer,
                          RequestCodeSerializer, VerifyCodeSerializer)
from .services import PhoneFormatError, SmsProviderUnavailableError
from .utils import cache_delete, cache_get, cache_set, profile_cache_key


class RequestCodeView(APIView):
    """
    Контроллер запроса 4-значного кода авторизации для телефонного номера.
    """
    permission_classes = [permissions.AllowAny]
    serializer_class = RequestCodeSerializer

    def post(self, request: Request) -> Response:
        serializer: RequestCodeSerializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            payload: dict[str, Any] = serializer.save()
        except PhoneFormatError as error:
            return Response(
                {"detail": "invalid_phone", "error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except SmsProviderUnavailableError as error:
            return Response(
                {"detail": "sms_provider_error", "error": str(error)},
                status=status.HTTP_502_BAD_GATEWAY
            )
        return Response(payload, status=status.HTTP_200_OK)


class VerifyCodeView(APIView):
    """
    Контроллер проверки кода авторизации и выдачи JWT-токена.
    """
    permission_classes = [permissions.AllowAny]
    serializer_class  = VerifyCodeSerializer

    def post(self, request: Request) -> Response:
        serializer: VerifyCodeSerializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        cache_delete(profile_cache_key(user.id))

        refresh: RefreshToken = RefreshToken.for_user(user)
        profile_data: dict[str, Any] = ProfileSerializer(user).data
        return Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "user": profile_data,
            },
            status=status.HTTP_200_OK,
        )


class ProfileView(APIView):
    """
    Контроллер получения данных профиля текущего пользователя.
    """
    serializer_class = ProfileSerializer

    def get(self, request: Request) -> Response:
        user_id: int = int(request.user.id)
        key: str = profile_cache_key(user_id)
        cached: Any = cache_get(key)
        if isinstance(cached, dict):
            return Response(cached, status=status.HTTP_200_OK)

        data: dict[str, Any] = self.serializer_class(request.user).data
        cache_set(key, data, timeout=60)
        return Response(data, status=status.HTTP_200_OK)


class ActivateInviteView(APIView):
    """
    Контроллер активации одного пригласительного кода для текущего пользователя.
    """
    serializer_class = ActivateInviteSerializer

    def post(self, request: Request) -> Response:
        serializer: ActivateInviteSerializer = self.serializer_class(
            data=request.data,
            context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        cache_delete(profile_cache_key(int(request.user.id)))

        data: dict[str, Any] = ProfileSerializer(request.user).data
        cache_set(profile_cache_key(int(request.user.id)), data, timeout=60)
        return Response(data, status=status.HTTP_200_OK)
