from django.urls import path

from .apps import WebConfig
from .views import RequestCodePageView

app_name = WebConfig.name

urlpatterns = [
    path("", RequestCodePageView.as_view(), name="ui-request-code"),
]
