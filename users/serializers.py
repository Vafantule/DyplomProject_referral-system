from django.conf import settings

from rest_framework import serializers

from .models import User
from .services import request_auth_code, verify_authentication_code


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


class VerifyCodeSerializer(serializers.Serializer):
    """
    Сериализатор для проверки кода авторизации телефона и выдачи JWT.
    """
    phone: serializers.CharField = serializers.CharField(max_length=32)
    code: serializers.CharField = serializers.CharField(max_length=4)

    def validate(self, attributes: dict) -> dict:
        """
        Проверка кода авторизации и привязка пользователя.
        """
        try:
            user: User = verify_authentication_code(phone=attributes["phone"], code=attributes["code"])
        except ValueError as error:
            raise serializers.ValidationError(str(error))
        attributes["user"] = user
        return attributes

    def create(self, validated_data: dict) -> User:
        """
        Возвращает аутентифицированного пользователя.
        """
        return validated_data["user"]
