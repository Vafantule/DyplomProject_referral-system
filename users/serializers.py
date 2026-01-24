from typing import Any

from django.conf import settings
from rest_framework import serializers

from .models import User
from .services import (activate_invite_code, request_auth_code,
                       verify_authentication_code)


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
        payload: dict[str, Any] = {"detail": "code_sent"}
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


class ProfileSerializer(serializers.ModelSerializer):
    """
    Сериализатор для ответа с данными профиля пользователя.
    """
    activated_invite_code: serializers.SerializerMethodField = serializers.SerializerMethodField()
    referrals: serializers.SerializerMethodField = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["phone", "invite_code", "activated_invite_code", "referrals"]

    def get_activated_invite_code(self, custom_object: User) -> str | None:
        """
        Возврат активированного кода приглашения, если он присутствует.
        """
        if custom_object.activated_invite is None:
            return None
        return custom_object.activated_invite.invite_code

    def get_referrals(self, custom_object: User) -> list[str]:
        """
        Возвращает список телефонов пользователей,
        которые активировали пригласительный код текущего пользователя.
        """
        return list(custom_object.referrals.order_by("phone").values_list("phone", flat=True))


class ActivateInviteSerializer(serializers.Serializer):
    """
    Сериализатор для активации чужого пригласительного кода.
    """
    invite_code: serializers.CharField = serializers.CharField(max_length=6)

    def validate(self, attributes: dict) -> dict:
        """
        Проверка и входных данных для текущего пользователя.
        """
        if not attributes.get("invite_code"):
            raise serializers.ValidationError({"invite_code": "Пригласительный код обязателен."})
        return attributes

    def create(self, validated_data: dict[str, Any]) -> User:
        """
        Активация кода приглашения для текущего пользователя и возврат пользователя.
        """
        user: User = self.context["request"].user
        try:
            activate_invite_code(user=user, invite_code=validated_data["invite_code"])
        except ValueError as error:
            raise serializers.ValidationError({"invite_code": str(error)})
        user.refresh_from_db()
        return user
