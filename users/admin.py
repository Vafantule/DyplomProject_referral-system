from django.contrib import admin

from .models import User, AuthenticationCode
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """
    Административные настройки для пользователя.
    """
    list_display = ("phone", "invite_code", "activated_invite", "is_staff", "is_active")
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Referral", {"fields": ("invite_code", "activated_invite")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"fields": ("phone", "password1", "password2")})
    )
    search_fields = ("phone", "invite_code")
    ordering = ("phone",)
    readonly_fields = ("date_joined", "last_login")
    filter_horizontal = ("groups", "user_permissions")


@admin.register(AuthenticationCode)
class AuthenticationCodeAdmin(admin.ModelAdmin):
    """
    Административные настройки для подтверждения номера телефона.
    """
    list_display = ("phone", "code", "created_at", "used_at")
    search_fields = ("phone", "code")
