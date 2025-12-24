from django.conf import settings

from rest_framework import serializers

from .services import request_auth_code


class RequestCodeSerializer(serializers.Serializer):
    """
    Сериализатор для запроса кода авторизации по телефону.
    """
    phone: serializers.CharField = serializers.CharField(max_length=32)

    def create(self, validated_data: dict) -> dict:
        """
        Создание запроса на получение кода авторизации и возврат ответа.
        """
        result = request_auth_code(phone=validated_data["phone"])
        payload: dict = {"detail": "code_sent"}
        if settings.DEBUG and settings.RETURN_DEBUG_AUTH_CODE:
            payload["debug_code"] = result.code
        return payload
