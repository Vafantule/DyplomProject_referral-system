from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (SpectacularAPIView,  # Документация
                                   SpectacularRedocView,
                                   SpectacularSwaggerView)

urlpatterns: list = [
    # path("", include("web.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]