from django.urls import path

from .apps import UsersConfig
from .views import RequestCodeView, VerifyCodeView

app_name = UsersConfig.name

urlpatterns = [
    path("request-code/", RequestCodeView.as_view(), name="request_code"),
    path("auth/verify-code/", VerifyCodeView.as_view(), name="verify-code"),
]