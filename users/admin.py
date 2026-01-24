from __future__ import annotations

from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.core.exceptions import ValidationError

from .models import AuthenticationCode, User


class UserCreationForm(forms.ModelForm):
    """
    Форма создания пользователя.
    """
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)  # Пароль 1
    password2 = forms.CharField(label="Password confirmation", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("phone", )

    def clean_password2(self) -> str:
        password_1: str = self.cleaned_data.get("password1", "")
        password_2: str = self.cleaned_data.get("password2", "")
        if password_1 and password_2 and password_1 != password_2:
            raise ValidationError("Пароли не совпадают.")
        return password_2

    def save(self, commit: bool = True) -> User:
        user: User = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class UserChangeForm(forms.ModelForm):
    """
    Форма редактирования пользователя.
    """
    password = ReadOnlyPasswordHashField(label="Password")

    class Meta:
        model = User
        fields = (
            "phone",
            "password",
            "invite_code",
            "activated_invite",
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
            "user_permissions"
        )

    def clean_password(self) -> str:
        return self.initial["password"]


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """
    Административные настройки для пользователя.
    """
    form = UserChangeForm
    add_form = UserCreationForm
    model = User

    list_display = ("phone", "invite_code", "activated_invite", "is_staff", "is_active")
    list_filter = ("is_staff", "is_active", "is_superuser")
    search_fields = ("phone", "invite_code")
    ordering = ("phone",)

    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Referral", {"fields": ("invite_code", "activated_invite")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None,
         {"classes": ("wide",),
          "fields": ("phone", "password1", "password2", "is_staff", "is_superuser", "is_active")}),
    )
    readonly_fields = ("last_login", "date_joined", "invite_code")
    filter_horizontal = ("groups", "user_permissions")


@admin.register(AuthenticationCode)
class AuthenticationCodeAdmin(admin.ModelAdmin):
    """
    Административные настройки для подтверждения номера телефона.
    """
    list_display = ("phone", "code", "created_at", "used_at")
    search_fields = ("phone", "code")
