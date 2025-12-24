from django.contrib import admin

from .models import User, AuthenticationCode
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """
    Административные настройки для пользователя.
    """
    list_display = ("phone", "invite_code", "activated_code", "is_staff", "is_active")
    fieldsets = (
        (None, {"fields": ("phone", "invite_code", "activated_code")}),
        ("Permissions", {"fields": ("is_staff", "is_active", "is_superuser", "groups", "user_permissions")})
    )
    add_fieldsets = (
        (None, {"fields": ("phone",)})
    )
    search_fields = ("phone", "invite_code")
    ordering = ("phone",)
    readonly_fields = ("invite_code",)
    filter_horizontal = ("group", "user_permissions")


@admin.register(AuthenticationCode)
class AuthenticationCodeAdmin(admin.ModelAdmin):
    """
    Административные настройки для подтверждения номера телефона.
    """
    list_display = ("phone", "code", "created_at", "used_at")
    search_fields = ("phone", "code")
