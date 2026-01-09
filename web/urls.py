from django.urls import path

from .apps import WebConfig
from .views import ProfilePageView, RequestCodePageView, VerifyCodePageView

app_name = WebConfig.name

urlpatterns = [
    path("", RequestCodePageView.as_view(), name="ui-request-code"),
    path("profile/user/verify/", VerifyCodePageView.as_view(), name="ui-verify-code"),
    path("profile/user/", ProfilePageView.as_view(), name="ui-profile"),
]
