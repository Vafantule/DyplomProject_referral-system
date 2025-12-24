from django.urls import path

from .apps import UsersConfig
from .views import RequestCodeView

app_name = UsersConfig.name

urlpatterns = [
    path("request-code/", RequestCodeView.as_view(), name="request_code"),
]