from django.urls import path

from .apps import WebConfig
from .views import RequestCodePageView, VerifyCodePageView

app_name = WebConfig.name

urlpatterns = [
    path("", RequestCodePageView.as_view(), name="ui-request-code"),
    path("verify/", VerifyCodePageView.as_view(), name="ui-verify-code"),
]
